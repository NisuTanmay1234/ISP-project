"""Score the SMS reader field by field on a test set.

    python3 scripts/reader_eval.py                              (every set below, one line each)
    python3 scripts/reader_eval.py scenarios/sms/dev.json       (development set used to improve the reader)
    python3 scripts/reader_eval.py scenarios/sms/heldout.json   (held-out: same bank styles, never used for tuning)
    python3 scripts/reader_eval.py scenarios/sms/unseen.json    (unseen styles; its misses were used for issue #12)
    python3 scripts/reader_eval.py scenarios/sms/fresh.json     (fresh styles written for #12, never used for tuning)
    add -v to list every miss

A field counts as right only if it matches exactly after light normalising (case and spaces).
The date-and-time field is right when the date matches and the time matches, or both have no time.
A payee the SMS doesn't name (expected null) is right when the reader leaves it empty.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agents.shared import demo  # noqa: E402

FIELDS = ("amount", "datetime", "bank", "utr", "payee")


def _iso(value: str | None) -> str | None:
    """Reader output → ISO 'YYYY-MM-DD' or 'YYYY-MM-DDTHH:MM'."""
    if not value:
        return None
    if re.match(r"^\d{4}-\d{2}-\d{2}", value):
        return value[:16]
    dt = demo.parse_sms_datetime(value)
    return dt.strftime("%Y-%m-%dT%H:%M") if dt else None


def extracted(sms: str) -> dict:
    rec = demo.read_sms(sms)
    get = lambda f: getattr(rec, f).value if getattr(rec, f) else None  # noqa: E731
    return {"amount": get("amount_inr"), "datetime": _iso(get("txn_datetime")), "bank": get("bank"),
            "utr": get("utr"), "payee": get("payee_handle")}


def norm(v):
    return re.sub(r"\s+", " ", str(v)).strip().lower() if v else None


def score(path: str) -> dict:
    cases = json.loads(Path(path).read_text(encoding="utf-8"))["cases"]
    right = {f: 0 for f in FIELDS}
    misses = []
    for c in cases:
        got = extracted(c["sms"])
        for f in FIELDS:
            want, have = c["expected"][f], got[f]
            ok = norm(want) == norm(have)
            if ok:
                right[f] += 1
            else:
                misses.append(f"{c['id']} {f}: expected {want!r}, got {have!r}")
    total = len(cases) * len(FIELDS)
    return {"cases": len(cases), "right": sum(right.values()), "total": total, "by_field": right, "misses": misses}


SETS = [ROOT / "scenarios" / "sms" / f"{name}.json" for name in ("dev", "heldout", "unseen", "fresh")]


def main(argv: list[str]) -> int:
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    paths = [a for a in argv if not a.startswith("-")] or [str(p) for p in SETS if p.exists()]
    for path in paths:
        if not Path(path).is_file():
            print(f"No test set at {path}.\nUsage: python3 scripts/reader_eval.py [SET.json ...] [-v]", file=sys.stderr)
            return 2
    for path in paths:
        r = score(path)
        if len(paths) > 1:
            print(f"{Path(path).name}:")
        print(f"{r['right']}/{r['total']} fields right ({100 * r['right'] / r['total']:.0f}%) on {r['cases']} messages")
        print("by field:", ", ".join(f"{k} {v}/{r['cases']}" for k, v in r["by_field"].items()))
        if "-v" in argv and r["misses"]:
            print("\n".join(r["misses"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
