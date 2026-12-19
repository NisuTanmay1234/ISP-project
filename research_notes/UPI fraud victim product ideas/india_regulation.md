# Indian regulatory context for digital payment fraud victims (as of 18 Dec 2026)

Method note: the MHA SOP full text was obtained as a PDF copy hosted by a co-operative bank (zoroastrianbank.bank.in, PDF metadata dated 11 Feb 2026) and read directly; the official MP judicial-academy copy returned HTTP 503. The RBI 2026 directions were read directly on rbi.org.in. Moneylife returned 403. Clause references below ("Para 10.1", "76T") are from those primary texts.

## 1. MHA / I4C SOP of January 2026 (holds, restoration, ₹50,000 threshold, grievances)

### Takeaway
The design's claim is **broadly right but needs correcting in two ways**. (1) Under the SOP, ₹50,000 is the line for police-ordered "interim custody" under S.106(3) BNSS: below ₹50,000 it can be given without an FIR, and above ₹50,000 only "in connection with an FIR". **Neither route needs a prior court order.** The investigating officer (IO) orders it with SP/DCP approval, the victim signs an indemnity bond, and the court is told afterwards. (2) What the victim gets is *interim custody* of money that is still **on hold**, not a final refund. If the money has already moved on, nothing is returned. The "90-day" rule is about lifting holds that an account holder has **contested**; it is not a victim refund deadline.

### Cited Findings
**Identity and status**
- Title: "SOP for NCRP-CFCFRMS, Custody, Restoration of money and Grievance Redressal". Press and LiveLaw date it **2 January 2026**. LiveLaw notes SOPs "do not have statutory force"; they are administrative instructions to police and, indirectly, to banks — [LiveLaw](https://www.livelaw.in/articles/cfcfrms-reading-mha-new-account-freeze-sop-537503); [Business Standard, 15 Jan 2026](https://www.business-standard.com/india-news/mha-sop-cyber-fraud-refunds-below-50000-no-court-order-126011500706_1.html); [Vision IAS summarising Indian Express, 14 Jan 2026](https://visionias.in/current-affairs/upsc-daily-news-summary/article/2026-01-14/the-indian-express/security/mhas-new-sop-for-cyber-financial-frauds-allows-swift-return-of-funds-below-rs-50000). (I could not see the date in the extracted PDF text; the cover is probably an image.)
- Why it was issued: CFCFRMS stopped **₹7,647 crore** out of **₹52,969 crore** reported (Apr 2021–Nov 2025) from reaching criminals, but only **₹167 crore (about 2.18%) had been restored** to victims — [SOP text, "Need for SOP"](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- Scope: the SOP applies "only for cybercrime complaints reported on NCRP including 1930 and escalated to CFCFRMS" — [SOP text](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)

**Reporting mechanics (useful for the call script)**
- NCRP: the complainant ("victim or a person on her behalf") registers with email and mobile number and gets a **14-digit acknowledgement starting with '2'** from SMS header 'XXNCRP' (XX = state code) — [SOP Para 6.1](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- 1930: the call is handled by state/UT police, who raise a CFCFRMS ticket. The caller gets a **14-digit acknowledgement starting with '3'** and an SMS telling them to submit full details on cybercrime.gov.in using that number — [SOP Para 6.2](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- Banks can register NCRP complaints on behalf of customers. "In due course" customers will be able to report through banking apps — [SOP Para 6.3](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- Police stations must also register complaints on CFCFRMS — [SOP Para 6.4](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)

**Holds / lien marking**
- Holds are placed by notices under S.168 read with S.94 BNSS. Seizures and suspension of digital services are made under S.106 BNSS, only with respect to an FIR/e-FIR — [SOP Guiding Principles i, iv](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- The beneficiary bank holds an amount "to the extent of the amount reported", i.e. the hold is limited to the disputed sum. The bank must upload the beneficiary's KYC and account details **within 1 week** — [SOP Para 6.1(j)-(k)](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf); LiveLaw: an account-level freeze is now the exception — [LiveLaw](https://www.livelaw.in/articles/cfcfrms-reading-mha-new-account-freeze-sop-537503)
- The victim gets an **SMS and email when money is put on hold**, with a weblink explaining how to get it released — [SOP Para 6.1(m)](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- If the suspect account has insufficient balance, a hold is marked on the *first-layer* account to catch later proceeds. "The bank will not be expected to return the money to the victim" whose money has moved on. No SMS goes to the victim for such holds — [SOP Para 7/8 (bank actions)](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf); [Guiding Principle xi](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- Repeatedly reported accounts: the bank suspends digital services (RTGS, NEFT, IMPS, UPI, AePS, ATM, PPI, cards) as lawfully directed — [SOP text](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- Commingled money from several victims is shared on an equitable or **pro-rata** basis — [SOP Guiding Principle xiii](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)

**Restoration: five alternative processes (Para 11)**
- **Process 1 (single victim, S.106(3) BNSS):** "(a) Interim custody of amount **below Rs. 50,000** put on hold can be given u/s 106(3) of the BNSS 2023 duly following the conditions prescribed. (b) Interim custody of amounts **above Rs. 50,000** … can be given u/s 106(3) … **in connection with an FIR**." — [SOP Para 11, Process 1](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
  - The victim checks NCRP-CFCFRMS for a hold and applies through the **Money Restoration Module**. The request goes to the police station.
  - The IO issues a notice to the suspect account holder **within 7 calendar days**. The holder gets **up to 15 calendar days** to appear (video conference preferred).
  - If the money is found to be the victim's, the IO seeks **SP/DCP approval** and directs the bank to remit "on her executing an **indemnity bond**, undertaking to produce the amount before the court as and when required".
  - The bank gives custody **within 15 calendar days** of receiving the IO's order and updates NCRP.
  - The IO forwards a report and the bond to the jurisdictional court.
  - If the suspect contests in writing within 15 days of the refund, the investigation continues.
- **Process 2:** same as Process 1 but for **multiple victims** (holds from several states). The same 7- and 15-day steps apply, with pro-rata shares — [SOP Para 11, Process 2](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- **Process 3:** the victim applies to the court under **S.497/498/503 BNSS** (old S.451/457 CrPC). State/District Legal Services Authorities and **Lok Adalat** may be used where feasible. The Money Restoration Module is to be integrated with e-courts — [SOP Para 11, Process 3](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- **Process 4:** attachment, forfeiture and restoration through the court under **S.107 BNSS** — [SOP](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- **Process 5:** any process prescribed by the jurisdictional court or High Court — [SOP](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- Before any S.106(3) release, an FIR/e-FIR "may be issued" under S.173(1) BNSS where money is to be returned — [SOP Para 6.1(i),(l)](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)

**The 90-day rule (often misreported)**
- Grievances about a hold come mainly from the **account holder whose money is held** (often a mule or innocent recipient), raised through their bank. The bank submits the grievance within **7 calendar days**. The IO decides within **15 calendar days**; otherwise it escalates automatically to the District Grievance Officer (Addl. SP/DSP rank). A review request can be filed within 15 days. The State Grievance Officer is of ADG/IG/DIG rank. Police must update the portal within 2 days of an instruction, and banks must give information within 2 days — [SOP Para 10, 10.1](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- If no lawful direction on the hold arrives **within 90 calendar days of a contested grievance**, the bank alerts the police 15 days before expiry. If no court petition and no extension request exist, the bank removes the hold after enhanced due diligence. Police can extend by **up to 90 more calendar days** — [SOP Para 10.1](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf); the Annexure-I hold notice repeats that the hold may be removed "after completion of 90 calendar days from the date of amount put on hold" when contested and not otherwise required — [SOP Annexure I](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- Press summaries simplify this to "banks must lift the freeze within 90 days if there is no court order" — [Drishti IAS](https://www.drishtiias.com/daily-updates/daily-news-analysis/mhas-new-sop-on-cyber-financial-frauds). LiveLaw ties the 90-day lift to amounts below ₹50,000 and says amounts above ₹50,000 have no fixed review interval — [LiveLaw](https://www.livelaw.in/articles/cfcfrms-reading-mha-new-account-freeze-sop-537503). Both differ from the SOP text, which ties the 90 days to contested holds and does not limit it by amount.
- Grievances may be raised on the account holder's behalf only for senior citizens, specially-abled people or the terminally ill who cannot visit a branch — [SOP Para 10 Note](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- Oversight: a Supervisory Committee (RBI, DFS, IBA, IB, I4C-MHA) will review the SOP; I4C will publish a monthly report and dashboards for the Grievance and Money Restoration modules — [SOP Para 11.2](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- Online Money Restoration Module launched for victims to apply for held funds — [Free Press Journal](https://www.freepressjournal.in/mumbai/relief-for-cyber-scam-victims-mha-launches-online-money-restoration-module-to-recover-frozen-funds)

### Inferences
- Product copy should say: "If money is **on hold**, you can apply on the Money Restoration Module. For amounts under ₹50,000, police can release it to you without an FIR or a court order, after verification and an indemnity bond." It should **not** say "you will get up to ₹50,000 back".
- Realistic best-case timeline once a hold exists: about 7 days (notice) + 15 days (holder may respond) + 15 days (bank remits), so roughly 5–6 weeks after the application is processed, plus SP/DCP approval time. The SOP sets no deadline for the police to act on the victim's restoration request itself.
- The tracker should store the 14-digit acknowledgement number (prefix '2' = NCRP, '3' = 1930) and remind the victim to complete the NCRP form after a 1930 call.
- The "2.18% restored" statistic is a strong framing fact for why a follow-through tracker matters.

### Gaps
- The text says the below-₹50,000 route follows "the conditions prescribed", but I found no separate list of conditions that differ from the above-₹50,000 route apart from the FIR requirement.
- I could not confirm the 2 Jan 2026 date from the PDF text itself, only from press and LiveLaw.
- I found no published operating statistics for the Money Restoration Module (2026).
- Note: a Tribune article on S.106(3) refunds and bonds is dated **July 2024** and describes an earlier, state-level procedure, not this SOP; it should not be cited for the 2026 SOP — [Tribune](https://tribuneindia.com/news/new-sops-streamline-cybercrime-refunds-victims-to-get-quick-relief-639564)

## 2. RBI customer-liability / compensation directions effective 1 January 2027 (and the 2017 circular)

### Takeaway
The design's figures are **confirmed**: a **5 calendar-day** reporting window, resolution within **45 calendar days** (60 for cross-border), and compensation of **85% of net loss capped at ₹25,000** for **gross loss up to ₹50,000**. Several conditions are missing from the design:
- the scheme is **once per lifetime**
- the victim must report to **both NCRP/1930 and the bank** within 5 calendar days
- the scheme **sunsets one year** after 1 Jan 2027
- coverage of victims who knowingly sent money to a fraudster (APP fraud) is **not explicit**

### Cited Findings
**Identity**
- Press release 2026-2027/533, **24 June 2026**: "RBI Issues Amendment Directions on 'Review of Framework of Limiting Customer Liability in Digital Transactions'". Seven parallel directions were issued under "Responsible Business Conduct" for Commercial, Small Finance, Payments, Local Area, Regional Rural, Urban Co-op and Rural Co-op banks. Timeline: announced in the Statement on Developmental and Regulatory Policies of 6 Feb 2026; draft (Third Amendment) of 6 Mar 2026 — [RBI press release](https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=63011)
- Commercial banks: **Reserve Bank of India (Commercial Banks – Responsible Business Conduct) Third Amendment Directions, 2026**, RBI/2026-27/167, DOR.MCS.REC.No.130/01-01-032/2026-27, dated 24 June 2026. It applies to electronic banking transactions (EBTs) **on or after 1 January 2027**. It replaces paras 64–76 ("Limiting Liability of Customers in Unauthorised Electronic Banking Transactions") of the RBC Directions 2025 — [RBI notification](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543)
- Rollout was delayed from the draft's proposed 1 July 2026 — [Moneylife (search snippet; page 403)](https://moneylife.in/article/rbi-notifies-digital-fraud-compensation-rules-gives-banks-more-time-delays-rollout/80882.html)

**Scope / definitions**
- **Fraudulent EBT (4(15A)):** "an EBT executed by a third-party using the credentials obtained from the customer through fraudulent means". It also covers EBTs the customer approved "under coercion or duress" from the third party, and all unauthorised EBTs — [RBI notification](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543)
- **Unauthorised EBT (4(26B)):** "an EBT which is not authorised by a customer", including those caused by bank negligence or third-party breach. Third-party breach covers intermediaries such as TPAPs (UPI apps), payment aggregators, payment gateways and telecom providers — [RBI notification](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543)
- **Customer negligence (4(20C))** includes not protecting PIN/password/OTP, delayed reporting, ignoring specific bank warnings that a transaction is likely a scam, downloading malicious apps, and not updating contact details — [RBI notification](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543)
- The text has **no explicit inclusion or exclusion** of payments a customer voluntarily authorised after being deceived (e.g. fake-seller or investment scams) — [RBI notification](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543)

**Liability and timelines**
- Bank negligence: **zero liability** whether or not reported (76L). Third-party breach reported **within 5 calendar days**: zero liability (76M). Later reports follow the bank's board policy — [RBI notification](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543)
- Customer negligence: the customer bears the loss until they report it, *minus the portion eligible for compensation* (76N). The bank bears losses after reporting (76O). Banks may waive liability (76P) — [RBI notification](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543)
- The bank must acknowledge immediately with a complaint number (76I). It must resolve within its policy timeline, **not exceeding 45 calendar days domestic / 60 cross-border** (76Q). Reversals are value-dated to the original transaction date (76R). Credit-card shadow reversal within **5 calendar days** (76R). A rejection must state reasons and evidence (76S) — [RBI notification](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543)
- Coverage says the burden of proving customer liability is shifted to the bank — [Outlook Money](https://www.outlookmoney.com/amp/story/banking/who-pays-when-a-digital-fraud-takes-place-rbi-shifts-burden-of-proof-to-banks)

**Compensation (76T–76U)**
- Eligible: bona fide individuals, including sole proprietors, with **gross loss ≤ ₹50,000** from a fraud of the 76N type (customer negligence). Amount: **85% of net loss or ₹25,000, whichever is less**. **Once in a lifetime**. Only one joint-account holder can claim — [RBI notification](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543)
- Condition: the fraud must be reported **on NCRP or 1930 and to the bank within 5 calendar days**. The bank pays **within 5 calendar days of the customer's application** — [RBI notification](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543)
- Funding, domestic: RBI 65%, customer's bank 10%, beneficiary bank 10% (on losses below ₹29,412). On ₹29,412–₹50,000: RBI ₹19,118, each bank ₹2,941. Cross-border: RBI 65%, customer's bank 20% — [RBI notification](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543). Business Today reported that the customer's bank pays; this is consistent in that the bank disburses, but the cost is shared — [Business Today](https://www.businesstoday.in/personal-finance/news/story/rbis-new-digital-fraud-compensation-rules-from-january-2027-how-victims-can-recover-up-to-rs25000-539435-2026-06-26)
- Sunset: covers fraudulent EBTs occurring **up to one year from the effective date**. Banks keep records for 2 years after the scheme closes (76U) — [RBI notification](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543)
- The final rules dropped compensation for reports after 5 days, which the draft had allowed — [Moneylife (snippet)](https://moneylife.in/article/rbi-notifies-digital-fraud-compensation-rules-gives-banks-more-time-delays-rollout/80882.html)

**2017 circular (for comparison, still governs EBTs before 1 Jan 2027)**
- RBI/2017-18/15, **6 July 2017**, "Customer Protection – Limiting Liability of Customers in Unauthorised Electronic Banking Transactions":
  - zero liability if a third-party breach is reported within **3 working days**
  - limited liability of **₹5,000–₹25,000** depending on account type (or the transaction value, if lower) if reported in **4–7 working days**
  - beyond 7 working days, per the bank's board policy
  - shadow credit **within 10 working days**
  - resolution within **90 days**, otherwise the bank must compensate
  - in negligence cases the customer bears the full loss until reporting

  — [RBI circular](https://rbi.org.in/Scripts/NotificationUser.aspx?Id=11040)

### Inferences
- For a fraud on 18–31 Dec 2026, the 2017 rules apply (working days); from 1 Jan 2027 the new rules apply (calendar days). Rules in `rulebook.json` need `effective_from` dates and should be picked by **transaction date**, not report date.
- The 5-day clock is the product's most valuable deadline: missing it loses both third-party-breach zero liability and the compensation. The tracker should start it at the transaction time and remind the victim to report to **both** 1930/NCRP **and** the bank.
- Compensation is "eligible, subject to bank's bona fide assessment", not guaranteed, so the product must never promise it. A typical UPI scam where the victim entered their own UPI PIN after being deceived is likely argued as "customer negligence" (credential misuse), which is exactly the category 76T compensates. A pure APP scam (paying a fake seller) is not clearly covered.
- 85% cap arithmetic: ₹25,000 / 0.85 = ₹29,412, so for net losses at or above ₹29,412 the payout is the flat ₹25,000.

### Gaps
- No primary text found on whether PPI wallets and non-bank issuers are covered. The seven directions cover banks only.
- Whether "credentials obtained through fraudulent means" covers a victim who personally enters a UPI PIN to pay a scammer is not defined. No RBI FAQ was found yet.
- The exact text of paras 76A–76K (complaint channels and the bank's 24×7 reporting duty) was not extracted verbatim.

## 3. NPCI / UPI measures, mule detection, DoT (Sanchar Saathi, Chakshu, FRI)

### Takeaway
The fraud-prevention layer is maturing, with MuleHunter.AI (RBI), DoT's Financial Fraud Risk Indicator fed by Chakshu reports, and a Digital Payments Intelligence Platform in the works. None of these is a victim-facing restoration route. **I could not verify 2025–26 NPCI specifics** (UPI limits, in-app fraud reporting, "UPI Help") from primary sources in this pass.

### Cited Findings
- **MuleHunter.AI:** built by the Reserve Bank Innovation Hub and launched December 2024. It is reported as operational in 26 banks and expanding — [Business Today](https://www.businesstoday.in/personal-finance/news/story/upi-fraud-is-surging-heres-how-fintechs-and-regulators-are-fighting-back-522822-2026-03-28); [TaxGuru](https://taxguru.in/rbi/ai-tool-launched-to-detect-mule-accounts-used-in-cyber-fraud.html)
- A claim that MHA directed banks to integrate MuleHunter.AI by December 2026 comes only from a law blog and is **unconfirmed** — [LawSikho](https://lawsikho.com/blog/?p=6648)
- Private estimate: **5,24,121** suspected mule accounts flagged in March 2026 (mFilterIt; not an official figure) — [CXOToday](https://cxotoday.com/media-coverage/the-upi-shadow-economy-mfilterit-uncovers-5-24-lakh-mule-accounts-driving-organized-fraud/)
- **Financial Fraud Risk Indicator (FRI):** launched by DoT on **22 May 2025**. It rates mobile numbers Medium/High/Very High risk using NCRP data, DoT's **Chakshu** (Sanchar Saathi reporting facility) and bank inputs, and is shared with banks, UPI apps and FIs for real-time action — [DoT/Sanchar Saathi PDF](https://www.sancharsaathi.gov.in/SancharSaathiDocuments/ImportantDocuments/DoT%20Introduces%20Financial%20Fraud%20Risk%20Indicator%20(FRI)%20to%20strengthen%20Cyber%20Fraud%20Prevention.pdf); [Business Standard](https://www.business-standard.com/industry/news/dot-launches-financial-fraud-risk-indicator-to-aid-cybercrime-detection-125052101912_1.html)
- FRI impact: ₹660 crore of losses prevented in 6 months (PIB, Dec 2025); more than ₹5,000 crore within 15 months (later Ministry figure); methodology not published — [PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2207376); [Upstox](https://upstox.com/news/business-news/latest-updates/govt-s-fraud-risk-tool-prevents-suspected-cyber-fraud-transactions-worth-over-5-000-crore/article-200002/)
- A DoT–FIU-India MoU provides real-time sharing of FRI data — [Sanchar Saathi PDF](https://www.sancharsaathi.gov.in/SancharSaathiDocuments/ImportantDocuments/DoT%20and%20Financial%20Intelligence%20Unit-%20India%20Sign%20Landmark%20MoU%20to%20Combat%20Cyber%20Crimes%20and%20Financial%20Frauds.pdf)
- The SOP notes CFCFRMS connects police with banks and intermediaries in real time (Drishti: "85+ banks and payment intermediaries") — [Drishti IAS](https://www.drishtiias.com/daily-updates/daily-news-analysis/mhas-new-sop-on-cyber-financial-frauds)
- The Supreme Court directed RBI to circulate an SOP on temporary debit holds for accounts linked to cyber fraud ("digital arrest" case) — [Deccan Herald](https://www.deccanherald.com/amp/story/india/digital-arrest-scams-supreme-court-gives-rbi-four-weeks-to-adopt-sop-for-banks-newsalert-4098839)

### Inferences
- A victim-help product can add "report the scammer's number on Chakshu (sancharsaathi.gov.in)" as a secondary, non-urgent step after 1930, the NCRP and the bank. Chakshu reports feed FRI, which helps future victims, but Chakshu is not a money-recovery route.

### Gaps
- Not verified: current UPI per-transaction and daily limits, NPCI's in-app dispute/fraud flows, whether a "UPI Help" fraud-reporting feature exists in 2026, and NPCI circulars from 2025–26. These should be checked on npci.org.in before going into `rulebook.json`.
- No details found on RBI's Digital Payments Intelligence Platform go-live.

## 4. DPDP Act 2023 and what a non-government product may do

### Takeaway
The DPDP Rules were notified on **14 Nov 2025** with phased commencement. The core duties of a data fiduciary (notice, consent, security, breach reporting, retention, rights) start on **13 May 2027**, so they are not yet binding during a December 2026 demo. Data from fraud victims (bank details, transaction IDs) should still be treated as if they were. On a private product's legal limits, the SOP allows "a person on her behalf" to file an NCRP complaint, but I found **no authoritative source** on the limits for non-lawyers giving legal advice.

### Cited Findings
- DPDP Rules notified **14 November 2025** (PIB). Rules 1, 2 and 17–21 took effect immediately. Consent-manager provisions apply after 12 months (about Nov 2026). Rules 3, 5–16, 22 and 23 (notice, security safeguards, breach intimation, retention, fiduciary obligations, data principal rights) apply after **18 months, about 13 May 2027** — [PIB document](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf); [YourStory](https://yourstory.com/2025/11/digital-personal-data-protection-dpdp-rules-2025-rollout-over-18-months); [Mondaq/Khaitan](https://www.mondaq.com/india/privacy-protection/1707558/digital-personal-data-protection-rules-2025-highlights) (Khaitan gives 13 Nov as the notification date)
- The SPDI Rules 2011 continue to apply during the transition — [India Briefing](https://www.india-briefing.com/news/dpdp-rules-2025-india-data-protection-law-compliance-40769.html)
- NCRP complaint filing: "The complainant (victim or a person on her behalf) visits www.cybercrime.gov.in and registers … using her email and mobile number" — [SOP Para 6.1(a)](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- The SOP warns against "motivated or frivolous complaints". I4C "reserves the right to suspend the accounts noticed for abuse of the system" — [SOP Guiding Principles ii–iii](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- The SOP says a victim's details must never be shared with the suspect account holder — [SOP bank actions ii](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)

### Inferences
- Filing on someone's behalf is allowed for a *person*, but registration is tied to the complainant's own email and mobile number, and the abuse warnings point against automated bulk filing. Pre-filling fields for the victim to submit themselves (the current design) is the safest posture.
- Compensation and zero liability depend on the victim's own report to their bank and NCRP/1930 within 5 days, so the product should hand the victim the actions rather than act for them.
- Under DPDP, a future live version would be a data fiduciary. It would need a notice in plain language (and in Indian languages on request), purpose-limited consent, reasonable security safeguards, breach notification, and deletion after the purpose ends. The current demo's synthetic-only rule avoids this entirely.

### Gaps
- I did not find or verify sources on the Advocates Act 1961 / Bar Council limits on non-advocates giving legal advice, or on "cyber-recovery agent" scams that impersonate helpers. Both are relevant to wording such as "this is not legal advice", but they are **unsourced here**.
- No source found on whether a private app may integrate with NCRP or CFCFRMS. There appears to be no public API; only banks and police are "participating entities".
