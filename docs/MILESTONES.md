# Milestones

Where each part of the plan (`docs/DESIGN.md`) stands, milestone by milestone. GitHub issue numbers are the
plan numbers plus 2. Status as of 20 Dec 2026, for the code on `main`.
Live view: [Milestones on GitHub](https://github.com/NisuTanmay1234/ISP-project/milestones?state=all).

Legend: ✅ done · ↻ done differently (see note) · 👥 team task · ⏳ open

## M0 Setup and foundations · open
| Issue | What | Status | Where |
|---|---|---|---|
| #3 | Laptops set up | 👥 | README → Quick start |
| #4 | Repo access, API key | 👥 | No paid key is needed any more (ADR 014); confirm everyone has access |
| #5 | Repo skeleton, README, CLAUDE.md, DESIGN.md | ✅ | repo root, `docs/DESIGN.md` |
| #6 | Data contracts | ✅ | `agents/shared/models.py` · `tests/test_models.py` |
| #7 | Rulebook with sources and dates | 👥 | `rules/rulebook.json`, checked 19 Dec 2026 in `docs/review/rules-check-2026-12-19.md`; a second member still reads it |
| #8 | One owner per component | 👥 | assign names on the open issues |

## M1 Extractor · closed
| Issue | What | Status | Where |
|---|---|---|---|
| #9 | Scenario generator | ✅ | `scenarios/generate.py` · `tests/test_scenario_generator.py` |
| #10 | Six core scenarios plus harder cases | ✅ | `scenarios/01_…` to `11_…` · `tests/test_scenarios.py` |
| #11 | Extractor | ↻ | Code SMS reader (`agents/shared/demo.py`) and free in-browser screenshot reading (tesseract.js), no paid API |
| #12 | Accuracy test | ✅ | `tests/test_reader_accuracy.py`, `scripts/reader_eval.py`, sets in `scenarios/sms/` |

## M2 Triage, Drafter, Checker · closed
| Issue | What | Status | Where |
|---|---|---|---|
| #13 | Triage | ✅ | `agents/triage/triage.py` |
| #14 | Drafter | ✅ | Templates from the rulebook (`agents/shared/demo.py`, `tests/test_letter_templates.py`); local AI writes the story parts (`agents/drafting/drafter.py`) |
| #15 | Code pre-checks | ✅ | `agents/drafting/prechecks.py` · `tests/test_prechecks.py` |
| #16 | Checker as a separate call, one redraft | ✅ | `agents/drafting/checker.py`, `server.py` (`ai_texts`) · ADR 014 |
| #17 | Planted-error test | ✅ | `tests/test_prechecks.py`, `tests/test_agents.py` |

## M3 Case Tracker and app · open
| Issue | What | Status | Where |
|---|---|---|---|
| #18 | Case Tracker | ✅ | `agents/tracker/tracker.py` · `tests/test_tracker_deadlines.py` |
| #19 | Deadline tests for both regimes | ✅ | `tests/test_tracker_deadlines.py` |
| #20 | Seven-screen web app | ✅ | `web/`, `server.py`, gates in `agents/shared/validation.py` |
| #21 | Escalation and restoration drafts | ✅ | step 7; “Approve” only downloads |
| #35 | Voice intake | ↻ | On `main`, built without Sarvam: Step 1 is a conversation, typed or spoken, in English, Hindi or Hinglish, then a review screen and “Confirm details” (`agents/intake/intake.py`, `agents/coordinator.py`, ADR 015 and 016 · `tests/test_intake.py`, `tests/e2e/voice_turns_e2e.js`). Hands-free talk on the browser's free speech: one tap, then the assistant speaks, listens and sends by itself (ADR 019, PR “Hands-free voice conversation for Step 1” · `tests/e2e/handsfree_e2e.js`) |

## M4 Safety and hardening · closed
| Issue | What | Status | Where |
|---|---|---|---|
| #22 | Prompt-injection tests | ✅ | `tests/test_prechecks.py` |
| #23 | Unsafe-answer tests | ✅ | `tests/test_prechecks.py`, `tests/test_agents.py`, `tests/test_voice.py`, `tests/test_intake.py` (OTP hidden, no promises) |
| #24 | Mask account numbers | ✅ | `agents/shared/demo.py` (`mask`) |
| #25 | Typing fallback | ✅ | “Type instead” on step 3; Type / Talk switch in the Step 1 assistant |

## M5 Results, demo, handover · open
| Issue | What | Status | Where |
|---|---|---|---|
| #26 | Results report | ⏳ | `docs/results/RESULTS.md` (`scripts/results_report.py`) and the Evidence tab (`scripts/booth_data.py`); real people's times still to measure at the booth (`docs/testing/usability-test.md`) |
| #27 | README, 3-minute video, public link | ⏳ | README done; 35 s recording in `site/assets/demo.mp4`; the website publishes to GitHub Pages on every push to `main` (`.github/workflows/pages.yml`); the 3-minute video is still to record |
| #28 | Retrospective and future work | ⏳ | Draft in `docs/RETROSPECTIVE.md`; the group still adds its own reflections |
| #29 | Remove API keys, close issues | ⏳ | at the end |

## Beyond the plan
| What | Where |
|---|---|
| Multi-agent coordination: intake → triage → guidance → review → documents → drafting and checking → case tracker | `agents/coordinator.py` · ADR 015 · `tests/test_coordination.py` |
| A natural conversation: urgent advice first, amounts in words, answers to questions and everyday replies, short empathy, one follow-up per kind of scam | `agents/intake/intake.py` · ADR 016 |
| A natural voice: the best free voice on the device, a Voice picker, live captions, interrupting by voice | `web/app.js` · `tests/e2e/voice_turns_e2e.js` |
| Thirteen kinds of scam, each with advice, a documents list and an NCRP sub-category | `agents/shared/demo.py`, `agents/guidance/guidance.py`, `agents/documents/documents.py` |
| One website: the live assistant on the home page, How it works, Try it, Evidence, Team; a walkthrough video when no server runs | `site/` · `server.py` |
| Accessibility (WCAG 2.1 AA, checked with axe-core), link previews, a wider app on laptops | `site/`, `web/` |
| Eight customer journeys tested end to end in a real browser | `tests/e2e/journeys_e2e.js` |

## Decisions along the way
- Calling 1930 is recommended, never required: the app works whether or not the person has called yet (ADR 015).
- No paid APIs: the agents run on a free local model, screenshots are read in the browser, voice runs locally (ADR 013, ADR 014). Pull requests #40, #41, #43, #44, #45, #46 (Claude and Sarvam versions) were closed for this reason.
- Rules were checked against the RBI and MHA documents on 19 Dec 2026; every deadline comes from `rules/rulebook.json`.
- Everything in the app and the website is available in Hindi; a fluent speaker still needs to review it (`docs/review/hindi-review.md`, `docs/review/hindi-review-site.md`).
- The repository was organised on 20 Dec 2026: research in `docs/research/`, review sheets in `docs/review/`, the timed test in `docs/testing/`; the folder map is in the README.
