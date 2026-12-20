"""Reader accuracy on three synthetic SMS sets (see scenarios/sms/*.json and scripts/reader_eval.py).

dev.json      used to improve the reader: must stay at 100%
heldout.json  same bank styles, never used for tuning
unseen.json   styles in neither set, run once without tuning: the honest number on the booth site
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import reader_eval  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent / "scenarios" / "sms"


def test_dev_set_stays_perfect():
    r = reader_eval.score(str(ROOT / "dev.json"))
    assert r["right"] == r["total"], r["misses"]


def test_heldout_set():
    r = reader_eval.score(str(ROOT / "heldout.json"))
    assert r["right"] / r["total"] >= 0.95, r["misses"]


def test_unseen_styles_never_guess_wrong():
    """Misses on unfamiliar styles must be blanks (the person types them), never wrong values."""
    import json
    cases = json.loads((ROOT / "unseen.json").read_text(encoding="utf-8"))["cases"]
    for c in cases:
        got = reader_eval.extracted(c["sms"])
        for f, want in c["expected"].items():
            if got[f] is not None and reader_eval.norm(got[f]) != reader_eval.norm(want):
                raise AssertionError(f"{c['id']} {f}: wrong value {got[f]!r} (expected {want!r})")


def test_balance_is_not_taken_as_the_amount():
    from agents.shared import demo
    rec = demo.read_sms("Avl Bal Rs 9,999.00. Rs 250.00 debited from A/c XX1 on 05-01-27 10:00 UPI Ref 712345678901 -SBI")
    assert rec.amount_inr.value == "250"


def test_destination_bank_is_not_the_persons_bank():
    from agents.shared import demo
    rec = demo.read_sms("Rs 500 debited from A/c XX1 on 05-01-27 to Airtel Payments Bank wallet. UPI Ref 712345678901. -Bank of India")
    assert rec.bank.value == "Bank of India"
