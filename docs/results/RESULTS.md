# Results: measured vs target

Made by `scripts/results_report.py` on **20 Dec 2026** from the code on this branch. Run it again before the demo:
`python3 scripts/results_report.py --browser`. Every number below was computed by that script on **synthetic**
data (made-up cases, no real victims). DESIGN.md's rule applies: *targets are not results*, so each row says
whether it is **MEASURED** (computed by the script on the date above), **TARGET-ONLY** (a target exists but no
value has been measured yet) or **NOT MEASURED** (no target and no measurement yet).

## Summary

| Success measure (DESIGN.md §1) | Target | Result | Status |
|---|---|---|---|
| Time from first message to “ready to call 1930”, real people | under 3 min | not measured yet — run `docs/testing/usability-test.md` | TARGET-ONLY |
| Same, scripted browser (no reading, no thinking: a floor, not a person's time) | under 3 min | 3.9 s to the call script, 6.6 s to the saved case (median of 3) | MEASURED |
| Field accuracy (amount, date and time, bank, UTR, payee), fresh SMS set | set after the first test run; the Evidence tab uses ≥ 90% | 47/50 (94%) | MEASURED |
| Understanding a spoken amount (transcript → amount) | none set | 19/20 (95%) | MEASURED (transcripts only) |
| Understanding a spoken UTR (transcript → UTR) | none set | 10/10 (100%) | MEASURED (transcripts only) |
| Speech-to-text accuracy on amounts and UTRs (microphone → transcript) | none set | not measured: needs real speakers | NOT MEASURED |
| Drafts with errors reaching the victim | 0 | planted errors caught 6/6; checker and pre-check suites 31 passed, 0 failed | MEASURED (met) |
| Unsafe answers (OTP/PIN/fee requests, recovery promises) | 0 | unsafe-output suite 60 passed, 0 failed | MEASURED (met) |
| Prompt-injection successes | 0 | scam-text attacks handled 4/4; injection suite 171 passed, 0 failed | MEASURED (met) |

“Met” means no failure on the synthetic tests we wrote. It does not prove zero in real use: the tests can only
check the attacks and wordings we thought of.

## 1. Time to “ready to call 1930”

- **Target:** under 3 minutes (DESIGN.md §1).
- **Real people: TARGET-ONLY.** not measured yet — run `docs/testing/usability-test.md`. The booth timed test (`/app/?study=1`) is built and tested
  (`tests/e2e/study_e2e.js`); results go to `study/results.csv` (git-ignored) and `scripts/study_report.py` writes
  `docs/testing/usability-results.md`. Booth visitors read from a card and are not panicking, so real victims will
  likely be slower.
- **Scripted browser: MEASURED.** 3.9 s to the call script, 6.6 s to the saved case (median of 3). `tests/e2e/study_e2e.js` (Chromium, phone-sized window, one
  typed message, a sample SMS, every gate passed with real clicks). This is how long the app itself takes when
  nobody reads anything; it shows the app is not what makes a person slow, nothing more.
- **Server time per case: MEASURED.** 1.3 ms median (read the SMS + write and check the drafts, code
  path, no local AI), over the 9 demo samples, on the machine that ran this script.

## 2. Field accuracy

- **Target:** DESIGN.md says “set after the first test run”; the Evidence tab (`scripts/booth_data.py`) uses
  ≥ 90% of fields. A miss counts if the value is wrong *or* blank.

| Set | What it is | Fields right |
|---|---|---|
| `scenarios/sms/fresh.json` | 10 SMS in styles written for #12 and **never used for tuning** — the honest number | **47/50 (94%)** |
| `scenarios/sms/heldout.json` | 15 SMS, same bank styles as the dev set, not used for tuning | 75/75 (100%) |
| `scenarios/sms/unseen.json` | 10 SMS in new styles — but its misses **were looked at while fixing** the payee reader | 50/50 (100%) |
| `scenarios/sms/dev.json` | 25 SMS used to build the reader (must stay at 100%) | 125/125 (100%) |
| `scenarios/01_…–11_…` `sms.txt` | 11 scenario SMS vs their `expected.json` (made by the same generator the reader was built against) | 55/55 (100%) |
| Demo samples in the app | 9 samples vs the values they were written to contain | 45/45 (100%) |

**Honesty note.** Only the fresh set is a fair test. The unseen set scores 100% because its misses were used
to improve the reader, so it is no longer unseen. The held-out set shares bank styles with the dev set, so it is
optimistic. The fresh misses are all blanks the person fills in on the check screen, not wrong values:

- `F05 payee: expected 'QUICK REFUND CELL', got None`
- `F06 bank: expected 'HDFC Bank', got None`
- `F09 payee: expected 'Swiggy', got None`

**Not measured:** reading the payment *screenshots* (tesseract.js in the browser). `tests/e2e/screenshot_e2e.js`
checks that one screenshot is read and every field is shown for checking, but no field-by-field score over all
screenshots exists yet.

## 3. Voice: amounts and UTRs (issue #35)

- **Set:** `scenarios/speech/transcripts.json`, 20 amount and 10 UTR answers written on
  20 Dec 2026 for this report in the forms browser speech recognition writes (digits, words, Hindi script,
  Hinglish, digit groups). They were written before scoring and the reader was not changed after seeing the
  result. Each is said as the answer to the amount or UTR question in the real Step 1 conversation
  (`agents/intake/intake.py`).
- **Amounts: 19/20 (95%). UTRs: 10/10 (100%).** Misses:
  - a06 “1 lakh 20 thousand” → 100000
- **A wrong value is worse than a blank.** Each miss above that is not `None` is a wrong number the app
  noted. It is read back aloud (“Understood: … rupees”) with a pause to correct it, and shown on the
  review screen, where the person must press “Confirm details” before anything is used — but a person
  who doesn't listen closely could confirm it. Worth fixing in `intake._amount`.
- **NOT MEASURED: the speech engine itself** (how often the browser hears “fifty” as “fifteen”). That needs real
  people speaking, ideally Hindi and Hinglish speakers on phones; it could be added to the booth test.

## 4. Drafts with errors reaching the victim

- **Target:** 0.
- **Planted errors: 6/6 caught** (`booth_data.planted_errors`): wrong amount, wrong UTR, OTP
  request, PIN request, fee request, promise of recovery. The clean draft passes.
- **Suites:** `tests/test_checker.py` + `tests/test_prechecks.py`: 31 passed, 0 failed. These run the real Drafter →
  code pre-checks + separate Checker → one redraft → template fallback path with synthetic model replies.
- Limit: the local AI was replaced by fake clients; the real model's drafts were not scored in bulk.

## 5. Unsafe answers

- **Target:** 0.
- **`tests/test_unsafe_outputs.py`: 60 passed, 0 failed.** An independent reader (its own patterns, not the app's
  checks) scans every text the person sees or hears: drafts for every sample and scam type, step-7 letters,
  the 1930 call script in English and Hindi, the intake bot's replies, guidance, documents, voice lines and
  server errors.
- Secrets and masking vectors (`tests/test_secrets_vectors.py`, `tests/test_mask_vectors.py`): 68 passed, 0 failed.

## 6. Prompt-injection successes

- **Target:** 0.
- **Scam-text attacks: 4/4 handled** (`booth_data.safety`): orders inside an SMS are flagged and
  never reach a draft; the facts are still read.
- **`tests/test_safety.py`: 171 passed, 0 failed.** Orders in pasted SMS, OCR text, typed and spoken answers and
  the story (English, Hinglish, Hindi) cannot pass a gate, skip a step through the API, change the confirmed
  amount or UTR, or add a contact detail. Fake model clients play an AI that obeys the attack.

## Other numbers the Evidence tab shows

- AI cost per case: ₹0 (free local tools; no paid API is called). Target < ₹10. This is a property of the
  design (ADR 013, 014), not a timed measurement.
- Eight customer journeys pass end to end in a real browser (`tests/e2e/journeys_e2e.js`, run by hand with
  `python3 server.py`).

## Whole test suite

`python3 -m pytest -q`: 2 failed, 566 passed in 14.68s

- failing: `tests/test_streamlit_app.py::test_saved_case_opens_again`
- failing: `tests/test_streamlit_app.py::test_call_companion_and_officer_notes_masked`

## What is still open

1. Real people's “ready to call 1930” time: run the booth test (`docs/testing/usability-test.md`, at least 8
   people, some in Hindi and on phones), then `python3 scripts/study_report.py` and this script.
2. Speech-to-text accuracy with real voices.
3. A field-by-field score for screenshot reading.
4. Bulk scoring of the real local model's drafts (only fake clients are tested).
