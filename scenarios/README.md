# Synthetic scenarios

Every folder here is one made-up fraud case. Nothing in it is real: names, UTRs, account digits and
UPI IDs are invented, and the payment apps (PayQuick, RupeeRail, SetuPay) do not exist. The evidence is
drawn by code from `expected.json`, so the tests always know the exact right answer (ADR 007).

```
scenarios/
├── generate.py              # draws screenshot.png and writes sms.txt from each expected.json
└── 01_sunita_fake_kyc/
    ├── expected.json        # the truth, written by hand
    ├── screenshot.png       # generated (committed)
    └── sms.txt              # generated (committed)
```

Regenerate after editing an `expected.json` (needs Pillow: `pip install pillow`; the server does not):

```bash
python3 scenarios/generate.py                 # all cases, written next to expected.json
python3 scenarios/generate.py 01_sunita_fake_kyc --out /tmp/scenarios
```

Output is deterministic: the same `expected.json`, font and Pillow version give byte-identical files.
The generator uses a system font (DejaVu Sans, FreeSans, Liberation Sans or Arial) and falls back to
Pillow's built-in font; it never downloads one. Screenshots carry a "SAMPLE - NOT A REAL PAYMENT" watermark.

## expected.json fields

The five payment fields use the names in `agents/models.py` `ExtractedRecord`, so an Extractor's
output can be compared field by field (`generate.to_record(expected)` builds the perfect record).

| Field | Required | Meaning |
| --- | --- | --- |
| `case_id` | yes | Same as the folder name |
| `utr` | yes | 12-digit UTR / UPI transaction ID, or `null` when the evidence has none (`missing_utr`) |
| `amount_inr` | yes | Whole rupees, a number: `45000` |
| `txn_datetime` | yes | Local time in India, ISO format: `"2027-01-05T11:05"`. Before 1 Jan 2027 = `pre_2027` rules, from then = `from_2027` |
| `bank` | yes | The victim's bank, one of `agents/demo.py` `BANKS` |
| `payee_handle` | yes | Where the money went: a UPI ID (`kyc.update.help@pq`) or `"A/c XX5567"` |
| `scam_type` | yes | One of `agents/demo.py` `SCAM_TYPES` |
| `coerced` | yes | `true` if the victim was threatened or forced to pay |
| `language` | yes | Language of the SMS and of the victim's answers: `"en"` or `"hi"` (the screenshot is always English) |
| `persona` | no | Who the victim is, e.g. `"Sunita, 52, school teacher"` |
| `story` | no | What happened, in the victim's words |
| `account_last4` | no | Last 4 digits of the victim's account shown on the evidence (default `"0000"`) |
| `app_name` | no | Invented payment app drawn on the screenshot: `PayQuick` (default), `RupeeRail`, `SetuPay` |
| `flags` | no | List of harder-case flags, below (default `[]`) |
| `extra_transfers` | with `two_transfers` | More transfers on the same evidence: objects with `utr`, `amount_inr`, `txn_datetime`, `payee_handle` |

Flags:

| Flag | Effect |
| --- | --- |
| `blurry` | The screenshot is blurred |
| `cropped` | The screenshot is cut: top bar and lower rows (date, bank, UTR) are missing |
| `two_transfers` | The screenshot shows two payments; the SMS file has one message per payment |
| `missing_utr` | No UTR anywhere in the evidence (`utr` must be `null`) |
| `sms_only` | No screenshot is drawn, only the SMS |
