"""Copy existing local document and attachment files to the configured S3 bucket."""
from pathlib import Path

from botocore.exceptions import ClientError
from sqlalchemy import select
from sqlalchemy.orm import Session

from .core import config
from .core.db import engine
from .models import Document, Message
from .services import storage

MISSING_OBJECT_CODES = {"404", "NoSuchKey", "NotFound"}


def _local_path(value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return Path(config.FILES_DIR) / path


def _copy_verified(key: str, source: Path) -> None:
    local_data = source.read_bytes() if source.is_file() else None
    try:
        remote_data = storage.read(key)
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code")
        if code not in MISSING_OBJECT_CODES:
            raise
        remote_data = None

    if local_data is None:
        if remote_data is None:
            raise FileNotFoundError(f"Neither local file nor S3 object exists for {key}")
        return
    if remote_data != local_data:
        storage.put(key, local_data)
    if storage.read(key) != local_data:
        raise IOError(f"S3 verification failed for {key}")


def migrate(db: Session) -> tuple[int, int]:
    if config.STORAGE_BACKEND != "s3":
        raise RuntimeError("Set STORAGE_BACKEND=s3 before migrating local files.")

    documents = list(db.scalars(select(Document)))
    messages = list(db.scalars(select(Message).where(Message.attachment.is_not(None))))
    objects: dict[str, Path] = {}
    document_keys: dict[int, str] = {}
    message_keys: dict[int, str] = {}

    for document in documents:
        source = _local_path(document.file_path)
        key = source.name
        if not key:
            raise ValueError(f"Document {document.id} has an invalid storage path.")
        objects.setdefault(key, source)
        document_keys[document.id] = key

    for message in messages:
        source = _local_path(message.attachment)
        key = source.name
        if not key:
            raise ValueError(f"Message {message.id} has an invalid attachment path.")
        objects.setdefault(key, source)
        message_keys[message.id] = key

    for key, source in objects.items():
        _copy_verified(key, source)

    for document in documents:
        document.file_path = document_keys[document.id]
    for message in messages:
        message.attachment = message_keys[message.id]
    db.commit()
    return len(documents), len(messages)


def main() -> None:
    with Session(engine) as db:
        documents, attachments = migrate(db)
    print(f"Verified MinIO storage for {documents} documents and {attachments} attachments; local copies retained.")


if __name__ == "__main__":
    main()
