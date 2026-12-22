"""Score the real-voice test: which details came out right from what the speech service wrote down (issue #90).

    python3 scripts/voice_eval.py --cards               print the sentences to read aloud
    python3 scripts/voice_eval.py --label "after #76"   score voice-recordings/heard.csv and add the result
    python3 scripts/voice_eval.py --sarvam --label ...  first have Sarvam write down the recordings (needs SARVAM_API_KEY; costs credit)

heard.csv has one row per recording: id,speaker,device,place,engine,heard. See docs/testing/real-voice-test.md.
Recordings and heard.csv stay out of git; only the totals go to docs/testing/real-voice-results.md.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from agents.intake import intake  # noqa: E402

SET = ROOT / "scenarios" / "speech" / "read_aloud.json"
FOLDER = ROOT / "voice-recordings"
RESULTS = ROOT / "docs" / "testing" / "real-voice-results.md"
NOW = datetime(2027, 1, 6, 10, 30)  # the day the sentences are written around
COLUMNS = ["id", "speaker", "device", "place", "engine", "heard"]
TYPES = {".webm": "audio/webm", ".ogg": "audio/ogg", ".m4a": "audio/mp4", ".mp4": "audio/mp4", ".wav": "audio/wav"}


def sentences() -> dict[str, dict]:
    return {s["id"]: s for s in json.loads(SET.read_text(encoding="utf-8"))["sentences"]}


def read(sentence: dict, heard: str) -> dict[str, bool]:
    """{detail: right?} for one recording, read exactly as the app reads an answer to that question."""
    lang = "hi" if sentence["lang"] == "hi" else "en"
    r = intake.turn([{"role": "agent", "slot": sentence["question"], "text": ""}, {"role": "user", "text": heard}], lang, NOW)
    return {k: r["fields"].get(k, {}).get("value") == v for k, v in sentence["expected"].items()}


def score(rows: list[dict]) -> dict[tuple[str, str], list[int]]:
    """{(group, value): [right, total]} over all details, and split by detail, language, device, place and engine."""
    known, out = sentences(), defaultdict(lambda: [0, 0])
    for row in rows:
        s = known.get((row.get("id") or "").strip())
        if not s:
            raise SystemExit(f"Unknown sentence id: {row.get('id')!r}")
        for detail, right in read(s, row.get("heard") or "").items():
            for group in [("All", "all details"), ("Detail", detail), ("Language", s["lang"])] + \
                    [(k.capitalize(), (row.get(k) or "not noted").strip()) for k in ("device", "place", "engine")]:
                out[group][0] += right
                out[group][1] += 1
    return dict(out)


def report(rows: list[dict], label: str) -> str:
    people = len({(r.get("speaker") or "").strip() for r in rows})
    lines = [f"## {label} · {date.today():%d %b %Y}", "", f"{len(rows)} recordings by {people} people.", "", "| Group | | Right | Share |", "|---|---|---|---|"]
    lines += [f"| {g} | {v} | {a} of {n} | {100 * a / n:.0f}% |" for (g, v), (a, n) in sorted(score(rows).items(), key=lambda x: (x[0][0] != "All", x[0]))]
    return "\n".join(lines) + "\n"


def write_down() -> list[dict]:
    """Recordings named <id>_<speaker>_<device>_<place>.<webm|ogg|m4a|wav>, written down by Sarvam."""
    from agents.voice import sarvam
    if not sarvam.enabled():
        raise SystemExit("SARVAM_API_KEY is not set in .env.")
    rows, known = [], sentences()
    for f in sorted(FOLDER.iterdir()):
        parts = f.stem.split("_")
        if f.suffix.lower() not in TYPES or parts[0] not in known:
            continue
        parts += ["not noted"] * (4 - len(parts))
        heard = sarvam.hear(f.read_bytes(), TYPES[f.suffix.lower()], "hi" if known[parts[0]]["lang"] != "en" else "en")
        rows.append(dict(zip(COLUMNS, [*parts[:4], "Sarvam", heard])))
    return rows


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--cards", action="store_true")
    a.add_argument("--sarvam", action="store_true")
    a.add_argument("--label", default="Run")
    args = a.parse_args()
    if args.cards:
        for s in sentences().values():
            print(f"{s['id']}  [{s['lang']}, {s['question']}]  {s['read_aloud']}")
        return
    csv_file = FOLDER / "heard.csv"
    if args.sarvam:
        rows = write_down()
    elif csv_file.exists():
        with csv_file.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
    else:
        raise SystemExit(f"No {csv_file.relative_to(ROOT)} yet. See docs/testing/real-voice-test.md.")
    if not rows:
        raise SystemExit("No recordings to score.")
    text = report(rows, args.label)
    old = RESULTS.read_text(encoding="utf-8") if RESULTS.exists() else "# Real-voice test: results\n\nMade by `scripts/voice_eval.py`, one table per run. Measured on real recordings, not targets.\n"
    RESULTS.write_text(old.rstrip() + "\n\n" + text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
