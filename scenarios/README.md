# Synthetic scenarios

Every folder here is one made-up fraud case. Nothing in it is real: names, UTRs, account digits and
UPI IDs are invented, and the payment apps (PayQuick, RupeeRail, SetuPay) do not exist. The evidence is
drawn by code from `expected.json`, so the tests always know the exact right answer (ADR 007).

```
scenarios/
├── generate.py              # draws screenshot.png and writes sms.txt from each expected.json
└── 01_sunita_fake_kyc/
    ├── expected.json        # the truth, written by hand
    ├── answers.json         # the victim's typed/spoken answers to the intake bot's questions (#35)
    ├── screenshot.png       # generated (committed)
    └── sms.txt              # generated (committed)
```

## The cases

Dates before 1 Jan 2027 fall under the `pre_2027` rules, later ones under `from_2027`.

| Case | Who | What | Bank, amount, date | Harder because |
| --- | --- | --- | --- | --- |
| `01_sunita_fake_kyc` | Sunita, 52, teacher | Fake KYC link | HDFC, ₹45,000, 5 Jan 2027 | – |
| `02_ramesh_refund_link` | Ramesh, 34, shop owner | "Refund" payment link | SBI, ₹25,000, 14 Dec 2026 | – |
| `03_priya_job_task` | Priya, 27, software tester | Job / task scam, paid to an account | ICICI, ₹1,20,000, 4 Jan 2027 | – |
| `04_abdul_digital_arrest` | Abdul, 61, retired clerk | "Digital arrest", forced to pay | PNB, ₹15,000, 5 Jan 2027 | coerced |
| `05_meena_qr_receive` | Meena, 45, homemaker | QR code "to receive money" | Axis, ₹9,999, 17 Dec 2026 | – |
| `06_karan_lucky_draw_sms` | Karan, 19, student | Lucky draw "tax" | Bank of Baroda, ₹30,000, 3 Jan 2027 | bank SMS only |
| `07_lakshmi_blurry_screen_share` | Lakshmi, 38, nurse | Screen-sharing app | Kotak, ₹18,500, 11 Dec 2026 | blurry screenshot |
| `08_vijay_cropped_link` | Vijay, 48, auto driver | Electricity bill link | SBI, ₹7,500, 2 Jan 2027 | cropped screenshot |
| `09_kamla_hindi_sms` | Kamla Devi, 58, vegetable seller | "Money sent by mistake" link | SBI, ₹12,000, 16 Dec 2026 | Hindi SMS and answers |
| `10_arjun_two_transfers` | Arjun, 31, delivery rider | Investment scam | HDFC, ₹5,000 + ₹20,000, 4 Jan 2027 | two transfers in one screenshot |
| `11_fatima_missing_utr` | Fatima, 42, tailor | Fake KYC link | Bank of Baroda, ₹8,000, 5 Jan 2027 | no UTR anywhere |

## answers.json

The victim's answers to the voice intake bot's fixed questions (#35), as text in the case's language,
so the question flow can be tested with typed answers. One key per question id:
`amount`, `when`, `method`, `coerced`, `what_happened`, `utr`, `bank`, `payee`. Answers are written the way
people talk ("Forty-five thousand rupees", "बारह हज़ार रुपये", "6338 2014 7751"), so the bot's
number and date parsing is tested too. No answer contains an OTP, PIN or password.

Regenerate after editing an `expected.json` (needs Pillow: `pip install pillow`; the server does not):

```bash
python3 scenarios/generate.py                 # all cases, written next to expected.json
python3 scenarios/generate.py 01_sunita_fake_kyc --out /tmp/scenarios
```

Output is deterministic: the same `expected.json`, font and Pillow version give byte-identical files.
The generator uses a system font (DejaVu Sans, FreeSans, Liberation Sans or Arial) and falls back to
Pillow's built-in font; it never downloads one. Screenshots carry a "SAMPLE - NOT A REAL PAYMENT" watermark.

## expected.json fields

The five payment fields use the names in `agents/shared/models.py` `ExtractedRecord`, so an Extractor's
output can be compared field by field (`generate.to_record(expected)` builds the perfect record).

| Field | Required | Meaning |
| --- | --- | --- |
| `case_id` | yes | Same as the folder name |
| `utr` | yes | 12-digit UTR / UPI transaction ID, or `null` when the evidence has none (`missing_utr`) |
| `amount_inr` | yes | Whole rupees, a number: `45000` |
| `txn_datetime` | yes | Local time in India, ISO format: `"2027-01-05T11:05"`. Before 1 Jan 2027 = `pre_2027` rules, from then = `from_2027` |
| `bank` | yes | The victim's bank, one of `agents/shared/demo.py` `BANKS` |
| `payee_handle` | yes | Where the money went: a UPI ID (`kyc.update.help@pq`) or `"A/c XX5567"` |
| `scam_type` | yes | One of `agents/shared/demo.py` `SCAM_TYPES` |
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
| `cropped` | The screenshot is cut: the top bar and the lower rows (bank, UTR, status) are missing |
| `two_transfers` | The screenshot shows two payments; the SMS file has one message per payment |
| `missing_utr` | No UTR anywhere in the evidence (`utr` must be `null`) |
| `sms_only` | No screenshot is drawn, only the SMS |

## Speech transcripts

`speech/transcripts.json` holds synthetic speech-recognition transcripts of answers to the amount and UTR
questions (digits, words, Hindi script, Hinglish). `scripts/results_report.py` scores how Step 1 understands them
(issue #26). They do not test the speech engine itself.
