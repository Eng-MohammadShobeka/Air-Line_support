
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from .api import auth, chat, content, documents, support
from .core.config import WEB_ORIGIN
from .core.db import get_db

app = FastAPI(title="Airline Support")
app.add_middleware(CORSMiddleware, allow_origins=[WEB_ORIGIN], allow_methods=["*"], allow_headers=["*"])
for module in (auth, content, documents, chat, support):
    app.include_router(module.router)

@app.get("/health", tags=["health"])
def health(db=Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"ok": True}
