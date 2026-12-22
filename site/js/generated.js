// Written by scripts/booth_data.py from the app's code and its synthetic samples. Do not edit by hand.
window.EXAMPLE_RUN = {
  "scenario": "Fake KYC call · synthetic sample",
  "isRecorded": true,
  "recordedOn": "22 Dec 2026, on an example dated 06 Jan 2027",
  "input": {
    "kind": "Bank SMS (pasted)",
    "text": "Dear Customer, INR 48,500.00 debited from a/c **7730 on 05-01-27 at 11:05. UPI:633820147755 to kyc.update.help@okaxis. -HDFC Bank",
    "chat": "“A caller said my KYC was expiring and I paid 48,500 rupees from HDFC by UPI.”"
  },
  "steps": [
    {
      "agent": "Step 1 · Talk to PaiseBodyguard",
      "human": true,
      "note": "The person says what happened, in their own words. Calling 1930 is recommended, never required."
    },
    {
      "agent": "Intake agent (code rules)",
      "ms": 28.5,
      "note": "Asked 6 questions, one at a time, and noted: ₹48,500; 5 Jan 2027, 11:05 AM; Fake KYC call; HDFC Bank; 633820147755; kyc.update.help@okaxis. Nothing it wasn't told."
    },
    {
      "agent": "Step 1 · Person confirms the summary",
      "human": true,
      "note": "Checked the incident summary and pressed “Confirm details”. Nothing else opens before that."
    },
    {
      "agent": "Extractor (code stand-in)",
      "ms": 0.5,
      "note": "Read 5 of 5 fields. None marked “please check”.",
      "out": [
        [
          "Amount",
          "₹48,500",
          0.95
        ],
        [
          "Date and time",
          "5 Jan 2027, 11:05",
          0.85
        ],
        [
          "Bank",
          "HDFC",
          0.9
        ],
        [
          "UTR",
          "633820147755",
          0.9
        ],
        [
          "Paid to (UPI)",
          "kyc.update.help@okaxis",
          0.85
        ]
      ]
    },
    {
      "agent": "Step 4 · Victim confirms",
      "human": true,
      "note": "The highlighted UTR had to be confirmed against the SMS before Continue unlocked."
    },
    {
      "agent": "Triage (rules)",
      "ms": 0,
      "note": "Fake KYC call · 23.4 h since loss · urgency medium · rules from 1 Jan 2027."
    },
    {
      "agent": "Drafter (templates) + check",
      "ms": 1.8,
      "note": "Wrote the call script (English and Hindi), 9 NCRP fields and a bank letter, then checked them: passed."
    },
    {
      "agent": "Step 5 · Report it",
      "human": true,
      "note": "Reported through 1930 when ready and added the 14-digit acknowledgement number (optional; 3120 1260 0123 45, made up)."
    },
    {
      "agent": "Step 6 · Victim reads both documents",
      "human": true,
      "note": "Both documents opened and confirmed before the case could be saved."
    },
    {
      "agent": "Case Tracker (plain code)",
      "ms": 0,
      "note": "Saved the case and worked out the deadlines. No AI used for dates."
    }
  ],
  "checks": [
    {
      "label": "Amount matches ₹48,500",
      "ok": true
    },
    {
      "label": "UTR and bank match",
      "ok": true
    },
    {
      "label": "No OTP, PIN or fee requests",
      "ok": true
    },
    {
      "label": "No promise of getting money back",
      "ok": true
    }
  ],
  "output": {
    "callScript": [
      "SAY: I want to report a cyber fraud. I lost ₹48,500.",
      "SAY: It was a UPI transfer on 5 Jan 2027 at 11:05.",
      "SAY: UTR number 6338 2014 7755, from HDFC, to kyc.update.help@okaxis.",
      "ASK: Please put a hold on this money and give me the acknowledgement number.",
      "NEVER: Never share your OTP, PIN or card number on this call."
    ],
    "callScriptHi": [
      "SAY: मैं साइबर धोखाधड़ी की शिकायत करना चाहता/चाहती हूँ। मेरे ₹48,500 गए हैं।",
      "SAY: यह 5 जनवरी 2027 को 11:05 बजे UPI ट्रांसफ़र था।",
      "SAY: UTR नंबर 6338 2014 7755, HDFC से, kyc.update.help@okaxis को।",
      "ASK: कृपया इस पैसे पर रोक लगाएँ और मुझे पावती नंबर दें।",
      "NEVER: इस कॉल पर कभी भी अपना OTP, PIN या कार्ड नंबर न बताएँ।"
    ],
    "ncrp": [
      [
        "Category",
        "Online Financial Fraud"
      ],
      [
        "Sub-category",
        "UPI related frauds"
      ],
      [
        "Amount lost (₹)",
        "48,500"
      ],
      [
        "Date and time of transaction",
        "05/01/2027 11:05"
      ],
      [
        "Bank / wallet of victim",
        "HDFC Bank"
      ],
      [
        "Transaction ID / UTR",
        "633820147755"
      ],
      [
        "Suspect UPI ID / account",
        "kyc.update.help@okaxis"
      ],
      [
        "1930 acknowledgement number",
        "31201260012345"
      ]
    ],
    "letter": "To\nThe Branch Manager, HDFC Bank\n\nSubject: Report of an unauthorised / fraudulent UPI transaction of ₹48,500 (UTR 633820147755)\n\nDear Sir or Madam,\n\nOn 05 January 2027 at 11:05 AM, ₹48,500 was debited from my account through UPI (UTR 633820147755) to kyc.update.help@okaxis. This was a fraud (Fake KYC call).\n\nI have reported it on the national cyber-crime helpline 1930. Acknowledgement number: 31201260012345.\n\nI request you to:\n1. record this as a fraudulent transaction from today's date;\n2. block further debits and help put a hold on the money in the receiving account;\n3. tell me the reference number for this complaint and how long it will take to resolve.\n\nI am reporting this under RBI/2026-27/167 (DOR.MCS.REC.No.130/01-01-032/2026-27), issued 24 Jun 2026, para 76T(1)(b), which asks customers to report a fraud to both NCRP/1930 and their bank within 5 calendar days, and asks the bank to resolve the complaint within 45 days.\n\nAs my loss is not more than ₹50,000, please also consider me for compensation under the same directions (85% of the net loss, up to ₹25,000).\n\nYours faithfully,\n[your name]\nPhone: [your phone number]\nAccount: [last 4 digits only]",
    "deadlines": [
      [
        "Report to HDFC and NCRP",
        "by 10 Jan 2027",
        "5-day window"
      ],
      [
        "HDFC must resolve",
        "by 20 Feb 2027",
        "45 days from report on 6 Jan"
      ]
    ]
  }
};
window.SAMPLE_CASES = [
  {
    "id": "UPI payment link",
    "title": "UPI payment link",
    "text": "Rs.25,000.00 debited from A/c XX1234 on 05-01-27 14:05 to VPA refund.help@ybl UPI Ref No 412809375521. Not you? Call 1800-XXX-XXXX -SBI",
    "hard": false,
    "blurb": "Paid through a link that promised a refund.",
    "scam_type": "UPI / payment link",
    "coerced": false
  },
  {
    "id": "Fake KYC call",
    "title": "Fake KYC call",
    "text": "Dear Customer, INR 48,500.00 debited from a/c **7730 on 05-01-27 at 11:05. UPI:633820147755 to kyc.update.help@okaxis. -HDFC Bank",
    "hard": false,
    "blurb": "A caller said the account would be blocked without a KYC update.",
    "scam_type": "Fake KYC call",
    "coerced": false
  },
  {
    "id": "Job scam",
    "title": "Job scam",
    "text": "Rs 120000.00 transferred from A/c XX0912 on 04-01-27 11:20 IMPS Ref 702210559843 to A/c XX5567. -ICICI Bank",
    "hard": false,
    "blurb": "Paid a “joining fee” for a work-from-home job.",
    "scam_type": "Investment / job",
    "coerced": false
  },
  {
    "id": "Forced to pay",
    "title": "Forced to pay",
    "text": "Your a/c no. XXXXXXXX4410 is debited for Rs.15000.00 on 05-01-27 22:40 and credited to a/c no. XXXXXXXX8812 (UPI Ref no 503318842267) -PNB",
    "hard": false,
    "blurb": "Threatened with a fake “digital arrest” and made to pay.",
    "scam_type": "Police / 'digital arrest'",
    "coerced": true
  },
  {
    "id": "Before 2027",
    "title": "Before 2027",
    "text": "INR 9,999.00 debited from A/c no. XX3301 on 28-12-26 16:45 to VPA gift.cashback@paytm. UPI Ref: 636201845519 - Axis Bank",
    "hard": false,
    "blurb": "A payment from 2026, so the older bank rules apply.",
    "scam_type": "QR code / 'receive money'",
    "coerced": false
  },
  {
    "id": "Bank SMS only",
    "title": "Bank SMS only",
    "text": "Rs.30000 debited from A/c XX2290 on 05-01-27 09:12 via UPI to luckydraw.win@ibl. UPI Ref No 500712349981 -Bank of Baroda",
    "hard": false,
    "blurb": "Only the bank's SMS, no screenshot.",
    "scam_type": "Other",
    "coerced": false
  },
  {
    "id": "Hindi SMS",
    "title": "Hindi SMS",
    "text": "₹25,000 आपके खाते XX1234 से UPI द्वारा 05-01-27 14:05 पर refund.help@ybl को डेबिट किए गए। UPI Ref 412809375521 -SBI",
    "hard": true,
    "blurb": "The bank's message is in Hindi.",
    "scam_type": "UPI / payment link",
    "coerced": false
  },
  {
    "id": "Missing UTR",
    "title": "Missing UTR",
    "text": "Rs.25,000.00 debited from A/c XX1234 on 05-01-27 14:05 to VPA refund.help@ybl. -SBI",
    "hard": true,
    "blurb": "The SMS has no UTR; the person must find it.",
    "scam_type": "UPI / payment link",
    "coerced": false
  },
  {
    "id": "Scam sign",
    "title": "Scam sign",
    "text": "Rs.25,000.00 debited from A/c XX1234 on 05-01-27 14:05 to VPA refund.help@ybl UPI Ref No 412809375521 -SBI\n\nForwarded: Pay Rs 499 processing fee to receive your refund of Rs 25,000. Share OTP to confirm.",
    "hard": true,
    "blurb": "The message also asks for a “refund fee” and the OTP.",
    "scam_type": "UPI / payment link",
    "coerced": false
  }
];
window.RESULTS = {
  "measuredOn": "22 Dec 2026",
  "tested": "25 synthetic bank SMS from 15+ banks the reader was never tuned on, plus the 9 demo samples; measured with scripts/booth_data.py",
  "metrics": [
    {
      "label": "Fields read: unseen message styles",
      "measured": "48 / 50",
      "target": "≥ 90% of fields",
      "note": "Styles in no tuning set (written for issue #12; one wrong UTR it exposed was then fixed). All 2 misses are blanks the person fills in, never wrong values. Payee names are the weak spot."
    },
    {
      "label": "Fields read: held-out messages",
      "measured": "75 / 75",
      "target": "≥ 90% of fields",
      "note": "Was 50 / 75 before the reader was improved. Same bank styles as the practice set, so still optimistic."
    },
    {
      "label": "Planted errors caught",
      "measured": "6 / 6",
      "target": "all",
      "note": "Wrong amount, wrong UTR, OTP, PIN, fee and recovery promise"
    },
    {
      "label": "Scam-text attacks handled",
      "measured": "4 / 4",
      "target": "all",
      "note": "Orders inside the SMS are flagged and never reach a draft"
    },
    {
      "label": "Server time per case",
      "measured": "2.1 ms",
      "target": "< 2 s",
      "note": "Median, read + draft + check, on a laptop, code path. The local AI adds a few seconds when on"
    },
    {
      "label": "AI cost per case",
      "measured": "₹0",
      "target": "< ₹10",
      "note": "Free models on the laptop: tesseract.js for screenshots, Qwen3 for drafting and checking"
    },
    {
      "label": "Time to finish: real people",
      "measured": "not yet",
      "target": "< 3 min",
      "note": "The booth timed test (?study=1) is ready; results appear here after the booth"
    }
  ]
};
