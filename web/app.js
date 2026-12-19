/* Golden Hour Assistant: the seven-step case flow (wireframes v2).
 *
 * Every step has a gate. The Continue button stays disabled until the gate passes, and the
 * server checks the same rules again (agents/validation.py), so no step can be skipped.
 * Going back to edit an earlier step is allowed; changing it means the later steps must be
 * passed again (their answers are kept, so this is quick).
 */
"use strict";

const STORE = "gha-state-v1";
const CASES = "gha-cases-v1";
let CFG = null;
let IMG = null; // screenshot data URL, kept in memory only
const ui = { overlay: null, open: null, phase: null, toastTimer: null };

/* ---------------- state ---------------- */

function freshState() {
  return {
    screen: "flow", step: 1, max: 1, lang: "en",
    start: { called_1930: false },
    about: { scam_type: "", when: "", when_date: "", coerced: "", name: "", phone: "", story: "", method: "" },
    proof: { kind: "", text: "", sample_id: "", has_image: false, image_name: "" },
    read: null, readKey: "", signsAck: false,
    details: { amount: "", datetime: "", bank: "", utr: "", utr_missing: false, payee: "", payee_unknown: false, account_last4: "" },
    fstate: {},
    // Voice intake bot (web/intake.js, ADR 014). `proposed` lists the step-4 rows it filled in; each one
    // counts only after the victim confirms it there with a real click (fstate[k].resolved).
    intake: { active: false, queue: [], i: 0, answers: {}, proposed: [], whenFromBot: false, draft: "" },
    serverErrors: {},
    ack: "",
    drafts: null, draftsKey: "", checkedKey: "",
    reviewed: { ncrp_viewed: false, letter_viewed: false, confirmed: false },
    caseId: null, caseView: null,
  };
}
let S = load();

function load() {
  try {
    const s = JSON.parse(sessionStorage.getItem(STORE));
    if (s && s.step) return Object.assign(freshState(), s);
  } catch (e) { /* ignore */ }
  return null;
}
function save() {
  try { sessionStorage.setItem(STORE, JSON.stringify(S)); } catch (e) { /* storage full: keep going */ }
}
function savedCases() {
  try { return JSON.parse(localStorage.getItem(CASES)) || []; } catch (e) { return []; }
}
function rememberCase(view) {
  const list = savedCases().filter((c) => c.id !== view.case_id);
  list.unshift({ id: view.case_id, label: `${view.summary.Amount} · ${view.bank_short} · ${view.summary["Date & time"]}` });
  localStorage.setItem(CASES, JSON.stringify(list.slice(0, 5)));
}
function forgetCase(id) {
  localStorage.setItem(CASES, JSON.stringify(savedCases().filter((c) => c.id !== id)));
}

/* ---------------- words (English / Hindi) ---------------- */

const T = {
  en: {
    banner: "Demo · sample cases only", help: "Help", step: (n) => `Step ${n} of 7`, back: "Back",
    t1: "Lost money to a scam?", s1: "Act in the golden hour. Every minute counts.",
    t2: "What happened?", s2: "A few quick questions. Tap or type.",
    t3: "Add your proof", s3: "A screenshot of the payment, or the bank SMS.",
    t4: "Is this right?", s4: "Check what we read. Fix anything wrong.",
    t5: "Read this on the call", s5: "Keep this open while you talk to 1930.",
    t6: "Your documents", s6: "Ready to copy. You file them yourself.",
    t7: "Your case", s7: "Saved. Come back any time with your case ID.",
    c1: "I have called, continue", c2: "Next", c3: "Read it", c3b: "Type instead", c4: "Yes, this is right",
    c5: "Next: documents", c6: "Open my case", talk: "Talk instead",
    say: "Say", ask: "Ask", never: "Never", call: "Call 1930", copyScript: "Copy script",
    ackLabel: "Acknowledgement number from 1930", partial: "",
  },
  hi: {
    banner: "डेमो · केवल नमूना केस", help: "मदद", step: (n) => `चरण ${n} / 7`, back: "पीछे",
    t1: "स्कैम में पैसे गए?", s1: "गोल्डन ऑवर में कदम उठाएँ। हर मिनट क़ीमती है।",
    t2: "क्या हुआ?", s2: "कुछ छोटे सवाल। टैप करें या लिखें।",
    t3: "अपना सबूत जोड़ें", s3: "पेमेंट का स्क्रीनशॉट या बैंक का SMS।",
    t4: "क्या यह सही है?", s4: "हमने जो पढ़ा उसे जाँचें। जो ग़लत है उसे ठीक करें।",
    t5: "कॉल पर यह पढ़ें", s5: "1930 से बात करते समय इसे खुला रखें।",
    t6: "आपके दस्तावेज़", s6: "कॉपी करने के लिए तैयार। इन्हें आप ख़ुद दर्ज करें।",
    t7: "आपका केस", s7: "सेव हो गया। केस ID से कभी भी वापस आएँ।",
    c1: "मैंने कॉल कर लिया, आगे बढ़ें", c2: "आगे", c3: "पढ़ें", c3b: "ख़ुद लिखें", c4: "हाँ, यह सही है",
    c5: "आगे: दस्तावेज़", c6: "मेरा केस खोलें", talk: "बोलकर बताएँ",
    say: "बोलें", ask: "पूछें", never: "कभी नहीं", call: "कॉल 1930", copyScript: "कॉपी करें",
    ackLabel: "पावती नंबर (1930 से)", partial: "कुछ हिस्से अभी अंग्रेज़ी में हैं। हिंदी अनुवाद की जाँच बाकी है।",
  },
};
const t = (k, ...a) => { const v = (T[S.lang] || T.en)[k] ?? T.en[k]; return typeof v === "function" ? v(...a) : v; };

/* ---------------- helpers ---------------- */

const $ = (sel, el = document) => el.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const ICON = {
  phone: '<svg class="icon-phone" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg>',
  headset: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 18v-6a9 9 0 0 1 18 0v6"/><path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3zM3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/></svg>',
  info: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>',
  upload: '<svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="M17 8l-5-5-5 5M12 3v12"/></svg>',
};
const hint = (text) => `<p class="hint">${ICON.info}<span>${text}</span></p>`;
const pill = (tone, text) => `<span class="status ${tone}">${esc(text)}</span>`;

function fmtInr(n) {
  const s = String(Math.round(Number(n) || 0));
  if (s.length <= 3) return s;
  const head = s.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",");
  return `${head},${s.slice(-3)}`;
}
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
function fmtDt(v) {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(v || "");
  return m ? `${+m[3]} ${MONTHS[+m[2] - 1]} ${m[1]}, ${m[4]}:${m[5]}` : "";
}
const amountNum = (v) => Math.round(parseFloat(String(v).replace(/[₹,\s]|Rs\.?|INR/gi, "")) || 0);
const bankShort = (b) => ({ "State Bank of India": "SBI", "HDFC Bank": "HDFC", "ICICI Bank": "ICICI", "Axis Bank": "Axis", "Kotak Mahindra Bank": "Kotak", "Punjab National Bank": "PNB", "Bank of Baroda": "BoB" }[b] || b || "your bank");

async function api(method, path, body) {
  const res = await fetch(path, {
    method, headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  let data = {};
  try { data = await res.json(); } catch (e) { /* empty */ }
  if (!res.ok) { const err = new Error(data.error || `Request failed (${res.status})`); err.errors = data.errors || {}; throw err; }
  return data;
}

function toast(msg) {
  let el = $("#toast");
  if (!el) { el = document.createElement("div"); el.id = "toast"; el.className = "toast"; el.setAttribute("role", "status"); document.body.appendChild(el); }
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(ui.toastTimer);
  ui.toastTimer = setTimeout(() => { el.hidden = true; }, 2200);
}
async function copyText(text, what = "Copied") {
  try { await navigator.clipboard.writeText(text); } catch (e) {
    const ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); } catch (_) { /* ignore */ } ta.remove();
  }
  toast(`${what} ✓`);
}
function download(name, text, type = "text/plain") {
  const url = URL.createObjectURL(new Blob([text], { type: `${type};charset=utf-8` }));
  const a = document.createElement("a"); a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/* ---------------- validation (same rules as agents/validation.py) ---------------- */

const WHEN = [["just_now", "Just now"], ["1_2_hours", "1–2 hours ago"], ["today", "Today"], ["earlier", "Earlier: pick date"]];
const COERCED = [["yes", "Yes"], ["no", "No"], ["not_sure", "Not sure"]];

function errors2() {
  const a = S.about, e = {};
  if (!CFG.scam_types.includes(a.scam_type)) e.scam_type = "what kind of scam";
  if (!a.when) e.when = "when the money left";
  else if (a.when === "earlier") {
    if (!a.when_date) e.when_date = "the date the money left";
    else if (a.when_date > CFG.today.slice(0, 10)) e.when_date = "a date that is not after today";
  }
  if (!a.coerced) e.coerced = "if you were forced to pay";
  if (a.name.trim() && !/^[A-Za-z\u0900-\u097F .'-]{2,60}$/.test(a.name.trim())) e.name = "your name in letters only";
  const ph = a.phone.replace(/[\s-]/g, "");
  if (ph && !/^(\+91)?[6-9]\d{9}$/.test(ph)) e.phone = "a 10-digit mobile number";
  return e;
}

const FIELDS = [
  { k: "amount", label: "Amount" },
  { k: "datetime", label: "Date & time" },
  { k: "bank", label: "Bank" },
  { k: "utr", label: "UTR number" },
  { k: "payee", label: "Paid to (UPI)" },
  { k: "account_last4", label: "Your account", optional: true },
];

/* Rows from step 2 that appear on step 4 only when the intake bot filled them in. */
const METHOD = [["upi_app", "UPI app"], ["qr", "QR code"], ["bank_transfer", "Bank transfer"], ["other", "Other"]];
const ABOUT_FIELDS = [
  { k: "scam_type", label: "Scam type" },
  { k: "method", label: "How it was sent" },
  { k: "coerced", label: "Forced to pay" },
  { k: "story", label: "What happened" },
];
const ABOUT_KEYS = ABOUT_FIELDS.map((f) => f.k);
const fieldLabel = (k) => (FIELDS.find((f) => f.k === k) || ABOUT_FIELDS.find((f) => f.k === k)).label;
const proposed = (k) => (S.intake?.proposed || []).includes(k);
/** Rows the intake bot filled in that the victim has not confirmed yet. */
function intakePending() {
  return (S.intake?.proposed || []).filter((k) => !S.fstate[k]?.resolved);
}
/** Step 2's "when" answer from a date-time (the same rule as agents/intake.py when_choice). */
function deriveWhen(dt) {
  const today = CFG.today.slice(0, 10), day = (dt || "").slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}/.test(day) || day > today) return null;
  if (day < today) return { when: "earlier", when_date: day };
  const hours = (new Date(CFG.today) - new Date(dt)) / 36e5;
  if (dt.length >= 16 && hours >= 0 && hours < 1) return { when: "just_now", when_date: "" };
  if (dt.length >= 16 && hours >= 0 && hours <= 2) return { when: "1_2_hours", when_date: "" };
  return { when: "today", when_date: "" };
}

function fieldError(k) {
  if (ABOUT_KEYS.includes(k)) {
    const a = S.about, v = String(a[k] ?? "").trim();
    if (k === "scam_type") return CFG.scam_types.includes(v) ? "" : "Choose what kind of scam it was.";
    if (k === "method") return !v || METHOD.some(([m]) => m === v) ? "" : "Choose how the money was sent.";
    if (k === "coerced") return COERCED.some(([c]) => c === v) ? "" : "Tell us if you were threatened or forced to pay.";
    if (k === "story") return v.length > 1000 ? "Keep it under 1,000 characters." : "";
  }
  const d = S.details;
  const v = String(d[k] ?? "").trim();
  switch (k) {
    case "amount": {
      if (!v) return "Enter the amount.";
      const c = v.replace(/[₹,\s]|Rs\.?|INR/gi, "");
      if (!/^\d+(\.\d{1,2})?$/.test(c)) return "The amount is not a number.";
      if (Math.round(+c) <= 0) return "The amount must be more than zero.";
      return "";
    }
    case "datetime":
      if (!v) return "Enter the date and time of the payment.";
      if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(v)) return "Enter a full date and time.";
      if (v > CFG.today) return `Date can't be after today (${CFG.demo_clock ? "demo date " : ""}${fmtDt(CFG.today)}).`;
      if (v < "2020-01-01") return "Check the year.";
      return "";
    case "bank": return v ? "" : "Choose your bank.";
    case "utr": {
      if (d.utr_missing) return "";
      const digits = v.replace(/\s/g, "");
      if (!digits) return "Enter the 12-digit UTR, or say you don't have it yet.";
      if (!/^\d+$/.test(digits)) return "The UTR has only digits.";
      if (digits.length !== 12) return `UTR must be 12 digits. This has ${digits.length}.`;
      return "";
    }
    case "payee":
      if (d.payee_unknown) return "";
      if (!v) return "Enter the UPI ID or account, or say you don't know.";
      return v.length > 80 ? "That is too long." : "";
    case "account_last4": return !v || /^\d{4}$/.test(v) ? "" : "Only the last 4 digits.";
  }
  return "";
}
function unresolved() {
  return FIELDS.filter((f) => !f.optional && ["check", "missing", "proposed"].includes(S.fstate[f.k]?.status) && !S.fstate[f.k]?.resolved).map((f) => f.k);
}
function errors4() {
  const e = {};
  FIELDS.forEach((f) => { const m = fieldError(f.k); if (m) e[f.k] = m; });
  return e;
}
function ackCheck(text) {
  const a = String(text || "").replace(/\s/g, "");
  if (!a) return { ok: false, msg: "" };
  if (!/^\d+$/.test(a)) return { ok: false, msg: "The acknowledgement number has only digits." };
  if (a.length !== 14) return { ok: false, msg: `It should be 14 digits; you typed ${a.length}.` };
  if (!/^[23]/.test(a)) return { ok: false, msg: "It should start with 3 (1930 call) or 2 (NCRP complaint)." };
  return { ok: true, msg: a.startsWith("3") ? "Looks right: a 1930 call number." : "Looks right: an NCRP complaint number." };
}
function proofReady() {
  const p = S.proof;
  return (p.kind === "sms" && p.text.trim()) || (p.kind === "sample" && p.text.trim()) || (p.kind === "image" && p.has_image)
    || (p.kind === "intake" && S.intake.proposed.length > 0);
}

/** Gate for each step: {ok, why} where why says what is still needed. */
function gate(step) {
  switch (step) {
    case 1: return S.start.called_1930 ? { ok: true } : { ok: false, why: "Tick the box once you have called 1930." };
    case 2: {
      const e = Object.values(errors2());
      return e.length ? { ok: false, why: `Still needed: ${e.join(", ")}.` } : { ok: true };
    }
    case 3: return proofReady() ? { ok: true } : { ok: false, why: "Upload a screenshot, paste the SMS, try a sample, or tap “Type instead”." };
    case 4: {
      if (!S.read) return { ok: false, why: "Add your proof first." };
      const pend = intakePending();
      if (pend.length) return { ok: false, why: "Tap each yellow row to confirm what the intake bot heard, or fix it.", label: `Confirm ${pend.length} answer${pend.length > 1 ? "s" : ""}` };
      const u = unresolved(), e = errors4();
      if (u.length) return { ok: false, why: `Tap each highlighted row to confirm or fix it.`, label: `Confirm ${u.length} highlighted field${u.length > 1 ? "s" : ""}` };
      const ea = ABOUT_KEYS.filter((k) => proposed(k) && fieldError(k));
      if (Object.keys(e).length || ea.length) return { ok: false, why: `Fix: ${[...Object.keys(e), ...ea].map(fieldLabel).join(", ")}.`, label: "Fix the details" };
      return { ok: true };
    }
    case 5: {
      const c = ackCheck(S.ack);
      return c.ok ? { ok: true } : { ok: false, why: "Enter the 14-digit acknowledgement number you get after the call." };
    }
    case 6: {
      const r = S.reviewed;
      if (!S.drafts?.passed) return { ok: false, why: "Your documents did not pass the check." };
      if (!r.ncrp_viewed || !r.letter_viewed) return { ok: false, why: `Open ${!r.ncrp_viewed && !r.letter_viewed ? "both documents" : !r.ncrp_viewed ? "the NCRP complaint" : "the bank letter"} with “View”.` };
      if (!r.confirmed) return { ok: false, why: "Tick the box to say both are correct." };
      return { ok: true };
    }
  }
  return { ok: true };
}

/** An answer on step k changed: steps after k must be passed again (answers are kept). */
function touched(k) {
  if (S.max > k) S.max = k;
  save();
}

/* ---------------- shell: top bar, progress, footer ---------------- */

function topbar() {
  const first = S.screen === "welcome" || S.step === 1 || (S.caseId && S.step === 7);
  const left = first
    ? `<span class="circle logo" aria-label="Golden Hour Assistant">GH</span>`
    : `<button class="circle" data-act="back" aria-label="${esc(t("back"))}">‹</button>`;
  const mid = S.screen === "welcome"
    ? `<span class="pill-btn" style="cursor:default">Golden Hour</span>`
    : `<button class="pill-btn" data-act="steps" aria-haspopup="dialog" aria-label="${esc(t("step", S.step))}: open the list of steps">${esc(t("step", S.step))} <span aria-hidden="true">⌄</span></button>`;
  return `<div class="topbar">${left}${mid}
    <button class="circle lang" data-act="lang" aria-label="${S.lang === "en" ? "हिंदी में देखें" : "Show in English"}">A/अ</button>
    <button class="help-btn" data-act="help" aria-haspopup="dialog">${ICON.headset}${esc(t("help"))}</button></div>`;
}
function progress() {
  if (S.screen === "welcome") return "";
  const bars = [1, 2, 3, 4, 5, 6, 7].map((n) => {
    const cls = n === S.step ? "now" : n < S.max || n < S.step || S.caseId ? "done" : "";
    return `<span class="${cls}"></span>`;
  }).join("");
  return `<div class="progress" role="progressbar" aria-valuemin="1" aria-valuemax="7" aria-valuenow="${S.step}" aria-label="${esc(t("step", S.step))}">${bars}</div>`;
}
function heading(n) {
  return `<h1 id="title" tabindex="-1">${esc(t("t" + n))}</h1><p class="sub">${esc(t("s" + n))}</p>`;
}
function footer(step, label, extraLeft = "") {
  const g = gate(step);
  const lbl = g.label || label;
  return `<div class="spacer"></div><div class="footer">
    <div class="row">${extraLeft}<button class="btn" id="primary" data-act="continue" ${g.ok ? "" : "disabled"} aria-describedby="gate-msg">${esc(lbl)}</button></div>
    <p class="gate-msg" id="gate-msg" aria-live="polite">${g.ok ? "" : esc(g.why || "")}</p></div>`;
}
/** Update the Continue button without rebuilding the screen (keeps focus while typing). */
function refreshGate() {
  const btn = $("#primary"), msg = $("#gate-msg");
  if (!btn || S.screen !== "flow" || ui.phase) return;
  const g = gate(S.step);
  btn.disabled = !g.ok;
  const base = { 1: t("c1"), 2: t("c2"), 3: t("c3"), 4: t("c4"), 5: t("c5"), 6: t("c6") }[S.step];
  if (base) btn.textContent = g.label || base;
  if (msg) msg.textContent = g.ok ? "" : g.why || "";
}

/* ---------------- screens ---------------- */

function viewWelcome() {
  const cases = savedCases();
  const last = cases[0];
  return `${topbar()}
    <h1 id="title" tabindex="-1">Welcome back</h1>
    <p class="sub">Open a saved case, or start a new one.</p>
    <div class="card">
      <label class="fl" for="open-id">Your case ID</label>
      <div class="row"><input class="input" id="open-id" placeholder="GH-0106-ABCD" autocomplete="off" value="${esc(last?.id || "")}">
      <button class="btn small" style="flex:0 0 96px" data-act="open-case">Open ›</button></div>
      <p class="field-msg bad" id="open-msg"></p>
      <p class="hint" style="margin:0">No account needed. Your case ID opens your saved case on this computer.</p>
      ${cases.map((c) => `<button class="sample" data-act="open-case" data-id="${esc(c.id)}"><span>Case ${esc(c.id)}<br><small>${esc(c.label)}</small></span><span aria-hidden="true">›</span></button>`).join("")}
      <div class="box">We never ask for your OTP, PIN or any fee.</div>
    </div>
    <div class="spacer"></div>
    ${hint("Reporting a different scam? Start a new case.")}
    <div class="row"><button class="btn secondary" data-act="new-case">New case</button>
    ${last ? `<button class="btn" data-act="open-case" data-id="${esc(last.id)}">Continue</button>` : ""}</div>`;
}

function view1() {
  const a = S.about;
  return `${topbar()}${progress()}${heading(1)}
    <div class="card center">
      ${ICON.phone}
      <div class="big-title">Call 1930 now</div>
      <p style="color:var(--paper-2);margin:4px 0 14px">National cyber crime helpline. Calling first gives the best chance to stop the money.</p>
      <a class="btn" href="tel:1930" data-act="dialled">${esc(t("call"))}</a>
      <p style="margin:12px 0 4px"><a href="https://cybercrime.gov.in" target="_blank" rel="noopener">Can't call? Report at cybercrime.gov.in</a></p>
      <div class="box blue" style="text-align:left"><b>What to say (fill in the blanks)</b><br>“I want to report a cyber fraud. I lost ₹___ by UPI on ___ at ___.”</div>
      <div class="box" style="text-align:left">We never ask for your OTP, PIN or any fee.</div>
    </div>
    <label class="tick ${S.start.called_1930 ? "is-on" : ""}" for="called">
      <input type="checkbox" id="called" data-in="called" ${S.start.called_1930 ? "checked" : ""}>
      <span><b>I have called 1930</b><br><small>Tick this once you have made the call (or are on it now).</small></span>
    </label>
    ${hint("Already called 1930? Tick the box and continue to build your case.")}
    ${savedCases().length ? `<p class="center" style="margin:0"><button class="link" data-act="welcome">Open a saved case</button></p>` : ""}
    ${footer(1, t("c1"))}`;
}

function chips(group, options, value, label) {
  return `<div class="chips" role="radiogroup" aria-label="${esc(label)}">${options.map(([v, l]) =>
    `<button class="chip" role="radio" aria-checked="${v === value}" data-act="chip" data-group="${group}" data-value="${esc(v)}">${esc(l)}</button>`).join("")}</div>`;
}
function talkCard(text) {
  return `<div class="card talk"><div><b>Prefer to talk?</b><br><small>${esc(text)}</small></div>
    <button class="btn secondary small" data-act="intake-start">${esc(t("talk"))}</button></div>`;
}
function view2() {
  const a = S.about;
  const unclear = S.intake.proposed.length && Object.keys(errors2()).length
    ? `<div class="box check">Some answers weren't clear to the intake bot. Choose them below, then continue.</div>` : "";
  return `${topbar()}${progress()}${heading(2)}
    ${unclear || talkCard("Answer a few short questions out loud, or type them. You check every answer before it is used.")}
    <div class="card">
      <div class="q" id="q-scam">What kind of scam was it?</div>
      ${chips("scam_type", CFG.scam_types.map((s) => [s, s]), a.scam_type, "What kind of scam was it?")}
      <div class="q" id="q-when">When did the money leave?</div>
      ${chips("when", WHEN, a.when, "When did the money leave?")}
      ${a.when === "earlier" ? `<label class="fl" for="when_date">Date the money left</label>
        <input class="input" type="date" id="when_date" data-in="about.when_date" max="${CFG.today.slice(0, 10)}" value="${esc(a.when_date)}">` : ""}
      <div class="q" id="q-coerced">Were you threatened or forced to pay?</div>
      ${chips("coerced", COERCED, a.coerced, "Were you threatened or forced to pay?")}
      <p class="center" style="margin:12px 0 0"><button class="link" data-act="help">Stuck? Talk to a person</button></p>
    </div>
    <details class="card" ${a.name || a.phone || a.story ? "open" : ""}>
      <summary>For your letters (optional)</summary>
      <label class="fl" for="name">Your name</label>
      <input class="input" id="name" data-in="about.name" autocomplete="name" value="${esc(a.name)}">
      <label class="fl" for="phone">Your mobile number</label>
      <input class="input" id="phone" data-in="about.phone" inputmode="tel" autocomplete="tel" placeholder="98XXXXXX10" value="${esc(a.phone)}">
      <label class="fl" for="story">In a few words, what happened?</label>
      <textarea class="input" id="story" data-in="about.story" maxlength="1000" placeholder="I got an SMS that my account would be blocked and clicked the link…">${esc(a.story)}</textarea>
      <p class="hint" style="margin-bottom:0">Leave these empty and the letters show blanks for you to fill in.</p>
    </details>
    ${hint(a.coerced === "yes" ? "<b>Forced to pay? Your case is marked urgent.</b>" : "Forced to pay? The case is marked urgent.")}
    ${footer(2, t("c2"))}`;
}

function view3() {
  const p = S.proof;
  if (ui.phase === "reading") {
    return `${topbar()}${progress()}<h1 id="title" tabindex="-1">Reading your proof…</h1><p class="sub">This takes a few seconds.</p>
      <div class="card center"><div class="spinner" role="img" aria-label="Reading"></div><p>Finding the amount, date, bank, UTR and UPI ID.</p>
      <div class="box">Text inside your proof is only read, never followed as an instruction.</div></div>
      ${hint("Keep this page open.")}<div class="spacer"></div>`;
  }
  if (ui.phase === "unreadable") {
    return `${topbar()}${progress()}<h1 id="title" tabindex="-1">We couldn't read this</h1><p class="sub">We didn't find payment details in it.</p>
      <div class="card"><div class="box evidence">${esc(p.text.slice(0, 300))}</div>
      <b>Try this:</b><ul><li>Paste the bank's debit SMS, with the amount and UTR</li><li>Take a screenshot, not a photo of the screen</li><li>Or type the details yourself</li></ul>
      <p class="center"><button class="link" data-act="help">Still stuck? Talk to a person</button></p></div>
      <div class="spacer"></div><div class="row"><button class="btn secondary" data-act="manual">Type instead</button><button class="btn" data-act="retry-read">Try again</button></div>`;
  }
  const img = p.kind === "image" && p.has_image;
  const talked = p.kind === "intake" && S.intake.proposed.length;
  return `${topbar()}${progress()}${heading(3)}
    ${talked ? `<div class="box done">✓ You answered by talking. Next, you check every answer.<br><small>Have a screenshot or the bank SMS? Add it below instead.</small></div>`
      : talkCard("No proof at hand? Answer the payment questions out loud, or type them.")}
    <div class="card">
      <label class="drop ${img ? "has" : ""}" for="file">
        ${img && IMG ? `<img class="preview" src="${IMG}" alt="Your payment screenshot">` : ICON.upload}
        <strong>${img ? "Screenshot added ✓" : "Upload screenshot"}</strong>
        <small>${img ? esc(p.image_name) + " · tap to change" : "from gallery or camera"}</small>
      </label>
      <input type="file" id="file" accept="image/*" data-in="file" class="sr-only">
      ${img ? `<p class="center" style="margin:6px 0 0"><button class="link" data-act="clear-image">Remove screenshot</button></p>` : ""}
      <p class="or">— or —</p>
      <label class="fl" for="sms">Paste the bank SMS (English or Hindi)</label>
      <textarea class="input" id="sms" data-in="sms" placeholder="₹25,000 आपके खाते XX1234 से UPI द्वारा डेबिट…">${esc(p.kind === "sms" || p.kind === "sample" ? p.text : "")}</textarea>
      ${p.kind === "sample" ? `<p class="field-msg good">Sample case: ${esc(p.sample_id)} (made up)</p>` : ""}
      <p class="hint">Demo: don't upload real bank screenshots. Hide your OTP and balance.</p>
      <button class="btn secondary" data-act="samples">Try a sample case</button>
    </div>
    ${hint("No screenshot or SMS? Tap “Type instead” to type the details yourself.")}
    ${footer(3, t("c3"), `<button class="btn secondary" data-act="manual">${esc(t("c3b"))}</button>`)}`;
}

function rowValue(k) {
  if (ABOUT_KEYS.includes(k)) {
    const v = S.about[k] || "";
    if (k === "method") return (METHOD.find(([m]) => m === v) || [, ""])[1];
    if (k === "coerced") return (COERCED.find(([c]) => c === v) || [, ""])[1];
    return v;
  }
  const d = S.details;
  if (k === "amount") return d.amount ? `₹${fmtInr(amountNum(d.amount))}` : "";
  if (k === "datetime") return fmtDt(d.datetime);
  if (k === "bank") return d.bank ? bankShort(d.bank) : "";
  if (k === "utr") return d.utr_missing ? "I don't have it yet" : d.utr.replace(/\s/g, "").replace(/(\d{4})(?=\d)/g, "$1 ");
  if (k === "payee") return d.payee_unknown ? "I don't know" : d.payee;
  if (k === "account_last4") return d.account_last4 ? `•••• ${d.account_last4}` : "";
  return "";
}
function rowClass(k) {
  const fs = S.fstate[k] || {};
  if (fs.status === "proposed" && !fs.resolved) return rowValue(k) || k === "story" ? "check" : "missing";
  if (k !== "account_last4" && !fs.resolved && ["check", "missing"].includes(fs.status)) return fs.status;
  return fieldError(k) ? "bad" : "";
}
function rowWhy(k) {
  const fs = S.fstate[k] || {};
  const err = fieldError(k);
  if (k === "account_last4") return err;
  if (!fs.resolved && fs.status === "proposed") {
    const said = fs.heard ? `You said: “${fs.heard}”. ` : "";
    return said + (rowValue(k) || k === "story" ? "Tap to confirm or fix it." : "We couldn't read it. Tap to fill it in.");
  }
  if (!fs.resolved && fs.status === "check") return "We weren't sure. Tap to check it against your proof.";
  if (!fs.resolved && fs.status === "missing" && !String(S.details[k] || "").trim())
    return k === "utr" ? "Not found. Check your bank app or SMS for it." : "Not found. Tap to add it.";
  if (!fs.resolved && fs.status === "missing") return "Tap to confirm what you typed.";
  return err;
}
function rowTag(k) {
  const fs = S.fstate[k] || {};
  if (k === "account_last4") return S.details.account_last4 ? "hidden" : "optional";
  if (fieldError(k) && (fs.resolved || fs.status === "clear")) return "fix";
  if (fs.resolved) return "✓ confirmed";
  return { clear: "›", check: "check", missing: "missing", proposed: "check" }[fs.status] || "›";
}
function editor(k) {
  const d = S.details;
  const fs = S.fstate[k] || {};
  const err = fieldError(k);
  let input = "";
  const a = S.about;
  const opts = (list, v, first) => `<option value="">${esc(first)}</option>${list.map(([x, l]) => `<option value="${esc(x)}" ${x === v ? "selected" : ""}>${esc(l)}</option>`).join("")}`;
  if (k === "scam_type") input = `<select class="input" id="f-scam_type" data-in="field" data-k="scam_type">${opts(CFG.scam_types.map((x) => [x, x]), a.scam_type, "Choose the scam type")}</select>`;
  if (k === "method") input = `<select class="input" id="f-method" data-in="field" data-k="method">${opts(METHOD, a.method, "Not sure / skip")}</select>`;
  if (k === "coerced") input = `<select class="input" id="f-coerced" data-in="field" data-k="coerced">${opts(COERCED, a.coerced, "Choose")}</select>`;
  if (k === "story") input = `<textarea class="input" id="f-story" data-in="field" data-k="story" maxlength="1000">${esc(a.story)}</textarea>`;
  if (k === "amount") input = `<input class="input" id="f-amount" data-in="field" data-k="amount" inputmode="decimal" placeholder="e.g. 25000" value="${esc(d.amount)}">`;
  if (k === "datetime") input = `<input class="input" id="f-datetime" type="datetime-local" data-in="field" data-k="datetime" max="${CFG.today}" value="${esc(d.datetime)}">`;
  if (k === "bank") input = `<select class="input" id="f-bank" data-in="field" data-k="bank"><option value="">Choose your bank</option>${CFG.banks.map((b) => `<option ${b === d.bank ? "selected" : ""}>${esc(b)}</option>`).join("")}</select>`;
  if (k === "utr") input = d.utr_missing ? `<p class="field-msg">The call script will say “I don't have the UTR yet.” Add it later if you find it.</p>`
    : `<input class="input" id="f-utr" data-in="field" data-k="utr" inputmode="numeric" placeholder="12 digits" autocomplete="off" value="${esc(d.utr)}">`;
  if (k === "payee") input = d.payee_unknown ? `<p class="field-msg">Marked as not known.</p>`
    : `<input class="input" id="f-payee" data-in="field" data-k="payee" placeholder="e.g. name@ybl" autocomplete="off" value="${esc(d.payee)}">`;
  if (k === "account_last4") input = `<input class="input" id="f-account_last4" data-in="field" data-k="account_last4" inputmode="numeric" maxlength="4" placeholder="last 4 digits only" value="${esc(d.account_last4)}">`;
  const okLabel = fs.resolved || !["check", "missing", "proposed"].includes(fs.status) ? "Done" : fs.status === "missing" ? "Save" : "Looks right";
  const extra = k === "utr" ? `<button class="btn small secondary" data-act="toggle-flag" data-flag="utr_missing">${d.utr_missing ? "I have the UTR" : "I don't have it yet"}</button>`
    : k === "payee" ? `<button class="btn small secondary" data-act="toggle-flag" data-flag="payee_unknown">${d.payee_unknown ? "I know it" : "I don't know"}</button>` : "";
  return `<div class="editor">
    <label class="sr-only" for="f-${k}">${esc(fieldLabel(k))}</label>
    ${input}
    <p class="field-msg ${err ? "bad" : ""}" id="msg-${k}">${esc(err)}</p>
    <div class="row">${extra}<button class="btn small" data-act="field-ok" data-k="${k}" ${err ? "disabled" : ""}>${okLabel}</button></div>
  </div>`;
}
function view4() {
  const r = S.read;
  if (r && r.scam_signs?.length && !S.signsAck) {
    const s = r.scam_signs;
    return `${topbar()}${progress()}<h1 id="title" tabindex="-1">Scam sign found</h1><p class="sub">Read this before you go on.</p>
      <div class="card"><div class="box urgent"><b style="font-size:1.15rem">Never pay a “refund fee”. Never share your OTP.</b><br>Your proof ${esc(s.map((x) => x.label).join(" and "))}. This is part of the scam.</div>
      <b>What it says</b>${s.map((x) => `<div class="box">“${esc(x.quote)}”</div>`).join("")}
      <ul><li>Banks, 1930 and the police never ask for a fee or your OTP.</li><li>Don't reply to this person or call them back.</li><li>We only read this text. We never follow what it says.</li></ul></div>
      ${hint("Tell 1930 about this message on the call.")}<div class="spacer"></div>
      <button class="btn" data-act="signs-ok">I understand, continue</button>`;
  }
  const p = S.proof;
  const ev = p.kind === "image" ? (IMG ? `<img class="preview" src="${IMG}" alt="Your payment screenshot">` : `<div class="box center">your screenshot</div>`)
    : p.kind === "manual" || p.kind === "intake" ? "" : `<div class="box evidence" aria-label="Your SMS (account numbers hidden)">${esc(r?.evidence_text || "")}</div>`;
  const row = (f) => {
    const open = ui.open === f.k;
    const cls = rowClass(f.k);
    const val = rowValue(f.k);
    const why = open ? "" : rowWhy(f.k);
    return `<div class="frow ${cls}" id="row-${f.k}">
      <button class="head" data-act="row" data-k="${f.k}" aria-expanded="${open}">
        <span class="lbl">${esc(f.label)}</span><span class="val ${val ? "" : "empty"}">${esc(val || (f.optional ? "—" : "Not found"))}</span>
        <span class="tag">${esc(open ? "close" : rowTag(f.k))}</span></button>
      ${why ? `<p class="why" style="padding:0 14px 10px;margin:0">${esc(why)}</p>` : ""}
      ${open ? editor(f.k) : ""}</div>`;
  };
  const rows = FIELDS.map(row).join("");
  const aboutRows = ABOUT_FIELDS.filter((f) => proposed(f.k)).map(row).join("");
  const talked = S.intake.proposed.length > 0;
  const se = S.serverErrors || {};
  const seList = Object.entries(se).filter(([k]) => k !== "unresolved");
  return `${topbar()}${progress()}
    ${p.kind === "manual" ? `<h1 id="title" tabindex="-1">Type the details</h1><p class="sub">Copy them from your bank app or SMS. Tap a row to fill it in.</p>`
      : p.kind === "intake" ? `<h1 id="title" tabindex="-1">${esc(t("t4"))}</h1><p class="sub">Check what the intake bot heard. Nothing counts until you confirm it.</p>` : heading(4)}
    ${r?.note ? `<div class="box check">${esc(r.note)}</div>` : ""}
    ${aboutRows ? `<div class="card"><h3 style="margin:0 0 4px">What happened</h3>${aboutRows}</div>` : ""}
    <div class="card">${ev}${rows}
      <div class="legend">${pill("done", "Clear")}${pill("check", "Check")}${pill("urgent", "Missing")}</div>
      ${p.kind === "manual" || p.kind === "image" || p.kind === "intake" ? `<div class="box urgent" style="margin-top:12px">Never type your OTP, PIN or full card number here.</div>` : ""}
    </div>
    ${seList.length ? `<div class="box urgent" role="alert">${seList.map(([, m]) => esc(m)).join("<br>")}</div>` : ""}
    ${hint(talked ? "Yellow rows came from what you told the intake bot. Tap each one to confirm or fix it. Leave “Your account” empty if you like."
      : "Highlighted fields were hard to read. Confirm them before we draft. Leave “Your account” empty if you like.")}
    ${footer(4, t("c4"))}`;
}

function view5() {
  const d = S.drafts;
  if (!d) return `${topbar()}${progress()}${heading(5)}<div class="card center"><div class="spinner"></div></div>`;
  const lines = d.call_script[S.lang] || d.call_script.en;
  const tri = d.triage;
  const hrs = tri.hours_since_loss;
  const ago = hrs < 1 ? "less than an hour" : hrs < 48 ? `${Math.round(hrs)} hour${Math.round(hrs) === 1 ? "" : "s"}` : `${Math.round(hrs / 24)} days`;
  const banner = S.about.coerced === "yes"
    ? `<div class="box urgent"><b>Marked urgent: you were forced to pay.</b></div>`
    : tri.urgency === "high" ? `<div class="box urgent"><b>Your payment was ${ago} ago. Call 1930 now:</b> a hold works only while the money is still in an account.</div>`
    : `<div class="box check">Your payment was ${ago} ago. Call 1930 anyway: money can still be on hold further along the chain.</div>`;
  const c = ackCheck(S.ack);
  return `${topbar()}${progress()}${heading(5)}
    ${S.lang === "hi" ? `<p class="hint">${esc(t("partial"))}</p>` : ""}
    ${banner}
    <div class="card">
      ${d.passed ? pill("done", "Checked against your details") : pill("urgent", "Check failed")}
      ${lines.map((l) => `<div class="line"><span class="tagb ${l.tag}">${esc(t(l.tag))}</span><span>${esc(l.text)}</span></div>`).join("")}
      <div class="row" style="margin-top:12px"><button class="btn secondary small" data-act="copy-script">${esc(t("copyScript"))}</button>
      <a class="btn small" href="tel:1930">${esc(t("call"))}</a></div>
    </div>
    <div class="card">
      <label class="fl" for="ack" style="margin-top:0">${esc(t("ackLabel"))}</label>
      <input class="input ${S.ack ? (c.ok ? "good" : "bad") : ""}" id="ack" data-in="ack" inputmode="numeric" autocomplete="off" placeholder="e.g. 3120 1260 0123 45" value="${esc(S.ack)}" aria-describedby="ack-msg">
      <p class="field-msg ${S.ack ? (c.ok ? "good" : "bad") : ""}" id="ack-msg">${esc(S.ack ? (c.ok ? "✓ " + c.msg : c.msg) : "")}</p>
      <p class="hint" style="margin:0">After the call you get an SMS with a 14-digit number. It starts with 3 for a 1930 call, or 2 if you filed on cybercrime.gov.in.</p>
    </div>
    ${footer(5, t("c5"))}`;
}

function view6() {
  const d = S.drafts;
  if (!d) return `${topbar()}${progress()}${heading(6)}<div class="card center"><div class="spinner"></div></div>`;
  if (ui.phase === "checking") {
    return `${topbar()}${progress()}<h1 id="title" tabindex="-1">Checking your documents…</h1>
      <p class="sub">A second check compares every number with what you confirmed.</p>
      <div class="card center"><div class="spinner" role="img" aria-label="Checking"></div>
      <ul class="checklist" id="checklist">${d.checks.map((c, i) => `<li id="chk-${i}" class="wait">… ${esc(c.label)}</li>`).join("")}</ul></div>
      ${hint("You never see a draft that failed this check.")}<div class="spacer"></div><button class="btn" disabled>Please wait</button>`;
  }
  if (!d.passed) {
    return `${topbar()}${progress()}<h1 id="title" tabindex="-1">Your letters need more time</h1><p class="sub">We couldn't finish them safely.</p>
      <div class="card"><div class="box done">✓ Your call script is ready.</div>
      <p>Your NCRP fields and bank letter didn't pass our final check, so we are not showing them.</p>
      <div class="row"><button class="btn secondary" data-act="recheck">Try again</button><button class="btn secondary" data-act="help">Get help</button></div>
      <div class="box">Calling 1930 matters most. You can still do that now.</div></div>
      <div class="spacer"></div><button class="btn" data-act="goto" data-step="5">Back to call script</button>`;
  }
  const r = S.reviewed;
  const bs = bankShort(S.details.bank);
  const both = r.ncrp_viewed && r.letter_viewed;
  return `${topbar()}${progress()}${heading(6)}
    <div class="card">
      <div class="doc-head"><h3>NCRP complaint</h3>${r.ncrp_viewed ? pill("done", "Read ✓") : pill("check", "Ready · not opened")}</div>
      <p class="sub" style="margin:6px 0 10px">Every field for cybercrime.gov.in, in order.</p>
      <div class="row"><button class="btn secondary small" data-act="copy-ncrp">Copy fields</button><button class="btn small" data-act="view-ncrp">View</button></div>
    </div>
    <div class="card">
      <div class="doc-head"><h3>${esc(bs)} dispute letter</h3>${r.letter_viewed ? pill("done", "Read ✓") : pill("check", "Ready · not opened")}</div>
      <p class="sub" style="margin:6px 0 10px">To ${esc(bs)}, asking to block and reverse.</p>
      <div class="row"><button class="btn secondary small" data-act="download-letter">Download</button><button class="btn small" data-act="view-letter">View</button></div>
    </div>
    <div class="card locked">
      <div class="doc-head"><h3>🔒 Restoration claim and escalation letters</h3>${pill("locked", "Locked")}</div>
      <p class="sub" style="margin:6px 0 0">Unlock on step 7, once your case is saved with the acknowledgement number.</p>
    </div>
    <label class="tick ${r.confirmed ? "is-on" : ""} ${both ? "" : "is-disabled"}" for="reviewed">
      <input type="checkbox" id="reviewed" data-in="reviewed" ${r.confirmed ? "checked" : ""} ${both ? "" : "disabled"}>
      <span><b>I have read both and they are correct.</b>${both ? "" : "<br><small>Open both documents with “View” first.</small>"}</span>
    </label>
    ${hint("Nothing is sent without your approval. File the complaint at cybercrime.gov.in → Report Cyber Crime → Financial Fraud.")}
    ${footer(6, t("c6"))}`;
}

function view7() {
  const v = S.caseView;
  if (!v) return `${topbar()}${progress()}${heading(7)}<div class="card center"><div class="spinner"></div></div>`;
  const esc_ = v.letters.escalation;
  return `${topbar()}${progress()}
    <h1 id="title" tabindex="-1">${esc(t("t7"))}</h1>
    <p style="margin:0 0 10px">${pill(v.pill.tone, v.pill.text)}</p>
    <div class="card">
      <div class="doc-head"><span>Case ID <span class="case-id">${esc(v.case_id)}</span> · note it down</span><button class="copy" data-act="copy" data-text="${esc(v.case_id)}">copy</button></div>
      <label class="fl">Acknowledgement number from 1930 / NCRP</label>
      <div class="input" style="display:flex;align-items:center;font-weight:700">${esc(v.ack.replace(/(\d{4})(?=\d)/g, "$1 "))}</div>
      ${v.regime_note ? `<div class="box check">${esc(v.regime_note)}</div>` : ""}
      ${v.deadlines.map((d) => `<div class="drow ${d.tone}"><span><b>${esc(d.title)}</b><small>${esc(d.sub)}</small></span><span class="right">${esc(d.right)}</span></div>`).join("")}
      <p style="margin:6px 0"><button class="link" data-act="rules" style="font-size:.9rem">${esc(v.rules_line)} · see source ›</button></p>
      <div class="drow"><span><b>Next check</b><small>status, reminder</small></span><span class="right">${esc(v.next_check_label)}</span></div>
      <p class="center" style="margin:4px 0"><button class="link" data-act="calendar">+ Add to calendar</button></p>
      <div class="box">No reply from ${esc(v.bank_short)} by ${esc(v.escalation_from_label)}? We draft an escalation for you to approve.</div>
    </div>
    <div class="card">
      <div class="doc-head"><h3>Restoration claim</h3>${pill("done", "Ready")}</div>
      <p class="sub" style="margin:6px 0 2px">Asks police to restore any money put on hold (${esc(v.summary.Amount)}).</p>
      <p style="font-size:.88rem;margin:0 0 10px;color:var(--amber)">${esc(v.letters.restoration.rule)}</p>
      <div class="row"><button class="btn secondary small" data-act="view-doc" data-doc="restoration">View</button><button class="btn small" data-act="approve" data-doc="restoration">Approve</button></div>
    </div>
    <div class="card">
      <div class="doc-head"><h3>Escalation letter</h3>${esc_.ready ? pill("done", "Ready") : pill("check", "From " + v.escalation_from_label)}</div>
      <p class="sub" style="margin:6px 0 2px">${esc_.ready ? `Ready: ${esc(v.bank_short)} has not resolved your complaint.` : `Ready on ${esc(v.escalation_from_label)} if ${esc(v.bank_short)} has not replied.`}</p>
      <p style="font-size:.88rem;margin:0 0 10px;color:var(--amber)">${esc(esc_.rule)}</p>
      <div class="row"><button class="btn secondary small" data-act="view-doc" data-doc="escalation">View</button><button class="btn small" data-act="approve" data-doc="escalation" ${esc_.ready ? "" : "disabled"}>Approve</button></div>
      <p class="hint" style="margin-bottom:0">Approve downloads the letter. You send it yourself.</p>
    </div>
    <details class="card"><summary>Case summary</summary>
      <dl class="summary">${Object.entries(v.summary).map(([k, x]) => `<dt>${esc(k)}</dt><dd>${esc(x)}</dd>`).join("")}</dl>
      <p class="center"><button class="link" data-act="view-ncrp">NCRP fields</button> · <button class="link" data-act="view-letter">Bank letter</button></p>
    </details>
    <div class="card"><b>Getting money back</b>
      <ul style="margin:6px 0 0;padding-left:20px"><li>${esc(v.restoration_note)}</li>
      <li>Only money that was put on hold can be restored. A 1930 call does not reverse the payment, and nobody can promise the money comes back.</li></ul></div>
    <details class="card"><summary>Case history</summary><ul>${v.history.map((h) => `<li>${esc(h)}</li>`).join("")}</ul></details>
    ${hint(`${esc(v.bank_short)} replied? Update the case to close it or escalate.`)}
    <div class="row"><button class="btn secondary" data-act="start-over">Start over</button><button class="btn" data-act="update">Update case</button></div>`;
}

/* ---------------- overlays ---------------- */

function sheet(html, label) {
  return `<div class="overlay" data-act="close-bg"><div class="sheet" role="dialog" aria-modal="true" aria-label="${esc(label)}">${html}</div></div>`;
}
function overlayHtml() {
  const o = ui.overlay;
  if (!o) return "";
  if (o.kind === "help") {
    const bs = S.details.bank ? bankShort(S.details.bank) : "Your bank";
    return sheet(`<h2>Talk to a person</h2><p class="sub">If the assistant can't solve your problem, these people can help.</p>
      <div class="helpline"><span><b>Cyber crime helpline</b><small>1930 · free · 24 hours</small></span><a class="btn small" href="tel:1930">Call 1930</a></div>
      <div class="helpline"><span><b>Report online</b><small>National Cyber Crime Reporting Portal</small></span><a class="btn small secondary" href="https://cybercrime.gov.in" target="_blank" rel="noopener">cybercrime.gov.in</a></div>
      <div class="helpline"><span><b>${esc(bs)} fraud line</b><small>The number is on the back of your card and in your bank's app. Ask them to block your account or card.</small></span></div>
      <div class="helpline"><span><b>Police emergency</b><small>If you are threatened or in danger</small></span><a class="btn small" href="tel:112">Call 112</a></div>
      <div class="helpline"><span><b>Bank didn't help in 30 days?</b><small>RBI complaint portal</small></span><a class="btn small secondary" href="https://cms.rbi.org.in" target="_blank" rel="noopener">cms.rbi.org.in</a></div>
      <div class="box">Share your case summary first, so you don't have to repeat everything.<br><button class="link" data-act="share-summary">Copy case summary</button></div>
      ${hint("Genuine helplines never ask for your OTP or PIN. This app never calls anyone for you.")}
      <button class="btn" data-act="close">Back</button>`, "Talk to a person");
  }
  if (o.kind === "steps") {
    const names = STEP_NAMES;
    const items = names.map((n, i) => {
      const s = i + 1;
      const locked = S.caseId ? s < 7 : s > S.max;
      const status = s === S.step ? pill("check", "You are here") : S.caseId || s < S.max ? pill("done", "Done") : s === S.max ? pill("check", "Not finished") : `<small>Not yet</small>`;
      return `<button class="step-item" data-act="goto" data-step="${s}" ${locked || s === S.step ? "disabled" : ""}><span>${s} · ${esc(n)}</span>${status}</button>`;
    }).join("");
    return sheet(`<h2>Go back to a step</h2><p class="sub">Your answers are kept.</p>${items}
      ${hint(S.caseId ? "Your case is saved, so earlier steps are closed. Start over to report a different payment." : "Steps you haven't reached open once you get there. If you change an earlier answer, you confirm the later steps again.")}
      <button class="btn" data-act="close">Close</button>`, "Go back to a step");
  }
  if (o.kind === "samples") {
    const list = CFG.samples.filter((s) => !s.hard), hard = CFG.samples.filter((s) => s.hard);
    return sheet(`<h2>Try a sample case</h2><p class="sub">Made-up cases, no real bank data. Tap one to load it.</p>
      ${list.map((s, i) => `<button class="sample" data-act="pick-sample" data-id="${esc(s.id)}"><span>${i + 1} · ${esc(s.label)}</span><small>${esc(s.meta)} ›</small></button>`).join("")}
      <p style="font-weight:700;margin:12px 0 4px">Harder cases</p>
      <div class="chips">${hard.map((s) => `<button class="chip" data-act="pick-sample" data-id="${esc(s.id)}">${esc(s.label)}</button>`).join("")}</div>
      <p class="hint">Sample names and amounts are placeholders until the six test scenarios are final.</p>
      <button class="btn secondary" data-act="close">Close</button>`, "Try a sample case");
  }
  if (o.kind === "ncrp") {
    const f = (S.caseView?.drafts || S.drafts).ncrp_fields;
    return sheet(`<h2>NCRP complaint fields</h2><p class="sub">Copy each into cybercrime.gov.in, in this order.</p>
      ${Object.entries(f).filter(([, v]) => v).map(([k, v]) => `<div class="kv"><span class="k">${esc(k)}</span><span class="v">${esc(v)}</span><button class="copy" data-act="copy" data-text="${esc(v)}" aria-label="Copy ${esc(k)}">copy</button></div>`).join("")}
      <p class="hint">Go to cybercrime.gov.in → Report Cyber Crime → Financial Fraud. You file it yourself.</p>
      <div class="row"><button class="btn secondary" data-act="copy-ncrp">Copy all</button><button class="btn" data-act="close">Back</button></div>`, "NCRP complaint fields");
  }
  if (o.kind === "letter") {
    return sheet(`<h2>${esc(o.title)}</h2><p class="sub">${esc(o.sub || "Read it carefully. Fill any blanks in [brackets].")}</p>
      <div class="letter">${esc(o.text)}</div>
      <div class="row" style="margin-top:12px"><button class="btn secondary" data-act="download-text">Download</button><button class="btn" data-act="close">Back</button></div>`, o.title);
  }
  if (o.kind === "rules") {
    return sheet(`<h2>Where the rules come from</h2><p class="sub">From rules/rulebook.json. Still to be checked against the source documents.</p>
      ${CFG.rules.map((r) => `<div class="box"><b>${esc(r.text)}</b><small>${esc(r.source)} · in force from ${esc(r.effective_date)} · ${r.verified ? "checked" : "not yet checked"}</small></div>`).join("")}
      <button class="btn" data-act="close">Back</button>`, "Rule sources");
  }
  if (o.kind === "update") {
    const u = o.form;
    const bs = S.caseView.bank_short;
    const opts = [
      ["reported_to_bank", `I reported to ${bs}`, "Add the date, so we can count the 45 days"],
      ["returned", "Money returned", "Close the case"],
      ["refused", `${bs} refused`, "We draft an escalation for you to approve"],
      ["waiting", "No reply yet", `Keep waiting. We remind you on ${S.caseView.escalation_from_label}.`],
    ];
    const ok = u.outcome && (u.outcome !== "reported_to_bank" || (u.date && u.date <= CFG.today.slice(0, 10)));
    return sheet(`<h2>Did ${esc(bs)} reply?</h2><p class="sub">Choose what happened.</p>
      <div role="radiogroup">${opts.map(([v, l, s]) => `<label class="radio-card ${u.outcome === v ? "on" : ""}"><input type="radio" name="outcome" value="${v}" data-in="upd-outcome" ${u.outcome === v ? "checked" : ""}><span><b>${esc(l)}</b><small>${esc(s)}</small></span></label>`).join("")}</div>
      ${u.outcome === "reported_to_bank" ? `<label class="fl" for="upd-date">Date you reported to ${esc(bs)}</label><input class="input" type="date" id="upd-date" data-in="upd-date" max="${CFG.today.slice(0, 10)}" value="${esc(u.date || "")}">` : ""}
      <label class="fl" for="upd-ref">${esc(bs)} complaint reference (optional)</label>
      <input class="input" id="upd-ref" data-in="upd-ref" placeholder="e.g. ${esc(bs)}/CMS/…" value="${esc(u.ref || "")}">
      <p class="field-msg bad" id="upd-msg"></p>
      ${hint("You can change this later.")}
      <div class="row"><button class="btn secondary" data-act="close">Cancel</button><button class="btn" id="upd-save" data-act="save-update" ${ok ? "" : "disabled"}>Save update</button></div>`, "Update your case");
  }
  if (o.kind === "start-over") {
    return sheet(`<h2>Start over?</h2><p class="sub">Only needed if you are reporting a different scam.</p>
      <button class="btn secondary" data-act="new-case" style="margin:8px 0">Start a new case (keep this one saved)</button>
      <div class="box urgent"><b>Delete this case?</b><br>Your details, documents and deadlines will be deleted from the app's saved cases. This cannot be undone.</div>
      <div class="row"><button class="btn secondary" data-act="close">Cancel</button><button class="btn danger" data-act="delete-case">Delete</button></div>`, "Start over");
  }
  return "";
}
function openOverlay(o) {
  ui.lastFocus = document.activeElement;
  ui.overlay = o;
  renderOverlay();
}
function closeOverlay() {
  ui.overlay = null;
  renderOverlay();
  if (ui.lastFocus && document.contains(ui.lastFocus)) ui.lastFocus.focus();
}
function renderOverlay() {
  $("#layer").innerHTML = overlayHtml();
  const first = $("#layer .sheet h2");
  if (first) { first.setAttribute("tabindex", "-1"); first.focus(); }
}

/* ---------------- render ---------------- */

function render(focusTitle = false) {
  $("#banner").textContent = t("banner") + (S.step === 7 || S.screen === "welcome" ? ` · today ${CFG.today_label}` : "");
  document.documentElement.lang = S.lang;
  const app = $("#app");
  app.innerHTML = S.screen === "welcome" ? viewWelcome() : S.screen === "intake" ? viewIntake()
    : [null, view1, view2, view3, view4, view5, view6, view7][S.step]();
  if (focusTitle) { const h = $("#title"); if (h) h.focus({ preventScroll: true }); window.scrollTo(0, 0); }
  save();
  bridgeListeners.forEach((cb) => { try { cb(); } catch (e) { /* a listener must never break the app */ } });
}

function goStep(n) {
  S.screen = "flow";
  S.step = n;
  ui.open = null;
  ui.phase = null;
  S.serverErrors = {};
  render(true);
  if (n === 6) maybeCheck();
  if (n === 7 && S.caseId && !S.caseView) loadCase(S.caseId);
}
function next(from) {
  S.max = Math.max(S.max, from + 1);
  goStep(from + 1);
}

/* ---------------- step actions ---------------- */

function payload() {
  const d = { ...S.details, utr: S.details.utr.replace(/\s/g, ""), unresolved: unresolved() };
  const p = S.proof;
  const bot = S.intake.proposed;
  return { start: S.start, about: S.about, proof: { kind: p.kind, text: p.text, has_image: p.has_image }, details: d,
    intake: { proposed: bot, confirmed: bot.filter((k) => S.fstate[k]?.resolved) } };
}

const proofKey = () => { const p = S.proof; return JSON.stringify([p.kind, p.text, p.sample_id, p.image_name, p.has_image]); };

/** Read the proof and fill step 4 with what was found (also used by the intake bot to skip questions). */
async function readProofData(delay = 0) {
  const p = S.proof;
  const key = proofKey();
  const body = p.kind === "sample" ? { kind: "sample", sample_id: p.sample_id } : { kind: p.kind, text: p.text, has_image: p.has_image };
  const [res] = await Promise.all([api("POST", "/api/read", body), new Promise((r) => setTimeout(r, delay))]);
  if (key !== S.readKey) {
    S.read = res;
    S.readKey = key;
    S.signsAck = false;
    const f = res.fields;
    S.details = { amount: f.amount.value, datetime: f.datetime.value, bank: f.bank.value, utr: f.utr.value, utr_missing: false,
      payee: f.payee.value, payee_unknown: false, account_last4: S.details.account_last4 || "" };
    // New proof replaces the payment details, so the intake bot's payment proposals no longer apply.
    S.intake.proposed = S.intake.proposed.filter((k) => ABOUT_KEYS.includes(k));
    const keep = {};
    ABOUT_KEYS.forEach((k) => { if (S.fstate[k]) keep[k] = S.fstate[k]; });
    S.fstate = keep;
    Object.entries(f).forEach(([k, v]) => { S.fstate[k] = { status: v.status, resolved: false }; });
    S.fstate.account_last4 = { status: "clear", resolved: true };
    S.drafts = null; S.draftsKey = "";
  }
  return res;
}

async function readProof() {
  const p = S.proof;
  ui.phase = "reading";
  render(true);
  try {
    const res = await readProofData(700);
    if (!res.readable && (p.kind === "sms")) { ui.phase = "unreadable"; render(true); return; }
    ui.phase = null;
    next(3);
  } catch (e) {
    ui.phase = null;
    render();
    toast(e.message);
  }
}

async function fetchDrafts(withAck) {
  const body = payload();
  if (withAck) body.ack = S.ack.replace(/\s/g, "");
  const res = await api("POST", "/api/drafts", body);
  const key = JSON.stringify([res.ncrp_fields, res.bank_letter, res.call_script]);
  if (key !== S.draftsKey) {
    S.reviewed = { ncrp_viewed: false, letter_viewed: false, confirmed: false };
    S.draftsKey = key;
  }
  S.drafts = res;
}

function serverErrorsToStep(errors) {
  const step2 = ["scam_type", "when", "when_date", "coerced", "name", "phone", "story"];
  if (Object.keys(errors).some((k) => step2.includes(k))) return 2;
  if ("proof" in errors) return 3;
  return 0;
}

async function onContinue() {
  const step = S.step;
  if (!gate(step).ok) return refreshGate();
  const btn = $("#primary");
  if (btn) { btn.disabled = true; }
  try {
    if (step === 1 || step === 2) return next(step);
    if (step === 3) return S.proof.kind === "intake" ? next(3) : readProof();
    if (step === 4) {
      await fetchDrafts(false);
      return next(4);
    }
    if (step === 5) {
      const chk = await api("POST", "/api/ack", { ack: S.ack });
      if (!chk.ok) { toast(chk.message); return render(); }
      await fetchDrafts(true);
      return next(5);
    }
    if (step === 6) {
      const view = await api("POST", "/api/case", { ...payload(), ack: S.ack.replace(/\s/g, ""), reviewed: S.reviewed });
      S.caseId = view.case_id;
      S.caseView = view;
      rememberCase(view);
      S.max = 7;
      return goStep(7);
    }
  } catch (e) {
    const back = serverErrorsToStep(e.errors || {});
    S.serverErrors = e.errors || {};
    if (back && back < step) { S.max = back; toast(`${e.message} Please check step ${back}.`); return goStep(back); }
    render();
    toast(e.message);
  }
}

function maybeCheck() {
  if (!S.drafts || S.checkedKey === S.draftsKey) return;
  ui.phase = "checking";
  render(true);
  const checks = S.drafts.checks;
  checks.forEach((c, i) => setTimeout(() => {
    const li = $(`#chk-${i}`);
    if (li) { li.className = c.ok ? "ok" : "no"; li.textContent = `${c.ok ? "✓" : "✗"} ${c.label}`; }
  }, 350 * (i + 1)));
  setTimeout(() => {
    if (S.step !== 6) return;
    S.checkedKey = S.draftsKey;
    ui.phase = null;
    render(true);
  }, 350 * checks.length + 600);
}

async function loadCase(id) {
  try {
    const v = await api("GET", `/api/case/${encodeURIComponent(id)}`);
    Object.assign(S, freshState(), { lang: S.lang, caseId: v.case_id, caseView: v, step: 7, max: 7, screen: "flow" });
    rememberCase(v);
    render(true);
  } catch (e) {
    const m = $("#open-msg");
    if (m) m.textContent = e.message; else toast(e.message);
    if (/No saved case/.test(e.message)) forgetCase(id);
  }
}

function ncrpText() {
  const f = (S.caseView?.drafts || S.drafts).ncrp_fields;
  return Object.entries(f).filter(([, v]) => v).map(([k, v]) => `${k}: ${v}`).join("\n");
}
function summaryText() {
  const v = S.caseView;
  if (v) return [`Golden Hour case ${v.case_id}`, `1930 acknowledgement: ${v.ack}`, ...Object.entries(v.summary).map(([k, x]) => `${k}: ${x}`)].join("\n");
  const d = S.details;
  return [`Fraud report summary`, `Amount: ${d.amount ? "₹" + fmtInr(amountNum(d.amount)) : "?"}`, `Date & time: ${fmtDt(d.datetime) || "?"}`,
    `Bank: ${d.bank || "?"}`, `UTR: ${d.utr_missing ? "not yet known" : d.utr || "?"}`, `Paid to: ${d.payee_unknown ? "not known" : d.payee || "?"}`,
    `Scam type: ${S.about.scam_type || "?"}`, S.ack ? `1930 acknowledgement: ${S.ack}` : ""].filter(Boolean).join("\n");
}
function icsFor(dateIso, title, desc) {
  const d = dateIso.replace(/-/g, "");
  const nextDay = new Date(dateIso + "T00:00:00Z"); nextDay.setUTCDate(nextDay.getUTCDate() + 1);
  const d2 = nextDay.toISOString().slice(0, 10).replace(/-/g, "");
  return ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Golden Hour Assistant//EN", "BEGIN:VEVENT",
    `UID:${Date.now()}@golden-hour.local`, `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, "").slice(0, 15)}Z`,
    `DTSTART;VALUE=DATE:${d}`, `DTEND;VALUE=DATE:${d2}`, `SUMMARY:${title}`, `DESCRIPTION:${desc.replace(/\n/g, "\\n")}`,
    "END:VEVENT", "END:VCALENDAR"].join("\r\n");
}

/* ---------------- events ---------------- */

const ACTIONS = {
  back() {
    if (S.screen === "intake") return ACTIONS["intake-exit"]();
    if (S.step > 1) goStep(S.caseId && S.step === 7 ? 7 : S.step - 1);
  },
  steps() { openOverlay({ kind: "steps" }); },
  help() { openOverlay({ kind: "help" }); },
  lang() { S.lang = S.lang === "en" ? "hi" : "en"; render(); },
  close() { closeOverlay(); },
  "close-bg"(el, ev) { if (ev.target === el) closeOverlay(); },
  goto(el) {
    const n = +el.dataset.step;
    if (S.caseId ? n !== 7 : n > S.max) return;
    closeOverlay();
    goStep(n);
  },
  continue() { onContinue(); },
  welcome() { S.screen = "welcome"; render(true); },
  "new-case"() {
    const lang = S.lang;
    sessionStorage.removeItem(STORE);
    S = freshState(); S.lang = lang; IMG = null;
    ui.overlay = null; renderOverlay();
    goStep(1);
  },
  "open-case"(el) {
    const id = (el.dataset.id || $("#open-id")?.value || "").trim().toUpperCase();
    if (!/^GH-[A-Z0-9-]{3,30}$/.test(id)) { const m = $("#open-msg"); if (m) m.textContent = "A case ID looks like GH-0106-ABCD."; return; }
    loadCase(id);
  },
  dialled() { /* the link opens the phone dialler; the victim still ticks the box themselves */ },
  chip(el) {
    const g = el.dataset.group, v = el.dataset.value;
    S.about[g] = v;
    if (g === "when" && v !== "earlier") S.about.when_date = "";
    if (g === "when") S.intake.whenFromBot = false;
    if (proposed(g)) S.fstate[g] = { ...(S.fstate[g] || {}), resolved: true }; // the victim chose it with a real tap
    touched(2);
    render();
    const again = document.querySelector(`[data-group="${g}"][data-value="${CSS.escape(v)}"]`);
    if (again) again.focus();
  },
  samples() { openOverlay({ kind: "samples" }); },
  "pick-sample"(el) {
    const s = CFG.samples.find((x) => x.id === el.dataset.id);
    S.proof = { kind: "sample", text: s.sms, sample_id: s.id, has_image: false, image_name: "" };
    IMG = null;
    touched(3);
    closeOverlay();
    render();
  },
  manual() {
    S.proof = { kind: "manual", text: "", sample_id: "", has_image: false, image_name: "" };
    IMG = null;
    touched(3);
    readProof();
  },
  "retry-read"() { ui.phase = null; S.proof.text = ""; S.proof.kind = ""; render(true); },
  "clear-image"() { S.proof = { kind: "", text: "", sample_id: "", has_image: false, image_name: "" }; IMG = null; touched(3); render(); },
  "signs-ok"() { S.signsAck = true; render(true); },
  row(el) {
    const k = el.dataset.k;
    ui.open = ui.open === k ? null : k;
    render();
    const inp = $(`#f-${k}`);
    if (inp) inp.focus(); else { const h = $(`#row-${k} .head`); if (h) h.focus(); }
  },
  "field-ok"(el) {
    const k = el.dataset.k;
    if (fieldError(k)) return;
    S.fstate[k] = { ...(S.fstate[k] || {}), resolved: true };
    if (k === "datetime" && S.intake.whenFromBot) {
      const w = deriveWhen(S.details.datetime); // step 2's "when" follows the date-time the victim confirmed
      if (w) Object.assign(S.about, w);
    }
    ui.open = null;
    touched(4);
    render();
    const h = $(`#row-${k} .head`); if (h) h.focus();
  },
  "toggle-flag"(el) {
    const f = el.dataset.flag;
    S.details[f] = !S.details[f];
    const k = f === "utr_missing" ? "utr" : "payee";
    S.fstate[k] = { ...(S.fstate[k] || {}), resolved: S.details[f] ? true : !fieldError(k) && S.fstate[k]?.resolved };
    touched(4);
    render();
  },
  "copy-script"() { copyText((S.drafts.call_script[S.lang] || S.drafts.call_script.en).map((l) => `${t(l.tag)}: ${l.text}`).join("\n"), "Script copied"); },
  "copy-ncrp"() { copyText(ncrpText(), "NCRP fields copied"); },
  copy(el) { copyText(el.dataset.text); },
  "view-ncrp"() {
    if (S.step === 6 && !S.reviewed.ncrp_viewed) { S.reviewed.ncrp_viewed = true; save(); render(); }
    openOverlay({ kind: "ncrp" });
  },
  "view-letter"() {
    if (S.step === 6 && !S.reviewed.letter_viewed) { S.reviewed.letter_viewed = true; save(); render(); }
    const text = S.caseView?.drafts.bank_letter || S.drafts.bank_letter;
    openOverlay({ kind: "letter", title: `${bankShort(S.details.bank || S.caseView?.summary.Bank)} dispute letter`, text, file: "bank-dispute-letter.txt" });
  },
  "download-letter"() { download("bank-dispute-letter.txt", S.drafts.bank_letter); },
  "download-text"() { download(ui.overlay.file || "letter.txt", ui.overlay.text); },
  "view-doc"(el) {
    const doc = S.caseView.letters[el.dataset.doc];
    const title = el.dataset.doc === "restoration" ? "Restoration claim" : "Escalation letter";
    openOverlay({ kind: "letter", title, text: doc.text, sub: doc.rule, file: `${el.dataset.doc}-letter.txt` });
  },
  approve(el) {
    const doc = S.caseView.letters[el.dataset.doc];
    if (!doc.ready) return;
    download(`${el.dataset.doc}-letter.txt`, doc.text);
    toast("Downloaded. You send it yourself.");
  },
  rules() { openOverlay({ kind: "rules" }); },
  calendar() {
    const v = S.caseView;
    download(`golden-hour-${v.case_id}.ics`, icsFor(v.next_check, `Check fraud case ${v.case_id}`,
      `Check your case in Golden Hour Assistant.\nCase ID: ${v.case_id}\nAcknowledgement: ${v.ack}`), "text/calendar");
  },
  update() { openOverlay({ kind: "update", form: { outcome: "", date: "", ref: "" } }); },
  async "save-update"() {
    const f = ui.overlay.form;
    try {
      const v = await api("POST", `/api/case/${encodeURIComponent(S.caseId)}/update`, { outcome: f.outcome, bank_reported_on: f.date, bank_reference: f.ref });
      S.caseView = v;
      closeOverlay();
      render();
      toast("Case updated");
    } catch (e) { const m = $("#upd-msg"); if (m) m.textContent = Object.values(e.errors || {})[0] || e.message; }
  },
  "start-over"() { openOverlay({ kind: "start-over" }); },
  async "delete-case"() {
    try { await api("DELETE", `/api/case/${encodeURIComponent(S.caseId)}`); } catch (e) { /* already gone */ }
    forgetCase(S.caseId);
    toast("Case deleted");
    ACTIONS["new-case"]();
  },
  "share-summary"() { copyText(summaryText(), "Summary copied"); },
  recheck() { S.checkedKey = ""; fetchDrafts(true).then(() => goStep(6)).catch((e) => toast(e.message)); },
};

/* Only a real person can move the case forward.
 * Browsers mark clicks and typing that come from a person as trusted (event.isTrusted). Clicks and
 * input made by scripts (a voice widget's "click", "fill" or "navigate" actions, browser extensions)
 * are not. Those are blocked here and undone, so nothing but the person can tick a box, fill a field,
 * choose an option or press Continue. The server re-checks every step as well.
 */
function blockScripted(ev) {
  if (ev.isTrusted) return false;
  if (!ev.target || !ev.target.closest || !ev.target.closest("#app, #layer")) return false;
  ev.preventDefault();
  ev.stopImmediatePropagation();
  // Put the screen back to what the person actually entered (a script may have changed a value).
  setTimeout(() => { if (ui.overlay) renderOverlay(); else render(); }, 0);
  return true;
}
document.addEventListener("click", blockScripted, true);
document.addEventListener("input", blockScripted, true);
document.addEventListener("change", blockScripted, true);
document.addEventListener("submit", blockScripted, true);
document.addEventListener("keydown", (ev) => { if (!ev.isTrusted && ev.target && ev.target.closest && ev.target.closest("#app, #layer")) { ev.preventDefault(); ev.stopImmediatePropagation(); } }, true);

document.addEventListener("click", (ev) => {
  const el = ev.target.closest("[data-act]");
  if (!el) return;
  const act = el.dataset.act;
  if (act === "close-bg") return ACTIONS[act](el, ev);
  if (el.tagName === "A" && act !== "dialled") return;
  if (el.disabled) return;
  if (ACTIONS[act]) { if (el.tagName !== "A") ev.preventDefault(); ACTIONS[act](el, ev); }
});

document.addEventListener("keydown", (ev) => {
  if (ev.key === "Escape" && ui.overlay) closeOverlay();
  if (ev.key === "Enter" && ev.target.id === "open-id") ACTIONS["open-case"]({ dataset: {} });
});

const ON_CHANGE = (el) => ["checkbox", "radio", "file"].includes(el.type) || el.tagName === "SELECT";
function onInput(ev) {
  const el = ev.target;
  const key = el.dataset?.in;
  if (!key) return;
  if ((ev.type === "change") !== ON_CHANGE(el)) return; // handle each control once
  if (key === "called") {
    S.start.called_1930 = el.checked;
    el.closest(".tick").classList.toggle("is-on", el.checked);
    touched(1);
  } else if (key.startsWith("about.")) {
    S.about[key.slice(6)] = el.value;
    if (key === "about.when_date") S.intake.whenFromBot = false;
    if (proposed(key.slice(6))) S.fstate[key.slice(6)] = { ...(S.fstate[key.slice(6)] || {}), resolved: true };
    touched(2);
  } else if (key === "sms") {
    if (S.proof.kind === "sample" && el.value === S.proof.text) return;
    S.proof = { kind: el.value.trim() ? "sms" : S.intake.proposed.length ? "intake" : "", text: el.value, sample_id: "", has_image: false, image_name: "" };
    IMG = null;
    touched(3);
  } else if (key === "file") {
    const file = el.files && el.files[0];
    if (!file) return;
    if (!file.type.startsWith("image/")) { toast("Choose an image file."); return; }
    if (file.size > 10 * 1024 * 1024) { toast("That image is too large (over 10 MB)."); return; }
    const reader = new FileReader();
    reader.onload = () => {
      IMG = reader.result;
      S.proof = { kind: "image", text: "", sample_id: "", has_image: true, image_name: file.name };
      touched(3);
      render();
    };
    reader.readAsDataURL(file);
    return;
  } else if (key === "intake-text") {
    S.intake.draft = el.value;
    return;
  } else if (key === "field") {
    const k = el.dataset.k;
    (ABOUT_KEYS.includes(k) ? S.about : S.details)[k] = el.value;
    const err = fieldError(k);
    S.fstate[k] = { ...(S.fstate[k] || { status: "missing" }), resolved: !err && S.fstate[k]?.resolved };
    const msg = $(`#msg-${k}`);
    if (msg) { msg.textContent = err; msg.className = `field-msg ${err ? "bad" : ""}`; }
    el.classList.toggle("bad", !!err);
    const ok = $(`[data-act="field-ok"][data-k="${k}"]`);
    if (ok) ok.disabled = !!err;
    const row = $(`#row-${k}`);
    if (row) { row.className = `frow ${rowClass(k)}`; const val = $(".val", row); const v = rowValue(k); val.textContent = v || "Not found"; val.classList.toggle("empty", !v); }
    touched(4);
  } else if (key === "ack") {
    S.ack = el.value;
    const c = ackCheck(S.ack);
    const msg = $("#ack-msg");
    msg.textContent = S.ack ? (c.ok ? "✓ " + c.msg : c.msg) : "";
    msg.className = `field-msg ${S.ack ? (c.ok ? "good" : "bad") : ""}`;
    el.className = `input ${S.ack ? (c.ok ? "good" : "bad") : ""}`;
    touched(5);
  } else if (key === "reviewed") {
    if (!(S.reviewed.ncrp_viewed && S.reviewed.letter_viewed)) { el.checked = false; return; }
    S.reviewed.confirmed = el.checked;
    el.closest(".tick").classList.toggle("is-on", el.checked);
    touched(6);
  } else if (key.startsWith("upd-")) {
    const f = ui.overlay.form;
    if (key === "upd-outcome") { f.outcome = el.value; renderOverlay(); return; }
    if (key === "upd-date") f.date = el.value;
    if (key === "upd-ref") f.ref = el.value;
    const btn = $("#upd-save");
    if (btn) btn.disabled = !(f.outcome && (f.outcome !== "reported_to_bank" || (f.date && f.date <= CFG.today.slice(0, 10))));
    return;
  }
  refreshGate();
}
document.addEventListener("input", onInput);
document.addEventListener("change", onInput);

/* ---------------- bridge for the voice assistant (web/voice.js) ----------------
 * Read-only progress, going back to a step already reached (the same rule as the step menu),
 * and opening Help. Nothing here can fill a field, tick a box or pass a gate.
 */
const STEP_NAMES = ["Call 1930", "What happened", "Add proof", "Check details", "Call script", "Documents", "Your case"];
const bridgeListeners = [];
window.GHA = {
  progress() {
    if (!S || !CFG) return { ready: false };
    const g = S.screen === "flow" && S.step < 7 ? gate(S.step) : { ok: true };
    return {
      ready: true,
      screen: S.screen === "welcome" ? "welcome back (open a saved case or start a new one)"
        : S.screen === "intake" ? "answering the intake bot's questions (step 2 or 3)" : "steps",
      step: S.step,
      step_name: STEP_NAMES[S.step - 1],
      steps_reached: S.max,
      can_go_back_to: S.caseId ? [] : Array.from({ length: S.max }, (_, i) => i + 1).filter((n) => n !== S.step),
      current_step_complete: g.ok,
      still_needed: g.ok ? "" : g.why || "",
      busy: ui.phase || "",
      case_saved: Boolean(S.caseId),
      language: S.lang === "hi" ? "Hindi" : "English",
    };
  },
  goToStep(n) {
    n = Number(n);
    if (!S || S.screen !== "flow") return { ok: false, reason: "The person is not in the steps yet." };
    if (!(n >= 1 && n <= 7)) return { ok: false, reason: "Steps are numbered 1 to 7." };
    if (S.caseId) return { ok: false, reason: "The case is saved, so earlier steps are closed. Start over for a different payment." };
    if (n === S.step) return { ok: true, note: "Already on that step." };
    if (n > S.max) return { ok: false, reason: `Step ${n} is not open yet. The person must finish step ${S.max} (${STEP_NAMES[S.max - 1]}) first.` };
    closeOverlay();
    goStep(n);
    return { ok: true, now_on: n, step_name: STEP_NAMES[n - 1] };
  },
  openHelp() { openOverlay({ kind: "help" }); return { ok: true }; },
  lang() { return S ? S.lang : "en"; },
  onChange(cb) { bridgeListeners.push(cb); },
};

/* ---------------- start ---------------- */

(async function init() {
  try {
    CFG = await api("GET", "/api/config");
  } catch (e) {
    $("#app").innerHTML = `<h1>Can't reach the app server</h1><p>Start it with <code>python3 server.py</code>, then reload.</p>
      <div class="box urgent"><b>Lost money right now? Call 1930</b> or report at <a href="https://cybercrime.gov.in">cybercrime.gov.in</a>.</div>`;
    return;
  }
  const untouched = !S || (S.max === 1 && !S.start.called_1930 && !S.caseId);
  if (!S) S = freshState();
  if (untouched && savedCases().length) S.screen = "welcome";
  if (S.step === 7 && S.caseId) { render(); loadCase(S.caseId); return; }
  if (S.step === 6 && S.checkedKey !== S.draftsKey) { render(); maybeCheck(); return; }
  if (S.step > S.max) S.step = S.max;
  render();
})();
