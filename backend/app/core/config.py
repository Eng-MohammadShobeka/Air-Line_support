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
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local").lower()
if STORAGE_BACKEND not in {"local", "s3"}:
    raise RuntimeError("STORAGE_BACKEND must be either 'local' or 's3'.")
S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL", "")
S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY", "")
S3_SECRET_KEY = os.getenv("S3_SECRET_KEY", "")
S3_BUCKET = os.getenv("S3_BUCKET", "airline-support")
DOCLING_ENABLED = os.getenv("DOCLING_ENABLED", "false").lower() == "true"
KEYCLOAK_ISSUER = os.getenv("KEYCLOAK_ISSUER", "").rstrip("/")
KEYCLOAK_INTERNAL_URL = os.getenv("KEYCLOAK_INTERNAL_URL", "").rstrip("/")
KEYCLOAK_CLIENT_ID = os.getenv("KEYCLOAK_CLIENT_ID", "airline-support")
KEYCLOAK_REDIRECT_URI = os.getenv("KEYCLOAK_REDIRECT_URI", "http://localhost:8000/auth/sso/callback")
WEB_ORIGIN = os.getenv("WEB_ORIGIN", "http://localhost:3000").rstrip("/")
WEB_ORIGINS = [WEB_ORIGIN]
if ENV in {"dev", "development"}:
    for origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
        if origin not in WEB_ORIGINS:
            WEB_ORIGINS.append(origin)

Path(FILES_DIR).mkdir(parents=True, exist_ok=True)
