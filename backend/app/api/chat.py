import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import Response
from ..core import config
from sqlalchemy import select
from .. import schemas as s
from ..core.db import get_db
from ..core.security import anyone, rate_limit
from ..models import Conversation, Message
from ..services.llm import LLMConfigurationError
from ..services.rag import answer
from ..services.tickets import classify, least_loaded
from ..services import storage
from ..services.realtime import publish

router = APIRouter(prefix="/conversations", tags=["chat"])

def readable(db, cid, u):
    """المالك دائماً، والموظفون للتذاكر فقط."""
    c = db.get(Conversation, cid)
    if not c or (c.user_id != u["sub"] and (u["role"] == "customer" or c.status == "bot")):
        raise HTTPException(404)
    return c

@router.post("/ask")
def ask(body: s.AskIn, u=Depends(rate_limit), db=Depends(get_db)):
    if body.conversation_id:
        conv = db.get(Conversation, body.conversation_id)
        if not conv or conv.user_id != u["sub"]:
            raise HTTPException(404)
    else:
        conv = Conversation(user_id=u["sub"])
        db.add(conv); db.flush()
    try:
        r = answer(db, body.text, u["role"])
    except LLMConfigurationError as exc:
        raise HTTPException(503, str(exc)) from exc
    escalate = not r["found"] and u["role"] == "customer"
    if not r["found"]:
        r["text"] = "لا أملك إجابة موثوقة." + (" تم تحويل سؤالك إلى موظف." if escalate else "")
    if escalate:
        conv.status = "escalated"
        conv.category, conv.priority = classify(body.text)
        conv.assigned_to = conv.assigned_to or least_loaded(db)
    db.add(Message(conversation_id=conv.id, sender="user", text=body.text, answered=r["found"]))
    db.add(Message(conversation_id=conv.id, sender="bot", text=r["text"], sources=r["sources"]))
    publish(f"user:{u['sub']}", {"type": "conversation.updated", "conversation_id": conv.id})
    if escalate:
        publish("staff", {"type": "ticket.created", "conversation_id": conv.id})
    db.commit()
    return {"conversation_id": conv.id, **r}

@router.get("", response_model=list[s.ConversationOut])
def mine(u=Depends(anyone), db=Depends(get_db)):
    q = select(Conversation).where(Conversation.user_id == u["sub"]).order_by(Conversation.id.desc())
    return db.scalars(q).all()

@router.get("/{cid}/messages", response_model=list[s.MessageOut])
def messages(cid: int, u=Depends(anyone), db=Depends(get_db)):
    readable(db, cid, u)
    return db.scalars(select(Message).where(Message.conversation_id == cid).order_by(Message.id)).all()

@router.post("/messages/{mid}/rate")
def rate(mid: int, value: int, u=Depends(anyone), db=Depends(get_db)):
    m = db.get(Message, mid)
    if not m or m.sender != "bot" or value not in (1, -1) or db.get(Conversation, m.conversation_id).user_id != u["sub"]:
        raise HTTPException(404)
    m.rating = value
    db.commit()
    return {"ok": True}

MAGIC = {".png": b"\x89PNG", ".jpg": b"\xff\xd8\xff", ".pdf": b"%PDF"}

@router.post("/{cid}/attachments")
def attach(cid: int, file: UploadFile, u=Depends(rate_limit), db=Depends(get_db)):
    conv = db.get(Conversation, cid)
    if not conv or conv.user_id != u["sub"]:
        raise HTTPException(404)
    ext = Path(file.filename or "").suffix.lower().replace(".jpeg", ".jpg")
    data = file.file.read(config.MAX_UPLOAD + 1)
    if ext not in MAGIC or not data.startswith(MAGIC[ext]) or len(data) > config.MAX_UPLOAD:
        raise HTTPException(422, "يسمح بصور PNG وJPG وملفات PDF حتى 10MB")
    name = f"{uuid.uuid4().hex}{ext}"
    storage.put(name, data)
    db.add(Message(conversation_id=cid, sender="user", text="مرفق", attachment=name))
    db.commit()
    return {"ok": True}

@router.get("/messages/{mid}/attachment")
def download(mid: int, u=Depends(anyone), db=Depends(get_db)):
    m = db.get(Message, mid)
    if not m or not m.attachment:
        raise HTTPException(404)
    readable(db, m.conversation_id, u)
    return Response(
        storage.read(m.attachment),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{m.attachment}"'},
    )
