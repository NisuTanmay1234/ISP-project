"""Extractor accuracy (plan #10, issue #12): each field vs scenarios/*/expected.json.

Claude's replies are saved in tests/recordings/extractor/<case>__<sms|screenshot>.json and
replayed on later runs, so the test is fast and free. A missing recording is made with a real
call only when ANTHROPIC_API_KEY is set; otherwise that case is skipped. Delete a recording
to force a fresh call after changing prompts/extractor.md.

Run with `pytest tests/test_extractor_accuracy.py -s` to see the table (it is printed anyway).
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

import pytest

from agents import demo, extractor, llm, voice
from agents.models import ExtractedRecord

ROOT = Path(__file__).resolve().parent.parent
RECORDINGS = Path(__file__).resolve().parent / "recordings" / "extractor"
FIELDS = extractor.FIELDS
EVIDENCE = {"sms": "sms.txt", "screenshot": "screenshot.png"}


def scenario_dirs() -> list[Path]:
    return sorted(p.parent for p in (ROOT / "scenarios").glob("*/expected.json"))


# ---------- scoring ----------

def _norm(field: str, value) -> Optional[str]:
    if value is None or value == "":
        return None
    v = str(value).strip()
    if field == "utr":
        return re.sub(r"\D", "", v)
    if field == "amount_inr":
        try:
            return str(int(round(float(re.sub(r"[₹,\s]|Rs\.?|INR", "", v, flags=re.I)))))
        except ValueError:
            return v
    if field == "txn_datetime":
        for fmt in ("%Y-%m-%dT%H:%M", "%d-%m-%Y %H:%M", "%d-%m-%y %H:%M"):
            try:
                return datetime.strptime(v, fmt).strftime("%Y-%m-%dT%H:%M")
            except ValueError:
                pass
        return v
    return v.lower()


def score(expected: dict, rec: ExtractedRecord) -> dict[str, bool]:
    """True per field when the Extractor's value matches expected.json (both empty also counts)."""
    return {f: _norm(f, expected.get(f)) == _norm(f, getattr(rec, f).value if getattr(rec, f) else None)
            for f in FIELDS}


def table(rows: dict[str, dict[str, bool]]) -> str:
    lines = [f"{'scenario':<34}" + "".join(f"{f:>14}" for f in FIELDS) + f"{'all':>8}"]
    for name, s in rows.items():
        lines.append(f"{name:<34}" + "".join(f"{'ok' if s[f] else 'WRONG':>14}" for f in FIELDS)
                     + f"{sum(s.values()) / len(FIELDS):>8.0%}")
    if rows:
        per_field = {f: sum(s[f] for s in rows.values()) / len(rows) for f in FIELDS}
        overall = sum(sum(s.values()) for s in rows.values()) / (len(rows) * len(FIELDS))
        lines.append(f"{'per-field accuracy':<34}" + "".join(f"{per_field[f]:>14.0%}" for f in FIELDS)
                     + f"{overall:>8.0%}")
    return "\n".join(lines)


def test_score_compares_normalised_values():
    exp = {"utr": "633820147751", "amount_inr": 45000, "txn_datetime": "2027-01-05T11:05",
           "bank": "HDFC Bank", "payee_handle": None}
    rec = demo.read_sms("Dear Customer, INR 45,000.00 debited from a/c **7730 on 05-01-27 at 11:05. "
                        "UPI:633820147751 -HDFC Bank")
    s = score(exp, rec)
    assert s == {"utr": True, "amount_inr": True, "txn_datetime": True, "bank": True, "payee_handle": True}
    rec.amount_inr.value = "4500"
    assert score(exp, rec)["amount_inr"] is False
    assert "per-field accuracy" in table({"x": s})


# ---------- replay ----------

def replaying_llm(path: Path):
    """Replay saved replies in order; record new ones with a real call only if a key is set."""
    saved = json.loads(path.read_text(encoding="utf-8"))["replies"] if path.exists() else None
    if saved is None:
        voice.load_dotenv()
        if not os.environ.get("ANTHROPIC_API_KEY"):
            pytest.skip(f"No recording at {path.relative_to(ROOT)} and no ANTHROPIC_API_KEY to make one.")
    new: list[str] = []

    def complete(system, messages):
        if saved is not None:
            if not saved:
                pytest.fail(f"{path.name} has fewer replies than the Extractor asked for; delete it to re-record.")
            return saved.pop(0)
        reply = llm.complete(system, messages)
        new.append(reply)
        return reply

    def save():
        if saved is None and new:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"model": llm.model(), "replies": new}, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")

    return complete, save


def run_case(case: Path, kind: str) -> ExtractedRecord:
    evidence = case / EVIDENCE[kind]
    if not evidence.exists():
        pytest.skip(f"{case.name} has no {EVIDENCE[kind]}")
    complete, save = replaying_llm(RECORDINGS / f"{case.name}__{kind}.json")
    if kind == "sms":
        rec = extractor.extract(sms=evidence.read_text(encoding="utf-8"), llm_fn=complete)
    else:
        rec = extractor.extract(image=evidence.read_bytes(), media_type="image/png", llm_fn=complete)
    save()
    return rec


RESULTS: dict[str, dict[str, bool]] = {}
CASES = scenario_dirs()


@pytest.mark.skipif(not CASES, reason="No scenarios/*/expected.json yet (scenarios come from issues #9 and #10).")
@pytest.mark.parametrize("kind", list(EVIDENCE))
@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_extractor_field_accuracy(case: Path, kind: str):
    expected = json.loads((case / "expected.json").read_text(encoding="utf-8"))
    rec = run_case(case, kind)
    RESULTS[f"{case.name} ({kind})"] = score(expected, rec)
    assert set(rec.missing_fields) == {f for f in FIELDS if getattr(rec, f) is None}


def test_print_accuracy_table(capsys):
    """Runs last in this file: prints per-scenario and per-field accuracy for everything above."""
    if not RESULTS:
        pytest.skip("No scenario was scored (no scenarios, or no recordings and no key).")
    with capsys.disabled():
        print("\n\nExtractor accuracy vs expected.json\n" + table(RESULTS) + "\n")
