# 017. "Call 1930 now" button on the first screen, with no gate

Date: 20 Dec 2026 · Status: proposed (for the group to accept; amends ADR 015, keeps its conversation-first flow)

## Context
DESIGN.md principle 1 ("1930 first: the first screen says 'Call 1930 now' before asking anything") and ADR 010
(show the 1930 call script before the other documents) put the helpline first because speed decides whether money
can be put on hold. ADR 015 then removed the first-screen tick "I have called 1930" so that nobody is blocked for
not having called, and made Step 1 a conversation. That was right about the gate, but it also took the words
"Call 1930 now" off the first screen: the app's home showed only "Talk to PaiseBodyguard", and 1930 appeared lower
down under "Official help, any time". Issue #20's last open box ("First screen says 'Call 1930 now'") stayed open.

## Decision
- The app's first screen (`/app/`, `viewHome()` in `web/app.js`) shows a large **Call 1930 now** button
  (`tel:1930`, at least 44 px tall, white on red) with the number as text, "1930 · free · 24 hours", and one line
  on why speed matters, **above** "Talk to PaiseBodyguard".
- The website's hero (`site/index.html`) shows the same **Call 1930 now** link beside "Talk to PaiseBodyguard".
  Inside the website's "Get help" tab the app opens straight on Step 1, whose call strip keeps its Call 1930
  button (now 44 px tall).
- No gate, no tick box, no stored state: the button only opens the phone's dialler. One tap on
  "Talk to PaiseBodyguard" still starts the conversation. ADR 015's gates are unchanged.
- Hindi comes from `scripts/i18n/hi_source.py` and `site_hi_source.py` (rebuilt with `scripts/i18n/build.py`).
- The Streamlit app (`app.py`) already shows a Call 1930 button first; unchanged.

## Consequences
- Principle 1 and ADR 015 agree again: 1930 is the first thing a panicking person sees, and calling stays their
  choice.
- `tests/e2e/journeys_e2e.js` checks that the first screen shows the `tel:1930` link before anything else, in
  English and Hindi, with no tick box, and that the conversation still starts with one tap.
- If the group rejects this, revert the `call-now` block in `viewHome()` and `#call-1930-now` on the site.
