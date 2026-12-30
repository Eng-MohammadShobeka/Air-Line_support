from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Visibility = Literal["internal", "public"]

class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int

class DocumentOut(Out):
    title: str
    status: str
    visibility: str
    ingest_status: str
    ingest_error: str | None
    valid_from: date
    valid_to: date | None

class ConversationOut(Out):
    user_id: str
    status: str
    assigned_to: str | None
    category: str | None
    priority: int | None
    created_at: datetime

class MessageOut(Out):
    sender: str
    text: str
    sources: list
    rating: int | None
    attachment: str | None

class SuggestionOut(Out):
    text: str

class AuditOut(Out):
    user_id: str
    action: str
    target: str
    created_at: datetime

class AnswerIn(BaseModel):
    questions: list[str] = Field(min_length=1, max_length=20)
    answer: str = Field(min_length=2, max_length=5000)
    visibility: Visibility = "internal"

class TextIn(BaseModel):
    text: str = Field(min_length=2, max_length=2000)

class AskIn(TextIn):
    conversation_id: int | None = None
