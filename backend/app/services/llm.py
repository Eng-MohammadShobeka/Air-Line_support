import os, litellm

class LLMConfigurationError(RuntimeError):
    pass

def _configured_model(name: str) -> str:
    model = os.getenv(name, "").strip()
    if not model:
        raise LLMConfigurationError(
            f"خدمة الذكاء الاصطناعي غير مهيأة: أضف {name} إلى ملف .env ثم أعد تشغيل الـAPI."
        )
    return model

def embed(texts: list[str]) -> list[list[float]]:
    r = litellm.embedding(model=_configured_model("EMBED_MODEL"), input=texts, timeout=30)
    return [d["embedding"] for d in r.data]

def complete(system: str, user: str) -> str:
    r = litellm.completion(model=_configured_model("LLM_MODEL"), temperature=0, timeout=60,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
    return r.choices[0].message.content
