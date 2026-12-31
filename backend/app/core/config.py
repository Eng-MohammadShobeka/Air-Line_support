import os
from pathlib import Path

ENV = os.getenv("APP_ENV", "prod")
JWT_SECRET = os.environ["JWT_SECRET"]
if len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters")
DATABASE_URL = os.environ["DATABASE_URL"]
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
FILES_DIR = os.getenv("FILES_DIR", "/data")
EMBED_DIM = int(os.getenv("EMBED_DIM", "1536"))
APPROVED_MIN = float(os.getenv("APPROVED_MIN", "0.88"))
SOURCE_MIN = float(os.getenv("SOURCE_MIN", "0.45"))
MAX_UPLOAD = 10 * 1024 * 1024
ASK_PER_MINUTE = 20
WEB_ORIGIN = os.getenv("WEB_ORIGIN", "http://localhost:3000").rstrip("/")
WEB_ORIGINS = [WEB_ORIGIN]
if ENV in {"dev", "development"}:
    for origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
        if origin not in WEB_ORIGINS:
            WEB_ORIGINS.append(origin)

Path(FILES_DIR).mkdir(parents=True, exist_ok=True)
