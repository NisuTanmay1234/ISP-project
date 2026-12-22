# Real-voice test: how to run it

The browser tests use simulated speech. This one uses real people, phones and rooms, to find what they miss (issue #90). About 45 minutes for 4 people.

## Rules
- Read only the made-up sentences from `python3 scripts/voice_eval.py --cards`. Never use real bank details or a real story.
- Ask each person before recording. Recordings stay in `voice-recordings/`, which git ignores; delete them after the project.

## Part 1: what the speech service writes down
Aim for 36 to 50 recordings: at least 4 people, English and Hindi, half in a quiet room and half somewhere noisy, on 2 cheap Android phones and 1 iPhone.

1. On the phone, open the app, tap **Talk hands-free** and read a sentence aloud when it listens.
2. Copy what the chat shows it heard into `voice-recordings/heard.csv`, mistakes included:
   ```
   id,speaker,device,place,engine,heard
   v01,A,Redmi 12,quiet,Chrome,I paid 25000 rupees from my SBI account by Google Pay to a fake refund link
   ```
   Use a letter for the person, not a name.
3. Run `python3 scripts/voice_eval.py --label "before the fixes"`. It adds a table to `docs/testing/real-voice-results.md`.

With a Sarvam key, record sound files instead, named like `v01_A_Redmi_quiet.m4a`, and add `--sarvam`. This uses paid credit.

Run it again after each change to the voice code, with the same sentences, so the tables can be compared.

## Part 2: things only a real phone can show
| Check | How | Android 1 | Android 2 | iPhone |
|---|---|---|---|---|
| Speaks on the first tap | Tap "Talk hands-free" | | | |
| Sound comes from the loudspeaker, not the earpiece | Listen to three questions in a row | | | |
| Its own voice doesn't interrupt it | Full volume, stay silent while it talks | | | |
| A short pause doesn't cut you off | "I paid five thousand… (1 second) …to a fake link" | | | |
| It can be interrupted (not iPhone) | Say "wait, it was yesterday" while it talks | | | |
| The keyboard stays shut while talking | Answer three questions by voice | | | |
| The chat stays at the newest message | Same three questions | | | |
| Bank names in Hindi | Say "एसबीआई" and "एचडीएफसी" | | | |
| Goes on after a refresh | Refresh, tap "Continue talking" | | | |
