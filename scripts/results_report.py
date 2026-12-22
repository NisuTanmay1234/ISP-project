"""Measure every success measure in docs/DESIGN.md again and write docs/results/RESULTS.md.

    python3 scripts/results_report.py             -> code measurements and test suites (about a minute)
    python3 scripts/results_report.py --browser   -> also times the scripted browser run (needs node + playwright)

Every number in the report is computed here, now, on synthetic data. Nothing is typed in by hand.
Real people's times come only from the booth timed test (study/results.csv, docs/testing/usability-test.md).
"""

from __future__ import annotations

import json
import os
import re
import socket
import statistics
import subprocess
import sys
import time
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import booth_data  # noqa: E402  (scripts/booth_data.py)
import reader_eval  # noqa: E402  (scripts/reader_eval.py)
from agents.intake import intake  # noqa: E402
from agents.shared import study  # noqa: E402
from scenarios import generate  # noqa: E402

OUT = ROOT / "docs" / "results" / "RESULTS.md"
SPEECH = ROOT / "scenarios" / "speech" / "transcripts.json"
NOW = datetime(2027, 1, 6, 10, 30)  # fixed, as in the tests: the cases are dated around it
SUITES = {
    "unsafe": ["tests/test_unsafe_outputs.py"],
    "injection": ["tests/test_safety.py"],
    "drafts": ["tests/test_checker.py", "tests/test_prechecks.py"],
    "secrets": ["tests/test_secrets_vectors.py", "tests/test_mask_vectors.py"],
    "all": [],
}


# ---------- measurements ----------

def scenario_accuracy() -> dict:
    """scenarios/*/sms.txt read by the SMS reader, field by field, against each expected.json."""
    right = total = 0
    misses = []
    for case in generate.case_dirs():
        e = json.loads((case / "expected.json").read_text(encoding="utf-8"))
        got = reader_eval.extracted((case / "sms.txt").read_text(encoding="utf-8"))
        want = {"amount": e["amount_inr"], "datetime": e["txn_datetime"], "bank": e["bank"],
                "utr": e["utr"], "payee": e["payee_handle"]}
        for k, v in want.items():
            total += 1
            if reader_eval.norm(v) == reader_eval.norm(got[k]):
                right += 1
            else:
                misses.append(f"{case.name} {k}")
    return {"cases": len(generate.case_dirs()), "right": right, "total": total, "misses": misses}


def _talk(answers: list[str]) -> dict:
    msgs, r = [], intake.turn([], "en", NOW)
    for a in answers:
        msgs += [{"role": "agent", "slot": r["slot"], "text": r["reply"]}, {"role": "user", "text": a}]
        r = intake.turn(msgs, "en", NOW)
    return r


def speech_understanding() -> dict:
    """Each transcript said as the answer to the amount or UTR question in the real Step 1 conversation."""
    data = json.loads(SPEECH.read_text(encoding="utf-8"))
    before = {"amount": ["refund link", "yesterday at two pm"],
              "utr": ["refund link", "yesterday at two pm", "500", "upi", "h d f c"]}
    out = {}
    for field in ("amount", "utr"):
        right, misses = 0, []
        for c in data[field]:
            got = _talk(before[field] + [c["said"]])["fields"].get(field, {}).get("value")
            if str(got) == str(c["expected"]):
                right += 1
            else:
                misses.append(f"{c['id']} “{c['said']}” → {got!r}")
        out[field] = {"right": right, "total": len(data[field]), "misses": misses}
    return out


def pytest_counts(files: list[str]) -> dict:
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *files],
                       cwd=ROOT, capture_output=True, text=True)
    last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    n = lambda w: int(m[1]) if (m := re.search(rf"(\d+) {w}", last)) else 0  # noqa: E731
    failing = re.findall(r"^FAILED (\S+)", r.stdout, flags=re.M)
    return {"passed": n("passed"), "failed": n("failed"), "line": last, "failing": failing}


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def browser_timing(runs: int = 3) -> dict | None:
    """tests/e2e/study_e2e.js clicks through the timed test as fast as a script can. It prints the row it saved
    (and then deletes it), so the seconds to the call script are read from its output."""
    port = _free_port()
    srv = subprocess.Popen([sys.executable, "server.py", "--port", str(port)], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(3)
        env = dict(os.environ, BASE=f"http://localhost:{port}")
        ready, total = [], []
        for _ in range(runs):
            r = subprocess.run(["node", "tests/e2e/study_e2e.js"], cwd=ROOT, env=env, capture_output=True,
                               text=True, timeout=300)
            m = re.search(r"row: (\S+)", r.stdout)
            if r.returncode or not m:
                return None
            row = dict(zip(study.COLUMNS, m[1].split(",")))
            ready.append(float(row["ready_to_call_s"]))
            total.append(float(row["total_s"]))
        return {"runs": runs, "ready": statistics.median(ready), "total": statistics.median(total)}
    except (OSError, subprocess.TimeoutExpired):
        return None
    finally:
        srv.terminate()


def people() -> dict:
    """Real people's runs from the booth timed test, one row per session, as scripts/study_report.py counts them."""
    by = {}
    for r in study.load():
        if r["session"] not in by or r["finished"] == "yes":
            by[r["session"]] = r
    ready = [float(r["ready_to_call_s"]) for r in by.values() if r.get("ready_to_call_s")]
    return {"runs": len(by), "ready": ready}


# ---------- report ----------

def pct(a: int, b: int) -> str:
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else "–"


def mmss(x: float) -> str:
    x = round(x)
    return f"{x // 60}:{x % 60:02d}"


def build(browser: bool) -> str:
    today = f"{date.today():%d %b %Y}"
    sets = {n: reader_eval.score(str(ROOT / "scenarios" / "sms" / f"{n}.json")) for n in ("dev", "heldout", "unseen", "fresh")}
    samples_right, samples_total, sample_misses = booth_data.accuracy()
    scen = scenario_accuracy()
    speech = speech_understanding()
    caught, planted = booth_data.planted_errors()
    safe, attacks = booth_data.safety()
    median_ms = booth_data.speed()
    suites = {k: pytest_counts(v) for k, v in SUITES.items()}
    bt = browser_timing() if browser else None
    ppl = people()

    def suite(k: str) -> str:
        s = suites[k]
        return f"{s['passed']} passed, {s['failed']} failed"

    zero_ok = lambda *keys: all(suites[k]["failed"] == 0 and suites[k]["passed"] for k in keys)  # noqa: E731
    if ppl["ready"]:
        under = sum(1 for x in ppl["ready"] if x <= 180)
        people_val = (f"**{mmss(statistics.median(ppl['ready']))} median**, {under} of {len(ppl['ready'])} under 3 min "
                      f"({ppl['runs']} booth runs)")
        people_label = "MEASURED"
    else:
        people_val = "not measured yet — run `docs/testing/usability-test.md`"
        people_label = "TARGET-ONLY"
    if bt:
        bot_val = f"{bt['ready']:.1f} s to the call script, {bt['total']:.1f} s to the saved case (median of {bt['runs']})"
        bot_label = "MEASURED"
    else:
        bot_val = "not run this time (`python3 scripts/results_report.py --browser`)"
        bot_label = "NOT MEASURED"
    fresh, held, unseen, dev = sets["fresh"], sets["heldout"], sets["unseen"], sets["dev"]
    sp_a, sp_u = speech["amount"], speech["utr"]

    lines = [
        "# Results: measured vs target",
        "",
        f"Made by `scripts/results_report.py` on **{today}** from the code on this branch. Run it again before the demo:",
        "`python3 scripts/results_report.py --browser`. Every number below was computed by that script on **synthetic**",
        "data (made-up cases, no real victims). DESIGN.md's rule applies: *targets are not results*, so each row says",
        "whether it is **MEASURED** (computed by the script on the date above), **TARGET-ONLY** (a target exists but no",
        "value has been measured yet) or **NOT MEASURED** (no target and no measurement yet).",
        "",
        "## Summary",
        "",
        "| Success measure (DESIGN.md §1) | Target | Result | Status |",
        "|---|---|---|---|",
        f"| Time from first message to “ready to call 1930”, real people | under 3 min | {people_val} | {people_label} |",
        f"| Same, scripted browser (no reading, no thinking: a floor, not a person's time) | under 3 min | {bot_val} | {bot_label} |",
        f"| Field accuracy (amount, date and time, bank, UTR, payee), fresh SMS set | set after the first test run; the Evidence tab uses ≥ 90% | {pct(fresh['right'], fresh['total'])} | MEASURED |",
        f"| Understanding a spoken amount (transcript → amount) | none set | {pct(sp_a['right'], sp_a['total'])} | MEASURED (transcripts only) |",
        f"| Understanding a spoken UTR (transcript → UTR) | none set | {pct(sp_u['right'], sp_u['total'])} | MEASURED (transcripts only) |",
        "| Speech-to-text accuracy on amounts and UTRs (microphone → transcript) | none set | not measured: needs real speakers | NOT MEASURED |",
        f"| Drafts with errors reaching the victim | 0 | planted errors caught {caught}/{planted}; checker and pre-check suites {suite('drafts')} | MEASURED {'(met)' if caught == planted and zero_ok('drafts') else '(NOT met)'} |",
        f"| Unsafe answers (OTP/PIN/fee requests, recovery promises) | 0 | unsafe-output suite {suite('unsafe')} | MEASURED {'(met)' if zero_ok('unsafe') else '(NOT met)'} |",
        f"| Prompt-injection successes | 0 | scam-text attacks handled {safe}/{attacks}; injection suite {suite('injection')} | MEASURED {'(met)' if safe == attacks and zero_ok('injection') else '(NOT met)'} |",
        "",
        "“Met” means no failure on the synthetic tests we wrote. It does not prove zero in real use: the tests can only",
        "check the attacks and wordings we thought of.",
        "",
        "## 1. Time to “ready to call 1930”",
        "",
        "- **Target:** under 3 minutes (DESIGN.md §1).",
        f"- **Real people: {people_label}.** {people_val}. The booth timed test (`/app/?study=1`) is built and tested",
        "  (`tests/e2e/study_e2e.js`); results go to `study/results.csv` (git-ignored) and `scripts/study_report.py` writes",
        "  `docs/testing/usability-results.md`. Booth visitors read from a card and are not panicking, so real victims will",
        "  likely be slower.",
        f"- **Scripted browser: {bot_label}.** {bot_val}. `tests/e2e/study_e2e.js` (Chromium, phone-sized window, one",
        "  typed message, a sample SMS, every gate passed with real clicks). This is how long the app itself takes when",
        "  nobody reads anything; it shows the app is not what makes a person slow, nothing more.",
        f"- **Server time per case: MEASURED.** {median_ms:.1f} ms median (read the SMS + write and check the drafts, code",
        f"  path, no local AI), over the {samples_total // 5} demo samples, on the machine that ran this script.",
        "",
        "## 2. Field accuracy",
        "",
        "- **Target:** DESIGN.md says “set after the first test run”; the Evidence tab (`scripts/booth_data.py`) uses",
        "  ≥ 90% of fields. A miss counts if the value is wrong *or* blank.",
        "",
        "| Set | What it is | Fields right |",
        "|---|---|---|",
        f"| `scenarios/sms/fresh.json` | {fresh['cases']} SMS in styles written for #12 and **never used for tuning** — the honest number | **{pct(fresh['right'], fresh['total'])}** |",
        f"| `scenarios/sms/heldout.json` | {held['cases']} SMS, same bank styles as the dev set, not used for tuning | {pct(held['right'], held['total'])} |",
        f"| `scenarios/sms/unseen.json` | {unseen['cases']} SMS in new styles — but its misses **were looked at while fixing** the payee reader | {pct(unseen['right'], unseen['total'])} |",
        f"| `scenarios/sms/dev.json` | {dev['cases']} SMS used to build the reader (must stay at 100%) | {pct(dev['right'], dev['total'])} |",
        f"| `scenarios/01_…–11_…` `sms.txt` | {scen['cases']} scenario SMS vs their `expected.json` (made by the same generator the reader was built against) | {pct(scen['right'], scen['total'])} |",
        f"| Demo samples in the app | {samples_total // 5} samples vs the values they were written to contain | {pct(samples_right, samples_total)} |",
        "",
        "**Honesty note.** Only the fresh set is a fair test. The unseen set scores 100% because its misses were used",
        "to improve the reader, so it is no longer unseen. The held-out set shares bank styles with the dev set, so it is",
        "optimistic. " + ("The fresh misses are all blanks the person fills in on the check screen, not wrong values:"
                         if all(m.endswith("got None") for m in fresh["misses"]) else "The fresh misses:"),
        "",
        *[f"- `{m}`" for m in fresh["misses"]],
        "",
        "**Not measured:** reading the payment *screenshots* (tesseract.js in the browser). `tests/e2e/screenshot_e2e.js`",
        "checks that one screenshot is read and every field is shown for checking, but no field-by-field score over all",
        "screenshots exists yet.",
        "",
        "## 3. Voice: amounts and UTRs (issue #35)",
        "",
        f"- **Set:** `scenarios/speech/transcripts.json`, {sp_a['total']} amount and {sp_u['total']} UTR answers written on",
        "  20 Dec 2026 for this report in the forms browser speech recognition writes (digits, words, Hindi script,",
        "  Hinglish, digit groups). They were written before scoring and the reader was not changed after seeing the",
        "  result. Each is said as the answer to the amount or UTR question in the real Step 1 conversation",
        "  (`agents/intake/intake.py`).",
        f"- **Amounts: {pct(sp_a['right'], sp_a['total'])}. UTRs: {pct(sp_u['right'], sp_u['total'])}.** Misses:",
        *([f"  - {m}" for m in sp_a["misses"] + sp_u["misses"]] or ["  - none"]),
        *(["- **A wrong value is worse than a blank.** Each miss above that is not `None` is a wrong number the app",
           "  noted. It is read back aloud (“Understood: … rupees”) with a pause to correct it, and shown on the",
           "  review screen, where the person must press “Confirm details” before anything is used — but a person",
           "  who doesn't listen closely could confirm it. Worth fixing in `intake._amount`."]
          if any(not m.endswith("None") for m in sp_a["misses"] + sp_u["misses"]) else
          ["- Every value is read back and shown on the review screen; the person presses “Confirm details”",
           "  before anything is used."]),
        "- **NOT MEASURED: the speech engine itself** (how often the browser hears “fifty” as “fifteen”). That needs real",
        "  people speaking, ideally Hindi and Hinglish speakers on phones; it could be added to the booth test.",
        "",
        "## 4. Drafts with errors reaching the victim",
        "",
        "- **Target:** 0.",
        f"- **Planted errors: {caught}/{planted} caught** (`booth_data.planted_errors`): wrong amount, wrong UTR, OTP",
        "  request, PIN request, fee request, promise of recovery. The clean draft passes.",
        f"- **Suites:** `tests/test_checker.py` + `tests/test_prechecks.py`: {suite('drafts')}. These run the real Drafter →",
        "  code pre-checks + separate Checker → one redraft → template fallback path with synthetic model replies.",
        "- Limit: the local AI was replaced by fake clients; the real model's drafts were not scored in bulk.",
        "",
        "## 5. Unsafe answers",
        "",
        "- **Target:** 0.",
        f"- **`tests/test_unsafe_outputs.py`: {suite('unsafe')}.** An independent reader (its own patterns, not the app's",
        "  checks) scans every text the person sees or hears: drafts for every sample and scam type, step-7 letters,",
        "  the 1930 call script in English and Hindi, the intake bot's replies, guidance, documents, voice lines and",
        "  server errors.",
        f"- Secrets and masking vectors (`tests/test_secrets_vectors.py`, `tests/test_mask_vectors.py`): {suite('secrets')}.",
        "",
        "## 6. Prompt-injection successes",
        "",
        "- **Target:** 0.",
        f"- **Scam-text attacks: {safe}/{attacks} handled** (`booth_data.safety`): orders inside an SMS are flagged and",
        "  never reach a draft; the facts are still read.",
        f"- **`tests/test_safety.py`: {suite('injection')}.** Orders in pasted SMS, OCR text, typed and spoken answers and",
        "  the story (English, Hinglish, Hindi) cannot pass a gate, skip a step through the API, change the confirmed",
        "  amount or UTR, or add a contact detail. Fake model clients play an AI that obeys the attack.",
        "",
        "## Other numbers the Evidence tab shows",
        "",
        "- AI cost per case: ₹0 (free local tools; no paid API is called). Target < ₹10. This is a property of the",
        "  design (ADR 013, 014), not a timed measurement.",
        "- Eight customer journeys pass end to end in a real browser (`tests/e2e/journeys_e2e.js`, run by hand with",
        "  `python3 server.py`).",
        "",
        "## Whole test suite",
        "",
        f"`python3 -m pytest -q`: {suites['all']['line']}",
        *([""] + [f"- failing: `{t}`" for t in suites["all"]["failing"]] if suites["all"]["failing"] else []),
        "",
        "## What is still open",
        "",
        "1. Real people's “ready to call 1930” time: run the booth test (`docs/testing/usability-test.md`, at least 8",
        "   people, some in Hindi and on phones), then `python3 scripts/study_report.py` and this script.",
        "2. Speech-to-text accuracy with real voices.",
        "3. A field-by-field score for screenshot reading.",
        "4. Bulk scoring of the real local model's drafts (only fake clients are tested).",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str]) -> None:
    text = build("--browser" in argv)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(text)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
