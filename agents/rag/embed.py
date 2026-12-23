"""Gemini embeddings for the meaning half of the RAG search (#109). Uses the embed agent's own key
(GEMINI_API_KEY_EMBED, else the shared GEMINI_API_KEY; ADR 025). No key: returns None and search uses keywords only.

Passage vectors are made once, at build time (python3 scripts/build_knowledge.py --embed), and saved in
rules/knowledge/embeddings.json (or, if that file isn't there, made by the server on the first question and kept
in memory: retrieve._runtime_vectors) with the model name and a hash of each passage's text, so a changed passage
is never matched with an old vector. A question's vector is made when it is asked (one call, 5 s at most).
"""
from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import urllib.request

from agents.shared import llm

DEFAULT_MODEL = "gemini-embedding-001"


def model() -> str:
    llm.load_dotenv()
    return os.environ.get("GEMINI_MODEL_EMBED", "").strip() or llm._picked.get("embed") or DEFAULT_MODEL


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def embed_many(texts: list[str], *, opener=None, timeout: float = 5) -> list[list[float]] | None:
    """Vectors for the texts, or None when the embed agent has no key or Gemini doesn't answer."""
    key = llm.gemini_key("embed")
    if not key or not texts:
        return None
    body = {"model": model(), "input": texts}
    req = urllib.request.Request(llm.GEMINI_URL + "/embeddings", data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    try:
        try:
            with (opener or urllib.request.urlopen)(req, timeout=timeout) as r:
                data = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:  # 404: the embedding model was retired; find the current one, once
            new = llm.pick_model(llm.list_models(key, opener), "embedding") if e.code == 404 and \
                "embed" not in llm._picked and not os.environ.get("GEMINI_MODEL_EMBED", "").strip() else None
            if not new or new == body["model"]:
                raise
            llm._picked["embed"] = body["model"] = new
            req = urllib.request.Request(req.full_url, data=json.dumps(body).encode("utf-8"), method="POST",
                                         headers=dict(req.header_items()))
            with (opener or urllib.request.urlopen)(req, timeout=timeout) as r:
                data = json.loads(r.read().decode("utf-8"))
        vectors = [d["embedding"] for d in sorted(data["data"], key=lambda d: d.get("index", 0))]
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, TypeError):
        llm.note("embed", "fallback")
        return None  # includes the free tier's limit (HTTP 429): keyword search carries on
    if len(vectors) != len(texts):
        llm.note("embed", "fallback")
        return None
    llm.note("embed", "ai")
    return vectors


def embed_question(text: str, *, opener=None) -> list[float] | None:
    from agents.rag import retrieve  # the question's secrets are hidden before it leaves the server
    v = embed_many([retrieve.safe_question(text)], opener=opener)
    return v[0] if v else None


def build_vectors(passages: list[dict], *, opener=None, batch: int = 50, timeout: float = 30) -> dict | None:
    """{"model", "vectors": {id: [...]}, "hashes": {id: hash}} for every passage, or None without a key."""
    vectors, hashes = {}, {}
    for i in range(0, len(passages), batch):
        part = passages[i:i + batch]
        got = embed_many([p["text"] for p in part], opener=opener, timeout=timeout)
        if got is None:
            return None
        for p, v in zip(part, got):
            vectors[p["id"]], hashes[p["id"]] = v, text_hash(p["text"])
    return {"model": model(), "vectors": vectors, "hashes": hashes}
