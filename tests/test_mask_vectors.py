"""Python mask() against the shared test cases; tests/e2e/mask_e2e.js runs the same file through the browser's mask()
(web/app.js), so the two stay in step (issue #24)."""
import json
from pathlib import Path

import pytest

from agents.shared import demo

CASES = json.loads((Path(__file__).parent / "mask_vectors.json").read_text(encoding="utf-8"))["cases"]


@pytest.mark.parametrize("case", CASES, ids=[c["text"][:40] or "empty" for c in CASES])
def test_python_mask_matches_the_shared_cases(case):
    assert demo.mask(case["text"], keep=tuple(case["keep"]), account=case["account"]) == case["want"]


def test_the_shared_cases_cover_both_directions():
    masked = [c for c in CASES if "XXXX" in c["want"] and "XXXX" not in c["text"]]
    kept = [c for c in CASES if c["want"] == c["text"] and any(ch.isdigit() for ch in c["text"])]
    assert len(masked) >= 10 and len(kept) >= 10
    assert any(c["account"] for c in masked) and any(c["keep"] for c in kept)


def test_the_browser_has_the_same_helper():
    js = (Path(__file__).parents[1] / "web" / "app.js").read_text(encoding="utf-8")
    assert "function mask(text, keep = [], account = false)" in js and "mask_vectors.json" in js
