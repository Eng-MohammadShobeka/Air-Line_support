from celery import Celery
from docx import Document as Docx
from pypdf import PdfReader
from sqlalchemy import delete
from sqlalchemy.orm import Session
from ..core.config import ENV, REDIS_URL
from ..core.db import engine
from ..models import Chunk, Document
from . import llm

celery = Celery("ingest", broker=REDIS_URL)
if ENV in {"dev", "development"}:
    celery.conf.task_always_eager = True
    celery.conf.task_eager_propagates = True

def extract(path: str) -> str:
    if path.endswith(".pdf"):
        return "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
    if path.endswith(".docx"):
        d = Docx(path)
        cells = [" | ".join(c.text for c in r.cells) for t in d.tables for r in t.rows]
        return "\n".join([p.text for p in d.paragraphs] + cells)
    with open(path, encoding="utf-8") as f:
        return f.read()

def split(text: str, size: int = 1200) -> list[str]:
    chunks, cur = [], ""
    for line in filter(None, map(str.strip, text.splitlines())):
        for piece in (line[i:i + size] for i in range(0, len(line), size)):
            if cur and len(cur) + len(piece) > size:
                chunks.append(cur)
                cur = ""
            cur += piece + "\n"
    return chunks + ([cur] if cur else [])

@celery.task
def ingest(document_id: int):
    with Session(engine) as db:
        doc = db.get(Document, document_id)
        if not doc:
            raise ValueError(f"Document {document_id} does not exist")
        try:
            parts = split(extract(doc.file_path))
            if not parts:
                raise ValueError("لا يوجد نص قابل للاستخراج (قد يكون الملف مصوراً)")
            db.execute(delete(Chunk).where(Chunk.document_id == doc.id))
            for i in range(0, len(parts), 64):
                batch = parts[i:i + 64]
                db.add_all(Chunk(document_id=doc.id, text=t, embedding=v) for t, v in zip(batch, llm.embed(batch)))
            doc.ingest_status, doc.ingest_error = "ready", None
        except Exception as e:
            db.rollback()
            doc.ingest_status, doc.ingest_error = "failed", str(e)[:500]
        db.commit()
