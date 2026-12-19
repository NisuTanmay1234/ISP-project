# Golden Hour Assistant — setup

## 1. Run locally
1. Install Python 3.11 or 3.12.
2. Clone the repository and check out `build/golden-hour-mvp`.
3. Create a virtual environment and run `pip install -r requirements.txt`.
4. Copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY` locally. Never commit `.env` or paste the key into chat.
5. Run `streamlit run app.py`.
6. Run tests with `pytest -q`.

## 2. Streamlit Community Cloud
Deploy this repository/branch with entrypoint `app.py`. In the app's Streamlit secrets settings, add:
```toml
ANTHROPIC_API_KEY = "your-key"
ANTHROPIC_MODEL = "claude-sonnet-4-5-20250929"
```
Do not put secrets in GitHub files, README, screenshots or source control. If a key is ever committed, revoke it with Anthropic and create a new one.

## 3. Demo limitations
- Use synthetic examples only. Do not upload real victim data to this demo.
- 1930, NCRP and bank letters are drafts; the app does not submit reports, call authorities, contact banks or freeze funds.
- The 5-day and 45-day dates are prototype follow-up reminders, not verified statutory deadlines.
- The rulebook is deliberately empty until official sources and effective dates are independently verified.
