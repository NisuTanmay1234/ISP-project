"""RAG knowledge base and search (#109): passages come only from reviewed app text, the rules period comes from
the transaction date (code), and search finds the right passage in English, Hindi and Hinglish, with no key."""
import io
import json
from datetime import date

import pytest

from agents.rag import embed, retrieve
from agents.shared import llm
from scripts import build_knowledge


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_the_knowledge_base_file_is_up_to_date():
    assert retrieve.PASSAGES.read_text(encoding="utf-8") == build_knowledge.render(build_knowledge.build()), \
        "run python3 scripts/build_knowledge.py"
    passages = list(retrieve.load())
    assert build_knowledge.SHEET.read_text(encoding="utf-8") == build_knowledge.sheet(passages)


def test_a_review_lapses_when_the_text_changes(monkeypatch, tmp_path):
    first = retrieve.load()[0]
    path = tmp_path / "reviewed.json"
    path.write_text(json.dumps({"passages": {first["id"]: build_knowledge._hash(first["text"]),
                                             retrieve.load()[1]["id"]: "old-text-hash"}}))
    monkeypatch.setattr(build_knowledge, "REVIEWED", path)
    built = {p["id"]: p["reviewed"] for p in build_knowledge.build()}
    assert built[first["id"]] is True and built[retrieve.load()[1]["id"]] is False


def test_every_passage_has_a_source_a_period_and_a_language():
    rules = {r["id"]: r for r in json.loads(build_knowledge.RULEBOOK.read_text(encoding="utf-8"))["rules"]}
    for p in retrieve.load():
        assert p["lang"] in ("en", "hi") and p["text"] and p["topics"]
        assert p["regime"] in ("pre_2027", "from_2027", "both")
        assert p["source"]["document"] and p["origin"] and isinstance(p["reviewed"], bool)
        if p["kind"] == "rule":
            r = rules[p["id"].split(".")[1]]
            assert p["effective_date"] == r["effective_date"] and p["source"]["document"] == r["source"]


def test_rule_passages_are_the_rulebook_word_for_word():
    rules = json.loads(build_knowledge.RULEBOOK.read_text(encoding="utf-8"))["rules"]
    en = {p["id"]: p["text"] for p in retrieve.load() if p["kind"] == "rule" and p["lang"] == "en"}
    assert en == {f"rule.{r['id']}.en": r["text"] for r in rules}


@pytest.mark.parametrize("question,lang,txn,expected", [
    ("Should I share my OTP?", "en", None, "faq.00"),
    ("will I get my money back?", "en", None, "faq.01"),
    ("paisa wapas milega kya", "en", None, "faq.01"),
    ("पैसा वापस मिलेगा क्या", "hi", None, "faq.01"),
    ("क्या मुझे OTP बताना चाहिए", "hi", None, "faq.00"),
    ("how many days do I have to tell my bank?", "en", date(2027, 1, 5), "rule.bank_report_from_2027"),
    ("how many days do I have to tell my bank?", "en", date(2026, 12, 20), "rule.bank_report_pre_2027"),
    ("how do I complain to the ombudsman", "en", None, "rule.ombudsman_wait"),
    ("how do I block my card", "en", None, "guidance.bank"),
    ("what is a UTR", "en", None, "faq.03"),
])
def test_search_finds_the_passage(question, lang, txn, expected):
    hits, _ = retrieve.search(question, lang=lang, txn_date=txn)
    assert hits and hits[0].passage["id"].rsplit(".", 1)[0] == expected
    assert hits[0].passage["lang"] == lang


def test_the_rules_period_comes_from_the_transaction_date():
    hits, regime = retrieve.search("bank report days liability compensation", txn_date=date(2026, 12, 31), k=20)
    assert regime == "pre_2027" and all(h.passage["regime"] in ("both", "pre_2027") for h in hits)
    hits, regime = retrieve.search("bank report days liability compensation", txn_date=date(2027, 1, 1), k=20)
    assert regime == "from_2027" and all(h.passage["regime"] in ("both", "from_2027") for h in hits)
    _, regime = retrieve.search("bank report days")
    assert regime is None  # no confirmed date: both periods


@pytest.mark.parametrize("question", ["what is the capital of France", "how do I make a cake", "", "???"])
def test_unrelated_questions_are_not_confident(question):
    hits, _ = retrieve.search(question)
    assert retrieve.confidence(hits) < retrieve.CONFIDENT


def test_one_fact_is_returned_once_not_in_both_languages():
    hits, _ = retrieve.search("Should I share my OTP?", k=10)
    bases = [h.passage["id"].rsplit(".", 1)[0] for h in hits]
    assert len(bases) == len(set(bases))


# ---------- Meaning search (Gemini embeddings), always with fake replies ----------

@pytest.fixture
def embed_key(monkeypatch):
    monkeypatch.setattr(llm, "load_dotenv", lambda *a, **k: None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY_EMBED", "embed-fake")
    monkeypatch.delenv("GEMINI_MODEL_EMBED", raising=False)


def test_without_an_embed_key_there_are_no_vectors(monkeypatch):
    monkeypatch.setattr(llm, "load_dotenv", lambda *a, **k: None)
    for k in ("GEMINI_API_KEY", "GEMINI_API_KEY_EMBED"):
        monkeypatch.delenv(k, raising=False)
    assert embed.embed_question("anything", opener=lambda *a, **k: pytest.fail("no call without a key")) is None


def test_the_question_leaves_with_its_secrets_hidden_and_the_embed_key(embed_key):
    seen = {}

    def opener(req, timeout):
        seen["body"], seen["auth"], seen["url"] = json.loads(req.data), req.headers.get("Authorization"), req.full_url
        return FakeResponse(json.dumps({"data": [{"index": 0, "embedding": [0.1, 0.2]}]}).encode())

    assert embed.embed_question("my otp is 482913, account 123456789012", opener=opener) == [0.1, 0.2]
    sent = json.dumps(seen["body"])
    assert "482913" not in sent and "123456789012" not in sent
    assert seen["auth"] == "Bearer embed-fake" and seen["url"].endswith("/embeddings")
    assert seen["body"]["model"] == embed.DEFAULT_MODEL


def test_a_gemini_failure_means_keyword_search(embed_key):
    def opener(req, timeout):
        raise TimeoutError("slow")

    assert embed.embed_question("q", opener=opener) is None


def test_vectors_are_built_in_batches_with_text_hashes(embed_key):
    passages = list(retrieve.load())[:5]
    opener = lambda req, timeout: FakeResponse(json.dumps({"data": [
        {"index": i, "embedding": [float(i)]} for i in range(len(json.loads(req.data)["input"]))]}).encode())
    v = embed.build_vectors(passages, opener=opener, batch=2)
    assert set(v["vectors"]) == {p["id"] for p in passages}
    assert v["hashes"][passages[0]["id"]] == embed.text_hash(passages[0]["text"])


def test_meaning_search_lifts_a_passage_and_stale_vectors_are_ignored(monkeypatch, tmp_path):
    target = "guidance.unsafe.en"
    texts = {p["id"]: p["text"] for p in retrieve.load()}
    data = {"model": "fake", "vectors": {target: [1.0, 0.0], "faq.00.en": [1.0, 0.0]},
            "hashes": {target: embed.text_hash(texts[target]), "faq.00.en": "stale"}}
    path = tmp_path / "embeddings.json"
    path.write_text(json.dumps(data))
    monkeypatch.setattr(retrieve, "EMBEDDINGS", path)
    retrieve._saved.cache_clear()
    try:
        assert set(retrieve._embeddings()) == {target}  # the stale one is left out
        hits, _ = retrieve.search("someone is threatening me", embed=lambda q: [1.0, 0.0])
        assert hits[0].passage["id"] == target
    finally:
        retrieve._saved.cache_clear()


def test_without_saved_vectors_the_server_makes_them_once_and_a_failure_waits(monkeypatch, tmp_path):
    monkeypatch.setattr(retrieve, "EMBEDDINGS", tmp_path / "missing.json")
    retrieve._saved.cache_clear()
    monkeypatch.setattr(retrieve, "_RUNTIME", {"data": None, "failed_at": 0.0})
    calls = []
    monkeypatch.setattr(embed, "build_vectors", lambda passages, **kw: calls.append(kw) or None)
    assert retrieve._embeddings() == {} and retrieve._embeddings() == {}
    assert len(calls) == 1 and calls[0]["timeout"] <= 8  # failed once: not again for 10 minutes
    target = retrieve.load()[0]
    monkeypatch.setattr(retrieve, "_RUNTIME", {"data": None, "failed_at": 0.0})
    monkeypatch.setattr(embed, "build_vectors", lambda passages, **kw: calls.append(kw) or {
        "model": "fake", "vectors": {target["id"]: [1.0]}, "hashes": {target["id"]: embed.text_hash(target["text"])}})
    assert set(retrieve._embeddings()) == {target["id"]} and set(retrieve._embeddings()) == {target["id"]}
    assert len(calls) == 2  # made once, then kept
    retrieve._saved.cache_clear()


def test_keyword_search_never_builds_vectors(monkeypatch):
    monkeypatch.setattr(retrieve, "_embeddings", lambda: pytest.fail("no vectors without an embed function"))
    assert retrieve.search("Should I share my OTP?")[0]
