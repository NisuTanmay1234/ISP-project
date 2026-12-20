"""Scenario generator (plan #7, issue #9): files appear, SMS carries the facts, output is deterministic."""

import json
import shutil

import pytest

from agents.drafting.prechecks import fmt_inr

Image = pytest.importorskip("PIL.Image", reason="Pillow is only needed for the scenario generator")
from scenarios import generate  # noqa: E402

EXAMPLE = generate.HERE / "01_sunita_fake_kyc"


@pytest.fixture
def tmp_root(tmp_path):
    root = tmp_path / "scenarios"
    (root / EXAMPLE.name).mkdir(parents=True)
    shutil.copy(EXAMPLE / "expected.json", root / EXAMPLE.name / "expected.json")
    return root


def test_generator_writes_screenshot_and_sms(tmp_root, tmp_path):
    out = tmp_path / "out"
    written = generate.generate_all(tmp_root, out)
    case_out = out / EXAMPLE.name
    assert sorted(p.name for p in written) == ["screenshot.png", "sms.txt"]
    exp = json.loads((tmp_root / EXAMPLE.name / "expected.json").read_text(encoding="utf-8"))
    sms = (case_out / "sms.txt").read_text(encoding="utf-8")
    assert fmt_inr(exp["amount_inr"]) in sms and exp["utr"] in sms and exp["payee_handle"] in sms
    with Image.open(case_out / "screenshot.png") as img:
        assert img.format == "PNG" and img.size == (generate.W, generate.H)


def test_generator_is_deterministic(tmp_root, tmp_path):
    generate.generate_all(tmp_root, tmp_path / "a")
    generate.generate_all(tmp_root, tmp_path / "b")
    for name in ("screenshot.png", "sms.txt"):
        assert (tmp_path / "a" / EXAMPLE.name / name).read_bytes() == \
               (tmp_path / "b" / EXAMPLE.name / name).read_bytes()


def test_committed_files_match_the_generator(tmp_path):
    generate.generate_case(EXAMPLE, tmp_path)
    assert (tmp_path / "sms.txt").read_text(encoding="utf-8") == (EXAMPLE / "sms.txt").read_text(encoding="utf-8")
    assert (EXAMPLE / "screenshot.png").exists()


def base(**over):
    d = {"case_id": "x", "utr": "123456789012", "amount_inr": 500, "txn_datetime": "2026-12-20T10:00",
         "bank": "State Bank of India", "payee_handle": "a@pq", "scam_type": "Other", "coerced": False,
         "language": "en"}
    d.update(over)
    return d


def test_flag_variants_draw():
    hard = generate.validate_expected(base(
        utr=None, flags=["missing_utr", "blurry", "cropped", "two_transfers"],
        extra_transfers=[{"utr": "210987654321", "amount_inr": 700, "txn_datetime": "2026-12-20T10:05",
                          "payee_handle": "b@pq"}]))
    img = generate.screenshot(hard)
    assert img.size == (generate.W, int(generate.H * 0.62) - 120)
    sms = generate.sms_text(hard)
    assert sms.count("-SBI") == 2 and "210987654321" in sms and "Ref" in sms.split("\n\n")[1]
    assert "Ref" not in sms.split("\n\n")[0]


def test_hindi_sms():
    sms = generate.sms_text(generate.validate_expected(base(language="hi", amount_inr=45000)))
    assert "₹45,000" in sms and "डेबिट" in sms and "UPI Ref 123456789012" in sms


@pytest.mark.parametrize("over, message", [
    ({"utr": "123"}, "12 digits"),
    ({"utr": None}, "missing_utr"),
    ({"flags": ["shiny"]}, "unknown flags"),
    ({"amount_inr": "45000"}, "whole number"),
    ({"txn_datetime": "5 Jan"}, "txn_datetime"),
    ({"language": "fr"}, "language"),
    ({"flags": ["two_transfers"]}, "extra_transfers"),
])
def test_bad_expected_is_rejected(over, message):
    with pytest.raises(ValueError, match=message):
        generate.validate_expected(base(**over))


def test_to_record_matches_models():
    rec = generate.to_record(generate.validate_expected(base(utr=None, flags=["missing_utr"])))
    assert rec.amount_inr.value == "500" and rec.utr is None and rec.missing_fields == ["utr"]
