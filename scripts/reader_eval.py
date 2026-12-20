"""Score the SMS reader field by field on a test set.

    python3 scripts/reader_eval.py scenarios/sms/heldout.json   (held-out: never used for tuning)
    python3 scripts/reader_eval.py scenarios/sms/dev.json       (development set used to improve the reader)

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


if __name__ == "__main__":
    r = score(sys.argv[1])
    print(f"{r['right']}/{r['total']} fields right ({100 * r['right'] / r['total']:.0f}%) on {r['cases']} messages")
    print("by field:", ", ".join(f"{k} {v}/{r['cases']}" for k, v in r["by_field"].items()))
    if "-v" in sys.argv:
        print("\n".join(r["misses"]))
