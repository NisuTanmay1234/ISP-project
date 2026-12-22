# Talk bot (Step 1) issues — 22 Dec 2026

Found by testing `main` at c1a425a (the same code as https://isp-project-sable.vercel.app) in a browser with simulated speech, plus reports from real use. **Nothing has been fixed yet and no GitHub issues have been created.** The product owner asked for this list to be confirmed first.

Code: `web/app.js` (Step 1 assistant, hands-free loop), `agents/intake/intake.py` (questions and answer reading), `server.py` (demo clock). The existing e2e tests (`handsfree_e2e.js`, `voice_turns_e2e.js`, `intake_e2e.js`) pass, because none of them check these behaviours.

| # | Problem | Severity | Where / why |
|---|---|---|---|
| 1 | **Talks over the user.** It stops listening at the first pause and replies mid-sentence (no `continuous` for most questions; 25 s cap). You can't interrupt during the "Got it…" read-back (barge-in only when `speak()` has no onDone). Short interruptions ("UPI", "yesterday") are ignored (needs ≥2 new words), and what was heard is thrown away. No barge-in on Safari. | High | `web/app.js` ~826, 840, 852, 941, 962–987 |
| 2 | **Jumps back to the first line** after every recorded answer. `render()` replaces the whole app via `innerHTML`, and voice state changes call it without `scrollChat()`, so the chat scrolls to the top. Focus also returns to the text box after each reply, so the phone keyboard pops up ("auto opens"). | High | `web/app.js` ~767, 826, 829, 902–917, 938–940, 984, 993, 1502 |
| 3 | **Re-asks details already given.** English one-sentence stories are read fine, but: Hindi-script bank and app names are never recognised (एसबीआई, एचडीएफसी, आईसीआईसीआई, गूगल पे, पेटीएम); the PhonePe Hindi pattern is broken ("फफोन" at intake.py:28); name, "I don't have the UTR", payees without "@" and "not threatened" aren't picked up from the story (`_skim`); "last Monday" and "on the 20th" aren't understood. Problem 1 also splits answers. | High | `agents/intake/intake.py` ~28, 702–725 |
| 4 | **Dates saved as January 2027.** `DEMO_NOW = 2027-01-06 10:30` unless `GHA_REAL_CLOCK=1`; the live site reports `demo_clock: true`. "Today/yesterday/kal" become 6 or 5 Jan 2027, deadlines count from 2027, and "today 2 pm" said in the morning is blocked on review as "after today". **Decision needed:** the real clock puts Dec 2026 payments under the pre-2027 rules (the RBI 5-day and 45-day rules don't apply). | High | `server.py` ~48–57, 351, 390–395, 474–482; `intake.py` ~675 |
| 5 | **Has to tap the speaker before it talks.** The default mode is Type, which never speaks; "Talk hands-free" starts listening without speaking the greeting; after a refresh in voice mode nothing restarts. Browsers allow speaking on the first tap, including iOS if `speak()` runs inside the tap. On Android, opening the mic twice with echo cancellation may route audio to the earpiece; needs a real phone. | Medium | `web/app.js` ~23, 764–767, 868, 995, 1880–1881 |
| 6 | **Scammer's phone number saved as the victim's.** "A caller from 9876543210…" is read back as "your number 9876543210" (`_skim` phone=True on the story). | High | `agents/intake/intake.py` ~708–710 |
| 7 | **Contradictory reply** ("Okay, ₹25,000 and State Bank of India. Sorry, I didn't catch that…"), counted as a failed try, so the question can get dropped. | Medium | `agents/intake/intake.py` ~1000–1004, 1033 |
| 8 | **Typing in Talk mode loses focus** (the keyboard closes) when a render happens mid-typing; the live chat region is rebuilt about 3× in 4 s, which is bad for screen readers. | Medium | `web/app.js` ~826, 1502 |
| 9 | **Hands-free stops for good** after "Go back and edit" or a refresh; nothing restarts listening. | Medium | `web/app.js` ~1885–1889, init |
| 10 | **"Because this just happened"** in the 1930 advice even for older payments (e.g. "yesterday evening at 7"). | Low | `agents/intake/intake.py` |
| 11 | **Two time formats:** chips show "15:00", the read-back says "3 PM". | Low | `web/app.js` / `intake.py` |
| 12 | **Corrections don't work** unless the reply starts with "no/actually/sorry/galat" and fixes only the previous answer. "It was 30000 not 25000", "wait, the amount was 30000", "the bank was HDFC not SBI", "can I change the amount to 30000" and correcting an earlier answer all get "Sorry, I didn't catch that" (or a canned "good question") and keep the wrong value. | High | `agents/intake/intake.py` ~151–156, 857–880 |
| 13 | **Crore amounts misread.** "Rs 1 crore" → ₹1, "₹1.5 crore" → ₹2, "1 crore 20 lakh" → ₹20,00,000, "1 crore rupees" / "1 करोड़" → not understood. A digit followed by crore has no rule, so "Rs/₹ + number" catches just the 1. Words ("ek crore", "एक करोड़") work. Lakh cases all passed in testing. | High | `agents/intake/intake.py` `_amount_raw` |

## Optional extras (from a review of Sarvam and free alternatives)
- **A. Sarvam as an optional better voice:** Saaras v4 in codemix mode for listening (writes English words like SBI or Google Pay in Latin script; helps #3 and part of #1) and Bulbul v4 Flash for speaking (a consistent Hindi voice, with fixed lines cached). Enabled only when `SARVAM_API_KEY` is set; browser speech stays the free fallback. The closed PR #41 has most of the code. Costs ₹0.49/min listening and ₹2 per 1,000 characters speaking after ₹100 of free credit.
- **B. A real-voice test set:** 30–50 recordings (accents, background noise, cheap phones), re-run after each fix. This also covers the missing real-people timing in #26.
- Not recommended for this project: LiveKit/Pipecat (needs an always-on audio server Vercel can't host), streaming (replies are already instant), Groq or other AI "brains" (would undo the "never invent" safety design), self-hosted Parler-TTS (needs a GPU).

## Only a real microphone and speaker can verify
Echo of the bot's own voice on a loudspeaker; how long a pause Chrome really allows; Android audio routing ("speaker mode"); what Hindi speech recognition actually writes for bank names; iOS behaviour.

## Evidence
Screenshots, timelines and scripts from the investigation were in the testing session's scratch folder (not committed). Every row above can be reproduced with `python3 server.py` and the steps described, or by calling `agents.intake.intake.turn()` / `_amount()` directly.
