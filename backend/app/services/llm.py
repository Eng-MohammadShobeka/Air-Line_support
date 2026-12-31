import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import litellm

from ..core.config import EMBED_DIM

class LLMConfigurationError(RuntimeError):
    pass

def _ollama_request(path: str, payload: dict[str, object], timeout: int) -> dict[str, Any]:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    request = Request(
        f"{base_url}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code == 404:
            model = payload.get("model", "unknown")
            raise LLMConfigurationError(
                f"نموذج Ollama غير محمّل. شغّل: ollama pull {model}"
            ) from exc
        raise
    except URLError as exc:
        raise LLMConfigurationError(
            "تعذّر الاتصال بـOllama المحلي. تأكد من تشغيل تطبيق Ollama."
        ) from exc
    if not isinstance(result, dict):
        raise LLMConfigurationError("أعاد Ollama استجابة غير صالحة.")
    return result

def _raise_if_region_restricted(exc: Exception) -> None:
    if "country, region, or territory not supported" in str(exc).casefold():
        raise LLMConfigurationError(
            "خدمة OpenAI API غير متاحة من بلدك أو منطقتك. استخدم مزودًا يدعم موقعك."
        ) from exc

def _configured_model(name: str) -> str:
    model = os.getenv(name, "").strip()
    if not model:
        raise LLMConfigurationError(
            f"خدمة الذكاء الاصطناعي غير مهيأة: أضف {name} إلى ملف .env ثم أعد تشغيل الـAPI."
        )
    if model.startswith("openai/") and not os.getenv("OPENAI_API_KEY", "").strip():
        raise LLMConfigurationError(
            "أضف OPENAI_API_KEY إلى ملف .env المحلي لتفعيل خدمة الذكاء الاصطناعي."
        )
    return model

def embed(texts: list[str]) -> list[list[float]]:
    model = _configured_model("EMBED_MODEL")
    if model.startswith("ollama/"):
        result = _ollama_request(
            "/api/embed",
            {
                "model": model.split("/", 1)[1],
                "input": texts,
                "dimensions": EMBED_DIM,
                "keep_alive": "0",
            },
            timeout=180,
        )
        embeddings = result.get("embeddings")
        if not isinstance(embeddings, list) or not all(
            isinstance(vector, list) and all(isinstance(value, (int, float)) for value in vector)
            for vector in embeddings
        ):
            raise LLMConfigurationError("أعاد نموذج Ollama متجهات غير صالحة.")
        vectors = [[float(value) for value in vector] for vector in embeddings]
        if len(vectors) != len(texts) or any(len(vector) != EMBED_DIM for vector in vectors):
            raise LLMConfigurationError(
                f"أبعاد تضمين Ollama لا تطابق EMBED_DIM={EMBED_DIM}."
            )
        return vectors
    try:
        r = litellm.embedding(model=model, input=texts, timeout=30)
    except litellm.exceptions.PermissionDeniedError as exc:
        _raise_if_region_restricted(exc)
        raise
    return [d["embedding"] for d in r.data]

def complete(system: str, user: str) -> str:
    model = _configured_model("LLM_MODEL")
    if model.startswith("ollama/"):
        result = _ollama_request(
            "/api/chat",
            {
                "model": model.split("/", 1)[1],
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "stream": False,
                "think": False,
                "keep_alive": "0",
                "options": {"temperature": 0, "num_predict": 128},
            },
            timeout=180,
        )
        message = result.get("message")
        if not isinstance(message, dict) or not isinstance(message.get("content"), str):
            raise LLMConfigurationError("أعاد Ollama إجابة غير صالحة.")
        return message["content"]
    try:
        r = litellm.completion(model=model, temperature=0, timeout=60,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
    except litellm.exceptions.PermissionDeniedError as exc:
        _raise_if_region_restricted(exc)
        raise
    return r.choices[0].message.content
