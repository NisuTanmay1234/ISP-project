# Golden Hour Assistant — setup

## Run locally without an API key (default)
1. Install Python 3.11 or 3.12.
2. Clone the repository and check out `build/golden-hour-mvp`.
3. Create a virtual environment and install dependencies: `pip install -r requirements.txt`.
4. Run `streamlit run app.py`.
5. Run tests with `pytest -q`.

The default `AI_PROVIDER=mock` runs a deterministic simulated demo. It uses regex-based extraction from pasted synthetic SMS, static document templates and simple safety checks. It does not use an AI model. Screenshot OCR is unavailable in this mode.

## Optional Claude mode
Set `AI_PROVIDER=anthropic` and configure `ANTHROPIC_API_KEY` in your local `.env` or Streamlit Cloud secrets. Optionally set `ANTHROPIC_MODEL`. Never paste keys into chat or commit them to GitHub.

## Safety and limitations
- Use synthetic examples only. Do not upload real victim data.
- All extraction and drafts require human confirmation; the app does not submit reports, call authorities, contact banks or freeze funds.
- Drafts are organisational templates, not legal advice or a promise of recovery.
- 5-day and 45-day dates are prototype follow-up reminders, not verified statutory deadlines.
- The rulebook is deliberately empty until official sources and effective dates are independently verified.
