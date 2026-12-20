"""Reader accuracy on three synthetic SMS sets (see scenarios/sms/*.json and scripts/reader_eval.py).

dev.json      used to improve the reader: must stay at 100%
heldout.json  same bank styles, never used for tuning
unseen.json   styles in neither set; its misses were used to improve the payee reader (issue #12)
fresh.json    styles written for #12 and never used for tuning: the honest number on the booth site
"""

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import reader_eval  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent / "scenarios" / "sms"


def test_dev_set_stays_perfect():
    r = reader_eval.score(str(ROOT / "dev.json"))
    assert r["right"] == r["total"], r["misses"]


def test_heldout_set():
    r = reader_eval.score(str(ROOT / "heldout.json"))
    assert r["right"] / r["total"] >= 0.95, r["misses"]


@pytest.mark.parametrize("name", ["unseen", "fresh"])
def test_unseen_styles_never_guess_wrong(name):
    """Misses on unfamiliar styles must be blanks (the person types them), never wrong values."""
    import json
    cases = json.loads((ROOT / f"{name}.json").read_text(encoding="utf-8"))["cases"]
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


def test_unseen_and_fresh_sets():
    """unseen.json was 43/50 (payee 4/10) before issue #12; fresh.json is the untuned number (40/50 before, 47/50)."""
    unseen = reader_eval.score(str(ROOT / "unseen.json"))
    assert unseen["right"] == unseen["total"], unseen["misses"]
    fresh = reader_eval.score(str(ROOT / "fresh.json"))
    assert fresh["right"] / fresh["total"] >= 0.9, fresh["misses"]


def test_payee_named_in_running_text():
    """Payee names after to / beneficiary / at and before 'को भेजे' (issue #12), but never a footer or an ATM."""
    from agents.shared import demo
    read = lambda s: (demo.read_sms(s).payee_handle.value if demo.read_sms(s).payee_handle else None)  # noqa: E731
    assert read("₹1,000 sent to Asha M via PhonePe from SBI on 6 Jan 2027. UTR: 712345678901") == "Asha M"
    assert read("Rs 500 debited at ATM on 05-01-27 from SBI A/c XX1") is None
    assert read("A/c XX5530 debited INR 600.00 thru UPI:700233445511. Fwd this SMS to 9264092640 to block UPI.-PNB") is None
    assert read("Rs.5,000.00 debited on Jan 04, 2027 to Airtel Payments Bank wallet 98XXXXXX21. -Bank of India") is None


def test_utr_is_never_cut_out_of_a_longer_reference():
    from agents.shared import demo
    assert demo.read_sms("Rs 15000 sent by NEFT from SBI on 07/01/2027. Ref No SBIN227007123456").utr is None


def test_eval_script_runs_without_arguments():
    script = Path(__file__).resolve().parent.parent / "scripts" / "reader_eval.py"
    r = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert all(f"{n}.json:" in r.stdout for n in ("dev", "heldout", "unseen", "fresh"))
    r = subprocess.run([sys.executable, str(script), "no-such-set.json"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 2 and "Usage:" in r.stderr and "Traceback" not in r.stderr
