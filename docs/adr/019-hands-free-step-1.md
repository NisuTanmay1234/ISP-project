# 019. Hands-free Step 1 conversation on the browser's own speech

Date: 20 Dec 2026 · Status: proposed (issue #35; builds on ADRs 015, 016 and 018)

## Context
Issue #35 asked for a voice intake: the bot says each question and the victim answers by voice. It was written for
Sarvam AI (paid speech-to-text and text-to-speech). Step 1 on `main` already talks with the browser's free speech
(ADRs 015 and 016), but the person still had to look after the microphone: a nudge after the first silence, then a tap;
microphone errors only showed a message. The team chose to make Step 1 a hands-free talk bot on the same free browser
speech, with no Sarvam and no key.

## Decision
- **One tap, then a turn-based loop** (`web/app.js`). “Talk hands-free” is the only tap (browsers need a user gesture
  before using the microphone and speaking). Then: the assistant speaks → when speech synthesis *ends*, recognition
  starts → when the person stops talking the transcript is sent to `/api/intake` like a typed answer → the reply is
  spoken → and so on. The read-back pause from ADR 018 (“Got it: ₹30,000.”, ~3 s to correct) stays in the loop.
- **When the person has finished:** the browser's own end of speech, or our silence timer: about 1.3 s after the last
  words heard (2 s for the UTR, payee and amount questions, where numbers are read slowly), never more than 25 s.
- **The microphone does not listen for answers while the assistant speaks.** The existing “interrupt by voice”
  listener (Chrome and Edge, ADR 016) stays: it ignores the assistant's own words and only stops it when the person
  says something new.
- **Silence:** nothing heard within about 8 s (or the browser's “no-speech”): it says “Sorry, I didn't catch that.
  Please say it again, or type it.” and listens once more; a second miss pauses hands-free and focuses the typing box.
- **Fallbacks:** a blocked or missing microphone, voice switched off, or no network for the speech service →
  back to typing with a one-line note. A browser without `SpeechRecognition` (Firefox) only offers typing.
- **Always in reach:** Pause/Resume (Resume says the last question again), Stop (back to typing), a typing box that
  cancels the current listening as soon as the person types, and the live captions of what was heard.
- **Unchanged rules:** when the intake has what it needs (`done`), hands-free stops by itself; the details count only
  after the review screen's “Confirm details” (`start.details_confirmed`, checked by the server); the assistant never
  fills, ticks or continues anything. Spoken answers take the typed path, so the server hides an OTP, PIN or password
  (`intake.redact`); the live captions hide it in the browser too.
- **Languages:** recognition and the fixed lines follow the language switch (en-IN or hi-IN); screen text is in
  `scripts/i18n/hi_source.py`.
- Timings can be shortened by setting `window.GHA_HF` before the page loads, which `tests/e2e/handsfree_e2e.js` does
  with stand-in speech services.

## Consequences
- ₹0 and no new dependency; nothing changes on the server. Typing still always works.
- Works in Chrome, Edge and Safari (desktop, Android, iOS). Firefox: typing only. Recognition quality, voices and how
  quickly the browser ends speech differ between browsers and devices; the silence timer keeps the loop moving.
- **Privacy:** in Chrome and Edge the audio goes to Google's or Microsoft's speech service, in Safari to Apple's
  (or on the device), not to our server. The page already says so and tells people never to say an OTP, PIN or
  password; testing uses only synthetic answers.
- Speakers without echo cancellation can still make the interrupt listener hear the assistant; it ignores its own
  words, and the answer microphone only opens after speaking ends.
- Not done from the Sarvam plan: server-side speech-to-text, a `SARVAM_API_KEY` and its spending limit.
