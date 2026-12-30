import time
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from ..core.db import get_db
from ..core.security import ROLES, admin, anyone, check_password, hash_password, make_token
from ..models import Audit, User

router = APIRouter(tags=["auth"])
_tries: dict[tuple, int] = {}

class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=8, max_length=128)

class NewUser(Credentials):
    role: str

def create(db, body, role):
    if db.scalar(select(User).where(User.username == body.username)):
        raise HTTPException(409, "اسم المستخدم مستعمل")
    db.add(User(username=body.username, password_hash=hash_password(body.password), role=role))
    db.commit()
    return {"ok": True}

@router.post("/auth/register")
def register(body: Credentials, db=Depends(get_db)):
    return create(db, body, "customer")

@router.post("/auth/login")
def login(body: Credentials, db=Depends(get_db)):
    key = (body.username, int(time.time() // 60))
    _tries[key] = _tries.get(key, 0) + 1
    if _tries[key] > 5:
        raise HTTPException(429, "محاولات كثيرة")
    u = db.scalar(select(User).where(User.username == body.username))
    if not u or not u.active or not check_password(body.password, u.password_hash):
        raise HTTPException(401, "بيانات غير صحيحة")
    return {"token": make_token(u.username, u.role), "role": u.role}

@router.get("/users")
def users(u=Depends(admin), db=Depends(get_db)):
    rows = db.scalars(select(User).order_by(User.id))
    return [{"id": x.id, "username": x.username, "role": x.role, "active": x.active} for x in rows]

@router.post("/users")
def add_user(body: NewUser, u=Depends(admin), db=Depends(get_db)):
    if body.role not in ROLES:
        raise HTTPException(422)
    db.add(Audit(user_id=u["sub"], action="create_user", target=body.username))
    return create(db, body, body.role)

@router.post("/users/{uid}/toggle")
def toggle(uid: int, u=Depends(admin), db=Depends(get_db)):
    row = db.get(User, uid)
    if not row or row.username == u["sub"]:
        raise HTTPException(409, "لا يمكن تعطيل هذا الحساب")
    row.active = not row.active
    db.add(Audit(user_id=u["sub"], action="toggle_user", target=row.username))
    db.commit()
    return {"ok": True}

class Password(BaseModel):
    password: str = Field(min_length=8, max_length=128)

@router.post("/users/{uid}/password")
def reset_password(uid: int, body: Password, u=Depends(admin), db=Depends(get_db)):
    row = db.get(User, uid)
    if not row:
        raise HTTPException(404)
    row.password_hash = hash_password(body.password)
    db.add(Audit(user_id=u["sub"], action="reset_password", target=row.username))
    db.commit()
    return {"ok": True}

class Change(Password):
    old: str

@router.post("/auth/password")
def change_password(body: Change, u=Depends(anyone), db=Depends(get_db)):
    row = db.scalar(select(User).where(User.username == u["sub"]))
    if not check_password(body.old, row.password_hash):
        raise HTTPException(403)
    row.password_hash = hash_password(body.password)
    db.commit()
    return {"ok": True}
