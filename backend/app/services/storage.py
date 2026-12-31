from functools import lru_cache
from pathlib import Path

from ..core import config


@lru_cache(maxsize=1)
def _client():
    if config.STORAGE_BACKEND != "s3":
        return None
    missing = [name for name, value in (
        ("S3_ENDPOINT_URL", config.S3_ENDPOINT_URL),
        ("S3_ACCESS_KEY", config.S3_ACCESS_KEY),
        ("S3_SECRET_KEY", config.S3_SECRET_KEY),
    ) if not value]
    if missing:
        raise RuntimeError(f"S3 storage is enabled but not configured: {', '.join(missing)}")
    try:
        import boto3
    except ImportError as exc:
        raise RuntimeError("Install backend S3 dependencies to use object storage.") from exc
    return boto3.client(
        "s3",
        endpoint_url=config.S3_ENDPOINT_URL,
        aws_access_key_id=config.S3_ACCESS_KEY,
        aws_secret_access_key=config.S3_SECRET_KEY,
    )


def put(key: str, data: bytes) -> None:
    client = _client()
    if client:
        client.put_object(Bucket=config.S3_BUCKET, Key=key, Body=data)
    else:
        (Path(config.FILES_DIR) / key).write_bytes(data)


def read(key: str) -> bytes:
    client = _client()
    if client:
        return client.get_object(Bucket=config.S3_BUCKET, Key=key)["Body"].read()
    path = Path(key)
    if not path.is_absolute():
        path = Path(config.FILES_DIR) / path
    return path.read_bytes()
