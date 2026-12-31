
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from .api import auth, chat, content, documents, support
from .core.config import WEB_ORIGINS
from .core.db import get_db

api = FastAPI(title="Airline Support")
for module in (auth, content, documents, chat, support):
    api.include_router(module.router)

@api.get("/health", tags=["health"])
def health(db=Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"ok": True}

app = CORSMiddleware(
    app=api,
    allow_origins=WEB_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)
