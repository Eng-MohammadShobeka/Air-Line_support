import os
import sys
import tempfile
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://app:app@localhost:5432/app_test")
os.environ.setdefault("LLM_MODEL", "test-model")
os.environ.setdefault("EMBED_MODEL", "test-model")
os.environ.update(APP_ENV="dev", JWT_SECRET="x" * 32, EMBED_DIM="1536", FILES_DIR=tempfile.mkdtemp())

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from app.models import User
from app.core import security
from app.core.db import engine
from app.main import app
from app.models import Base
from app.services import ingest, llm
from app.services import realtime
from app.api import chat, support

@pytest.fixture(scope="session", autouse=True)
def schema():
    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")

@pytest.fixture(autouse=True)
def clean(monkeypatch):
    # نموذج وهمي: كل النصوص لها نفس المتجه
    monkeypatch.setattr(llm, "embed", lambda texts: [[1.0] + [0.0] * 1535 for _ in texts])
    monkeypatch.setattr(llm, "complete", lambda system, user: "الإجابة [1]")
    monkeypatch.setattr(realtime, "publish", lambda recipient, event: None)
    monkeypatch.setattr(chat, "publish", lambda recipient, event: None)
    monkeypatch.setattr(support, "publish", lambda recipient, event: None)
    security._hits.clear()
    with engine.begin() as c:
        table_names = ", ".join(sorted(Base.metadata.tables))
        c.execute(text(f"TRUNCATE {table_names} RESTART IDENTITY CASCADE"))

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def auth():
    def headers(role, user=None):
        name = user or role
        with Session(engine) as db:
            row = db.scalar(select(User).where(User.username == name))
            if not row:
                db.add(User(username=name, password_hash="-", role=role, active=True))
            else:
                row.role = role
                row.active = True
            db.commit()
        return {"Authorization": f"Bearer {security.make_token(name, role)}"}
    return headers
