import hashlib, hmac, os, time, jwt
from sqlalchemy import select
from .db import get_db
from ..models import User
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from .config import ASK_PER_MINUTE, JWT_SECRET

ROLES = {"admin", "employee", "customer"}
bearer = HTTPBearer()
_hits: dict[tuple, int] = {}

def make_token(user: str, role: str) -> str:
    return jwt.encode({"sub": user, "role": role, "exp": time.time() + 28800}, JWT_SECRET, "HS256")

def hash_password(p: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    return salt.hex() + ":" + hashlib.scrypt(p.encode(), salt=salt, n=2**14, r=8, p=1).hex()

def check_password(p: str, stored: str) -> bool:
    return hmac.compare_digest(hash_password(p, bytes.fromhex(stored.split(":")[0])), stored)

def require(*roles):
    def check(cred=Depends(bearer), db=Depends(get_db)):
        try:
            u = jwt.decode(cred.credentials, JWT_SECRET, algorithms=["HS256"])
        except jwt.PyJWTError:
            raise HTTPException(401)
        row = db.scalar(select(User).where(User.username == u["sub"]))
        if not row or not row.active:
            raise HTTPException(401)
        u["role"] = row.role  # تغيير الدور أو التعطيل يسري فوراً
        if u["role"] not in roles:
            raise HTTPException(403)
        return u
    return check

admin, staff, anyone = require("admin"), require("admin", "employee"), require(*ROLES)

def rate_limit(u=Depends(anyone)):
    """عدّاد لعملية واحدة. انقله إلى Redis عند تشغيل أكثر من نسخة."""
    key = (u["sub"], int(time.time() // 60))
    _hits[key] = _hits.get(key, 0) + 1
    if _hits[key] > ASK_PER_MINUTE:
        raise HTTPException(429, "طلبات كثيرة، حاول بعد دقيقة")
    return u
