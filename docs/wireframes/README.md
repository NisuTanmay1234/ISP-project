# Wireframes: Golden Hour Assistant

Phone wireframes for the Streamlit app (issue #20), updated 17 Dec 2026.

- **Figma file (clickable prototype):** https://www.figma.com/design/FyzKKznDtp8BOBdNj2R8QL
  The file is private to its owner until it is shared. Ask the owner for access, then press **Present** (▶) and pick the "Main flow" or "Returning victim" starting point.
- **PDF snapshot:** [Golden_Hour_Assistant_wireframes_v2.pdf](Golden_Hour_Assistant_wireframes_v2.pdf). It doesn't update when the Figma file changes.

## What is in it

27 screens at phone size (360 × 808), built from shared parts: buttons, chips, hints, the top bar, status pills and a demo banner.

| Row | Screens |
|---|---|
| Main flow | 01 Call 1930 · 02 What happened · 03 Add proof · 04 Is this right · 05 Call script · 06 Documents · 07 Your case |
| States and fallbacks | 00 Welcome back · 03b Type the details · 03c Reading · 03d Could not read · 05b Call script (urgent) · 06a Checking · 06b Could not finish |
| Details | 06c NCRP fields · 07b Letters unlocked · 07c Update case · 07d Start over? · 07e Your case (before 2027) · 05 Call script (Hindi) · 08 Talk to a person |
| From the project review | 03a Sample cases · 04b Missing UTR · 04c Two payments · 04d Fix the details · 04e Scam sign found · 09 Go back to a step |

Each screen's note in Figma (and on its PDF page) starts with a priority tag:

- **MUST FOR DEMO**: needed for the 23 Dec demo.
- **IF TIME**: build after the demo screens work.
- **AFTER DEMO**: future work.

## Things to check before building

- The sample case names and amounts on 03a are placeholders until issue #10 defines the six scenarios.
- The Hindi text on the Hindi call script needs a check by a Hindi speaker.
- Deadline dates use the example payment of 5 Jan 2027 and a demo "today" of 6 Jan 2027. The Case Tracker should take "today" as an input, so the deadline tests (#19) and the demo give the same dates.
- Rule details (5-day and 45-day deadlines, MHA SOP restoration limit) must match `rules/rulebook.json` once it is checked against the sources (#7).
