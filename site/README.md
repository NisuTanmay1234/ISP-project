# Booth website

A static site (no server) for the Golden Hour Assistant booth: Overview, How it works, Try it, Evidence, Team, and a Supabase sign-in page.

| File | What to edit |
|---|---|
| `js/config.js` | Team name, booth number, members, email, slide/poster/video links, Supabase keys |
| `js/data.js` | The example run, the sandbox sample cases, and your measured test results |
| `index.html` | Page text (How it works, Evidence lists) |
| `css/style.css` | Colours and layout |
| `src/scene.js` | The 3D scene. After editing, run `npm install && npm run build` here to rebuild `js/scene.bundle.js` |

Anything still in `[square brackets]` in `config.js` or `data.js` shows up highlighted on the page so you can see what's left.

## Run it locally

```bash
cd site && python3 -m http.server 8080
```

Then open http://localhost:8080.

## Turn on sign-in (Supabase Auth)

1. Create a free project at supabase.com.
2. **Project Settings → API**: copy the Project URL and the `anon` public key into `supabaseUrl` and `supabaseAnonKey` in `js/config.js`. Never use the `service_role` key here.
3. **Authentication → URL Configuration**: set **Site URL** to your live site address (for example `https://nisutanmay1234.github.io/ISP-project/`) and add it, plus `http://localhost:8080/*`, under **Redirect URLs**.
4. **Authentication → Providers → Email** is on by default. For a smoother booth demo you can turn off **Confirm email** so new accounts can sign in at once.

Until the keys are set, the login page says sign-in is not set up and the sandbox stays open to everyone.

## Put it online (GitHub Pages)

1. Merge this branch into `main`.
2. In the repo on GitHub: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. The workflow `.github/workflows/pages.yml` deploys the `site/` folder on every push to `main` (or run it by hand from the **Actions** tab).

The QR code on the Team tab is generated from whatever address the page is opened at, so it's correct once the site is live.

## Before the booth

- [ ] Fill in booth number, members and contact email in `js/config.js`
- [ ] Replace `EXAMPLE_RUN` in `js/data.js` with a real run of the app on a synthetic scenario, then set `isRecorded: true`
- [ ] Fill in `RESULTS` from your results report; leave `measured: null` for anything you didn't measure
- [ ] Check the targets in `RESULTS` match what your group agreed
- [ ] Add a demo video (`demoVideoUrl`) and slides/poster links if you have them
- [ ] Add Supabase keys and test sign-up, sign-in and sign-out on the live site
