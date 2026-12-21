# Website redesign plan: "case file" style, same colours

Goal: make the website (`site/`) look designed by people, not generated, without changing its colours
or breaking anything that works today. Built in small steps; each step is finished, checked and shown
before the next starts. Mock-up of the target look: the "Your colours · case-file style" image (21 Dec).

Out of scope: the app itself (`web/`), the agents and the server. The live assistant on the home page
keeps working exactly as now.

---

## Objectives

### 1. Colours (kept as they are, with fixed jobs)
| Colour | Job | Never used for |
|---|---|---|
| Navy `#0b1736 → #13306a` | page backgrounds, ink on paper | decoration-only gradients |
| Gold `#f0a24a` / `#f6c56b` | "act now": Call 1930, deadlines, the first-hour arc, handwritten notes | anything that isn't urgent or a highlight |
| Teal `#19b3a0` / `#5fd6c6` | "done / safe": CHECKED stamps, ticks, small labels | buttons |
| White / paper `#fffdf8` | text on navy; paper objects (letter, SMS, calendar) | — |
| Red | errors only (as today) | — |

Removed: gradient-coloured headline text, purple/blue glows, aurora blobs, the star field outside the
3D story. Dark mode stays (the site already follows the device).

### 2. Typography
- Headlines: **Fraunces** (serif), with one word in italic for emphasis.
- Body and buttons: **Inter** (as now).
- Small labels: **JetBrains Mono** in capitals (already loaded).
- Handwritten notes: **Caveat**, gold, used sparingly (at most 2 per screen).
- Hindi: **Mukta** for Devanagari, so Hindi headlines look as designed as English ones.
- Fonts are stored in `site/vendor/fonts/` so the site works offline at the booth.

### 3. Texture and objects
- A fine paper grain over the navy instead of glows.
- "Real objects" instead of glass cards: the SMS, the bank letter, the tear-off calendar, the complaint
  form, sticky notes. Flat paper with a real drop shadow and a slight tilt.
- Icons: one hand-drawn line set (SVG) replaces every emoji.

### 4. Animations (calm and purposeful)
- Every motion explains something; nothing loops forever except the clock hand.
- Entrances on scroll, played once: the pen underline draws itself, paper slides in and settles, the
  CHECKED stamp lands with a small bounce, the calendar page flips to the deadline, numbers count up.
- Timing: 300–700 ms, ease-out; a page never moves more than two things at once.
- Hover: paper lifts 2–4 px; buttons press down (the hard shadow shrinks).
- "Reduce motion" on the device: everything appears in its final place, no movement.
- The 3D story keeps its scroll and swipe controls; its visuals move to the same paper style.

### 5. Flow (what a visitor does, in order)
1. **Understand in 5 seconds:** headline + Sunita's story + the desk of objects.
2. **Act:** "Call 1930 now" (gold, first) or "Talk to PaiseBodyguard".
3. **See how:** the 3D story (intro → about → how to try → sample case → get started).
4. **Trust it:** Evidence (accuracy, tests, safety rules), then Team.
5. Every page ends with the same two buttons, so a person is never stuck.

---

## Steps

Status (21 Dec 2026): all 11 steps done on branch `claude/zen-maxwell-qs4uz2`; the assistant is now named PaiseBodyguard.


| # | Step | What changes | Done when |
|---|---|---|---|
| 1 | **Foundations** | Colour roles as CSS variables; fonts added offline; paper grain; remove gradient text, glows and aurora; new button styles; hand-drawn icon set | Every page still works; nothing looks broken with the new fonts |
| 2 | **Header and navigation** | Serif brand name, thin rule under the bar, gold underline for the active tab, mobile bottom bar restyled | Tabs, Hindi switch and Sign in work on laptop and phone |
| 3 | **Home hero** | New headline and Sunita story; desk of objects (SMS, letter, calendar) with handwritten notes; numbers strip; live assistant opens from "Talk to PaiseBodyguard" | Matches the mock-up; the assistant, full screen and offline video still work |
| 4 | **Animation pass for the home page** | Underline draw, paper settle, stamp, calendar flip, count-up; reduce-motion version | Smooth at 60 fps on a laptop; nothing moves with reduce-motion on |
| 5 | **3D story restyle** | Serif titles, paper cards instead of glass, drawn icons instead of emoji, softer stars; same chapters and controls | Scroll, swipe, arrows and buttons work; phone layout still readable |
| 6 | **How it works** | Agents shown as a relay of paper forms passed along; 7 steps as a timeline with drawn icons | Content unchanged, only the look |
| 7 | **Try it** | Sample SMS cards as real phone messages; results as stamped documents | The sample run still plays |
| 8 | **Evidence** | Results as a newspaper-style data page: big serif numbers, small notes | Numbers come from the same generated data as now |
| 9 | **Team** | Member cards as ID cards or polaroids, with one line each; QR code kept | QR code still opens the public address |
| 10 | **Sign-in page** | Same style: paper card on navy | Email and Google sign-in still work |
| 11 | **Hindi, mobile, accessibility, speed** | All new text translated; every page checked on a phone; no accessibility errors in light or dark; page weight checked | All checks below pass |

## Checks after every step
- `python3 -m pytest` passes.
- Browser tests pass: journeys, intake, mask, voice turns, hands-free, study, screenshot.
- Accessibility check (axe) shows no errors in light and dark mode.
- Hindi: no English left on the changed page except names and data.
- Screenshots on a laptop (1440 px) and a phone (390 px) shown to the team before moving on.
- Nothing is pushed to `main` without the team's go-ahead.

## Rules this redesign keeps
- Only made-up data in pictures (e.g. "Sample Bank", "AX-SAMPLEBK"); no real bank names, logos or people.
- Never shows or suggests asking for an OTP, PIN or fee, or promises the money back.
- "Call 1930 now" stays the first button; calling stays a choice, never required.
- No paid fonts, images or services.
