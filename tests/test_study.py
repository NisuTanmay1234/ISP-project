"""The booth timed test keeps only numbers and fixed labels."""
import pytest
from pydantic import ValidationError

from agents.shared import study
from scripts import study_report

GOOD = {"session": "a1b2c3d4", "lang": "hi", "device": "phone", "proof_kind": "sample", "finished": True,
        "ready_to_call_s": 95.2, "total_s": 300.0, "step_s": [20.0, 30.0, 25.0, 20.0, 40.0, 60.0, None],
        "backs": 1, "help_opens": 0, "ease": 6}


def test_record_and_report(tmp_path):
    path = tmp_path / "results.csv"
    study.record(study.StudyRun.model_validate(GOOD), path=path)
    study.record(study.StudyRun.model_validate({**GOOD, "session": "ffffffff", "finished": False, "ready_to_call_s": None,
                                                "step_s": [10.0, None, None, None, None, None, None], "ease": None}), path=path)
    rows = study.load(path)
    assert len(rows) == 2 and rows[0]["lang"] == "hi" and rows[0]["ready_to_call_s"] == "95.2"
    text = study_report.summarise(rows)
    assert "People who started: **2**" in text and "finished all seven steps: **1**" in text
    assert "1 of 1 under 3 minutes" in text


@pytest.mark.parametrize("bad", [
    {"name": "Ravi"},                      # no extra fields (personal data) accepted
    {"session": "Ravi Kumar"},
    {"lang": "fr"},
    {"total_s": -1},
    {"ease": 9},
    {"step_s": [1.0]},
])
def test_rejects_anything_else(bad):
    with pytest.raises(ValidationError):
        study.StudyRun.model_validate({**GOOD, **bad})


def test_empty_report():
    assert "No runs yet" in study_report.summarise([])
