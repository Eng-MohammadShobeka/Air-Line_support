import uuid
from datetime import date
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy import delete, select
from .. import schemas as s
from ..core import config
from ..core.db import get_db
from ..core.security import admin, staff
from ..models import Answer, Audit, Document, Phrasing
from ..services import llm, rag
from ..services.content import publish_document
from ..services.ingest import ingest
from ..services import storage

router = APIRouter(tags=["content"])

def found(db, model, id):
    row = db.get(model, id)
    if not row:
        raise HTTPException(404)
    return row

@router.get("/documents", response_model=list[s.DocumentOut])
def documents(u=Depends(staff), db=Depends(get_db)):
    return db.scalars(select(Document).order_by(Document.id.desc())).all()

@router.post("/documents")
def upload(title: str, valid_from: date, file: UploadFile, visibility: s.Visibility = "internal",
           valid_to: date | None = None, supersedes_id: int | None = None,
           u=Depends(staff), db=Depends(get_db)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in {".pdf", ".docx", ".txt"} or (valid_to and valid_to < valid_from):
        raise HTTPException(422, "نوع ملف أو تاريخ غير صالح")
    data = file.file.read(config.MAX_UPLOAD + 1)
    if len(data) > config.MAX_UPLOAD:
        raise HTTPException(413, "الملف أكبر من 10MB")
    if supersedes_id:
        found(db, Document, supersedes_id)
    path = Path(config.FILES_DIR) / f"{uuid.uuid4().hex}{ext}"
    storage.put(path.name, data)
    doc = Document(title=title, valid_from=valid_from, valid_to=valid_to, visibility=visibility,
                   supersedes_id=supersedes_id, file_path=path.name)
    db.add(doc); db.flush()
    db.add(Audit(user_id=u["sub"], action="upload", target=f"document:{doc.id}"))
    db.commit()
    ingest.delay(doc.id)
    return {"id": doc.id}

@router.post("/documents/{doc_id}/publish")
def publish(doc_id: int, u=Depends(admin), db=Depends(get_db)):
    publish_document(db, found(db, Document, doc_id), u["sub"])
    return {"ok": True}

@router.get("/answers")
def answers(u=Depends(staff), db=Depends(get_db)):
    rows = db.scalars(select(Answer).order_by(Answer.id.desc())).all()
    return [{"id": a.id, "answer": a.answer, "status": a.status, "visibility": a.visibility,
             "questions": db.scalars(select(Phrasing.text).where(Phrasing.answer_id == a.id)).all()} for a in rows]

@router.post("/answers")
def add_answer(body: s.AnswerIn, u=Depends(staff), db=Depends(get_db)):
    a = Answer(answer=body.answer, visibility=body.visibility)
    db.add(a); db.flush()
    db.add_all(Phrasing(answer_id=a.id, text=t, embedding=v)
               for t, v in zip(body.questions, llm.embed(body.questions)))
    db.commit()
    return {"id": a.id}

@router.post("/answers/{answer_id}/publish")
def publish_answer(answer_id: int, u=Depends(admin), db=Depends(get_db)):
    found(db, Answer, answer_id).status = "published"
    db.add(Audit(user_id=u["sub"], action="publish", target=f"answer:{answer_id}"))
    db.commit()
    return {"ok": True}

@router.get("/audit", response_model=list[s.AuditOut])
def audit(u=Depends(admin), db=Depends(get_db)):
    return db.scalars(select(Audit).order_by(Audit.id.desc()).limit(100)).all()

@router.put("/answers/{answer_id}")
def edit_answer(answer_id: int, body: s.AnswerIn, u=Depends(staff), db=Depends(get_db)):
    a = found(db, Answer, answer_id)
    if a.status == "published" and u["role"] != "admin":
        raise HTTPException(403)
    a.answer, a.visibility, a.status = body.answer, body.visibility, "draft"
    db.execute(delete(Phrasing).where(Phrasing.answer_id == a.id))
    db.add_all(Phrasing(answer_id=a.id, text=t, embedding=v)
               for t, v in zip(body.questions, llm.embed(body.questions)))
    db.commit()
    return {"ok": True}

@router.delete("/answers/{answer_id}")
def delete_answer(answer_id: int, u=Depends(admin), db=Depends(get_db)):
    a = found(db, Answer, answer_id)
    db.execute(delete(Phrasing).where(Phrasing.answer_id == a.id))
    db.delete(a)
    db.add(Audit(user_id=u["sub"], action="delete", target=f"answer:{answer_id}"))
    db.commit()
    return {"ok": True}

@router.post("/answers/from-question")
def from_question(body: s.TextIn, u=Depends(admin), db=Depends(get_db)):
    r = rag.answer(db, body.text, "employee")
    if not r["found"]:
        raise HTTPException(409, "لا يوجد مصدر، اكتب الرد يدوياً")
    a = Answer(answer=r["text"])
    db.add(a); db.flush()
    db.add(Phrasing(answer_id=a.id, text=body.text, embedding=llm.embed([body.text])[0]))
    db.commit()
    return {"id": a.id}
