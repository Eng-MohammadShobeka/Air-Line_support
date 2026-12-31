from io import BytesIO
from pathlib import Path
import tempfile
from celery import Celery
from docx import Document as Docx
from pypdf import PdfReader
from sqlalchemy import delete
from sqlalchemy.orm import Session
from ..core.config import DOCLING_ENABLED, ENV, REDIS_URL
from ..core.db import engine
from ..models import Chunk, Document
from . import llm
from . import storage

celery = Celery("ingest", broker=REDIS_URL)
if ENV in {"dev", "development"}:
    celery.conf.task_always_eager = True
    celery.conf.task_eager_propagates = True

def extract(path: str) -> str:
    data = storage.read(path)
    if path.endswith(".pdf"):
        text = "\n".join(p.extract_text() or "" for p in PdfReader(BytesIO(data)).pages)
        if text.strip() or not DOCLING_ENABLED:
            return text
        return extract_with_docling(path, data)
    if path.endswith(".docx"):
        d = Docx(BytesIO(data))
        cells = [" | ".join(c.text for c in r.cells) for t in d.tables for r in t.rows]
        return "\n".join([p.text for p in d.paragraphs] + cells)
    return data.decode("utf-8")


def extract_with_docling(filename: str, data: bytes) -> str:
    try:
        from docling.document_converter import DocumentConverter
    except ImportError as exc:
        raise RuntimeError("Scanned PDF requires Docling; install backend/requirements-ocr.txt.") from exc
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / Path(filename).name
        source.write_bytes(data)
        return DocumentConverter().convert(str(source)).document.export_to_markdown()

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
