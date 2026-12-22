# Booth website

The Golden Hour Assistant booth website: Overview, How it works, Try it, Evidence, Team, and a Supabase sign-in page.
It is static, so GitHub Pages can host it, and `server.py` also serves it at `/booth/` so the live sandbox runs the real app.

| File | What to edit |
|---|---|
| `js/config.js` | Team name, booth number, members, email, slide/poster/video links, Supabase keys |
| `js/generated.js` | **Don't edit.** The example run, sample cases and measured results. Rebuild with `python3 scripts/booth_data.py` |
| `assets/` | Real app screenshots (`app-*.webp`) and the screen recording (`demo.mp4`) |
| `index.html` | Page text (How it works, Evidence lists) |
| `css/site.css`, `css/fonts.css` | Colours, layout and fonts |
| `src/movement.js` | The 3D watch movement, built in code (no model files). Add `?3d` to the address to force it on a computer without a graphics card |
| `src/stage.js` | Where the camera stands on each page, scrolling, the opening, page changes, card tilt |
| `assets/watch.webp`, `watch-phone.webp` | Still pictures shown while the 3D loads, or when there is no WebGL |

After editing anything in `src/`, run `npm install && npm run build` here to rebuild `js/*.bundle.js`.

Anything still in `[square brackets]` in `config.js` or `data.js` shows up highlighted on the page so you can see what's left.

## Run it locally (at the booth)

From the repo root:

```bash
python3 server.py
```

Then open **http://localhost:8000** (the site, with the working assistant under **Get help**; the old /booth/ address still works).
Served this way, the Try it sandbox runs the real app engine (marked “Live”). Opened any other
way (GitHub Pages, or `python3 -m http.server` in `site/`), it falls back to a simpler copy that runs
in the browser.

After changing the app's code or samples, refresh the numbers and the example run:

```bash
python3 scripts/booth_data.py
```

## Turn on sign-in (Supabase Auth)

1. Create a free project at supabase.com.
2. **Project Settings → API**: copy the Project URL and the `anon` public key into `supabaseUrl` and `supabaseAnonKey` in `js/config.js`. Never use the `service_role` key here.
3. **Authentication → URL Configuration**: set **Site URL** to your live site address (for example `https://nisutanmay1234.github.io/ISP-project/`) and add it, plus `http://localhost:8000/*`, under **Redirect URLs**.
4. **Authentication → Providers → Email** is on by default. For a smoother booth demo you can turn off **Confirm email** so new accounts can sign in at once.

5. **Sign in with Google** (free): see "Turn on Google sign-in" below. Until it is on, the Google button says so and email still works.

Until the keys are set, the login page says sign-in is not set up and the sandbox stays open to everyone.

## Turn on Google sign-in

1. In [Google Cloud Console](https://console.cloud.google.com/): create a project (free), then **APIs & Services → OAuth consent screen**: choose **External**, fill in the app name and your email, and save. While it is in "Testing", add the Google accounts that may sign in as test users, or press **Publish app**.
2. **APIs & Services → Credentials → Create credentials → OAuth client ID** → type **Web application**.
   Under **Authorised redirect URIs** add exactly: `https://xmltdfmchbohweeawjea.supabase.co/auth/v1/callback`. Create it and copy the **Client ID** and **Client secret**.
3. In Supabase: **Authentication → Sign In / Providers → Google**: switch it on, paste the Client ID and Client secret, save.
   The client secret goes only into the Supabase dashboard, never into this repo.
4. Check **Authentication → URL Configuration → Redirect URLs** includes `http://localhost:8000/*` (and the live site address).

## Put it online (GitHub Pages)

1. Merge this branch into `main`.
2. In the repo on GitHub: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. The workflow `.github/workflows/pages.yml` deploys the `site/` folder on every push to `main` (or run it by hand from the **Actions** tab).

The QR code on the Team tab is generated from whatever address the page is opened at, so it's correct once the site is live.

## Before the booth

- [ ] Fill in booth number, members and contact email in `js/config.js`
- [x] `publicUrl` in `js/config.js` is the address in the QR code: the main site on Vercel, which runs the assistant
- [ ] Run `python3 scripts/booth_data.py` after the last code change, so the numbers are current
- [ ] Check the targets in `scripts/booth_data.py` match what your group agreed
- [ ] Add slides/poster links if you have them (the screen recording is already in `assets/demo.mp4`)
- [x] Supabase project `xmltdfmchbohweeawjea` connected in `js/config.js`
- [ ] Test sign-up, sign-in and sign-out at http://localhost:8000/login.html and on the live site
