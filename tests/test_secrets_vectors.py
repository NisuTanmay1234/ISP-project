"""Python redact()/scrub() against the shared test cases; tests/e2e/mask_e2e.js runs the same file through the
browser's hideSecrets()/scrub() (web/app.js), so an OTP typed into the story box is hidden the same way on both
sides (issues #23, #24)."""
import json
from pathlib import Path

import pytest

from agents.intake import intake

CASES = json.loads((Path(__file__).parent / "secrets_vectors.json").read_text(encoding="utf-8"))["cases"]


@pytest.mark.parametrize("case", CASES, ids=[c["text"][:40] or "empty" for c in CASES])
def test_python_redact_matches_the_shared_cases(case):
    assert intake.redact(case["text"])[0] == case["want"]
    assert intake.scrub(case["text"])[0] == case["scrubbed"]


def test_the_shared_cases_cover_both_directions():
    hidden = [c for c in CASES if "••••" in c["want"]]
    kept = [c for c in CASES if c["want"] == c["text"] and any(ch.isdigit() for ch in c["text"])]
    assert len(hidden) >= 10 and len(kept) >= 4
    # amounts, a UTR, a year and an acknowledgement number stay whole next to a hidden OTP
    assert any("45000 rupees" in c["want"] and "633820147751" in c["want"] for c in CASES)
    assert any("Jan 2027" in c["want"] and "••••" in c["want"] for c in CASES)
    assert any("31234567890123" in c["want"] and "••••" in c["want"] for c in CASES)
    assert any("XXXX" in c["scrubbed"] for c in CASES)


def test_the_browser_has_the_same_helper():
    js = (Path(__file__).parents[1] / "web" / "app.js").read_text(encoding="utf-8")
    assert "function hideSecrets(text)" in js and "secrets_vectors.json" in js
    assert "const scrub = (text) => mask(hideSecrets(text));" in js
    # the story is hidden wherever it is stored or shown, and the summary download uses it too
    assert '"WHAT HAPPENED", ...scrub(S.about.story).split(' in js
    assert 'a.story = scrub(v("story"))' in js
    # the SMS box keeps the raw text only in memory, for the reader
    assert "RAW_SMS.raw" in js and "text: shown" in js
