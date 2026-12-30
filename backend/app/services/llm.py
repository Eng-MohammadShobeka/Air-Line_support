import os, litellm

def embed(texts: list[str]) -> list[list[float]]:
    r = litellm.embedding(model=os.environ["EMBED_MODEL"], input=texts, timeout=30)
    return [d["embedding"] for d in r.data]

def complete(system: str, user: str) -> str:
    r = litellm.completion(model=os.environ["LLM_MODEL"], temperature=0, timeout=60,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
    return r.choices[0].message.content
