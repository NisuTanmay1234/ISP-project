"""The results report (issue #26) measures from the code, never from typed-in numbers."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import results_report  # noqa: E402


def test_scenario_sms_are_scored_against_expected_json():
    r = results_report.scenario_accuracy()
    assert r["total"] == 5 * r["cases"] >= 55 and r["right"] == r["total"], r["misses"]


def test_speech_transcripts_are_scored_through_the_step1_conversation():
    data = json.loads(results_report.SPEECH.read_text(encoding="utf-8"))
    r = results_report.speech_understanding()
    assert r["amount"]["total"] == len(data["amount"]) and r["utr"]["total"] == len(data["utr"])
    assert r["utr"]["right"] == r["utr"]["total"], r["utr"]["misses"]
    assert r["amount"]["right"] + len(r["amount"]["misses"]) == r["amount"]["total"]


def test_pytest_counts_are_parsed():
    r = results_report.pytest_counts(["tests/test_models.py"])
    assert r["passed"] > 0 and r["failed"] == 0 and "passed" in r["line"]
