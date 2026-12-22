# 022. Sarvam AI as an optional voice for the Step 1 conversation

Date: 22 Dec 2026 · Status: accepted (issue #89; reuses ideas from the closed pull request #41; builds on ADR 019 and 021)

## Context
The browser's free speech recognition often writes "SBI" or "Google Pay" wrongly in mixed Hindi and English, and its Hindi voice differs by device.

## Decision
- **Off by default.** It is on only when `SARVAM_API_KEY` is set on the server. Without it nothing changes and nothing is sent.
- **Listening:** the page records one answer (it ends after the silence of ADR 021, at most 28 s) and the server has it written down by Saaras v4 in
  codemix mode. **Speaking:** Bulbul v4 Flash. Both are called from `agents/voice/sarvam.py`; the key never reaches the page.
- **What was heard takes the typed path:** an OTP or PIN is hidden, details are only noted, and the person still confirms them.
- **Only the assistant's own lines can be spoken.** Each reply comes with a signature for its lines, so the endpoint can't be used to spend the
  project's credit on other text. There is also a limit on requests per minute and per hour.
- **Lines are kept in memory**, so a repeated question is paid for once while the server runs. On Vercel each new instance starts empty.
- **Any error switches it off for that visit** and the browser's speech takes over.
- The page says while talking that the voice is sent to Sarvam AI, and PRIVACY.md says so too.
- Interrupting while it speaks still uses the browser's own recogniser (Chrome and Edge), which then writes down that one answer.

## Cost (Sarvam's prices, Dec 2026)
About ₹0.49 per minute of listening and ₹2 per 1,000 characters spoken, after ₹100 of free credit. Set a spending limit on the key.

## Not checked yet
It has been tested with stand-ins for Sarvam, not with a real key. The voice (`simran_enhi_customer`) should be listened to before a demo; change it with `SARVAM_SPEAKER`.
