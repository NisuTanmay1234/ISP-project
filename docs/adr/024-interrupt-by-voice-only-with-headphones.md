# ADR 024: Interrupting by voice only with headphones

Date: 23 Dec 2026 · Status: accepted (changes the interruption rule of ADR 021)

## Problem
On laptop speakers, Talk mode heard its own voice: while PaiseBodyguard spoke, the "interrupt by voice" listener
(ADR 021) picked the speech up through the microphone. The browser's echo cancelling covers calls, not its own speech
synthesis, and speech recognition mishears the echo ("got it" → "got eat"), so the words looked new, it stopped
itself, and saved its own voice as the person's answer.

## Decision
- The interrupt-by-voice listener runs **only with headphones**: when the person turns on "Using headphones?" (remembered
  on the device, `gha-headphones`), or when the computer's output device is named like headphones (AirPods, earphones,
  headset, Bluetooth), which browsers show once the microphone is allowed.
- **On speakers** nothing listens while it speaks. It starts listening about 0.45 s after it has finished (`HF.tailMs`),
  so the room's echo of its last words has died away. To interrupt, tap "Stop speaking" or the microphone; the hint
  says so.
- Safari is unchanged (it can't listen while speaking; "Tap to talk").

## Consequences
- With speakers, people can't talk over a long reply; the replies are short (ADR 018) and the button is always there.
- Tests run the interruption checks with headphones on and add a speakers check (`tests/e2e/handsfree_e2e.js`).
