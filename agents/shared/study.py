"""Booth usability test: how long real people take, with nothing personal kept.

Only numbers and a few fixed labels are accepted (no names, no case details, no free text).
Rows go to study/results.csv, which is git-ignored. scripts/study_report.py summarises them.
"""
from __future__ import annotations

import csv
import pathlib
import threading
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

ROOT = pathlib.Path(__file__).resolve().parents[2]
STUDY_DIR = ROOT / "study"
RESULTS = STUDY_DIR / "results.csv"
_LOCK = threading.Lock()

Secs = Optional[float]


class StudyRun(BaseModel):
    """One timed run. Times are seconds; None means the person never reached that point."""
    model_config = ConfigDict(extra="forbid")

    session: str = Field(pattern=r"^[a-f0-9]{8}$")
    lang: Literal["en", "hi"]
    device: Literal["phone", "computer"]
    proof_kind: Literal["sample", "manual", "none"]
    finished: bool
    ready_to_call_s: Secs = Field(default=None, ge=0, le=7200)
    total_s: float = Field(ge=0, le=7200)
    step_s: list[Secs] = Field(min_length=7, max_length=7)
    backs: int = Field(ge=0, le=500)
    help_opens: int = Field(ge=0, le=500)
    ease: Optional[int] = Field(default=None, ge=1, le=7)


COLUMNS = (["recorded_on", "session", "lang", "device", "proof_kind", "finished", "ready_to_call_s", "total_s"]
           + [f"step{i}_s" for i in range(1, 8)] + ["backs", "help_opens", "ease"])


def _fmt(x):
    return "" if x is None else (f"{x:.1f}" if isinstance(x, float) else x)


def record(run: StudyRun, today: Optional[datetime] = None, path: pathlib.Path = RESULTS) -> None:
    for s in run.step_s:
        if s is not None and not 0 <= s <= 7200:
            raise ValueError("step time out of range")
    row = [f"{(today or datetime.now()):%Y-%m-%d}", run.session, run.lang, run.device, run.proof_kind,
           "yes" if run.finished else "no", _fmt(run.ready_to_call_s), _fmt(run.total_s),
           *[_fmt(s) for s in run.step_s], run.backs, run.help_opens, _fmt(run.ease)]
    with _LOCK:
        path.parent.mkdir(exist_ok=True)
        new = not path.exists()
        with path.open("a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(COLUMNS)
            w.writerow(row)


def load(path: pathlib.Path = RESULTS) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))
