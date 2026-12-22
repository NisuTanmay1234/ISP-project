# 021. Talk mode waits for the person and can always be interrupted

Date: 22 Dec 2026 · Status: accepted (issue #76; changes the timings and the interruption rules of ADR 019)

## Decision
- **When an answer is finished:** after our own silence of about 1.4 s (2 s for the UTR, payee and amount), never at the browser's own end of
  speech. If the browser stops at a pause, the app listens again and adds to what was heard. At most about a minute per answer (it was 25 s).
- **Interrupting works in every reply**, the read-back too, in Chrome and Edge. The app goes on with the recogniser that heard the person, so their
  first words are kept.
- **One word is enough** when it is a usual answer or a "stop" (yes, no, wait, yesterday, a number, a bank, an app…). Any other single word is
  ignored, because it may be the loudspeaker misheard.
- **Safari** can't listen while it speaks: a "Tap to talk" button is shown instead.

## Limit
A word the assistant is itself saying can't be told apart from its echo. "UPI" said over "How did you pay: UPI, card…?" doesn't interrupt; say it
when the question ends, or use the button.
