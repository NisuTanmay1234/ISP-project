"""Gemini as the cloud model when GEMINI_API_KEY is set (ADR 023); the local model otherwise."""
import io
import json
import urllib.error

import pytest

from agents.shared import llm


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)


def test_without_a_key_the_local_model_is_used(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert llm.gemini_key() is None
    assert llm.provider() in ("local", None)


def test_with_a_key_gemini_answers_through_its_openai_compatible_api(key):
    seen = {}

    def opener(req, timeout):
        seen["url"], seen["auth"], seen["timeout"] = req.full_url, req.headers.get("Authorization"), timeout
        seen["body"] = json.loads(req.data)
        return FakeResponse(json.dumps({"choices": [{"message": {"content": " Drafted. "}}]}).encode())

    assert llm.provider() == "gemini" and llm.available()
    assert llm.chat("system rules", "case text", opener=opener) == "Drafted."
    assert seen["url"] == "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    assert seen["auth"] == "Bearer test-key-not-real"
    assert seen["body"]["model"] == llm.GEMINI_DEFAULT_MODEL
    assert seen["body"]["messages"][0] == {"role": "system", "content": "system rules"}
    assert "/no_think" not in seen["body"]["messages"][1]["content"]  # that switch is for the local model only
    assert seen["timeout"] <= 25  # fits a serverless request


def test_the_model_can_be_changed_without_code(key, monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-something-newer")
    assert llm.model_name() == "gemini-something-newer"


@pytest.mark.parametrize("failure", [
    urllib.error.HTTPError("u", 429, "Too Many Requests (free tier limit)", {}, None),
    urllib.error.URLError("no network"),
    TimeoutError("slow"),
])
def test_any_gemini_failure_means_the_code_stand_ins_take_over(key, failure):
    def opener(req, timeout):
        raise failure

    with pytest.raises(llm.LLMUnavailable):
        llm.chat("s", "u", opener=opener)


def test_an_empty_reply_is_not_used(key):
    opener = lambda req, timeout: FakeResponse(json.dumps({"choices": [{"message": {"content": "  "}}]}).encode())
    with pytest.raises(llm.LLMUnavailable):
        llm.chat("s", "u", opener=opener)


def test_the_key_is_not_in_the_reply_or_error(key):
    def opener(req, timeout):
        raise urllib.error.URLError("boom")

    with pytest.raises(llm.LLMUnavailable) as e:
        llm.chat("s", "u", opener=opener)
    assert "test-key-not-real" not in str(e.value)


# ---------- One key per agent (ADR 025) ----------

@pytest.fixture
def no_keys(monkeypatch):
    for name in ["GEMINI_API_KEY", "GEMINI_MODEL", "GEMINI_API_KEY_EMBEB"] + [f"GEMINI_{k}_{a.upper()}" for k in ("API_KEY", "MODEL")
                                                      for a in llm.AGENTS]:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(llm, "load_dotenv", lambda *a, **k: None)  # a laptop's .env never leaks into the tests
    return monkeypatch


def test_each_agent_uses_its_own_key_else_the_shared_one(no_keys):
    no_keys.setenv("GEMINI_API_KEY", "shared-fake")
    no_keys.setenv("GEMINI_API_KEY_CHECKER", "checker-fake")
    assert llm.gemini_key("checker") == "checker-fake" and llm.key_source("checker") == "own"
    assert llm.gemini_key("drafter") == "shared-fake" and llm.key_source("drafter") == "shared"
    assert not llm.checker_shares_drafter_key()


def test_the_request_carries_that_agents_key_and_model(no_keys):
    no_keys.setenv("GEMINI_API_KEY_RAG", "rag-fake")
    no_keys.setenv("GEMINI_MODEL_RAG", "gemini-rag-model")
    seen = {}

    def opener(req, timeout):
        seen["auth"], seen["model"] = req.headers.get("Authorization"), json.loads(req.data)["model"]
        return FakeResponse(json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode())

    assert llm.chat("s", "u", opener=opener, agent="rag") == "ok"
    assert seen == {"auth": "Bearer rag-fake", "model": "gemini-rag-model"}


def test_an_agent_without_any_key_does_not_borrow_another_agents_key(no_keys):
    no_keys.setenv("GEMINI_API_KEY_DRAFTER", "drafter-fake")
    no_keys.setenv("LOCAL_LLM_URL", "http://127.0.0.1:9/v1")  # no local model either
    llm._cache.update(at=0.0, model=None)
    assert llm.gemini_key("checker") is None and llm.key_source("checker") is None
    assert not llm.available("checker") and llm.available("drafter")
    assert llm.provider() == "gemini"  # the site as a whole has Gemini on
    llm._cache.update(at=0.0, model=None)


def test_one_shared_key_is_reported_as_shared_by_checker_and_drafter(no_keys):
    no_keys.setenv("GEMINI_API_KEY", "shared-fake")
    assert llm.checker_shares_drafter_key()


def test_an_unknown_agent_name_is_a_mistake(no_keys):
    with pytest.raises(ValueError):
        llm.gemini_key("drafterr")


def test_config_shows_ai_on_or_off_per_agent_and_never_a_key(no_keys):
    import server
    no_keys.setenv("GEMINI_API_KEY_INTAKE", "intake-fake-key")
    no_keys.setenv("GEMINI_API_KEY_CHECKER", "checker-fake-key")
    cfg = server.api_config()
    assert cfg["ai"] == "gemini"
    assert cfg["ai_agents"]["intake"] == {"on": True, "key": "own"}
    assert cfg["ai_agents"]["checker"]["key"] == "own" and cfg["ai_agents"]["triage"]["key"] is None
    assert set(cfg["ai_agents"]) == set(llm.AGENTS)
    assert "fake-key" not in json.dumps(cfg)


def test_drafts_use_templates_when_the_checker_has_no_model(no_keys):
    """The Checker is always a separate call: no Checker key (and no local model) means no AI draft at all."""
    import server
    from datetime import datetime
    no_keys.setenv("GEMINI_API_KEY_DRAFTER", "drafter-fake")
    no_keys.setenv("LOCAL_LLM_URL", "http://127.0.0.1:9/v1")
    llm._cache.update(at=0.0, model=None)
    called = []
    no_keys.setattr(llm, "chat", lambda *a, **k: called.append(k) or "{}")
    d = server.build_drafts({"scam_type": "Fake KYC call", "when": "today", "coerced": "no", "story": "KYC call."},
                            {"bank": "State Bank of India", "utr": "412809375521", "payee": "refund.help@ybl"},
                            datetime(2027, 1, 5, 14, 5), 25000)
    assert d["agents"]["drafter"] == "template" and not [k for k in called if k.get("agent") in ("drafter", "checker")]
    llm._cache.update(at=0.0, model=None)


def test_the_embed_key_is_also_read_under_the_live_sites_spelling(no_keys):
    no_keys.setenv("GEMINI_API_KEY_EMBEB", "embeb-fake")
    assert llm.gemini_key("embed") == "embeb-fake" and llm.key_source("embed") == "own"
    assert llm.gemini_key("rag") is None  # no other agent picks it up
    no_keys.setenv("GEMINI_API_KEY_EMBED", "embed-fake")
    assert llm.gemini_key("embed") == "embed-fake"  # the right spelling wins when both are set


# ---------- A retired model name (HTTP 404) ----------

IDS = ["models/gemini-2.0-flash", "models/gemini-3.1-flash-lite", "models/gemini-3.1-flash-lite-001",
       "models/gemini-3.5-flash-lite-preview-11-2026", "models/gemini-3.1-flash", "models/gemini-3.1-pro",
       "models/gemini-3.1-flash-image", "models/gemini-embedding-001", "models/gemma-3-27b-it"]


def test_the_newest_stable_flash_lite_is_picked():
    assert llm.pick_model(IDS) == "gemini-3.1-flash-lite"
    assert llm.pick_model([i for i in IDS if "lite" not in i]) == "gemini-3.1-flash"
    assert llm.pick_model(["models/gemini-4-flash-lite-preview"]) == "gemini-4-flash-lite-preview"
    assert llm.pick_model(IDS, "embedding") == "gemini-embedding-001"
    assert llm.pick_model([]) is None


@pytest.fixture
def fresh_pick(no_keys, monkeypatch):
    monkeypatch.setattr(llm, "_picked", {})
    no_keys.setenv("GEMINI_API_KEY_RAG", "rag-fake")
    return no_keys


def test_a_404_finds_the_current_model_once_and_retries(fresh_pick):
    seen = []

    def opener(req, timeout):
        if req.full_url.endswith("/models"):
            seen.append("list")
            return FakeResponse(json.dumps({"data": [{"id": i} for i in IDS]}).encode())
        model = json.loads(req.data)["model"]
        seen.append(model)
        assert req.headers.get("Authorization") == "Bearer rag-fake"
        if model == llm.GEMINI_DEFAULT_MODEL:
            raise urllib.error.HTTPError(req.full_url, 404, "model not found", {}, None)
        return FakeResponse(json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode())

    assert llm.chat("s", "u", opener=opener, agent="rag") == "ok"
    assert seen == [llm.GEMINI_DEFAULT_MODEL, "list", "gemini-3.1-flash-lite"]
    assert llm.model_name(agent="rag") == "gemini-3.1-flash-lite"
    seen.clear()
    assert llm.chat("s", "u", opener=opener, agent="rag") == "ok"
    assert seen == ["gemini-3.1-flash-lite"]  # remembered: no second list


def test_a_model_the_owner_chose_is_never_replaced(fresh_pick):
    fresh_pick.setenv("GEMINI_MODEL_RAG", "gemini-chosen")

    def opener(req, timeout):
        assert not req.full_url.endswith("/models")
        raise urllib.error.HTTPError(req.full_url, 404, "model not found", {}, None)

    with pytest.raises(llm.LLMUnavailable, match="404"):
        llm.chat("s", "u", opener=opener, agent="rag")


def test_a_404_with_no_usable_model_falls_back(fresh_pick):
    def opener(req, timeout):
        if req.full_url.endswith("/models"):
            return FakeResponse(json.dumps({"data": []}).encode())
        raise urllib.error.HTTPError(req.full_url, 404, "model not found", {}, None)

    with pytest.raises(llm.LLMUnavailable, match="404"):
        llm.chat("s", "u", opener=opener, agent="rag")
    assert "chat" not in llm._picked


def test_the_embedding_model_is_found_the_same_way(fresh_pick):
    from agents.rag import embed
    fresh_pick.setenv("GEMINI_API_KEY_EMBED", "embed-fake")
    fresh_pick.delenv("GEMINI_MODEL_EMBED", raising=False)
    ids = ["models/gemini-embedding-002", "models/gemini-3.1-flash-lite"]

    def opener(req, timeout):
        if req.full_url.endswith("/models"):
            return FakeResponse(json.dumps({"data": [{"id": i} for i in ids]}).encode())
        if json.loads(req.data)["model"] == embed.DEFAULT_MODEL:
            raise urllib.error.HTTPError(req.full_url, 404, "model not found", {}, None)
        return FakeResponse(json.dumps({"data": [{"index": 0, "embedding": [0.5]}]}).encode())

    assert embed.embed_many(["q"], opener=opener) == [[0.5]] and embed.model() == "gemini-embedding-002"


# ---------- X-Agents: which agents used the AI in a request ----------

def test_the_trace_lists_each_agent_once_with_its_latest_outcome(no_keys):
    llm.start_trace()
    llm.note("rag", "ai")
    llm.note("embed", "ai")
    llm.note("rag", "fallback")  # its answer was then thrown out by a check
    assert llm.trace_header() == "rag=fallback; embed=ai"


def test_chat_notes_ai_or_fallback(no_keys):
    no_keys.setenv("GEMINI_API_KEY_TRIAGE", "triage-fake")
    llm.start_trace()
    ok = lambda req, timeout: FakeResponse(json.dumps({"choices": [{"message": {"content": "{}"}}]}).encode())
    llm.chat("s", "u", opener=ok, agent="triage")
    assert llm.trace_header() == "triage=ai"

    def down(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 503, "overloaded", {}, None)

    no_keys.setattr(llm, "RETRY_WAIT", 0)
    with pytest.raises(llm.LLMUnavailable):
        llm.chat("s", "u", opener=down, agent="triage")
    assert llm.trace_header() == "triage=fallback; retried=triage"  # 503: tried twice, then code took over


def test_no_trace_outside_a_request():
    import contextvars
    ctx = contextvars.Context()
    assert ctx.run(lambda: (llm.note("rag", "ai"), llm.trace_header())[1]) == ""


# ---------- One retry when Google is busy ----------

@pytest.mark.parametrize("code", [500, 502, 503, 504])
def test_a_busy_google_is_tried_once_more(no_keys, code):
    no_keys.setenv("GEMINI_API_KEY_RAG", "rag-fake")
    no_keys.setattr(llm, "RETRY_WAIT", 0)
    calls = []

    def opener(req, timeout):
        calls.append(1)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, code, "busy", {}, None)
        return FakeResponse(json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode())

    llm.start_trace()
    assert llm.chat("s", "u", opener=opener, agent="rag") == "ok" and len(calls) == 2
    assert llm.trace_header() == "retried=rag; rag=ai"


@pytest.mark.parametrize("failure", [urllib.error.HTTPError("u", 429, "quota", {}, None), TimeoutError("slow"),
                                     urllib.error.HTTPError("u", 400, "bad request", {}, None)])
def test_quota_timeouts_and_bad_requests_are_not_retried(no_keys, failure):
    no_keys.setenv("GEMINI_API_KEY_RAG", "rag-fake")
    no_keys.setattr(llm, "RETRY_WAIT", 0)
    calls = []

    def opener(req, timeout):
        calls.append(1)
        raise failure

    with pytest.raises(llm.LLMUnavailable):
        llm.chat("s", "u", opener=opener, agent="rag")
    assert len(calls) == 1


def test_two_busy_replies_in_a_row_fall_back(no_keys):
    no_keys.setenv("GEMINI_API_KEY_RAG", "rag-fake")
    no_keys.setattr(llm, "RETRY_WAIT", 0)
    calls = []

    def opener(req, timeout):
        calls.append(1)
        raise urllib.error.HTTPError(req.full_url, 503, "busy", {}, None)

    with pytest.raises(llm.LLMUnavailable, match="503"):
        llm.chat("s", "u", opener=opener, agent="rag")
    assert len(calls) == 2  # once more, never a loop


def test_embeddings_are_retried_too(no_keys):
    from agents.rag import embed
    no_keys.setenv("GEMINI_API_KEY_EMBED", "embed-fake")
    no_keys.setattr(llm, "RETRY_WAIT", 0)
    calls = []

    def opener(req, timeout):
        calls.append(1)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 503, "busy", {}, None)
        return FakeResponse(json.dumps({"data": [{"index": 0, "embedding": [0.1]}]}).encode())

    assert embed.embed_many(["q"], opener=opener) == [[0.1]] and len(calls) == 2


def test_token_counts_are_added_up_per_agent_for_the_x_tokens_header():
    llm.start_trace()
    llm.count_tokens("triage", {"prompt_tokens": 270, "completion_tokens": 40})
    llm.count_tokens("drafter", {"prompt_tokens": 900, "completion_tokens": 310})
    llm.count_tokens("triage", {"prompt_tokens": 30, "completion_tokens": 5})
    llm.count_tokens("checker", None)  # a reply without usage adds nothing
    assert llm.tokens_header() == "triage=300+45; drafter=900+310; total=1200+355"
    llm.start_trace()
    assert llm.tokens_header() == ""
