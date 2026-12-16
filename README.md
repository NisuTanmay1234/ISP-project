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

## Contributing

Pick an open issue, write your name on it, work on a branch named `issue-N`, and open a pull request that says `Closes #N`. Another member reviews before merging.
