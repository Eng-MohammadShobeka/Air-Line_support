from datetime import date, timedelta
from fastapi import HTTPException
from ..models import Audit, Document

def publish_document(db, doc: Document, user: str):
    if doc.status != "draft" or doc.ingest_status != "ready":
        raise HTTPException(409, "التعميم غير جاهز للنشر")
    doc.status = "published"
    old = db.get(Document, doc.supersedes_id) if doc.supersedes_id else None
    if old:
        # القديم يبقى سارياً حتى اليوم السابق لسريان الجديد
        end = doc.valid_from - timedelta(days=1)
        old.valid_to = min(old.valid_to or end, end)
        if doc.valid_from <= date.today():
            old.status = "archived"
    db.add(Audit(user_id=user, action="publish", target=f"document:{doc.id}"))
    db.commit()
