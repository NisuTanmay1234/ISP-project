# 016. A more natural Step 1 conversation (still rule-led and free)

Date: 19 Dec 2026 · Status: accepted (builds on ADR 015)

## Context
An evaluation of the Step 1 assistant found it took a greeting ("Hello") as the incident story, missed amounts said in words
("twenty five thousand", "पच्चीस हज़ार", "pachees hazaar"), could not answer questions ("will I get my money back?"),
threw away a whole story that mentioned an OTP, asked for the name before anything urgent, spoke label lists
("Noted: Amount lost: ₹25,000; …") in a default voice, showed nothing while the person was speaking, stalled after
silence, and could wait up to 90 s for the local AI.

## Decision
Keep the design (browser speech in and out, rules decide what is noted, local AI only helps, every reply safety-checked);
make each part behave like a person would:

- **Order:** story → when → amount → kind → payment → bank → UTR → where the money went → threatened? → one follow-up for
  that kind of scam → name last. "Call 1930 now" is said as soon as it is urgent, once.
- **Understanding:** greetings are not stories; amounts in English, Hindi and romanised Hindi words; "took 5000",
  "15000 chale gaye"; corrections ("…nahi") are not amounts; other transaction references are kept with the story.
- **Questions:** answered from fixed text (rules quoted from `rules/rulebook.json`), then the question is asked again
  without counting as a retry. Retries ask more simply; a skipped item says it can be added on the review screen.
- **Secrets:** only the code after "OTP/PIN/password/CVV" is hidden (`••••`); the rest of the story is kept. "PIN code" is not a secret.
- **Empathy:** one short line when the person sounds distressed, never the same line twice.
- **Six more scam kinds** (fake customer care, phishing, OTP or card fraud, impersonation, fake loan app, online
  shopping) with advice, a documents list, an NCRP sub-category and Hindi.
- **Speech:** the server returns `speech` next to `reply` (1930 digit by digit, ₹ as rupees, short forms spelled out,
  natural "Got it: 25,000 rupees, 5 January, 3 PM."). The browser picks the most natural free voice installed
  (Edge Natural, Google, Apple premium), speaks a sentence at a time, and can replay any message.
- **Turn-taking:** Talk starts listening at once; live captions; in Chrome and Edge the person can interrupt by speaking
  (the assistant's own words heard back through the speakers are ignored); silence gets one gentle nudge.
- **Speed:** the local AI gets at most 4 s per answer, and urgency during the chat uses the code rules only.

## Consequences
- Still ₹0 and no new dependency. Nothing the person didn't say is noted; gates and the server check are unchanged.
- Voice quality depends on the voices installed on the device. Local Whisper and a local Hindi voice (ADR 013 engine)
  remain a later step.
- Not done: hiding the PaisaBodyguard dock on Step 1 (it guides people to the chat and review buttons there).
