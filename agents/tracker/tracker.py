"""Case Tracker: deadlines, acknowledgement checks and case files. Plain code, no AI for dates.

"today" is always passed in, so tests and the demo give the same dates.
"""

from __future__ import annotations

import json
import re
import secrets
from datetime import date, datetime, timedelta
from pathlib import Path

from agents.shared.models import CaseFile

ROOT = Path(__file__).resolve().parents[2]
RULEBOOK = ROOT / "rules" / "rulebook.json"
CASES_DIR = ROOT / "cases"
REGIME_SWITCH = date(2027, 1, 1)


def load_rules() -> dict[str, dict]:
    data = json.loads(RULEBOOK.read_text(encoding="utf-8"))
    return {r["id"]: r for r in data["rules"]}


def regime_for(txn_date: date) -> str:
    return "from_2027" if txn_date >= REGIME_SWITCH else "pre_2027"


def add_working_days(start: date, days: int) -> date:
    """Mon–Fri only. Bank holidays are not counted (known gap, see rulebook)."""
    d = start
    added = 0
    while added < days:
        d += timedelta(days=1)
        if d.weekday() < 5:
            added += 1
    return d


def compute_deadlines(txn_date: date, bank_reported: date | None = None) -> dict[str, date]:
    """Deadlines from the rulebook, by the regime of the transaction date."""
    rules = load_rules()
    deadlines: dict[str, date] = {}
    if regime_for(txn_date) == "from_2027":
        r = rules["bank_report_from_2027"]["value"]
        deadlines["report_to_bank_and_ncrp"] = txn_date + timedelta(days=r["days"])
        if bank_reported:
            res = rules["bank_resolution_from_2027"]["value"]
            deadlines["bank_resolution"] = bank_reported + timedelta(days=res["days"])
    else:
        r = rules["bank_report_pre_2027"]["value"]
        deadlines["report_to_bank"] = add_working_days(txn_date, r["days"])
    return deadlines


def days_left(deadline: date, today: date) -> int:
    return (deadline - today).days


ACK_RE = re.compile(r"^[23]\d{13}$")


def check_ack_number(text: str) -> tuple[bool, str]:
    """14 digits; starts with 3 for a 1930 call, 2 for an NCRP complaint."""
    ack = re.sub(r"\s", "", text or "")
    if not ack.isdigit():
        return False, "The acknowledgement number has only digits."
    if len(ack) != 14:
        return False, f"It should be 14 digits; you typed {len(ack)}."
    if not ACK_RE.match(ack):
        return False, "It should start with 3 (1930 call) or 2 (NCRP complaint)."
    return True, "1930 call" if ack.startswith("3") else "NCRP complaint"


def restoration_note(amount_inr: int) -> str:
    """MHA SOP, 2 Jan 2026, Para 11 Process 1: below ₹50,000 no FIR; from ₹50,000 linked to an FIR."""
    limit = load_rules()["restoration_fir_threshold"]["value"]["no_fir_below_inr"]
    if amount_inr < limit:
        return f"Your loss is below ₹{limit:,}: the police can release money on hold to you without an FIR."
    return f"Your loss is ₹{limit:,} or more: getting money on hold back must be linked to an FIR."


def save_case(case: CaseFile) -> Path:
    CASES_DIR.mkdir(exist_ok=True)
    path = CASES_DIR / f"{case.case_id}.json"
    path.write_text(case.model_dump_json(indent=2), encoding="utf-8")
    return path


def load_case(case_id: str) -> CaseFile | None:
    path = CASES_DIR / f"{re.sub(r'[^A-Za-z0-9-]', '', case_id)}.json"
    if not path.exists():
        return None
    return CaseFile.model_validate_json(path.read_text(encoding="utf-8"))


def new_case_id(now: datetime) -> str:
    """Short, hard-to-guess ID the victim notes down. The random part keeps cases from the same day apart."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "GH-" + now.strftime("%m%d") + "-" + "".join(secrets.choice(alphabet) for _ in range(4))


def delete_case(case_id: str) -> bool:
    path = CASES_DIR / f"{re.sub(r'[^A-Za-z0-9-]', '', case_id)}.json"
    if path.exists():
        path.unlink()
        return True
    return False


def next_check(today: date) -> date:
    """When the app next asks the victim for news: two days on."""
    return today + timedelta(days=2)


def escalation_from(bank_reported: date, txn_date: date | None = None) -> date:
    """When the victim may go to the RBI Ombudsman if the bank hasn't replied: 30 days, or 45 calendar
    days for fraud complaints about payments from 1 Jan 2027 (RB-IOS 2026 FAQ Q17 with RBI/2026-27/167 76Q)."""
    rule = load_rules()["ombudsman_wait"]["value"]
    fraud_2027 = regime_for(txn_date or bank_reported) == "from_2027"
    return bank_reported + timedelta(days=rule["fraud_from_2027_days"] if fraud_2027 else rule["days"])


def tone_for(days: int) -> str:
    """Status colour: red = act now, yellow = coming up, green = on track."""
    if days <= 1:
        return "urgent"
    if days <= 7:
        return "check"
    return "done"
