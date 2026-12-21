# Setting up AnveVoice (free plan) for Golden Hour Assistant

About 10 minutes. You need an email address. No credit card.

## 1. Create the account and the assistant
1. Sign up at https://app.anvevoice.app/auth?mode=sign-up (free plan: 1 assistant, 1 website, 50,000 tokens a month).
2. In the dashboard, create an assistant (AnveVoice calls it an "Anve" under **Embeds**). Name it `PaiseBodyguard`.

## 2. Tell it how to behave
- **Prompt** tab → System Prompt: paste the whole of [`system-prompt.txt`](system-prompt.txt) (1,642 characters; the limit is about 2,000).
- **Welcome message**: `Hi, I'm PaiseBodyguard. Lost money to a scam, or want to know how this works? Ask me in English or Hindi.`
- **Voice**: choose either voice (AnveVoice Female or Male).

## 3. Give it the facts
- **Knowledge Base** → upload [`golden-hour-guide.md`](golden-hour-guide.md). If the upload only accepts certain types, save it as `.txt` and upload that. It holds the seven steps, what to do after a scam in India, the dated rules and the test results.
- Don't add a website URL to crawl: `localhost` can't be crawled from the internet.
- After the app or the rules change, rebuild the file with `python3 scripts/anvevoice_knowledge.py` and upload it again.

## 4. Keep it a guide, not an actor (important)
**Tools** tab:
- **On:** `search_knowledge`. `get_page_content` and `scroll_to_element` are fine to turn on: they only read the page or scroll it.
- **Off:** `click_element`, `fill_form_field`, `navigate_to_url`.

Even if they were switched on by mistake, the app ignores any click or typing that doesn't come from a real person. No widget can tick a box, fill a field or press Continue, and the server re-checks every step.

## 5. Appearance
- Theme: **Dark**. Brand colour: **#F0A24A** (the amber used on the site). Position: **bottom-right**.

## 6. Connect it to this project
1. **Embeds → your Anve → Install / Embed**: copy the script tag. It contains `embedId=` followed by a long ID like `1b2c3d4e-…-123456789abc`.
2. In the `ISP-project` folder, add it to `.env` with this command. Paste your ID in place of the example:
   ```bash
   printf '\nVOICE_PROVIDER=anvevoice\nANVEVOICE_EMBED_ID=PASTE-YOUR-ID-HERE\n' >> .env
   ```
   You can also paste the whole script tag as the value; the server picks out the ID.
3. Restart the server: `python3 server.py`. The start-up lines should say `Voice  AnveVoice (embed …xxxx)`.

The embed ID is public by design (it's visible in any website's source). **Don't** create or share AnveVoice's Developer API key (`anvk_…`); this project doesn't need it.

## If the orb doesn't appear
- Reload the page (Cmd+Shift+R). Check the start-up lines say `AnveVoice`, not `off`.
- Open the browser console (Cmd+Option+J in Chrome). `[AnveVoice] Embed not found` means the ID is wrong. An error mentioning the domain or origin means AnveVoice wants the site's address registered: add `localhost` (or `http://localhost:8000`) in the assistant's settings, if there's such a field.
- The microphone needs permission: click **Allow**. On a Mac, also check System Settings → Privacy & Security → Microphone.
