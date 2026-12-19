# Milestones

Where each part of the plan (`docs/DESIGN.md`) stands, milestone by milestone. GitHub issue numbers are the
plan numbers plus 2. Status as of 19 Dec 2026, for the code on `main`.
Live view: [Milestones on GitHub](https://github.com/NisuTanmay1234/ISP-project/milestones?state=all).

Legend: ✅ done · ↻ done differently (see note) · 👥 team task · ⏳ open

## M0 Setup and foundations · open
| Issue | What | Status | Where |
|---|---|---|---|
| #3 | Laptops set up | 👥 | README → Quick start |
| #4 | Repo access, API key | 👥 | No paid key is needed any more (ADR 014); confirm everyone has access |
| #5 | Repo skeleton, README, CLAUDE.md, DESIGN.md | ✅ | repo root, `docs/DESIGN.md` |
| #6 | Data contracts | ✅ | `agents/models.py` · `tests/test_models.py` |
| #7 | Rulebook with sources and dates | 👥 | `rules/rulebook.json`, checked 19 Dec 2026 in `docs/review/rules-check-2026-12-19.md`; a second member still reads it |
| #8 | One owner per component | 👥 | assign names on the open issues |

## M1 Extractor · closed
| Issue | What | Status | Where |
|---|---|---|---|
| #9 | Scenario generator | ✅ | `scenarios/generate.py` · `tests/test_scenario_generator.py` |
| #10 | Six core scenarios plus harder cases | ✅ | `scenarios/01_…` to `11_…` · `tests/test_scenarios.py` |
| #11 | Extractor | ↻ | Code SMS reader (`agents/demo.py`) and free in-browser screenshot reading (tesseract.js), no paid API |
| #12 | Accuracy test | ✅ | `tests/test_reader_accuracy.py`, `scripts/reader_eval.py`, sets in `scenarios/sms/` |

## M2 Triage, Drafter, Checker · closed
| Issue | What | Status | Where |
|---|---|---|---|
| #13 | Triage | ✅ | `agents/triage.py` |
| #14 | Drafter | ✅ | Templates from the rulebook (`agents/demo.py`, `tests/test_letter_templates.py`); local AI writes the story parts (`agents/drafter.py`) |
| #15 | Code pre-checks | ✅ | `agents/prechecks.py` · `tests/test_prechecks.py` |
| #16 | Checker as a separate call, one redraft | ✅ | `agents/checker.py`, `server.py` (`ai_texts`) · ADR 014 |
| #17 | Planted-error test | ✅ | `tests/test_prechecks.py`, `tests/test_agents.py` |

## M3 Case Tracker and app · open
| Issue | What | Status | Where |
|---|---|---|---|
| #18 | Case Tracker | ✅ | `agents/tracker.py` · `tests/test_tracker_deadlines.py` |
| #19 | Deadline tests for both regimes | ✅ | `tests/test_tracker_deadlines.py` |
| #20 | Seven-screen web app | ✅ | `web/`, `server.py`, gates in `agents/validation.py` |
| #21 | Escalation and restoration drafts | ✅ | step 7; “Approve” only downloads |
| #35 | Voice intake | ↻ ⏳ | Built without Sarvam on branch `claude/zen-maxwell-qs4uz2` (Step 1 chat, typed or spoken, review and confirm); closes when merged |

## M4 Safety and hardening · closed
| Issue | What | Status | Where |
|---|---|---|---|
| #22 | Prompt-injection tests | ✅ | `tests/test_prechecks.py` |
| #23 | Unsafe-answer tests | ✅ | `tests/test_prechecks.py`, `tests/test_agents.py`, `tests/test_voice.py` |
| #24 | Mask account numbers | ✅ | `agents/demo.py` (`mask`) |
| #25 | Typing fallback | ✅ | “Type instead” on step 3; text mode in the voice assistant |

## M5 Results, demo, handover · open
| Issue | What | Status | Where |
|---|---|---|---|
| #26 | Results report | ⏳ | Evidence tab (`scripts/booth_data.py`); real people's times from the booth test (`docs/testing/usability-test.md`) |
| #27 | README, 3-minute video, public link | ⏳ | README done; 31 s recording in `site/assets/demo.mp4`; turn on GitHub Pages |
| #28 | Retrospective and future work | ⏳ | not started |
| #29 | Remove API keys, close issues | ⏳ | at the end |

## Decisions along the way
- No paid APIs: the agents run on a free local model, screenshots are read in the browser, voice runs locally (ADR 013, ADR 014). Pull requests #40, #41, #43, #44, #45, #46 (Claude and Sarvam versions) were closed for this reason.
- Rules were checked against the RBI and MHA documents on 19 Dec 2026; every deadline comes from `rules/rulebook.json`.
- Everything in the app is available in Hindi; a fluent speaker still needs to review it (`docs/review/hindi-review.md`).
