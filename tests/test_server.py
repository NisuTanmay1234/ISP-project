"""The local server's API: a case can only be saved when every step is complete."""

import json
import threading
import urllib.error
import urllib.request

import pytest

import server
from agents import tracker

CASE = {
    "start": {"called_1930": True},
    "about": {"scam_type": "UPI / payment link", "when": "today", "coerced": "yes", "name": "Test Person"},
    "proof": {"kind": "sample", "text": "sample"},
    "details": {"amount": "25000", "datetime": "2027-01-05T14:05", "bank": "State Bank of India",
                "utr": "412809375521", "payee": "refund.help@ybl", "unresolved": []},
    "ack": "31201260012345",
    "reviewed": {"ncrp_viewed": True, "letter_viewed": True, "confirmed": True},
}


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    tracker.CASES_DIR = tmp_path_factory.mktemp("cases")
    httpd = server.make_server("127.0.0.1", 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


def call(base, method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_index_and_config(base):
    with urllib.request.urlopen(base + "/") as r:
        assert b"Golden Hour Assistant" in r.read()
    status, cfg = call(base, "GET", "/api/config")
    assert status == 200 and len([s for s in cfg["samples"] if not s["hard"]]) == 6


def test_voice_endpoints_without_key(base, monkeypatch):
    from agents import voice
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(voice, "load_dotenv", lambda *a, **k: None)
    status, res = call(base, "GET", "/api/voice/status")
    assert status == 200 and res["configured"] is False
    status, res = call(base, "POST", "/api/voice/session", {})
    assert status == 503 and "OPENAI_API_KEY" in res["error"]


def test_voice_loader_served_as_javascript(base):
    with urllib.request.urlopen(base + "/api/voice/loader.js") as r:
        assert r.headers["Content-Type"].startswith("text/javascript")
        assert r.headers["Cache-Control"] == "no-store"
        assert b"sk-" not in r.read()


def test_local_voice_routes(base, monkeypatch):
    from agents import voice
    monkeypatch.setattr(voice, "load_dotenv", lambda *a, **k: None)
    monkeypatch.setenv("LOCAL_VOICE_URL", "http://127.0.0.1:9")  # nothing listens there
    req = lambda: urllib.request.Request(base + "/api/voice/local/calls", data=b"v=0\r\n", method="POST",
                                         headers={"Content-Type": "application/sdp"})
    monkeypatch.setenv("VOICE_PROVIDER", "anvevoice")
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(req())
    assert e.value.code == 404  # only when the local engine is the chosen provider
    monkeypatch.setenv("VOICE_PROVIDER", "local")
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(req())
    assert e.value.code == 503 and b"isn't running" in e.value.read()
    status, res = call(base, "GET", "/api/voice/status")
    assert status == 200 and res["provider"] == "local" and res["configured"] is False
    status, res = call(base, "POST", "/api/voice/local/session", {"context": "website"})
    assert status == 200 and res["session"]["tools"][0]["name"] == "get_page"


def test_booth_site_served(base):
    with urllib.request.urlopen(base + "/booth/") as r:
        assert b"Run a case on sample data" in r.read()
    req = urllib.request.Request(base + "/booth/assets/demo.mp4", headers={"Range": "bytes=0-99"})
    with urllib.request.urlopen(req) as r:
        assert r.status == 206 and len(r.read()) == 100
    assert call(base, "GET", "/booth/../server.py")[0] == 404


def test_read_flags_scam_signs_and_unsure_fields(base):
    _, res = call(base, "POST", "/api/read", {"kind": "sample", "sample_id": "Scam sign"})
    assert res["scam_signs"]
    _, res = call(base, "POST", "/api/read", {"kind": "sample", "sample_id": "Missing UTR"})
    assert res["fields"]["utr"]["status"] == "missing"


@pytest.mark.parametrize("skip", ["start", "about", "proof", "details", "ack", "reviewed"])
def test_case_cannot_skip_a_step(base, skip):
    body = {**CASE, skip: {} if skip != "ack" else ""}
    status, res = call(base, "POST", "/api/case", body)
    assert status == 422, res
    assert res["errors"]


def test_full_case_saved_and_updated(base):
    status, view = call(base, "POST", "/api/case", CASE)
    assert status == 200, view
    assert view["summary"]["Amount"] == "₹25,000"
    assert view["deadlines"][0]["title"] == "Report to SBI"
    status, again = call(base, "GET", f"/api/case/{view['case_id']}")
    assert status == 200 and again["ack"] == CASE["ack"]
    status, upd = call(base, "POST", f"/api/case/{view['case_id']}/update",
                       {"outcome": "reported_to_bank", "bank_reported_on": "2027-01-06"})
    assert status == 200 and upd["status"] == "bank_reported"
    status, _ = call(base, "DELETE", f"/api/case/{view['case_id']}")
    assert status == 200
    assert call(base, "GET", f"/api/case/{view['case_id']}")[0] == 404


def test_drafts_pass_the_check_for_every_sample(base):
    for sample in ("UPI payment link", "Job scam", "Forced to pay", "Before 2027", "Hindi SMS", "Missing UTR"):
        _, read = call(base, "POST", "/api/read", {"kind": "sample", "sample_id": sample})
        f = read["fields"]
        details = {k: f[k]["value"] for k in ("amount", "datetime", "bank", "utr", "payee")}
        details["utr_missing"] = not details["utr"]
        status, res = call(base, "POST", "/api/drafts", {**CASE, "details": {**details, "unresolved": []}})
        assert status == 200, (sample, res)
        assert res["passed"], (sample, res["problems"])


# ---------- the voice intake bot (ADR 014) ----------

BOT_CASE = {**CASE, "proof": {"kind": "intake"},
            "about": {**CASE["about"], "method": "upi_app", "story": "I clicked a refund link"},
            "intake": {"proposed": ["amount", "datetime", "bank", "utr", "payee", "scam_type", "method",
                                    "coerced", "story"], "confirmed": []}}
ALL_CONFIRMED = {**BOT_CASE, "intake": {**BOT_CASE["intake"], "confirmed": BOT_CASE["intake"]["proposed"]}}


@pytest.mark.parametrize("path", ["/api/drafts", "/api/case"])
def test_bot_proposals_cannot_reach_step5_unconfirmed(base, path):
    status, res = call(base, "POST", path, BOT_CASE)
    assert status == 422 and "intake" in res["errors"] and "Step 4" in res["error"], res
    half = {**BOT_CASE, "intake": {**BOT_CASE["intake"], "confirmed": ["amount", "datetime", "bank"]}}
    status, res = call(base, "POST", path, half)
    assert status == 422 and "Confirm 6 answers" in res["errors"]["intake"]


def test_intake_proof_needs_the_bot_record(base):
    body = {k: v for k, v in ALL_CONFIRMED.items() if k != "intake"}
    status, res = call(base, "POST", "/api/drafts", body)
    assert status == 422 and "proof" in res["errors"]  # can't claim "answered by talking" with nothing proposed


@pytest.mark.parametrize("skip", ["start", "about", "details", "ack", "reviewed"])
def test_bot_case_cannot_skip_a_step(base, skip):
    body = {**ALL_CONFIRMED, skip: {} if skip != "ack" else ""}
    status, res = call(base, "POST", "/api/case", body)
    assert status == 422 and res["errors"], res


def test_bot_case_saved_once_every_answer_is_confirmed(base):
    status, res = call(base, "POST", "/api/drafts", ALL_CONFIRMED)
    assert status == 200 and res["passed"], res
    assert "Paid by UPI app" in res["ncrp_fields"]["Description"]
    status, view = call(base, "POST", "/api/case", ALL_CONFIRMED)
    assert status == 200 and view["summary"]["Amount"] == "₹25,000"
    call(base, "DELETE", f"/api/case/{view['case_id']}")
