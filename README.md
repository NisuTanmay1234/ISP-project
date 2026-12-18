# Golden Hour Assistant

Helps a UPI fraud victim act in the first hour after a scam: upload a payment screenshot or bank SMS and get a checked 1930 call script, NCRP complaint fields, a bank dispute letter and a deadline tracker. A student demo on synthetic data only; it never files, calls or contacts a bank for you.

Design: [docs/DESIGN.md](docs/DESIGN.md) · Rules for contributors and Claude Code: [CLAUDE.md](CLAUDE.md)

## Setup

Needs Python 3.11 or 3.12 and an Anthropic API key.

```bash
git clone https://github.com/NisuTanmay1234/ISP-project.git
cd ISP-project
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then put your key after ANTHROPIC_API_KEY=
```

Never commit `.env`. If a key leaks, delete it in the Anthropic Console at once.

## Run

```bash
streamlit run app.py
pytest
```

## Demo mode

The app runs with no API key: try the sample cases, paste a bank SMS, or type the details.
Until the AI agents are built, `agents/demo.py` stands in for them (a regex SMS reader,
simple triage rules and fixed draft templates), and `agents/prechecks.py` checks every draft
for the confirmed amount and UTR and for unsafe wording. Deadlines come from
`rules/rulebook.json`, which is still an unverified draft (issue #7).

## Public link on Streamlit Community Cloud

1. Sign in at share.streamlit.io with the GitHub account that can see this repo.
2. Click **Create app** → **Deploy a public app from GitHub**.
3. Repository `NisuTanmay1234/ISP-project`, branch `main` (or the branch you want to show), main file `app.py`.
4. Under **Advanced settings**, pick Python 3.12. No secrets are needed for demo mode.
   When the AI agents are added, put `ANTHROPIC_API_KEY = "..."` under **Secrets**, never in the repo.
5. Click **Deploy**. Every push to that branch updates the link.

Saved cases live on the app's disk and can be wiped when the app restarts.

## Contributing

Pick an open issue, write your name on it, work on a branch named `issue-N`, and open a pull request that says `Closes #N`. Another member reviews before merging.
