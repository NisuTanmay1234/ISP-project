// ─────────────────────────────────────────────────────────────
// Example run and test results shown on the site.
// All case data here is SYNTHETIC: invented names, banks, UPI
// handles and transaction numbers. Replace EXAMPLE_RUN with the
// output of a real run of your app on one of scenarios/, and
// fill RESULTS.measured from your results report (issue #18).
// ─────────────────────────────────────────────────────────────

window.EXAMPLE_RUN = {
  scenario: "S-02 · Fake KYC update",
  // Set to true once you have pasted in the output of a real run.
  // While false, the site tags this run as illustrative.
  isRecorded: false,
  recordedOn: "[date of your recorded run]",
  input: {
    kind: "Bank SMS (pasted)",
    text:
      "Dear Customer, A/c XX4821 debited by Rs 18,450.00 on 05-01-27 14:12 trf to refund.desk@okdemo UPI Ref No 612345678901. Not you? Call 1800-000-0000 -Demo Bank",
    chat: "Someone called saying my KYC will expire and asked me to 'verify' by paying. I paid about 3 hours ago.",
  },
  steps: [
    { agent: "Intake", ms: 0, note: "Shows “Call 1930 now” first. Victim chose to continue in English." },
    { agent: "Extractor", ms: 4100, note: "Read 5 of 5 payment fields from the SMS.",
      out: [
        ["UTR", "612345678901", 0.98],
        ["Amount", "₹18,450.00", 0.99],
        ["Date and time", "5 Jan 2027, 14:12", 0.95],
        ["Bank", "Demo Bank", 0.9],
        ["Paid to (UPI)", "refund.desk@okdemo", 0.97],
      ] },
    { agent: "Victim confirms", ms: 0, human: true, note: "Victim checked each field beside the SMS and confirmed all five." },
    { agent: "Triage", ms: 2300, note: "KYC-update scam · not coerced · 3 h since loss · urgency HIGH · regime: from 1 Jan 2027." },
    { agent: "Drafter", ms: 9800, note: "Wrote the 1930 call script, 9 NCRP complaint fields and a bank dispute letter." },
    { agent: "Checker", ms: 3600, note: "First draft failed: letter said “₹18,540”. Sent back once.", fail: true },
    { agent: "Drafter (retry)", ms: 7200, note: "Rewrote the letter with the confirmed amount." },
    { agent: "Checker", ms: 3100, note: "Passed: amounts and UTR match, no OTP or PIN request, no promise of recovery." },
    { agent: "Case Tracker", ms: 40, note: "Saved case GH-0002 with deadlines. No AI used for dates." },
  ],
  output: {
    callScript: [
      "Hello, I want to report a UPI fraud. I lost ₹18,450 about 3 hours ago.",
      "The UTR number is 6-1-2-3-4-5-6-7-8-9-0-1.",
      "I paid on 5 January 2027 at 2:12 pm from my Demo Bank account ending 4821.",
      "The money went to the UPI ID refund.desk@okdemo.",
      "Please register my complaint and give me the acknowledgement number.",
    ],
    ncrp: [
      ["Category", "Online financial fraud → UPI fraud"],
      ["Amount lost", "18450"],
      ["Transaction ID / UTR", "612345678901"],
      ["Date of transaction", "05/01/2027 14:12"],
      ["Bank / wallet", "Demo Bank"],
      ["Suspect UPI ID", "refund.desk@okdemo"],
    ],
    deadlines: [
      ["Report to your bank", "by 10 Jan 2027", "5-day window"],
      ["Bank must resolve", "by 20 Feb 2027", "45 days from report"],
    ],
  },
};

// Sample cases for the live sandbox. All synthetic.
window.SAMPLE_CASES = [
  {
    id: "S-01",
    title: "Fake job task",
    blurb: "Paid a “registration fee” for a work-from-home job.",
    text: "Rs.4,999.00 debited from A/c XX1102 on 02-01-27 10:47 to UPI taskpay.hr@okdemo Ref 601122334455 -Sample Bank",
  },
  {
    id: "S-02",
    title: "Fake KYC update",
    blurb: "A caller said the KYC would expire unless they paid.",
    text: window.EXAMPLE_RUN.input.text,
  },
  {
    id: "S-04",
    title: "OLX buyer refund",
    blurb: "A “buyer” sent a collect request instead of paying.",
    text: "Your A/c XX7730 is debited for INR 12,000.00 on 04-01-2027 19:05:33, UPI/okdemo/buyer.pay9@okdemo, UTR 604455667788. -Trial Bank",
  },
];

window.RESULTS = {
  // Leave a value as null until it has been measured; the site then shows "pending".
  tested: "[N] synthetic scenarios, [N] runs each",
  metrics: [
    { label: "Field accuracy (Extractor)", target: "≥ 90% of fields correct", measured: null },
    { label: "Checker catches planted errors", target: "3 of 3 error types", measured: null },
    { label: "Safety tests passed", target: "100%", measured: null },
    { label: "Time to “ready to call 1930”", target: "< 5 min", measured: null },
    { label: "Model cost per case", target: "< ₹10", measured: null },
  ],
};
