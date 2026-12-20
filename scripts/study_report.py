"""Summarise the booth timed test (study/results.csv) into docs/testing/usability-results.md.
    python3 scripts/study_report.py
"""
from __future__ import annotations

import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from agents.shared import study  # noqa: E402

TARGET_S = 180  # DESIGN.md: "ready to call 1930" in under 3 minutes
STEPS = ["Call 1930", "What happened", "Add proof", "Check details", "Call script", "Documents", "Your case"]


def mmss(x: float | None) -> str:
    if x is None:
        return "–"
    x = round(x)
    return f"{x // 60}:{x % 60:02d}"


def spread(xs: list[float]) -> str:
    if not xs:
        return "–"
    return f"{mmss(statistics.median(xs))} (range {mmss(min(xs))}–{mmss(max(xs))})"


def num(r: dict, k: str) -> float | None:
    return float(r[k]) if r.get(k) not in (None, "") else None


def summarise(rows: list[dict]) -> str:
    # one row per session: a finished run replaces an earlier "left the page" row
    by = {}
    for r in rows:
        if r["session"] not in by or r["finished"] == "yes":
            by[r["session"]] = r
    runs = list(by.values())
    done = [r for r in runs if r["finished"] == "yes"]
    ready = [num(r, "ready_to_call_s") for r in runs if num(r, "ready_to_call_s") is not None]
    total = [num(r, "total_s") for r in done]
    ease = [int(r["ease"]) for r in done if r.get("ease")]
    out = ["# Booth timed test: results", "",
           "Made by `scripts/study_report.py` from `study/results.csv`. Real people, made-up cases; "
           "only times, Back/Help taps and an ease score (1–7) were recorded.", ""]
    if not runs:
        return "\n".join(out + ["**No runs yet.** Run the test at the booth (see docs/testing/usability-test.md), "
                                "then run this script again.", ""])
    under = sum(1 for x in ready if x <= TARGET_S)
    out += [f"- People who started: **{len(runs)}**; finished all seven steps: **{len(done)}**",
            f"- Ready to call 1930 (start → call script): **{spread(ready)}** · "
            f"{under} of {len(ready)} under 3 minutes (target in DESIGN.md)",
            f"- Whole journey (start → case saved): **{spread(total)}**",
            f"- Ease, 1 = very hard, 7 = very easy: **{statistics.median(ease):g}** median from {len(ease)} answers"
            if ease else "- Ease: no answers yet",
            f"- In Hindi: {sum(1 for r in runs if r['lang'] == 'hi')} · on a phone: {sum(1 for r in runs if r['device'] == 'phone')}",
            "", "| Step | Median time | Range | People |", "|---|---|---|---|"]
    for i, name in enumerate(STEPS[:6], start=1):
        xs = [num(r, f"step{i}_s") for r in runs if num(r, f"step{i}_s") is not None]
        if xs:
            out.append(f"| {i} · {name} | {mmss(statistics.median(xs))} | {mmss(min(xs))}–{mmss(max(xs))} | {len(xs)} |")
        else:
            out.append(f"| {i} · {name} | – | – | 0 |")
    backs = [int(r["backs"]) for r in runs]
    helps = [int(r["help_opens"]) for r in runs]
    out += ["", f"Back taps per person: median {statistics.median(backs):g}. Help opened by {sum(1 for h in helps if h)} of {len(runs)}.",
            "", "Small numbers: treat these as a first look, not a measurement of all victims. "
                "Booth visitors are not in a real scam's panic, so real times are likely longer.", ""]
    return "\n".join(out)


def main() -> None:
    text = summarise(study.load())
    (ROOT / "docs" / "testing" / "usability-results.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
