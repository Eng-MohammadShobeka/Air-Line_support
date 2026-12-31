import re
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select
from .. import schemas as s
from ..core.db import get_db
from ..core.security import admin, anyone, rate_limit, staff
from ..services.tickets import draft_reply
from ..models import Conversation, Document, DocumentRead, Message, ReplyDraft, Suggestion
from ..services.realtime import publish

router = APIRouter()

def redact(text: str) -> str:  # تنقية أولية، والمراجعة البشرية تبقى ضرورية
    return re.sub(r"\+?\d[\d\s-]{6,}\d", "[number]", re.sub(r"\S+@\S+", "[email]", text))

@router.post("/suggested-questions")
def suggest(body: s.TextIn, u=Depends(rate_limit), db=Depends(get_db)):
    text = " ".join(redact(body.text).split())
    if not db.scalar(select(Suggestion.id).where(func.lower(Suggestion.text) == text.lower())):
        db.add(Suggestion(text=text)); db.commit()
    return {"ok": True}

@router.get("/suggested-questions")
def approved(u=Depends(anyone), db=Depends(get_db)):
    return db.scalars(select(Suggestion.text).where(Suggestion.status == "approved").limit(8)).all()

@router.get("/suggested-questions/pending", response_model=list[s.SuggestionOut])
def pending(u=Depends(admin), db=Depends(get_db)):
    return db.scalars(select(Suggestion).where(Suggestion.status == "pending")).all()

def decide(db, sid, status):
    row = db.get(Suggestion, sid)
    if not row:
        raise HTTPException(404)
    row.status = status; db.commit()
    return {"ok": True}

@router.post("/suggested-questions/{sid}/approve")
def approve(sid: int, u=Depends(admin), db=Depends(get_db)):
    return decide(db, sid, "approved")

@router.post("/suggested-questions/{sid}/reject")
def reject(sid: int, u=Depends(admin), db=Depends(get_db)):
    return decide(db, sid, "rejected")

@router.get("/tickets", response_model=list[s.ConversationOut])
def tickets(u=Depends(staff), db=Depends(get_db)):
    return db.scalars(select(Conversation).where(Conversation.status == "escalated").order_by(Conversation.priority, Conversation.id)).all()

@router.post("/tickets/{cid}/reply")
def reply(cid: int, body: s.TextIn, u=Depends(staff), db=Depends(get_db)):
    c = db.get(Conversation, cid)
    if not c or c.status != "escalated":
        raise HTTPException(404)
    db.add(Message(conversation_id=cid, sender="employee", text=body.text))
    c.status = "closed"
    db.execute(delete(ReplyDraft).where(ReplyDraft.conversation_id == cid))
    publish(f"user:{c.user_id}", {"type": "conversation.updated", "conversation_id": cid})
    publish("staff", {"type": "ticket.closed", "conversation_id": cid})
    db.commit()
    return {"ok": True}

@router.post("/tickets/{cid}/draft")
def draft(cid: int, u=Depends(staff), db=Depends(get_db)):
    c = db.get(Conversation, cid)
    if not c or c.status != "escalated":
        raise HTTPException(404)
    result = draft_reply(db, cid)
    row = db.scalar(select(ReplyDraft).where(ReplyDraft.conversation_id == cid))
    if row:
        row.user_id, row.summary, row.text = u["sub"], result["summary"], result["draft"]
    else:
        db.add(ReplyDraft(conversation_id=cid, user_id=u["sub"], summary=result["summary"], text=result["draft"]))
    db.commit()
    return result

@router.get("/tickets/{cid}/draft")
def saved_draft(cid: int, u=Depends(staff), db=Depends(get_db)):
    conv = db.get(Conversation, cid)
    if not conv or conv.status != "escalated":
        raise HTTPException(404)
    row = db.scalar(select(ReplyDraft).where(ReplyDraft.conversation_id == cid))
    return {"summary": row.summary, "draft": row.text} if row else {"summary": "", "draft": ""}

@router.put("/tickets/{cid}/draft")
def save_draft(cid: int, body: s.TextIn, u=Depends(staff), db=Depends(get_db)):
    conv = db.get(Conversation, cid)
    if not conv or conv.status != "escalated":
        raise HTTPException(404)
    row = db.scalar(select(ReplyDraft).where(ReplyDraft.conversation_id == cid))
    if row:
        row.user_id, row.text = u["sub"], body.text
    else:
        db.add(ReplyDraft(conversation_id=cid, user_id=u["sub"], text=body.text))
    db.commit()
    return {"ok": True}

@router.get("/reports/summary")
def summary(u=Depends(admin), db=Depends(get_db)):
    data = dict(db.execute(select(Conversation.status, func.count()).group_by(Conversation.status)).all())
    for value, key in ((1, "helpful"), (-1, "unhelpful")):
        data[key] = db.scalar(select(func.count()).where(Message.rating == value))
    asked = select(func.count()).where(Message.answered.is_not(None))
    total = db.scalar(asked)
    data["auto_rate"] = round(100 * db.scalar(asked.where(Message.answered)) / total) if total else 0
    wait = db.scalar(select(func.avg(func.extract("epoch", Message.created_at - Conversation.created_at)))
        .join(Conversation, Conversation.id == Message.conversation_id).where(Message.sender == "employee"))
    data["reply_minutes"] = round(float(wait or 0) / 60)
    top = select(Message.text, func.count()).where(Message.sender == "user", Message.attachment.is_(None))
    data["top"] = [[redact(t), n] for t, n in db.execute(top.group_by(Message.text).order_by(func.count().desc()).limit(5))]
    return data

@router.get("/reports/unanswered")
def unanswered(u=Depends(admin), db=Depends(get_db)):
    q = select(Message.text).where(Message.answered.is_(False)).order_by(Message.id.desc()).limit(100)
    return [redact(t) for t in db.scalars(q)]

@router.get("/notifications")
def notifications(u=Depends(anyone), db=Depends(get_db)):
    if u["role"] == "customer":
        rows = db.scalars(select(Conversation.id).where(Conversation.user_id == u["sub"], Conversation.status == "closed")
                          .order_by(Conversation.id.desc()).limit(5))
        return [{"text": f"تم الرد على محادثتك {i}", "href": f"/customer?c={i}"} for i in rows]
    if u["role"] == "employee":
        out = []
        mine = db.scalar(select(func.count()).where(Conversation.assigned_to == u["sub"], Conversation.status == "escalated"))
        read = select(DocumentRead.document_id).where(DocumentRead.user_id == u["sub"])
        new = db.scalar(select(func.count()).where(Document.status == "published", Document.id.not_in(read)))
        if mine:
            out.append({"text": f"{mine} تذاكر مسندة إليك", "href": "/employee"})
        if new:
            out.append({"text": f"{new} تعاميم لم تقرأها", "href": "/employee/circulars"})
        return out
    n = db.scalar(select(func.count()).where(Suggestion.status == "pending"))
    return [{"text": f"{n} اقتراحات للمراجعة", "href": "/admin/suggestions"}] if n else []
