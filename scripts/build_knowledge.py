"""Builds rules/knowledge/passages.json, the knowledge base of the RAG assistant (#109).

Run:  python3 scripts/build_knowledge.py          (check only:  --check)
      python3 scripts/build_knowledge.py --embed  (also saves Gemini vectors; needs GEMINI_API_KEY_EMBED or
                                                   GEMINI_API_KEY in .env, and is optional: no vectors = keyword search)

Every passage is copied word for word from text the team already keeps and reviews, never written here:
- rules/rulebook.json (each rule, with its source, paragraph and date) and its Hindi in scripts/i18n/hi_source.py
- agents/guidance/guidance.py (what to do now, en + hi)
- agents/documents/documents.py (what to keep ready, en + hi)
- agents/intake/intake.py FAQ answers (en + hi)
So the knowledge base can't drift from the app: change the text there, then run this again (a test checks it).
A second team member reviews the passages on docs/review/knowledge-review.md (made here too). Ticked passages go
into rules/knowledge/reviewed.json as {"reviewer", "date", "passages": {id: text hash}}; a passage is `reviewed`
only while its text still has that hash, so a changed passage needs a new review.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "i18n"))

from agents.documents import documents  # noqa: E402
from agents.guidance import guidance  # noqa: E402
from agents.intake import intake  # noqa: E402
import hi_source  # noqa: E402

OUT = ROOT / "rules" / "knowledge" / "passages.json"
VECTORS = ROOT / "rules" / "knowledge" / "embeddings.json"
REVIEWED = ROOT / "rules" / "knowledge" / "reviewed.json"
SHEET = ROOT / "docs" / "review" / "knowledge-review.md"
RULEBOOK = ROOT / "rules" / "rulebook.json"

# Topic tags per rule id (for search and for the review sheet); words a person would use.
RULE_TOPICS = {
    "bank_report_pre_2027": ["bank", "deadline", "liability", "report"],
    "zero_liability_from_2027": ["bank", "deadline", "liability", "report"],
    "bank_report_from_2027": ["bank", "deadline", "compensation", "report", "ncrp", "1930"],
    "bank_resolution_from_2027": ["bank", "deadline", "resolution"],
    "compensation_from_2027": ["compensation", "bank", "amount"],
    "restoration_fir_threshold": ["restoration", "police", "fir", "hold"],
    "restoration_timeline": ["restoration", "police", "deadline", "hold"],
    "ombudsman_wait": ["ombudsman", "escalate", "bank", "deadline"],
    "acknowledgement_number": ["acknowledgement", "ncrp", "1930"],
}
GUIDANCE_TOPICS = {"urgent": ["1930", "urgent", "hold"], "soon": ["1930", "ncrp", "hold"], "later": ["ncrp", "bank", "report"],
                   "bank": ["bank", "block", "upi", "card"], "evidence": ["evidence", "documents"],
                   "secret": ["otp", "pin", "safety", "fee"], "unsafe": ["safety", "threat", "112"],
                   "scope": ["about", "app"]}
FAQ_TOPICS = [["otp", "pin", "share", "safety"], ["recovery", "recover", "back", "refund", "promise"],
              ["1930", "call", "helpline"], ["utr", "reference", "number"], ["police", "fir", "station"],
              ["about", "assistant", "safe"], ["next", "steps", "after"]]
APP = {"document": "Golden Hour Assistant reviewed app text", "effective_date": None, "regime": "both", "url": None}


def regime(applies: dict) -> str:
    if applies.get("before") == "2027-01-01":
        return "pre_2027"
    if applies.get("from") == "2027-01-01":
        return "from_2027"
    if applies:
        raise ValueError(f"New date range in the rulebook: {applies}; add it to regime()")
    return "both"


def _hash(text: str) -> str:
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]  # same as agents/rag/embed.text_hash


def _reviewed() -> dict:
    return json.loads(REVIEWED.read_text(encoding="utf-8")).get("passages", {}) if REVIEWED.exists() else {}


def passage(pid, lang, text, *, document, paragraph, url, effective_date, regime, topics, origin, kind):
    if not (text or "").strip():
        raise ValueError(f"{pid}: empty text")
    return {"id": f"{pid}.{lang}", "lang": lang, "text": text.strip(), "kind": kind,
            "source": {"document": document, "paragraph": paragraph, "url": url},
            "effective_date": effective_date, "regime": regime, "topics": topics, "origin": origin, "reviewed": False}


def build() -> list[dict]:
    out = []
    for r in json.loads(RULEBOOK.read_text(encoding="utf-8"))["rules"]:
        hi = hi_source.EXACT.get(r["text"])
        for lang, text in (("en", r["text"]), ("hi", hi)):
            if lang == "hi" and not hi:
                continue  # no reviewed Hindi yet: English only
            out.append(passage(f"rule.{r['id']}", lang, text, document=r["source"], paragraph=None, url=r.get("url"),
                               effective_date=r.get("effective_date"), regime=regime(r.get("applies_to_txn_dates", {})),
                               topics=RULE_TOPICS.get(r["id"], ["rules"]), origin="rules/rulebook.json", kind="rule"))
    for key, pair in guidance.T.items():
        for i, lang in enumerate(("en", "hi")):
            out.append(passage(f"guidance.{key}", lang, pair[i], **APP, paragraph=None, kind="guidance",
                               topics=GUIDANCE_TOPICS.get(key, ["guidance"]), origin="agents/guidance/guidance.py"))
    for n, (scam, pair) in enumerate(guidance.BY_TYPE.items()):
        for i, lang in enumerate(("en", "hi")):
            out.append(passage(f"guidance.type{n:02d}", lang, pair[i], **APP, paragraph=scam, kind="guidance",
                               topics=["scam_type", scam], origin="agents/guidance/guidance.py"))
    for n, scam in enumerate(documents.BY_TYPE):
        for i, lang in enumerate(("en", "hi")):
            items = "; ".join(documents.checklist(scam, lang))
            lead = "What to keep ready for “" + scam + "”: " if lang == "en" else "“" + scam + "” के लिए क्या तैयार रखें: "
            out.append(passage(f"documents.type{n:02d}", lang, lead + items + ".", **APP, paragraph=scam, kind="documents",
                               topics=["documents", "evidence", scam], origin="agents/documents/documents.py"))
    n = 0
    for _pattern, answer in intake.FAQ:
        if isinstance(answer, str):  # "RULES" / "SIMPLER" are handled by code, not fixed text
            continue
        for i, lang in enumerate(("en", "hi")):
            out.append(passage(f"faq.{n:02d}", lang, answer[i], **APP, paragraph=None, kind="faq",
                               topics=FAQ_TOPICS[n] if n < len(FAQ_TOPICS) else ["faq"], origin="agents/intake/intake.py"))
        n += 1
    done = _reviewed()
    for p in out:
        p["reviewed"] = done.get(p["id"]) == _hash(p["text"])
    ids = [p["id"] for p in out]
    assert len(ids) == len(set(ids)), "duplicate passage ids"
    return out


def sheet(passages: list[dict]) -> str:
    rows = "\n".join(f"| {'✓' if p['reviewed'] else '☐'} | `{p['id']}` | {p['regime']} | "
                     f"{p['text'].replace('|', '/')} | {p['source']['document'].replace('|', '/')} | |" for p in passages)
    todo = sum(not p["reviewed"] for p in passages)
    return f"""# Knowledge base review sheet (RAG assistant, #109)

Every passage the assistant can quote or cite, made by `python3 scripts/build_knowledge.py`. Each one is copied word
for word from text the app already shows (the rulebook, guidance, documents lists, intake FAQ), so this checks that
the text is right **as an answer to a question on its own**, and that the source and rules period fit.

Reviewer (not the person who built it): tick a passage that is correct, or write the problem in the last column.
Then add the ticked ids to `rules/knowledge/reviewed.json` (or ask Claude to) and run the script again.
A passage whose text changes later goes back to ☐.

Reviewer name: ____________  Date: ____________

{len(passages)} passages, {todo} still to review. Periods: pre_2027 = payments before 1 Jan 2027, from_2027 = from then, both = any.

| ✓ | Id | Period | Passage | Source | Problem |
|---|---|---|---|---|---|
{rows}
"""


def render(passages: list[dict]) -> str:
    return json.dumps({"note": "Built by scripts/build_knowledge.py from reviewed app text; do not edit by hand.",
                       "passages": passages}, ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__":
    text = render(build())
    if "--check" in sys.argv:
        ok = OUT.exists() and OUT.read_text(encoding="utf-8") == text and \
            SHEET.exists() and SHEET.read_text(encoding="utf-8") == sheet(json.loads(text)["passages"])
        print("up to date" if ok else "out of date: run python3 scripts/build_knowledge.py")
        sys.exit(0 if ok else 1)
    OUT.write_text(text, encoding="utf-8")
    passages = json.loads(text)["passages"]
    SHEET.write_text(sheet(passages), encoding="utf-8")
    print(f"{len(passages)} passages → {OUT.relative_to(ROOT)} and {SHEET.relative_to(ROOT)}")
    if "--embed" in sys.argv:
        from agents.rag import embed
        vectors = embed.build_vectors(passages)
        if vectors is None:
            sys.exit("No vectors: the embed agent has no Gemini key, or Gemini didn't answer.")
        VECTORS.write_text(json.dumps(vectors) + "\n", encoding="utf-8")
        print(f"{len(vectors['vectors'])} vectors ({vectors['model']}) → {VECTORS.relative_to(ROOT)}")
