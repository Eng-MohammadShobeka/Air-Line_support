import base64
import hashlib
import hmac
import json
import secrets
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request as APIRequest
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from ..core import config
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
    if body.username.startswith("oidc_"):
        raise HTTPException(422, "اسم المستخدم محجوز لتسجيل الدخول الموحد")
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


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _state_cookie(payload: dict) -> str:
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    signature = hmac.new(config.JWT_SECRET.encode(), body.encode(), hashlib.sha256).digest()
    return f"{body}.{_b64(signature)}"


def _read_state(value: str | None) -> dict:
    try:
        body, signature = value.split(".", 1)
        expected = _b64(hmac.new(config.JWT_SECRET.encode(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            raise ValueError("Invalid signature")
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        if payload["exp"] < time.time():
            raise ValueError("Expired state")
        return payload
    except (AttributeError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(400, "انتهت صلاحية تسجيل الدخول الموحد؛ أعد المحاولة.") from exc


@router.get("/auth/sso")
def sso_login():
    if not config.KEYCLOAK_ISSUER:
        raise HTTPException(503, "تسجيل الدخول الموحد غير مهيأ.")
    state, nonce, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    challenge = _b64(hashlib.sha256(verifier.encode()).digest())
    authorization = config.KEYCLOAK_ISSUER + "/protocol/openid-connect/auth"
    query = urlencode({
        "client_id": config.KEYCLOAK_CLIENT_ID,
        "redirect_uri": config.KEYCLOAK_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid profile",
        "state": state,
        "nonce": nonce,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    })
    response = RedirectResponse(f"{authorization}?{query}")
    response.set_cookie(
        "oidc_state", _state_cookie({"state": state, "nonce": nonce, "verifier": verifier, "exp": time.time() + 600}),
        max_age=600, httponly=True, secure=config.ENV not in {"dev", "development"}, samesite="lax",
    )
    return response


@router.get("/auth/sso/callback")
def sso_callback(request: APIRequest, code: str, state: str, db=Depends(get_db)):
    saved = _read_state(request.cookies.get("oidc_state"))
    if not hmac.compare_digest(state, saved["state"]):
        raise HTTPException(400, "تعذر التحقق من طلب تسجيل الدخول.")
    internal = config.KEYCLOAK_INTERNAL_URL or config.KEYCLOAK_ISSUER
    token_url = internal + "/protocol/openid-connect/token"
    body = urlencode({
        "grant_type": "authorization_code",
        "client_id": config.KEYCLOAK_CLIENT_ID,
        "code": code,
        "redirect_uri": config.KEYCLOAK_REDIRECT_URI,
        "code_verifier": saved["verifier"],
    }).encode()
    try:
        with urlopen(Request(token_url, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"}), timeout=10) as result:
            tokens = json.loads(result.read())
    except (HTTPError, URLError, TimeoutError) as exc:
        raise HTTPException(503, "تعذر الاتصال بخدمة تسجيل الدخول الموحد.") from exc
    id_token = tokens.get("id_token")
    if not isinstance(id_token, str):
        raise HTTPException(401, "لم تُرجع خدمة تسجيل الدخول رمز هوية صالحاً.")
    try:
        keys_url = internal + "/protocol/openid-connect/certs"
        signing_key = jwt.PyJWKClient(keys_url).get_signing_key_from_jwt(id_token)
        claims = jwt.decode(id_token, signing_key.key, algorithms=["RS256"],
                            audience=config.KEYCLOAK_CLIENT_ID, issuer=config.KEYCLOAK_ISSUER,
                            options={"require": ["exp", "iss", "aud", "sub", "nonce"]})
        if not hmac.compare_digest(claims["nonce"], saved["nonce"]):
            raise jwt.InvalidTokenError("OIDC nonce mismatch")
    except (jwt.PyJWTError, URLError, TimeoutError) as exc:
        raise HTTPException(401, "تعذر التحقق من رمز تسجيل الدخول.") from exc
    username = f"oidc_{hashlib.sha256(claims['sub'].encode()).hexdigest()[:40]}"
    user = db.scalar(select(User).where(User.username == username))
    if not user:
        user = User(username=username, password_hash=hash_password(secrets.token_urlsafe(48)), role="customer")
        db.add(user)
        db.commit()
    if not user.active:
        raise HTTPException(403, "الحساب غير مفعل.")
    fragment = urlencode({"token": make_token(user.username, user.role), "role": user.role, "user": user.username})
    response = RedirectResponse(f"{config.WEB_ORIGIN}/#sso&{fragment}")
    response.delete_cookie("oidc_state")
    return response
