
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import text
from .api import auth, chat, content, documents, realtime, support
from .core.config import WEB_ORIGINS
from .core.db import get_db

api = FastAPI(title="Airline Support")
for module in (auth, content, documents, chat, support, realtime):
    api.include_router(module.router)

@api.get("/health", tags=["health"])
def health(db=Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"ok": True}

@api.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

app = CORSMiddleware(
    app=api,
    allow_origins=WEB_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)
