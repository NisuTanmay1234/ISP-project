"""Retrieval for the RAG assistant (#109): finds the knowledge-base passages that answer a question.

Hybrid search:
- keyword search (BM25, plain Python), always on, works with no key;
- meaning search with Gemini embeddings, only when rules/knowledge/embeddings.json exists and the embed agent
  has a key (GEMINI_API_KEY_EMBED or the shared GEMINI_API_KEY). Otherwise keyword search alone.
The rules period (before 2027 / from 2027) comes from the confirmed transaction date through
tracker.regime_for, never from the AI. Passages of the other period are left out.
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path

from agents.tracker import tracker

KB = Path(__file__).resolve().parents[2] / "rules" / "knowledge"
PASSAGES = KB / "passages.json"
EMBEDDINGS = KB / "embeddings.json"

# Hinglish and everyday words → the words the passages use. Only widens the search, never changes an answer.
SYNONYMS = {
    "wapas": "back recover", "vapas": "back recover", "refund": "back recover", "return": "back recover",
    "paisa": "money", "paise": "money", "rupaye": "money", "khata": "account", "account": "account",
    "shikayat": "complaint report", "complain": "complaint report", "complaint": "complaint report",
    "kab": "when within days", "deadline": "within days", "din": "days", "time": "within days",
    "tell": "report", "inform": "report", "batana": "report", "bataun": "report", "report": "report",
    "band": "block", "freeze": "hold block", "frozen": "hold", "rok": "hold",
    "much": "amount", "kitna": "amount", "kitni": "amount", "compensation": "compensation", "muavza": "compensation", "bharpai": "compensation",
    "thana": "police", "fir": "fir police", "otp": "otp", "pin": "pin", "password": "password",
    "number": "number", "ack": "acknowledgement", "acknowledgment": "acknowledgement",
    "ombudsman": "ombudsman", "escalate": "ombudsman", "documents": "documents keep", "proof": "screenshot keep",
    "saboot": "screenshot keep", "helpline": "1930", "cybercrime": "cybercrime ncrp",
    # Hindi
    "पैसा": "money", "पैसे": "money", "शिकायत": "complaint report", "पुलिस": "police",
    "थाना": "police", "बताना": "report share", "बताऊँ": "report share", "बताएँ": "report share",
    "कितना": "amount", "कितनी": "amount", "दिन": "days within", "दिनों": "days within", "ओटीपी": "otp", "पिन": "pin", "वापस": "back recover", "मुआवज़ा": "compensation", "मुआवजा": "compensation", "बैंक": "bank",
}
STOP = set("a an the is are am was were be to of in on at for and or i my me you your it this that do does did can "
           "could would should will what how when why who which with from by as have has had get got not no yes "
           "please hai hain kya kaise ka ki ke ko se me mein main mera meri mujhe aur bhi to ho".split()) | set(
    "क्या मुझे मैं मेरा मेरी मेरे को में है हैं का की के से और भी तो कि यह वह हो था थी चाहिए कैसे कब आप आपका".split())
TOKEN = re.compile(r"[a-z0-9]+|[\u0900-\u0963\u0966-\u097F]+")  # Devanagari words, without the danda (।)


def _norm(text: str) -> str:
    # NFC writes ज़ one way (ज + nukta) whichever way it was typed; Hindi text has both.
    return unicodedata.normalize("NFC", (text or "").lower())


def tokens(text: str) -> list[str]:
    out = []
    for w in TOKEN.findall(_norm(text)):
        if w in STOP:
            continue
        if w.isascii() and len(w) > 4:
            w = re.sub(r"(ing|ed|es|s)$", "", w)  # light stemming: "reporting", "reported", "reports" → "report"
        elif not w.isascii() and len(w) > 3:
            w = re.sub(r"[\u093e-\u094c\u0902]+$", "", w)  # Hindi endings: मुआवज़ा / मुआवज़े → मुआवज़
        out.append(w)
    return out


SYNONYMS = {_norm(k): v for k, v in SYNONYMS.items()}


def groups(text: str) -> list[set[str]]:
    """One set per word of the question: the word itself plus its synonyms."""
    out = []
    for w in TOKEN.findall(_norm(text)):
        g = set(tokens(w)) | set(tokens(SYNONYMS.get(w, "")))
        if g:
            out.append(g)
    return out


def expand(text: str) -> list[str]:
    return sorted(set().union(*groups(text))) if groups(text) else []


@dataclass
class Hit:
    passage: dict
    score: float  # 0..1, comparable between questions


@lru_cache(maxsize=1)
def load() -> tuple[dict, ...]:
    return tuple(json.loads(PASSAGES.read_text(encoding="utf-8"))["passages"])


def _doc_tokens(p: dict) -> list[str]:
    return tokens(p["text"] + " " + " ".join(p.get("topics", [])) + " " + (p["source"].get("paragraph") or ""))


@lru_cache(maxsize=1)
def _index():
    docs = [_doc_tokens(p) for p in load()]
    df: dict[str, int] = {}
    for d in docs:
        for w in set(d):
            df[w] = df.get(w, 0) + 1
    avg = sum(map(len, docs)) / max(len(docs), 1)
    return docs, df, avg


def bm25(query: list[str], k1: float = 1.4, b: float = 0.75) -> list[float]:
    docs, df, avg = _index()
    n = len(docs)
    scores = []
    for d in docs:
        s = 0.0
        for w in set(query):
            f = d.count(w)
            if f:
                idf = math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5))
                s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(d) / avg))
        scores.append(s)
    return scores


def _cosine(a: list[float], b: list[float]) -> float:
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 0.0


_RUNTIME: dict = {"data": None, "failed_at": 0.0}


def _runtime_vectors() -> dict | None:
    """No saved vectors but the embed agent has a key (the live site): make them once and keep them in memory.
    One failure (quota, slow) waits 10 minutes before trying again, so questions stay fast."""
    import time
    from agents.rag import embed
    if _RUNTIME["data"] is None and time.time() - _RUNTIME["failed_at"] > 600:
        _RUNTIME["data"] = embed.build_vectors(list(load()), batch=100, timeout=8)  # one call: fits the 30 s function
        if _RUNTIME["data"] is None:
            _RUNTIME["failed_at"] = time.time()
    return _RUNTIME["data"]


@lru_cache(maxsize=1)
def _saved() -> dict | None:
    return json.loads(EMBEDDINGS.read_text(encoding="utf-8")) if EMBEDDINGS.exists() else None


def _embeddings() -> dict:
    """Passage vectors whose text hasn't changed since they were made (others are left out)."""
    from agents.rag.embed import text_hash
    data = _saved() or _runtime_vectors()
    if not data:
        return {}
    hashes, texts = data.get("hashes", {}), {p["id"]: p["text"] for p in load()}
    return {pid: v for pid, v in data.get("vectors", {}).items()
            if pid in texts and hashes.get(pid) == text_hash(texts[pid])}


def safe_question(text: str) -> str:
    """The question as it may leave the server: an OTP/PIN/CVV hidden, account numbers masked."""
    from agents.intake import intake
    from agents.shared import demo
    return demo.mask(intake.redact(text or "")[0])


def search(question: str, *, lang: str = "en", txn_date: date | None = None, k: int = 3,
           embed=None) -> tuple[list[Hit], str | None]:
    """The best k passages for a question, and the rules period used ("pre_2027", "from_2027" or None).

    `embed(text) -> vector or None` is the meaning search (agents/rag/embed.py); None means keyword search only.
    The score mixes the keyword score (scaled to 0..1 by a fixed ceiling, so a weak match stays weak) with the
    meaning score when there is one. Passages in the person's language come first; the other language is a fallback.
    """
    regime = tracker.regime_for(txn_date) if txn_date else None
    gs = groups(question)
    q = expand(question)
    if not q:
        return [], regime
    kw = bm25(q)
    vectors, qv = (_embeddings() if embed else {}), None
    if embed and vectors:
        try:
            qv = embed(question)
        except Exception:  # noqa: BLE001 - meaning search is optional; keyword search carries on
            qv = None
    hits = []
    docs = _index()[0]
    for p, s, d in zip(load(), kw, docs):
        if regime and p["regime"] not in ("both", regime):
            continue
        # How much of the question the passage covers: "make a cake" matching only "make" stays weak.
        dset = set(d)
        coverage = sum(1 for g in gs if g & dset) / len(gs)
        score = min(s / 8.0, 1.0) * coverage  # a BM25 score of 8 or more is a strong match on this small base
        if qv is not None and p["id"] in vectors:
            score = 0.5 * score + 0.5 * max(_cosine(qv, vectors[p["id"]]), 0.0)
        if score > 0:
            hits.append(Hit(p, round(score, 3) if p["lang"] == lang else round(score * 0.8, 3)))
    hits.sort(key=lambda h: -h.score)
    # One passage per fact: drop the other language's copy of a passage already chosen.
    seen, out = set(), []
    for h in hits:
        base = h.passage["id"].rsplit(".", 1)[0]
        if base not in seen:
            seen.add(base)
            out.append(h)
        if len(out) == k:
            break
    return out, regime


# At or above this, the best passage answers the question ("in scope"); below it, general-help mode (#109).
CONFIDENT = 0.35


def confidence(hits: list[Hit]) -> float:
    return hits[0].score if hits else 0.0
