import asyncio
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import JWT_SECRET, REDIS_URL
from ..core.db import engine
from ..core.security import anyone
from ..models import User
from ..services.realtime import channels
import jwt

router = APIRouter(tags=["realtime"])


async def _messages(user: dict):
    client = Redis.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=2, socket_timeout=20)
    pubsub = client.pubsub()
    try:
        await pubsub.subscribe(*channels(user))
        while True:
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=15)
            if message:
                yield message["data"]
            else:
                yield ""
    finally:
        await pubsub.aclose()
        await client.aclose()


@router.get("/events")
async def events(user=Depends(anyone)):
    async def stream():
        yield ": connected\n\n"
        async for message in _messages(user):
            yield f"data: {message}\n\n" if message else ": keepalive\n\n"
    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.websocket("/ws")
async def websocket(websocket: WebSocket):
    await websocket.accept()
    try:
        supplied = await asyncio.wait_for(websocket.receive_json(), timeout=10)
        token = supplied.get("token") if isinstance(supplied, dict) else None
        if not isinstance(token, str):
            raise jwt.InvalidTokenError("Missing token")
        claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        with Session(engine) as db:
            row = db.scalar(select(User).where(User.username == claims["sub"]))
            if not row or not row.active:
                raise jwt.InvalidTokenError("Inactive user")
            user = {"sub": row.username, "role": row.role}
    except (jwt.PyJWTError, KeyError, TypeError, TimeoutError):
        await websocket.close(code=4401)
        return
    try:
        async for message in _messages(user):
            if message:
                await websocket.send_text(message)
    except WebSocketDisconnect:
        return
