from datetime import date, timedelta

import httpx

from app.services import llm
from app.core import config
from urllib.parse import parse_qs, urlparse
from botocore.exceptions import ClientError
from pathlib import Path

real_embed = llm.embed
real_complete = llm.complete

def test_missing_embedding_configuration_returns_cors_visible_error(client, auth, monkeypatch):
    monkeypatch.setattr(llm, "embed", real_embed)
    monkeypatch.delenv("EMBED_MODEL", raising=False)
    response = client.post(
        "/conversations/ask",
        headers={**auth("customer"), "Origin": "http://localhost:3000"},
        json={"text": "ما وزن الأمتعة؟"},
    )

    assert response.status_code == 503
    assert "EMBED_MODEL" in response.json()["detail"]
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"

def test_missing_openai_key_returns_cors_visible_error(client, auth, monkeypatch):
    monkeypatch.setattr(llm, "embed", real_embed)
    monkeypatch.setenv("EMBED_MODEL", "openai/text-embedding-3-small")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    response = client.post(
        "/conversations/ask",
        headers={**auth("customer"), "Origin": "http://localhost:3000"},
        json={"text": "ما وزن الأمتعة؟"},
    )

    assert response.status_code == 503
    assert "OPENAI_API_KEY" in response.json()["detail"]
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"

def test_unsupported_openai_region_returns_actionable_error(client, auth, monkeypatch):
    monkeypatch.setattr(llm, "embed", real_embed)
    monkeypatch.setenv("EMBED_MODEL", "openai/text-embedding-3-small")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    def reject_region(**kwargs):
        response = httpx.Response(
            403,
            request=httpx.Request("POST", "https://api.openai.com/v1/embeddings"),
        )
        raise llm.litellm.exceptions.PermissionDeniedError(
            message="Error code: 403 - Country, region, or territory not supported",
            llm_provider="openai",
            model="openai/text-embedding-3-small",
            response=response,
        )

    monkeypatch.setattr(llm.litellm, "embedding", reject_region)
    response = client.post(
        "/conversations/ask",
        headers={**auth("customer"), "Origin": "http://localhost:3000"},
        json={"text": "ما وزن الأمتعة؟"},
    )

    assert response.status_code == 503
    assert "غير متاحة من بلدك أو منطقتك" in response.json()["detail"]
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"

def test_ollama_embedding_uses_database_dimension(monkeypatch):
    monkeypatch.setattr(llm, "embed", real_embed)
    monkeypatch.setenv("EMBED_MODEL", "ollama/qwen3-embedding:4b")
    seen = {}

    def fake_request(path, payload, timeout):
        seen.update(path=path, payload=payload, timeout=timeout)
        return {"embeddings": [[0.0] * 1536]}

    monkeypatch.setattr(llm, "_ollama_request", fake_request)
    assert len(llm.embed(["سؤال تجريبي"])[0]) == 1536
    assert seen["path"] == "/api/embed"
    assert seen["payload"]["dimensions"] == 1536

def test_ollama_completion_uses_local_chat_api(monkeypatch):
    monkeypatch.setattr(llm, "complete", real_complete)
    monkeypatch.setenv("LLM_MODEL", "ollama/qwen3:1.7b")
    seen = {}

    def fake_request(path, payload, timeout):
        seen.update(path=path, payload=payload, timeout=timeout)
        return {"message": {"content": "إجابة محلية"}}

    monkeypatch.setattr(llm, "_ollama_request", fake_request)
    assert llm.complete("تعليمات", "سؤال") == "إجابة محلية"
    assert seen["path"] == "/api/chat"
    assert seen["payload"]["model"] == "qwen3:1.7b"

def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True}

def test_metrics_endpoint(client):
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "python_info" in response.text

def test_sso_login_uses_pkce_and_signed_state(client, monkeypatch):
    monkeypatch.setattr(config, "KEYCLOAK_ISSUER", "http://localhost:8080/realms/airline")
    response = client.get("/auth/sso", follow_redirects=False)
    assert response.status_code == 307
    query = parse_qs(urlparse(response.headers["location"]).query)
    assert query["code_challenge_method"] == ["S256"]
    assert query["state"] and query["nonce"] and response.cookies.get("oidc_state")
    client.cookies.set("oidc_state", response.cookies["oidc_state"])
    rejected = client.get("/auth/sso/callback", params={"code": "unused", "state": "forged"})
    assert rejected.status_code == 400
    reserved = client.post("/auth/register", json={"username": "oidc_reserved", "password": "secret-123"})
    assert reserved.status_code == 422

def test_storage_migration_verifies_minio_and_keeps_local_copy(client, auth, monkeypatch):
    from app import migrate_storage
    from app.core import config
    from app.core.db import engine
    from app.models import Document
    from sqlalchemy.orm import Session

    doc_id = upload(client, auth)
    with Session(engine) as db:
        original_path = db.get(Document, doc_id).file_path
    local_file = Path(config.FILES_DIR) / original_path
    original = local_file.read_bytes()
    remote = {}

    def read(key):
        if key not in remote:
            raise ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")
        return remote[key]

    monkeypatch.setattr(config, "STORAGE_BACKEND", "s3")
    monkeypatch.setattr(migrate_storage.storage, "read", read)
    monkeypatch.setattr(migrate_storage.storage, "put", lambda key, data: remote.update({key: data}))
    with Session(engine) as db:
        assert migrate_storage.migrate(db) == (1, 0)
        assert db.get(Document, doc_id).file_path == original_path
    assert remote[original_path] == original
    assert local_file.read_bytes() == original

def upload(client, auth, visibility="public", start=None, **extra):
    r = client.post("/documents", headers=auth("admin"),
        params={"title": "الأمتعة", "valid_from": str(start or date.today()), "visibility": visibility, **extra},
        files={"file": ("a.txt", "وزن الحقيبة المسموح 23 كغ".encode())})
    assert r.status_code == 200, r.text
    doc = r.json()["id"]
    assert client.post(f"/documents/{doc}/publish", headers=auth("admin")).status_code == 200
    return doc

def ask(client, headers):
    return client.post("/conversations/ask", headers=headers, json={"text": "وزن الحقيبة"}).json()

def test_answer_with_source(client, auth):
    upload(client, auth)
    r = ask(client, auth("customer"))
    assert r["found"] and r["sources"][0]["title"] == "الأمتعة"

def test_internal_content_hidden_from_customer(client, auth):
    upload(client, auth, "internal")
    assert not ask(client, auth("customer"))["found"]
    assert ask(client, auth("employee"))["found"]

def test_only_customers_create_tickets(client, auth):
    ask(client, auth("employee"))
    assert client.get("/tickets", headers=auth("employee")).json() == []
    ask(client, auth("customer"))
    assert len(client.get("/tickets", headers=auth("employee")).json()) == 1

def test_future_version_keeps_old_one(client, auth):
    old = upload(client, auth)
    upload(client, auth, start=date.today() + timedelta(days=10), supersedes_id=old)
    assert ask(client, auth("customer"))["found"]

def test_permissions(client, auth):
    cid = ask(client, auth("customer", "ali"))["conversation_id"]
    assert client.get(f"/conversations/{cid}/messages", headers=auth("customer", "sara")).status_code == 404
    assert client.post("/documents/1/publish", headers=auth("employee")).status_code == 403
    assert client.get("/audit", headers=auth("customer")).status_code == 403

def test_rate_limit(client, auth):
    codes = [client.post("/suggested-questions", headers=auth("customer"), json={"text": "سؤال"}).status_code for _ in range(21)]
    assert codes[-1] == 429

def test_login_and_deactivate(client, auth):
    cred = {"username": "nour", "password": "secret-123"}
    client.post("/auth/register", json=cred)
    r = client.post("/auth/login", json=cred).json()
    h = {"Authorization": f"Bearer {r['token']}"}
    assert r["role"] == "customer" and client.get("/conversations", headers=h).status_code == 200
    uid = client.get("/users", headers=auth("admin")).json()[0]["id"]
    client.post(f"/users/{uid}/toggle", headers=auth("admin"))
    assert client.get("/conversations", headers=h).status_code == 401

def test_assign_draft_and_attachment(client, auth):
    emp = auth("employee")
    h = auth("customer", "ali")
    cid = ask(client, h)["conversation_id"]
    assert client.get("/tickets", headers=emp).json()[0]["assigned_to"] == "employee"
    generated = client.post(f"/tickets/{cid}/draft", headers=emp)
    assert generated.status_code == 200
    assert client.get(f"/tickets/{cid}/draft", headers=emp).json()["draft"] == generated.json()["draft"]
    assert client.put(f"/tickets/{cid}/draft", headers=emp, json={"text": "رد محفوظ"}).status_code == 200
    assert client.get(f"/tickets/{cid}/draft", headers=emp).json()["draft"] == "رد محفوظ"
    assert client.post(f"/tickets/{cid}/reply", headers=emp, json={"text": "تم الحل"}).status_code == 200
    assert client.get(f"/tickets/{cid}/draft", headers=emp).status_code == 404
    ok = client.post(f"/conversations/{cid}/attachments", headers=h, files={"file": ("a.png", b"\x89PNG123")})
    bad = client.post(f"/conversations/{cid}/attachments", headers=h, files={"file": ("a.png", b"<html>")})
    assert ok.status_code == 200 and bad.status_code == 422

def test_overlaps(client, auth):
    old, new = upload(client, auth), upload(client, auth)
    assert client.get(f"/documents/{new}/overlaps", headers=auth("admin")).json()[0]["id"] == old

def test_remaining_features(client, auth):
    admin, h = auth("admin"), auth("customer", "ali")
    old = upload(client, auth)
    new = upload(client, auth, supersedes_id=old)
    assert client.get(f"/documents/{new}/changes", headers=admin).json()["summary"]
    assert client.post(f"/documents/{new}/try", headers=admin, json={"text": "الوزن"}).status_code == 200
    a = client.post("/answers/from-question", headers=admin, json={"text": "وزن الحقيبة"}).json()["id"]
    body = {"questions": ["الوزن"], "answer": "23 كغ", "visibility": "public"}
    assert client.put(f"/answers/{a}", headers=admin, json=body).status_code == 200
    assert client.delete(f"/answers/{a}", headers=admin).status_code == 200
    ask(client, h)
    assert client.get("/reports/summary", headers=admin).json()["auto_rate"] == 100
    assert client.get("/notifications", headers=h).status_code == 200
