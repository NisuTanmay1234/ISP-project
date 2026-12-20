# Booth timed test: how to run it

Goal: measure how long a **real person** takes with the app, against the DESIGN.md target of
"ready to call 1930" in under 3 minutes, without collecting anything personal.

## Before
1. Start the app on the booth laptop: `python3 server.py`.
2. Open **http://localhost:8000/?study=1**. A "Timed test" sheet asks for consent first.
3. Print test cards with one made-up case each (the samples in the app: amount, bank, SMS text, what happened).
   Never let anyone use their own bank details.

## Script for the volunteer (read aloud)
"We're testing this app, not you. Pretend you just lost the money on this card in a scam.
Use the app to get ready to call 1930 and to make your documents. Please don't really call 1930 —
tick the box as if you had. Tell us what you think as you go. You can stop at any time."
Give them the card. Don't help unless they are stuck for more than a minute (note it if you do).

## What is recorded
For each run, in `study/results.csv` (git-ignored, never committed):
date, a random 8-letter run ID, language, phone or computer, sample or typed, finished or not,
seconds to reach the call script ("ready to call"), total seconds, seconds on each step,
number of Back and Help taps, and the 1–7 ease answer. No names, typed values or case details.
The server accepts only these fields (`agents/shared/study.py`).

## After
`python3 scripts/study_report.py` writes `docs/testing/usability-results.md` (medians, ranges, how many were under 3 minutes).
Aim for at least 8 people, including some who use the app in Hindi and some on a phone.

## Limits
Booth visitors are not panicking, they read from a card, and they know it is a test. Real victims will
likely take longer. Report the numbers with these limits.
