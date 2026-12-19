"""The Hindi dictionary: built file up to date, patterns valid, safety words kept."""
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "i18n"))
import hi_source  # noqa: E402

KEEP = ["1930", "OTP", "PIN", "UTR", "UPI", "NCRP", "cybercrime.gov.in", "cms.rbi.org.in", "₹", "112"]


def test_built_file_matches_source():
    text = (ROOT / "web" / "i18n-hi.js").read_text(encoding="utf-8")
    data = json.loads(text.split("window.GHA_HI = ", 1)[1].rstrip().rstrip(";"))
    assert data["exact"] == hi_source.EXACT, "run: python3 scripts/i18n/build.py"
    assert data["patterns"] == hi_source.PATTERNS, "run: python3 scripts/i18n/build.py"


def test_every_line_is_hindi_and_keeps_key_words():
    for en, hi in hi_source.EXACT.items():
        if en == "Show in English":
            continue
        assert re.search(r"[\u0900-\u097F]", hi), en
        for word in KEEP:
            if word in en:
                assert word in hi, f"{word!r} lost in: {en}"


def test_patterns_compile_and_keep_numbers():
    for rx, hi in hi_source.PATTERNS:
        groups = re.compile(rx).groups
        used = {int(n) for n in re.findall(r"\$(\d)|\{(\d)", hi) for n in n if n}
        assert used <= set(range(1, groups + 1)), rx


def test_no_promise_of_recovery_in_hindi():
    for hi in hi_source.EXACT.values():
        assert "ज़रूर वापस" not in hi and "गारंटी" not in hi


def test_site_file_matches_source():
    import site_hi_source
    text = (ROOT / "site" / "js" / "i18n-hi.js").read_text(encoding="utf-8")
    data = json.loads(text.split("window.GHA_HI = ", 1)[1].rstrip().rstrip(";"))
    assert data["exact"] == site_hi_source.EXACT and data["patterns"] == site_hi_source.PATTERNS, \
        "run: python3 scripts/i18n/build.py"
    for en, hi in site_hi_source.EXACT.items():
        assert re.search(r"[\u0900-\u097F]", hi), en
        for word in KEEP:
            if word in en:
                assert word in hi, f"{word!r} lost in: {en}"
