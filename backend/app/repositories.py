"""كل استعلامات البحث هنا، وتصفية الدور والسريان تتم قبل وصول أي نص إلى النموذج."""
from datetime import date
from sqlalchemy import func, or_, select
from .models import Answer, Chunk, Document, Phrasing

def visible(role: str) -> list[str]:
    return ["public"] if role == "customer" else ["public", "internal"]

def best_answer(db, vector, role):
    d = Phrasing.embedding.cosine_distance(vector)
    return db.execute(select(Answer, d).join(Phrasing, Phrasing.answer_id == Answer.id)
        .where(Answer.status == "published", Answer.visibility.in_(visible(role)))
        .order_by(d).limit(1)).first()

def search_chunks(db, vector, question, role):
    today = date.today()
    base = select(Chunk, Document.title).join(Document, Chunk.document_id == Document.id).where(
        Document.status == "published", Document.visibility.in_(visible(role)),
        Document.valid_from <= today, or_(Document.valid_to.is_(None), Document.valid_to >= today))
    d = Chunk.embedding.cosine_distance(vector)
    semantic = db.execute(base.add_columns(d).order_by(d).limit(8)).all()
    tsv, tsq = func.to_tsvector("simple", Chunk.text), func.plainto_tsquery("simple", question)
    keyword = db.execute(base.where(tsv.op("@@")(tsq)).order_by(func.ts_rank(tsv, tsq).desc()).limit(8)).all()
    return semantic, keyword

def related(db, vector, question, role) -> list[str]:
    q = (select(Phrasing.text).join(Answer, Phrasing.answer_id == Answer.id)
         .where(Answer.status == "published", Answer.visibility.in_(visible(role)), Phrasing.text != question)
         .order_by(Phrasing.embedding.cosine_distance(vector)).limit(3))
    return list(db.scalars(q))
