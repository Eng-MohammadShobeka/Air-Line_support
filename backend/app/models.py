from datetime import date, datetime
from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, ForeignKey, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from .core.config import EMBED_DIM

class Base(DeclarativeBase):
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

class Document(Base):
    __tablename__ = "documents"
    title: Mapped[str] = mapped_column(String(300))
    visibility: Mapped[str] = mapped_column(default="internal")
    status: Mapped[str] = mapped_column(default="draft")
    ingest_status: Mapped[str] = mapped_column(default="pending")  # pending | ready | failed
    ingest_error: Mapped[str | None]
    valid_from: Mapped[date]
    valid_to: Mapped[date | None]
    supersedes_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id"))
    file_path: Mapped[str]

class Chunk(Base):
    __tablename__ = "chunks"
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"), index=True)
    text: Mapped[str] = mapped_column(Text)
    embedding = mapped_column(Vector(EMBED_DIM))

class Answer(Base):
    __tablename__ = "approved_answers"
    answer: Mapped[str] = mapped_column(Text)
    visibility: Mapped[str] = mapped_column(default="internal")
    status: Mapped[str] = mapped_column(default="draft")

class Phrasing(Base):
    __tablename__ = "answer_questions"
    answer_id: Mapped[int] = mapped_column(ForeignKey("approved_answers.id"), index=True)
    text: Mapped[str] = mapped_column(Text)
    embedding = mapped_column(Vector(EMBED_DIM))

class Conversation(Base):
    __tablename__ = "conversations"
    user_id: Mapped[str] = mapped_column(index=True)
    status: Mapped[str] = mapped_column(default="bot")  # bot | escalated | closed
    assigned_to: Mapped[str | None]
    category: Mapped[str | None]
    priority: Mapped[int | None]  # 1 عاجل

class Message(Base):
    __tablename__ = "messages"
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), index=True)
    sender: Mapped[str]
    text: Mapped[str] = mapped_column(Text)
    sources: Mapped[list] = mapped_column(JSON, default=list)
    rating: Mapped[int | None]
    attachment: Mapped[str | None]
    answered: Mapped[bool | None]  # لرسائل المستخدم

class Suggestion(Base):
    __tablename__ = "suggested_questions"
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(default="pending")

class Audit(Base):
    __tablename__ = "audit_logs"
    user_id: Mapped[str]
    action: Mapped[str]
    target: Mapped[str]

class User(Base):
    __tablename__ = "users"
    username: Mapped[str] = mapped_column(String(80), unique=True)
    password_hash: Mapped[str]
    role: Mapped[str]
    active: Mapped[bool] = mapped_column(default=True)

class DocumentRead(Base):
    __tablename__ = "document_reads"
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"), index=True)
    user_id: Mapped[str]

class ReplyDraft(Base):
    __tablename__ = "reply_drafts"
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), unique=True, index=True)
    user_id: Mapped[str] = mapped_column(String(80))
    summary: Mapped[str] = mapped_column(Text, default="")
    text: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
