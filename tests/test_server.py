"""The local server's API: a case can only be saved when every step is complete."""

import json
import threading
import urllib.error
import urllib.request

import pytest

import server
from agents.tracker import tracker

CASE = {
    "start": {"called_1930": True, "details_confirmed": True},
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
    with urllib.request.urlopen(base + "/app/") as r:
        assert b"/app.js" in r.read()
    with urllib.request.urlopen(base + "/") as r:  # one website: the showcase, with the app inside
        assert b'id="app-frame"' in r.read()
    status, cfg = call(base, "GET", "/api/config")
    assert status == 200 and len([s for s in cfg["samples"] if not s["hard"]]) == 6


def test_voice_endpoints_without_key(base, monkeypatch):
    from agents.voice import voice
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
    from agents.voice import voice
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
    assert call(base, "GET", "/../server.py")[0] == 404
    with urllib.request.urlopen(base + "/app/../server.py") as r:  # never the file itself
        assert b"import" not in r.read()
    with urllib.request.urlopen(base + "/app.js") as r:
        assert r.status == 200


def test_read_flags_scam_signs_and_unsure_fields(base):
    _, res = call(base, "POST", "/api/read", {"kind": "sample", "sample_id": "Scam sign"})
    assert res["scam_signs"]
    _, res = call(base, "POST", "/api/read", {"kind": "sample", "sample_id": "Missing UTR"})
    assert res["fields"]["utr"]["status"] == "missing"


@pytest.mark.parametrize("skip", ["start", "about", "proof", "details", "reviewed"])
def test_case_cannot_skip_a_step(base, skip):
    body = {**CASE, skip: {}}
    status, res = call(base, "POST", "/api/case", body)
    assert status == 422, res
    assert res["errors"]


def test_case_without_a_1930_report_is_saved(base):
    status, view = call(base, "POST", "/api/case", {**CASE, "ack": ""})
    assert status == 200, view
    assert view["ack"] == "" and any(r["right"] == "Do it now" for r in view["deadlines"])
    assert "[add your acknowledgement number]" in view["letters"]["restoration"]["text"]
    assert call(base, "POST", "/api/case", {**CASE, "ack": "123"})[0] == 422  # a typed number must be real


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


def test_officer_notes_saved_masked_and_shown(base):
    """Call companion: what the officer said is saved with the case, long numbers masked, UTR and ack kept."""
    notes = "Bring a statement of account 123456789012 and call 9876543210. UTR 412809375521."
    status, view = call(base, "POST", "/api/case", {**CASE, "ack": "", "officer_notes": notes})
    assert status == 200, view
    assert view["officer_notes"] == "Bring a statement of account 123456789012 and call XXXX3210. UTR 412809375521."
    assert "9876543210" not in json.dumps(view)
    assert any("Noted what the officer told you to do" in h for h in view["history"])
    status, again = call(base, "GET", f"/api/case/{view['case_id']}")
    assert status == 200 and again["officer_notes"] == view["officer_notes"]
    saved = tracker.load_case(view["case_id"])
    assert saved.officer_notes == view["officer_notes"] and "9876543210" not in saved.model_dump_json()
    # reported later from the case page: the officer's advice from that call is added too
    status, upd = call(base, "POST", f"/api/case/{view['case_id']}/update",
                       {"outcome": "reported_official", "ack": "31201260012345", "officer_notes": "Visit cyber cell 98765432"})
    assert status == 200 and upd["ack"] == "31201260012345"
    assert upd["officer_notes"].endswith("\nVisit cyber cell XXXX5432")
    assert call(base, "POST", f"/api/case/{view['case_id']}/update",
                {"outcome": "reported_official", "ack": ""})[0] == 422


def test_officer_notes_are_optional_and_bounded(base):
    status, view = call(base, "POST", "/api/case", CASE)
    assert status == 200 and view["officer_notes"] == ""
    assert not any("officer" in h for h in view["history"])
    status, res = call(base, "POST", "/api/case", {**CASE, "officer_notes": "x" * 1001})
    assert status == 422 and "officer_notes" in res["errors"]


def test_drafts_pass_the_check_for_every_sample(base):
    for sample in ("UPI payment link", "Job scam", "Forced to pay", "Before 2027", "Hindi SMS", "Missing UTR"):
        _, read = call(base, "POST", "/api/read", {"kind": "sample", "sample_id": sample})
        f = read["fields"]
        details = {k: f[k]["value"] for k in ("amount", "datetime", "bank", "utr", "payee")}
        details["utr_missing"] = not details["utr"]
        status, res = call(base, "POST", "/api/drafts", {**CASE, "details": {**details, "unresolved": []}})
        assert status == 200, (sample, res)
        assert res["passed"], (sample, res["problems"])


def test_screenshot_text_is_read_and_every_field_needs_checking(base):
    ocr = "₹2 5,000\nPaid to\nRefund Help Desk\nrefund.help@ybl\nCompleted\n5Jan 2027, 2:05 pm\nUPI transaction ID\n412809375521\nm: Sunita S (State Bank of India) ****12"
    status, res = call(base, "POST", "/api/read", {"kind": "image", "has_image": True, "text": ocr})
    assert status == 200 and res["readable"]
    f = res["fields"]
    assert (f["amount"]["value"], f["datetime"]["value"], f["bank"]["value"], f["utr"]["value"], f["payee"]["value"]) == \
        ("25000", "2027-01-05T14:05", "State Bank of India", "412809375521", "refund.help@ybl")
    assert all(v["status"] in ("check", "missing") for v in f.values())  # never "clear" from a screenshot
    status, res = call(base, "POST", "/api/read", {"kind": "image", "has_image": True, "text": ""})
    assert status == 200 and not res["readable"] and all(v["status"] == "missing" for v in res["fields"].values())
