import json

from redis import Redis
from ..core.config import REDIS_URL

_client = Redis.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=2, socket_timeout=2)


def publish(recipient: str, event: dict) -> None:
    _client.publish(f"airline-support:{recipient}", json.dumps(event))


def channels(user: dict) -> list[str]:
    result = [f"airline-support:user:{user['sub']}"]
    if user["role"] in {"admin", "employee"}:
        result.append("airline-support:staff")
    return result
