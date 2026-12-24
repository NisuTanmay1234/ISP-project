/* Golden Hour Assistant: the seven-step case flow (wireframes v2).
 *
 * Every step has a gate. The Continue button stays disabled until the gate passes, and the
 * server checks the same rules again (agents/shared/validation.py), so no step can be skipped.
 * Going back to edit an earlier step is allowed; changing it means the later steps must be
 * passed again (their answers are kept, so this is quick).
 */
"use strict";

const STORE = "gha-state-v1";
const CASES = "gha-cases-v1";
let CFG = null;
const EMBED = new URLSearchParams(location.search).get("embed") === "1"; // shown inside the website's “Get help” tab
const TOUCH = matchMedia("(pointer: coarse)").matches; // a phone or tablet: focusing a box opens its keyboard
let IMG = null; // screenshot data URL, kept in memory only
const ui = { overlay: null, open: null, phase: null, toastTimer: null };

/* ---------------- state ---------------- */

function freshState() {
  return {
    screen: "flow", step: 1, max: 1, lang: "en",
    start: { called_1930: false, details_confirmed: false },
    intake: { msgs: [], fields: {}, edits: {}, view: "chat", done: false, busy: false, told: {}, mode: "text", urgent: false, guidance: null, review: null },
    advice: null, adviceKey: "", attachments: [],
    about: { scam_type: "", when: "", when_date: "", coerced: "", name: "", phone: "", story: "" },
    proof: { kind: "", text: "", sample_id: "", has_image: false, image_name: "" },
    read: null, readKey: "", signsAck: false,
    details: { amount: "", datetime: "", bank: "", utr: "", utr_missing: false, payee: "", payee_unknown: false, account_last4: "" },
    fstate: {},
    serverErrors: {},
    ack: "", said: {}, officer: "",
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
    t1: "Talk to PaiseBodyguard", s1: "Tell us what happened, by voice or text. We'll organise the details with you.",
    t1b: "Check your details", s1b: "Review each detail, fix anything that's wrong, then confirm.",
    t2: "What happened?", s2: "A few quick questions. Tap or type.",
    t3: "Add your proof", s3: "A screenshot of the payment, or the bank SMS.",
    t4: "Is this right?", s4: "Check what we read. Fix anything wrong.",
    t5: "Report it", s5: "Use the official channels. Your details are ready to read out or copy.",
    t6: "Your documents", s6: "Ready to copy. You file them yourself.",
    t7: "Your case", s7: "Saved. Come back any time with your case ID.",
    c1: "Confirm details", c2: "Next", c3: "Read it", c3b: "Type instead", c4: "Yes, this is right",
    c5: "Next: documents", c6: "Open my case",
    say: "Say", ask: "Ask", never: "Never", call: "Call 1930", copyScript: "Copy script",
    ackLabel: "Acknowledgement number", partial: "",
  },
  hi: {
    banner: "डेमो · केवल नमूना केस", help: "मदद", step: (n) => `चरण ${n} / 7`, back: "पीछे",
    t1: "हमारे असिस्टेंट से बात करें", s1: "बोलकर या लिखकर बताएँ कि क्या हुआ। हम आपके साथ जानकारी तैयार करेंगे।",
    t1b: "अपनी जानकारी जाँचें", s1b: "हर जानकारी जाँचें, जो ग़लत है उसे ठीक करें, फिर पक्का करें।",
    t2: "क्या हुआ?", s2: "कुछ छोटे सवाल। टैप करें या लिखें।",
    t3: "अपना सबूत जोड़ें", s3: "पेमेंट का स्क्रीनशॉट या बैंक का SMS।",
    t4: "क्या यह सही है?", s4: "हमने जो पढ़ा उसे जाँचें। जो ग़लत है उसे ठीक करें।",
    t5: "शिकायत करें", s5: "आधिकारिक तरीकों का इस्तेमाल करें। आपकी जानकारी पढ़कर सुनाने या कॉपी करने के लिए तैयार है।",
    t6: "आपके दस्तावेज़", s6: "कॉपी करने के लिए तैयार। इन्हें आप ख़ुद दर्ज करें।",
    t7: "आपका केस", s7: "सेव हो गया। केस ID से कभी भी वापस आएँ।",
    c1: "जानकारी पक्की करें", c2: "आगे", c3: "पढ़ें", c3b: "ख़ुद लिखें", c4: "हाँ, यह सही है",
    c5: "आगे: दस्तावेज़", c6: "मेरा केस खोलें",
    say: "बोलें", ask: "पूछें", never: "कभी नहीं", call: "कॉल 1930", copyScript: "कॉपी करें",
    ackLabel: "पावती नंबर", partial: "",
  },
};
const t = (k, ...a) => { const v = (T[S.lang] || T.en)[k] ?? T.en[k]; return typeof v === "function" ? v(...a) : v; };

/* Hindi for everything else on screen. web/i18n-hi.js (built from scripts/i18n/hi_source.py) maps each
 * English line, and patterns cover lines with numbers or names in them. While Hindi is on, a watcher swaps
 * every English line the app shows (screens, sheets, messages, toasts) for its Hindi line. Kept in English:
 * what people type, their proof, the NCRP field values and letters (the portal and banks take English). */
const HI = window.GHA_HI || { exact: {}, patterns: [] };
const HI_RX = HI.patterns.map(([rx, out]) => [new RegExp(rx), out]);
const HI_SKIP = "textarea,script,style,.letter,.evidence,.kv .v,.line > span:not(.tagb),.case-id,.vdock,[data-no-tr]";
const HI_SKIP_ATTR = ".letter,.kv .v,.vdock,[data-no-tr]";
function hiLine(s) {
  if (Object.prototype.hasOwnProperty.call(HI.exact, s)) return HI.exact[s];
  for (const [rx, out] of HI_RX) {
    const m = s.match(rx);
    if (!m) continue;
    return out.replace(/\$(\d)/g, (_, i) => m[+i] ?? "").replace(/\{(\d)(,|\|and)?\}/g, (_, i, sep) => {
      const part = m[+i] ?? "";
      if (sep === ",") return part.split(", ").map(hiWord).join(", ");
      if (sep === "|and") return part.split(" and ").map(hiWord).join(" और ");
      return hiWord(part);
    });
  }
  return null;
}
const hiWord = (s) => hiLine(s) ?? s;
function hiText(n) {
  const v = n.nodeValue, core = v.trim();
  if (!core || !/[A-Za-z]/.test(core) || !n.parentElement || n.parentElement.closest(HI_SKIP)) return;
  const h = hiLine(core);
  if (h != null && h !== core) n.nodeValue = v.replace(core, h);
}
function hiAttrs(el) {
  if (el.closest(HI_SKIP_ATTR)) return;
  for (const a of ["placeholder", "aria-label", "alt", "title"]) {
    const v = el.getAttribute(a);
    const h = v && hiLine(v.trim());
    if (h != null && h !== v.trim()) el.setAttribute(a, h);
  }
}
function hiTree(node) {
  if (!S || S.lang !== "hi") return;
  if (node.nodeType === 3) return hiText(node);
  if (node.nodeType !== 1) return;
  const w = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = w.nextNode())) hiText(n);
  hiAttrs(node);
  node.querySelectorAll("[placeholder],[aria-label],[alt],[title]").forEach(hiAttrs);
}
new MutationObserver((list) => {
  if (!S || S.lang !== "hi") return;
  for (const m of list) {
    if (m.type === "childList") m.addedNodes.forEach(hiTree);
    else if (m.type === "characterData") hiText(m.target);
    else if (m.target.nodeType === 1) hiAttrs(m.target);
  }
}).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true,
  attributeFilter: ["placeholder", "aria-label", "alt", "title"] });

/* ---------------- helpers ---------------- */

const $ = (sel, el = document) => el.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const ICON = {
  mark: '<svg viewBox="0 0 32 32" width="22" height="22" aria-hidden="true"><circle cx="16" cy="16" r="13" fill="none" stroke="currentColor" stroke-width="2"/><path d="M16 3 A13 13 0 0 1 22.5 4.74" fill="none" stroke="#7fdccc" stroke-width="3.2" stroke-linecap="round"/><path d="M16 16 L16 8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
  send: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
  file: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/></svg>',
  mic: '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0M12 17v5"/></svg>',
  phone: '<svg class="icon-phone" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg>',
  headset: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 18v-6a9 9 0 0 1 18 0v6"/><path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3zM3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/></svg>',
  info: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>',
  speaker: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 5 6 9H3v6h3l5 4z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13"/></svg>',
  check: '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5 10 17 19 7"/></svg>',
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
const HI_MONTHS = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"];
/** "5 Jan 2027, 2:05 PM" or "5 जनवरी 2027, दोपहर 2:05 बजे", as clock() in agents/shared/demo.py; a date alone has no time. */
function fmtDt(v, lang = S.lang) {
  const m = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/.exec(v || "");
  if (!m) return "";
  const hi = lang === "hi", day = `${+m[3]} ${(hi ? HI_MONTHS : MONTHS)[+m[2] - 1]} ${m[1]}`;
  if (!m[4]) return day;
  const h = +m[4], t = `${h % 12 || 12}:${m[5]}`;
  return `${day}, ${hi ? `${h >= 4 && h < 12 ? "सुबह" : h >= 12 && h < 16 ? "दोपहर" : h >= 16 && h < 20 ? "शाम" : "रात"} ${t} बजे` : `${t} ${h < 12 ? "AM" : "PM"}`}`;
}
const amountNum = (v) => Math.round(parseFloat(String(v).replace(/[₹,\s]|Rs\.?|INR/gi, "")) || 0);
/* Account numbers keep only their last 4 digits (XXXX6789), by the same rules as mask() in agents/shared/demo.py:
 * 9–18 digits (8 or more right after A/c, acct, account, खाता, also typed in groups). Amounts, dates, times, UPI
 * handles, 10-digit mobiles, the 12-digit UTR and a 14-digit acknowledgement number (starting 2 or 3) stay whole.
 * account = true: the text is itself an account field (the payee), so a bare 12- or 14-digit number is masked too.
 * Both versions run over the same cases (tests/mask_vectors.json: pytest and tests/e2e/mask_e2e.js). */
const WORD = "\\p{L}\\p{N}_"; // what Python's \w matches
const ACCOUNT_NO = new RegExp("((?<![a-z])(?:a/c|acct|account|khata|खाता)\\.?(?:\\s*(?:no\\.?|num(?:ber)?|is|was|संख्या|नंबर|:|-|#))*\\s*)"
  + "(\\p{Nd}+(?:[ -]\\p{Nd}+)*)", "giu");
const LONG_NUMBER = new RegExp(`(?<![${WORD}@./-])\\p{Nd}{9,18}(?![${WORD}@]|[./-]\\p{Nd})`, "gu");
const MONEY_BEFORE = new RegExp(`(?:₹|(?<![${WORD}])rs\\.?|(?<![${WORD}])inr)\\s*$`, "iu");
const MONEY_AFTER = new RegExp(`^\\s*(?:₹|rs(?![${WORD}])|rupees?|रुपये|रुपए|rupaye|/-)`, "iu");
const isMoney = (text, start, end) => MONEY_BEFORE.test(text.slice(Math.max(0, start - 6), start)) || MONEY_AFTER.test(text.slice(end, end + 10));
function mask(text, keep = [], account = false) {
  text = String(text ?? "");
  const kept = new Set(keep.filter(Boolean).map((k) => String(k).replace(/\P{Nd}/gu, "")));
  const t = text.replace(ACCOUNT_NO, (all, word, num, at) => {
    const groups = num.replace(/-/g, " ").split(" ");
    const whole = groups[0].length >= 8; // already a whole number: later groups are something else (a date, an amount)
    const digits = whole ? groups[0] : groups.join(""), rest = whole ? num.slice(groups[0].length) : "";
    const start = at + word.length;
    if (digits.length < 8 || digits.length > 18 || kept.has(digits) || isMoney(text, start, start + num.length)) return all;
    return word + "XXXX" + digits.slice(-4) + rest;
  });
  return t.replace(LONG_NUMBER, (d, at) => {
    if (kept.has(d) || (d.length === 10 && "6789".includes(d[0]))) return d;
    if (!account && (d.length === 12 || (d.length === 14 && "23".includes(d[0])) || isMoney(t, at, at + d.length))) return d;
    return "XXXX" + d.slice(-4);
  });
}
/* An OTP, PIN, password or CVV becomes ••••, by the same rule as redact() in agents/intake/intake.py: the code after
 * the word ("OTP is 482913", "pin-4821") is hidden, and when the text names a secret anywhere, so is every other
 * 4–8-digit number in it, except the amount, a ₹/Rs/rupees amount, a 12-digit UTR and a year after a month
 * ("5 Jan 2027"). One gap, on the safe side: an amount written only in words ("pachees hazaar") is not read here,
 * so a matching digit run would be hidden too. Both versions run over tests/secrets_vectors.json (pytest and
 * tests/e2e/mask_e2e.js). */
const NOT_W_BEFORE = `(?<![${WORD}])`, NOT_W_AFTER = `(?![${WORD}])`;
const SECRET_WORD = new RegExp(`${NOT_W_BEFORE}(?:otp|o\\.t\\.p|pin|m-?pin|cvv|password|pasword|passwd|passcode)${NOT_W_AFTER}(?!\\s*-?\\s*code)`
  + "|ओटीपी|पिन(?!\\s*कोड)|पासवर्ड", "iu");
const SECRET_VALUE = new RegExp(`(${NOT_W_BEFORE}(?:otp|o\\.t\\.p|upi\\s?pin|atm\\s?pin|m-?pin|pin|cvv|password|passcode)${NOT_W_AFTER}(?!\\s*-?\\s*code)|ओटीपी|पिन|पासवर्ड)`
  + "(\\s*(?:is|was|number|no\\.?|:|=|-|था|है|tha|hai)?\\s*(?:is|was|:)?\\s*)(\\p{Nd}[\\p{Nd}\\s-]{2,14}\\p{Nd}|[^\\s,.;!?]+)", "giu");
const SECRET_STOP = new Set(("and to for the i it from was is on by which that so but they he she me my also too of in a an or with them him "
  + "her then because when code number no yes aur ko ka ki ke diya de di mang manga maanga भी और को दिया bataya batayi bata btaya told "
  + "gave shared share asked said kiya poocha pucha puchha बताया बता बताई मांगा माँगा").split(" "));
const SECRET_DIGITS = new RegExp(`(?<![${WORD}@./-])\\p{Nd}{4,8}(?![${WORD}@]|[./-]\\p{Nd})`, "gu");
const UTR_RUN = /(?<!\p{Nd})\p{Nd}{4}\s?\p{Nd}{4}\s?\p{Nd}{4}(?!\p{Nd})/gu;
const MONTH_BEFORE = /(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s*$|(?:जनवरी|फ़रवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|अक्टूबर|नवंबर|दिसंबर)\s*$/i;
const asciiDigits = (s) => s.replace(/[०-९]/g, (c) => String(c.charCodeAt(0) - 0x966));
const LOST = new RegExp(String.raw`(?:lost|took|paid|sent|transferred|debited|deducted|gave|cut|lose)\s+(?:me\s+|of\s+|around\s+|about\s+|almost\s+)?(?:rs\.?\s*|inr\s*)?`
  + String.raw`(\d[\d,]*(?:\.\d{1,2})?)(?![\d,]*\s*(?:am|pm|a\.m|p\.m|baje|बजे|:|hours?|hrs?|mins?|minutes?|days?))`
  + String.raw`|(\d[\d,]*(?:\.\d{1,2})?)\s+(?:[a-z\u0900-\u097F]+\s+){0,2}?`
  + "(?:went|gone|got debited|was debited|debited|deducted|chale gaye|chala gaya|kat gaye|kat gaya|gaye|gaya|cut|कट गए|कट गया|चले गए|चला गया|गए|गया)"
  + String.raw`(?![a-z\u0900-\u097F])`, "i");
/** The amount the text states, as _amount(text, loose=False) in agents/intake/intake.py reads it (digits only). */
function textAmount(text) {
  const t = asciiDigits(text.toLowerCase().replace(/,/g, ""));
  let m = /(\d+(?:\.\d+)?)\s*(lakh|lac|लाख)/.exec(t);
  if (m) return Math.round(parseFloat(m[1]) * 100000);
  m = new RegExp(`(\\d+(?:\\.\\d+)?)\\s*(k|thousand|hazar|hazaar|हज़?ार)${NOT_W_AFTER}`, "u").exec(t);
  if (m) return Math.round(parseFloat(m[1]) * 1000);
  m = new RegExp(`(?:₹|rs\\.?|inr|rupees?)\\s*(\\d+(?:\\.\\d{1,2})?)|(\\d+(?:\\.\\d{1,2})?)\\s*(?:₹|rs${NOT_W_AFTER}|rupees?|रुपये|रुपए|rupaye)`, "u").exec(t);
  if (m) return Math.round(parseFloat(m[1] || m[2]));
  m = LOST.exec(t);
  if (m && (m[1] || m[2]).split(".")[0].length >= 2 && (m[1] || m[2]).split(".")[0].length <= 9) return Math.round(parseFloat(m[1] || m[2]));
  return null;
}
function hideSecrets(text) {
  text = String(text ?? "");
  const out = text.replace(SECRET_VALUE, (all, word, sep, value) => {
    const noDigit = !/\p{Nd}/u.test(value); // only a password can be a word; "OTP bataya" names no code
    if (SECRET_STOP.has(value.toLowerCase()) || (noDigit && ([...value].length < 4 || !/pass|पासवर्ड/i.test(word)))) return all;
    return word + sep + "••••";
  });
  if (!SECRET_WORD.test(text)) return out;
  const amount = textAmount(text);
  const utrs = [...out.matchAll(UTR_RUN)].map((m) => [m.index, m.index + m[0].length]);
  return out.replace(SECRET_DIGITS, (d, at) => {
    const n = +asciiDigits(d);
    if ((amount !== null && n === amount) || isMoney(out, at, at + d.length) || utrs.some(([a, b]) => a <= at && at < b)
      || (d.length === 4 && n >= 1900 && n <= 2099 && MONTH_BEFORE.test(out.slice(Math.max(0, at - 15), at)))) return d;
    return "••••";
  });
}
/** What is kept of free text the person types or pastes: secrets hidden and account numbers masked (scrub() in intake.py). */
const scrub = (text) => mask(hideSecrets(text));
const MASKED_BOXES = { "about.story": false, "intake:story": false, "intake:payee": true, "field:payee": true }; // box -> is an account field
const SECRET_BOXES = new Set(["about.story", "intake:story"]); // free text, where an OTP may be typed
const boxKey = (el) => (el.dataset?.k ? `${el.dataset.in}:${el.dataset.k}` : el.dataset?.in);
const maskedBox = (el) => MASKED_BOXES[boxKey(el)];
/** The value of a masked box as it may be stored, sent or shown: OTPs hidden (free text only), account numbers masked. */
const safeValue = (el) => mask(SECRET_BOXES.has(boxKey(el)) ? hideSecrets(el.value) : el.value, [], maskedBox(el));
let RAW_SMS = { shown: "", raw: "" }; // the pasted SMS as typed, in memory only, for the reader; S.proof.text holds the masked form
const bankShort = (b) => ({ "State Bank of India": "SBI", "HDFC Bank": "HDFC", "ICICI Bank": "ICICI", "Axis Bank": "Axis", "Kotak Mahindra Bank": "Kotak", "Punjab National Bank": "PNB", "Bank of Baroda": "BoB" }[b] || b || "your bank");

async function api(method, path, body) {
  const headers = body ? { "Content-Type": "application/json" } : {};
  if (window.Auth?.client) {
    const { data: { session } } = await window.Auth.client.auth.getSession();
    if (session?.access_token) headers.Authorization = "Bearer " + session.access_token;
  }
  const res = await fetch(path, {
    method, headers,
    body: body ? JSON.stringify(body) : undefined,
  });
  let data = {};
  try { data = await res.json(); } catch (e) { /* empty */ }
  if (res.status === 401 && /sign in/i.test(data.error || "")) askToSignIn(data.error);
  if (!res.ok) { const err = new Error(data.error || `Request failed (${res.status})`); err.errors = data.errors || {}; throw err; }
  return data;
}

// Hosted with Supabase (Vercel), saving a case or uploading proof needs an account. The answers so far stay in
// this tab's sessionStorage, and sign-in comes back to the assistant, so the person carries on where they were.
function askToSignIn(msg) {
  toast((msg || "Please sign in to save a case or upload evidence.") + " Opening sign-in…");
  setTimeout(() => { (window.top || window).location.href = "/login.html?next=" + encodeURIComponent("?open=help"); }, 1800);
}

function toast(msg) {
  let el = $("#toast");
  if (!el) { el = document.createElement("div"); el.id = "toast"; el.className = "toast"; el.setAttribute("role", "status"); document.body.appendChild(el); }
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(ui.toastTimer);
  ui.toastTimer = setTimeout(() => { el.hidden = true; }, msg.length > 60 ? 5000 : 2200);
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

/* ---------------- validation (same rules as agents/shared/validation.py) ---------------- */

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
  { k: "payee", label: "Paid to" },
  { k: "account_last4", label: "Your account", optional: true },
];

/** A row's label; the payee says what it is (a UPI ID or an account), never "UPI" for an account number. */
function fieldLabel(f) {
  if (f.k !== "payee" || S.details.payee_unknown) return f.label;
  const v = String(S.details.payee || "").trim();
  return /@[a-z]/i.test(v) ? "Paid to (UPI ID)" : /^(?:\+91)?[6-9]\d{9}$/.test(v.replace(/[\s-]/g, "")) ? "Paid to (mobile number)"
    : /\d{4}$/.test(v) ? "Paid to (account)" : f.label;
}
function fieldError(k) {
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
      if (v > CFG.today) return `Date can't be after today (${fmtDt(CFG.today)}).`;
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
  return FIELDS.filter((f) => !f.optional && ["check", "missing"].includes(S.fstate[f.k]?.status) && !S.fstate[f.k]?.resolved).map((f) => f.k);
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
  return (p.kind === "sms" && p.text.trim()) || (p.kind === "sample" && p.text.trim()) || (p.kind === "image" && p.has_image);
}

/** Gate for each step: {ok, why} where why says what is still needed. */
function gate(step) {
  switch (step) {
    case 1:
      if (S.intake.view !== "review") return { ok: false, why: "Finish the conversation, or tap “Review my details”." };
      if (!S.intake.review) return { ok: false, why: "Checking your details…" };
      return S.intake.review.ok ? { ok: true } : { ok: false, why: "Fix the items marked in red first." };
    case 2: {
      const e = Object.values(errors2());
      return e.length ? { ok: false, why: `Still needed: ${e.join(", ")}.` } : { ok: true };
    }
    case 3:
      if (STUDY && ["sms", "image"].includes(S.proof.kind) && proofReady())
        return { ok: false, why: "For the timed test, use “Try an example” or type the details from your test card." };
      return proofReady() ? { ok: true } : { ok: false, why: "Upload a screenshot, paste the SMS, try an example, or tap “Type instead”." };
    case 4: {
      if (!S.read) return { ok: false, why: "Add your proof first." };
      const u = unresolved(), e = errors4();
      if (u.length) return { ok: false, why: `Tap each highlighted row to confirm or fix it.`, label: `Confirm ${u.length} highlighted field${u.length > 1 ? "s" : ""}` };
      if (Object.keys(e).length) return { ok: false, why: `Fix: ${Object.keys(e).map((k) => FIELDS.find((f) => f.k === k).label).join(", ")}.`, label: "Fix the details" };
      return { ok: true };
    }
    case 5: {
      if (!S.ack.trim()) return { ok: true };
      const c = ackCheck(S.ack);
      return c.ok ? { ok: true } : { ok: false, why: "Check the acknowledgement number, or leave it empty." };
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
    ? `<button class="circle logo" data-act="home" aria-label="Golden Hour Assistant: home">${ICON.mark}</button>`
    : `<button class="circle" data-act="back" aria-label="${esc(t("back"))}">‹</button>`;
  const mid = S.screen === "welcome"
    ? `<span class="pill-btn" style="cursor:default">Golden Hour Assistant</span>`
    : `<button class="pill-btn" data-act="steps" aria-haspopup="dialog" aria-label="${esc(t("step", S.step))}: open the list of steps">${esc(t("step", S.step))} <span aria-hidden="true">⌄</span></button>`;
  return `<div class="topbar">${left}${mid}
    ${S.step === 1 && S.intake.view === "chat" && S.screen !== "welcome" ? "" : `<button class="circle lang" data-act="lang" aria-label="${S.lang === "en" ? "हिंदी में देखें" : "Show in English"}">A/अ</button>`}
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

function viewHome() {
  const card = (icon, h, p) => `<div class="feat"><span class="feat-i" aria-hidden="true">${icon}</span><div><h2>${h}</h2><p>${p}</p></div></div>`;
  return `<header class="home-top"><span class="brand">${ICON.mark}<b>Golden Hour Assistant</b></span>
      <span class="row" style="flex:0 0 auto;gap:8px"><button class="circle lang" data-act="lang" aria-label="${S.lang === "en" ? "हिंदी में देखें" : "Show in English"}">A/अ</button>
      <button class="help-btn" data-act="help" aria-haspopup="dialog">${ICON.headset}${esc(t("help"))}</button></span></header>
    <section class="hero-home">
      <p class="eyebrow-sm">Help after an online payment scam</p>
      <h1 id="title" tabindex="-1">Lost money to a scam? Let's work out what to do, together.</h1>
      <p class="sub">Tell PaiseBodyguard what happened, by voice or text, in English or Hindi. In a few minutes you'll have a checked summary, the details to report, ready-to-send letters and your deadlines.</p>
      <div class="call-now" id="call-now"><a class="btn call1930" href="tel:1930" data-act="dialled">${ICON.phone}<span>Call 1930 now</span></a>
        <p><b>1930 · free · 24 hours</b> The sooner you call, the better the chance the money can be put on hold.</p></div>
      <button class="btn" data-act="start">Talk to PaiseBodyguard</button>
      ${savedCases().length ? `<p class="center" style="margin:10px 0 0"><button class="link" data-act="welcome">Open a saved case</button></p>` : ""}
    </section>
    <section class="home-sec"><h2>How we help</h2><div class="feats">
      ${card(ICON.mark, "Understand what happened", "PaiseBodyguard asks simple questions one at a time and spots the type of scam and anything urgent.")}
      ${card(ICON.file, "Get everything ready to report", "Your details, checked, plus the complaint fields for cybercrime.gov.in and a letter for your bank.")}
      ${card(ICON.info, "Know your deadlines", "See what to do today, what your bank must do, and when to escalate, from the official rules.")}
    </div></section>
    <section class="home-sec"><h2>How it works</h2>
      <ol class="how"><li><b>Talk to PaiseBodyguard.</b> Explain what happened in your own words.</li>
      <li><b>Check and confirm.</b> Review the summary, fix anything, add your proof.</li>
      <li><b>Report and follow up.</b> Use your prepared documents with 1930, cybercrime.gov.in and your bank.</li></ol>
    </section>
    <div class="home-pair"><section class="card trust"><h2>Your safety comes first</h2>
      <ul class="ticks"><li>We never ask for your OTP, UPI PIN, CVV or passwords.</li>
      <li>We never promise your money back, and we never contact anyone on your behalf.</li>
      <li>Your case stays on this device unless you choose to share it.</li></ul></section>
    <section class="card official"><h2>Official help, any time</h2>
      <div class="helpline"><span><b>Cyber crime helpline</b><small>1930 · free · 24 hours</small></span><a class="btn small" href="tel:1930">Call 1930</a></div>
      <div class="helpline"><span><b>Report online</b><small>National Cyber Crime Reporting Portal</small></span><a class="btn small secondary" href="https://cybercrime.gov.in" target="_blank" rel="noopener">cybercrime.gov.in</a></div>
      <div class="helpline"><span><b>In danger right now?</b><small>Police emergency</small></span><a class="btn small secondary" href="tel:112">Call 112</a></div>
    </section></div>
    <footer class="home-foot"><b>Golden Hour Assistant</b><span>Helps you prepare. Official reporting happens through 1930, cybercrime.gov.in, your bank and the police. Not legal or financial advice.</span></footer>`;
}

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

/* ---------------- step 1: conversation, then review ----------------
 * The intake agent (/api/intake, agents/intake/intake.py) asks one question at a time and notes the details.
 * The person checks and edits them on the review screen and confirms; only then do they fill later steps.
 * Voice uses the browser's own speech recognition and speech, where the browser has them. */
const INTAKE = [
  ["About you", [["name", "Your name", "text"], ["phone", "Mobile number (optional)", "tel"]]],
  ["What happened", [["scam_type", "Type of scam", "scam"], ["coerced", "Threatened or forced to pay?", "coerced"], ["story", "In your words", "story"]]],
  ["The payment", [["amount", "Amount lost (₹)", "amount"], ["datetime", "Date and time", "datetime"], ["payment", "Payment method", "payment"],
    ["bank", "Bank", "bank"], ["app", "Payment app (optional)", "text"], ["utr", "UTR / transaction ID", "utr"], ["payee", "Paid to (UPI ID or account, optional)", "text"]]],
];
const INTAKE_OPTIONAL = ["name", "phone", "app", "payee"];
const PAYMENT_METHODS = ["UPI", "Net banking / IMPS / NEFT", "Debit or credit card", "Wallet", "Other"];
let SR = window.SpeechRecognition || window.webkitSpeechRecognition; // Sarvam's stand-in when only that is available
let rec = null;
const IS_SAFARI = /^((?!chrome|chromium|android|crios|edg).)*safari/i.test(navigator.userAgent);
const MIC_ERRORS = {
  "not-allowed": "Allow the microphone to talk, or type instead.",
  "service-not-allowed": "Voice is switched off in this browser. On a Mac, turn on Dictation in System Settings, or type instead.",
  "no-speech": "I didn't hear anything. Tap the microphone and try again.",
  "audio-capture": "No microphone was found. Connect one, or type instead.",
  "network": "Voice needs an internet connection in this browser. You can type instead.",
};

function iv(k) {
  const I = S.intake;
  return k in I.edits ? I.edits[k] : I.fields[k] ? String(I.fields[k].value ?? "") : "";
}
function istatus(k) {
  const I = S.intake;
  if (k in I.edits) return String(I.edits[k]).trim() ? "ok" : "missing";
  return I.fields[k] && String(I.fields[k].value ?? "") ? I.fields[k].status : "missing";
}
function infoStrip() {
  return `<div class="call-strip"><span><b>Money left in the last few hours?</b> The official helpline 1930 can try to have it put on hold. Calling is your choice, any time.</span>
    <a class="btn small secondary" href="tel:1930" data-act="dialled">${esc(t("call"))}</a></div>`;
}
const VSTATE = { idle: "Ready", listening: "Listening…", thinking: "Thinking…", speaking: "Speaking…" };
let vstate = "idle", meter = null;
function setV(st) {
  vstate = st;
  const el = $("#vstate"); if (el) { el.textContent = VSTATE[st]; el.dataset.st = st; dirty(el); }
  const panel = $(".assistant"); if (panel) panel.dataset.st = st;
}
const NOTED_KEYS = ["amount", "datetime", "scam_type", "payment", "bank", "app", "utr", "payee"];
function notedChips() {
  const F = S.intake.fields || {};
  const show = (k, v) => k === "amount" ? `₹${fmtInr(+v)}` : k === "datetime" ? fmtDt(String(v)) : k === "utr" ? `UTR ${String(v).slice(-4).padStart(8, "•")}` : String(v);
  const chips = NOTED_KEYS.filter((k) => F[k] && String(F[k].value ?? "")).map((k) => `<span class="nchip ${F[k].status === "ok" ? "ok" : ""}">${ICON.check || "✓"}<span>${esc(show(k, F[k].value))}</span></span>`);
  return chips.length ? `<div class="noted" aria-label="What I've noted so far">${chips.join("")}</div>` : "";
}
function view1() {
  const I = S.intake;
  if (I.view === "review") return viewReview();
  if (!I.msgs.length && !I.busy) setTimeout(() => intakeTurn(""), 0);
  const voice = I.mode === "voice";
  const canSay = Boolean(window.speechSynthesis) || sarvamOn();
  const msgs = I.msgs.map((m, i) => m.role === "agent"
    ? `<div class="msg agent" data-no-tr>${esc(m.text).replace(/\n/g, "<br>")}${canSay ? `<button class="replay" data-act="replay" data-i="${i}" aria-label="${S.lang === "hi" ? "इसे फिर से सुनें" : "Play this again"}">${ICON.speaker}</button>` : ""}</div>`
    : `<div class="msg user" data-no-tr>${esc(m.text).replace(/\n/g, "<br>")}</div>`).join("");
  const seg = (act, items, cur, keep) => `<div class="seg" role="group">${items.map(([v, l]) => `<button class="${v === cur ? "on" : ""}" data-act="${act}" data-v="${v}" aria-pressed="${v === cur}" ${keep ? "data-no-tr" : ""}>${l}</button>`).join("")}</div>`;
  const busy = I.busy ? "disabled" : "";
  // Hands-free (ADR 019): after the first tap on "Talk hands-free" the assistant speaks, listens, sends and speaks again by itself.
  const hint = ui.fixWindow ? "Is that right? Say “no” to change it." : I.done && !ui.editing ? "That's everything I need. Tap “Review my details” to check them."
    : ui.hfPaused ? (ui.hfNote ? "" : "Hands-free is paused. Type your answer, or tap Resume.") : vstate === "speaking" ? (IS_SAFARI ? "Tap the microphone to interrupt" : canBarge() ? "Speak at any time to interrupt" : "Tap “Stop speaking” to talk")
    : vstate === "listening" ? "I'm listening. Just speak, and I'll send it when you pause." : vstate === "thinking" ? "One moment…" : "Tap the microphone and speak";
  const hfBtns = I.done && !ui.editing ? "" : `<div class="hf-btns" role="group" aria-label="Hands-free">
        ${ui.hfPaused ? `<button class="btn small" data-act="hf-resume">${ui.hfReload ? "Continue talking" : "Resume"}</button>` : `<button class="btn small secondary" data-act="hf-pause">Pause</button>`}
        <button class="btn small secondary" data-act="hf-stop">Stop</button>
        ${vstate === "speaking" ? `<button class="btn small secondary" data-act="stop-speaking">${IS_SAFARI ? "Tap to talk" : "Stop speaking"}</button>` : ""}
        ${IS_SAFARI ? "" : `<button class="btn small secondary hp-toggle" data-act="hp-toggle" aria-pressed="${canBarge()}" title="With headphones you can interrupt by speaking. On speakers it waits until it has finished.">${canBarge() ? "Headphones: on" : "Using headphones?"}</button>`}
      </div>`;
  const composer = (mic) => `<div class="composer">
      <textarea class="input" id="chat-input" data-in="chat" rows="1" maxlength="1000" placeholder="Type your answer…" aria-label="Your answer" ${I.busy ? "readonly" : ""}>${esc(I.draft || "")}</textarea>
      ${mic && SR ? `<button class="circle mic ${rec ? "on" : ""}" id="mic" data-act="chat-mic" aria-label="${rec ? "Stop listening" : "Answer by voice"}" ${busy}>${ICON.mic}</button>` : ""}
      <button class="circle send" data-act="chat-send" aria-label="Send" ${busy}>${ICON.send}</button>
    </div>`;
  const voiceCtl = `<div class="voice-ctl">
      <button class="mic-big ${rec ? "on" : ""}" id="mic" data-act="chat-mic" ${busy} aria-label="${rec ? "Stop listening" : vstate === "speaking" ? "Interrupt and talk" : "Start talking"}">${ICON.mic}</button>
      <div class="vmeter" id="vmeter" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>
      ${hint ? `<p class="vhint" id="vhint" aria-live="polite">${esc(hint)}</p>` : ""}
      ${hfBtns}
      ${voiceSelect()}
    </div>${composer(false)}`;
  const textCtl = composer(true);
  const note = ui.hfNote ? `<p class="hf-note" id="hf-note" role="status">${esc(ui.hfNote)}</p>` : "";
  const offer = I.langOffer ? `<div class="lang-offer" data-no-tr>${I.langOffer === "hi" ? "हिंदी में बात करें?" : "Continue in English?"}
      <button class="btn small" data-act="set-lang" data-v="${I.langOffer}">${I.langOffer === "hi" ? "हाँ, हिंदी" : "Yes, English"}</button>
      <button class="btn small secondary" data-act="lang-offer-no">${S.lang === "hi" ? "नहीं" : "No"}</button></div>` : "";
  return `${topbar()}${progress()}${heading(1)}
    ${I.urgent ? `<div class="box urgent" role="alert"><b>This sounds urgent.</b> If you haven't yet, call 1930 now: a quick report gives the best chance to have the money put on hold. <a href="tel:1930" data-act="dialled">Call 1930</a></div>` : infoStrip()}
    <section class="assistant" data-st="${vstate}" aria-label="PaiseBodyguard">
      <header class="as-head">
        <span class="as-mark" aria-hidden="true">${ICON.mark}</span>
        <span class="as-name"><b>PaiseBodyguard</b><small id="vstate" data-st="${vstate}" ${voice ? "" : `aria-live="polite"`}>${VSTATE[vstate]}</small></span>
        ${I.progress && !I.done ? `<span class="as-count">Question ${I.progress.n} of ${I.progress.of}</span>` : ""}
        ${seg("set-lang", [["en", "English"], ["hi", "हिंदी"]], S.lang, true)}
      </header>
      ${notedChips()}
      <div class="chat" id="chat" role="log" aria-live="polite" aria-relevant="additions">${msgs}${!I.busy && !I.done && (I.choices || []).length && !rec ? `<div class="quick" role="group" aria-live="off" aria-label="Quick answers" data-no-tr>${I.choices.map((c) => `<button class="qchip" data-act="quick" data-v="${esc(c)}">${esc(c)}</button>`).join("")}</div>` : ""}${rec && ui.liveText ? `<div class="msg user live" id="live-cap" aria-live="off" data-no-tr>${esc(ui.liveText)}</div>` : ""}${I.busy ? `<div class="msg agent typing" aria-live="off" aria-label="Thinking"><span></span><span></span><span></span></div>` : ""}</div>
      <div class="as-foot">
        ${offer}
        ${SR ? `<div class="mode">${seg("set-mode", [["text", "Type"], ["voice", "Talk hands-free"]], voice ? "voice" : "text")}</div>` : ""}
        ${note}
        ${voice && SR ? voiceCtl : textCtl}
      </div>
    </section>
    ${SR ? (voice ? `<p class="hint">${sarvamOn() ? "Your voice is sent to Sarvam AI, which turns it into text. Never say an OTP, PIN or password out loud." : "Your browser's speech service turns your voice into text. Never say an OTP, PIN or password out loud."}</p>` : "") : `<p class="hint">Voice isn't available in this browser. You can type, or use Chrome, Edge or Safari to talk.</p>`}
    <p class="fine-note">PaiseBodyguard helps you understand what happened and prepare your report. It never asks for an OTP, PIN or password, can't promise your money back, and doesn't report anything for you: you do that through 1930, cybercrime.gov.in and your bank.</p>
    <div class="spacer"></div>
    <button class="btn ${I.done ? "" : "secondary"}" data-act="intake-review" ${I.msgs.some((m) => m.role === "user") ? "" : "disabled"}>${I.done ? "Review my details" : "I'm done, review my details"}</button>`;
}
function intakeInput(k, kind) {
  const v = iv(k);
  const a = `data-in="intake" data-k="${k}" id="i-${k}"`;
  const sel = (opts) => `<select class="input" ${a}><option value="">Not provided</option>${opts.map(([val, lab]) => `<option value="${esc(val)}" ${val === v ? "selected" : ""}>${esc(lab)}</option>`).join("")}</select>`;
  if (kind === "scam") return sel(CFG.scam_types.map((x) => [x, x]));
  if (kind === "coerced") return sel([["yes", "Yes"], ["no", "No"], ["not_sure", "Not sure"]]);
  if (kind === "payment") return sel(PAYMENT_METHODS.map((x) => [x, x]));
  if (kind === "bank") return sel(CFG.banks.map((x) => [x, x]));
  if (kind === "story") return `<textarea class="input" ${a} maxlength="1000">${esc(scrub(v))}</textarea>`;
  if (kind === "datetime") {
    return `<div class="row"><input class="input" type="date" data-in="intake-date" id="i-datetime" aria-label="Date" max="${CFG.today.slice(0, 10)}" value="${esc(v.slice(0, 10))}">
      <input class="input" type="time" data-in="intake-time" aria-label="Time" value="${esc(v.slice(11, 16))}"></div>`;
  }
  const extra = kind === "amount" ? `inputmode="numeric" placeholder="e.g. 25000"` : kind === "utr" ? `inputmode="numeric" placeholder="${S.intake.fields.utr?.none ? "You said you don't have it yet" : "12 digits"}"` : kind === "tel" ? `inputmode="tel"` : "";
  return `<input class="input" ${a} ${extra} autocomplete="off" value="${esc(k === "payee" ? mask(v, [], true) : v)}">`;
}
function reviewValues() {
  const o = {};
  INTAKE.forEach(([, rows]) => rows.forEach(([k]) => { o[k] = iv(k); }));
  return o;
}
let reviewTimer = 0;
async function checkReview(now) {
  clearTimeout(reviewTimer);
  const run = async () => {
    try {
      const r = await api("POST", "/api/intake/review", { values: reviewValues(), lang: S.lang });
      S.intake.review = r; save();
      paintIssues(); refreshGate();
    } catch (e) { /* the server re-checks on confirm */ }
  };
  if (now) return run();
  reviewTimer = setTimeout(run, 350);
}
function paintIssues() {
  const r = S.intake.review || { issues: [] };
  document.querySelectorAll(".irow .issue").forEach((x) => x.remove());
  r.issues.forEach((i) => {
    const row = $(`#i-${i.field}`)?.closest(".irow");
    if (row) row.insertAdjacentHTML("beforeend", `<p class="issue ${i.level}">${esc(i.message)}</p>`);
  });
  const n = r.issues.filter((i) => i.level === "error").length;
  const bar = $("#review-bar");
  if (bar) { bar.className = `review-bar ${n ? "bad" : "ok"}`; bar.textContent = n ? `${n} item${n > 1 ? "s" : ""} to fix before you confirm` : "Everything needed is here. Check it, then confirm."; }
}
function viewReview() {
  const I = S.intake;
  if (!I.review) setTimeout(() => checkReview(true), 0); else setTimeout(paintIssues, 0);
  const g = I.guidance;
  const sections = INTAKE.map(([title, rows]) => `<section class="card isec"><h2>${esc(title)}</h2>${rows.map(([k, label, kind]) => {
    const st = istatus(k);
    const notYet = k === "utr" && st === "missing" && I.fields.utr?.none && !("utr" in I.edits);
    const opt = INTAKE_OPTIONAL.includes(k) || notYet;
    const tag = notYet ? pill("check", "Not available yet") : st === "missing" ? (opt ? pill("locked", "Not provided") : pill("urgent", "Not provided")) : st === "check" ? pill("check", "Needs confirmation") : "";
    return `<div class="irow s-${opt && st === "missing" ? "opt" : st}"><div class="irow-head"><label for="i-${k}">${esc(label)}</label><span class="ipill">${tag}</span></div>${intakeInput(k, kind)}</div>`;
  }).join("")}</section>`).join("");
  return `${topbar()}${progress()}
    <div class="report-head"><div><p class="eyebrow-sm">Incident summary · draft</p><h1 id="title" tabindex="-1">${esc(t("t1b"))}</h1><p class="sub">${esc(t("s1b"))}</p></div></div>
    <p class="review-bar" id="review-bar" aria-live="polite"></p>
    <div class="review-grid">${sections}
    ${g ? `<section class="card guide ${g.urgent ? "urgent" : ""}"><h2>${esc(g.headline)}</h2><ol>${g.steps.map((x) => `<li>${esc(x)}</li>`).join("")}</ol><p class="hint" style="margin:8px 0 0">${esc(g.note)}</p></section>` : ""}</div>
    ${hint("Nothing is sent or filed. Confirming saves these details for the next steps.")}
    ${footer(1, t("c1"), `<button class="btn secondary" data-act="intake-back">Go back and edit</button>`)}`;
}
async function intakeTurn(text, viaVoice, alts, extra) {
  const I = S.intake;
  if (I.busy) return;
  if (text) {
    I.msgs.push({ role: "user", text, at: CFG.today, ...(alts && alts.length ? { alts: alts.slice(0, 4) } : {}), ...(extra && extra.fix ? { fix: true } : {}) }); unconfirm();
    // Writing in the other language? Offer to switch, once.
    const dev = (text.match(/[\u0900-\u097F]/g) || []).length, lat = (text.match(/[A-Za-z]/g) || []).length;
    const want = S.lang === "en" && dev > lat ? "hi" : S.lang === "hi" && dev === 0 && lat > 12 ? "en" : "";
    if (want && !I.langOffered) { I.langOffer = want; I.langOffered = true; } else I.langOffer = "";
  }
  I.busy = true; I.draft = ""; I.review = null;
  setV("thinking");
  render(); scrollChat();
  try {
    const r = await api("POST", "/api/intake", { lang: S.lang, messages: I.msgs.map(({ role, slot, text, at, ai, alts, fix }) => ({ role, slot, text, ...(at ? { at } : {}), ...(ai !== undefined ? { ai } : {}), ...(alts ? { alts } : {}), ...(fix ? { fix } : {}) })) });
    if (text && "ai" in r) I.msgs[I.msgs.length - 1].ai = r.ai; // keep the local AI's reading so it isn't asked again
    if (text && r.redacted) { const m = I.msgs[I.msgs.length - 1]; m.text = r.redacted; delete m.alts; } // an OTP, PIN or password is never kept
    if (text && r.heard) { const m = I.msgs[I.msgs.length - 1]; m.text = r.heard; delete m.alts; } // what it understood (already scrubbed by the server)
    I.fields = r.fields;
    if (r.say) I.say = { ...I.say, ...r.say }; // the lines Sarvam may say
    I.done = r.done;
    I.choices = r.choices || []; I.progress = r.progress || null;
    I.urgent = r.urgent;
    if (r.guidance) I.guidance = r.guidance;
    I.msgs.push({ role: "agent", slot: r.slot, text: r.reply, speech: r.speech });
    I.busy = false;
    setV("idle");
    if ((viaVoice || I.mode === "voice") && r.readback && r.speech_rest && handsFree()) {
      // say what was noted, pause so it can be corrected, then ask the next question
      readBack(r);
    } else if ((viaVoice || I.mode === "voice") && !ui.hfPaused) speak(r.speech || r.reply); // paused: quiet until Resume
  } catch (e) { toast("Something went wrong. Please try again in a moment."); I.busy = false; setV("idle"); }
  render(); scrollChat();
  // Back to the typing box, but on a phone only after a typed answer: otherwise the keyboard would open by itself.
  const box = $("#chat-input"), typed = Boolean(extra && extra.typed);
  if (box && !viaVoice && I.mode !== "voice" && (typed || (!TOUCH && (text || !EMBED)))) box.focus(); // inside the website, the greeting must not pull the page down
}
function scrollChat() { const c = $("#chat"); if (c) c.scrollTop = c.scrollHeight; }
function unconfirm() { S.start.details_confirmed = false; touched(1); }

/* ---------- the assistant's voice: the best voice on this device, a sentence at a time ---------- */
let voicePick = {}, sayGen = 0;
if (window.speechSynthesis) speechSynthesis.onvoiceschanged = () => { voicePick = {}; if (S && S.step === 1 && S.intake.mode === "voice" && vstate === "idle") render(); };
const VOICE_KEY = "gha-voice-";
const isLekha = (v) => /^lekha\b/i.test(v.name);
function voicesFor(lang) {
  const all = window.speechSynthesis && speechSynthesis.getVoices ? speechSynthesis.getVoices() : [];
  // Lekha (Apple's Indian female voice) is the assistant's voice in both languages when it is installed
  return all.filter((v) => (lang === "hi" ? /^hi/i : /^en/i).test(v.lang) || isLekha(v));
}
/** How natural a voice sounds, from its name and language (higher is better). Free voices only. */
function voiceScore(v, lang) {
  const n = v.name, local = lang === "hi" ? /^hi/i.test(v.lang) : /^en[-_]IN/i.test(v.lang);
  if (isLekha(v)) return /premium|enhanced/i.test(n) ? 101 : 100; // the team's chosen voice (issue #60)
  let q = /natural|neural|online/i.test(n) ? 50 : /premium/i.test(n) ? 45 : /enhanced/i.test(n) ? 40 : /google/i.test(n) ? 35
    : /siri/i.test(n) ? 30 : 0;
  if (!q && /^(rishi|veena|lekha|isha|sangeeta|kalpana|hemant|ravi|heera)$/i.test(n.replace(/\s*\(.*\)$/, ""))) q = 12; // basic Indian voices
  if (!q && /^(samantha|daniel|karen|moira|tessa|serena|alex)$/i.test(n.replace(/\s*\(.*\)$/, ""))) q = 15; // clear basic English voices
  return q + (local ? 8 : 0) + (/female|neerja|swara|lekha|veena|isha|samantha|ava|zoe/i.test(n) ? 1 : 0);
}
function pickVoice(lang) {
  if (lang in voicePick) return voicePick[lang];
  const pool = voicesFor(lang);
  if (!pool.length) return null;
  let saved = ""; try { saved = localStorage.getItem(VOICE_KEY + lang) || ""; } catch (e) { /* private mode */ }
  const chosen = saved && pool.find((v) => v.name === saved);
  // A natural-sounding English voice beats a robotic Indian one; among good voices, an Indian one wins.
  return (voicePick[lang] = chosen || pool.slice().sort((x, y) => voiceScore(y, lang) - voiceScore(x, lang))[0]);
}
function voiceSelect() {
  const pool = voicesFor(S.lang);
  if (pool.length < 2) return "";
  const cur = pickVoice(S.lang);
  const opts = pool.slice().sort((x, y) => voiceScore(y, S.lang) - voiceScore(x, S.lang))
    .map((v) => `<option value="${esc(v.name)}" ${cur && cur.name === v.name ? "selected" : ""}>${esc(v.name.replace(/^Microsoft /, ""))}</option>`).join("");
  return `<label class="voice-pick"><span>Voice</span><select class="input" data-in="voice" aria-label="Choose PaiseBodyguard's voice" data-no-tr>${opts}</select></label>`;
}
function sentences(text) {
  return (text.replace(/•/g, "").match(/[^.!?।]+[.!?।]+[)"”’]*|[^.!?।]+$/g) || [text]).map((x) => x.trim()).filter(Boolean);
}
function handsFree() { return S.intake.mode === "voice" && !ui.hfPaused && (!S.intake.done || ui.editing) && S.step === 1 && S.intake.view === "chat"; }
function speechStarted(text) { ui.saying = text; setV("speaking"); render(); startBargeIn(text); }
function speechEnded(onDone) {
  stopBargeIn(); setV("idle"); render();
  const go = () => { if (onDone) onDone(); else if (handsFree()) listen(); }; // hands-free: listen again when the assistant has finished
  if (canBarge()) return go();
  const g = sayGen; // on speakers, wait for the room's echo of the last words to die away
  setTimeout(() => { if (g === sayGen && vstate === "idle" && !rec) go(); }, HF.tailMs);
}
/** Stop any speech, the browser's or Sarvam's. */
function hush() { if (window.speechSynthesis) speechSynthesis.cancel(); if (player && player.src) player.pause(); }

/* ---------- Sarvam, the optional better voice (issue #89, ADR 022): only when the server has a key ----------
 * On any error it is switched off for this visit and the browser's own speech takes over. */
let sarvamFailed = false, player = null;
const SILENT = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=";
function sarvamOn() { return Boolean(CFG && CFG.better_voice) && !sarvamFailed && Boolean(window.MediaRecorder && navigator.mediaDevices); }
function sarvamOff() { sarvamFailed = true; if (SR === SarvamSR) SR = null; }
/** One player for everything, first used inside a tap: iPhones then let it speak later without another tap. */
function unlockPlayer() { if (sarvamOn() && !player) { player = new Audio(SILENT); player.play().catch(() => {}); } }
async function sarvamSay(text, onDone) {
  unlockPlayer();
  const gen = ++sayGen;
  try {
    const { audio } = await api("POST", "/api/speech/say", { text, lang: S.lang, sig: (S.intake.say || {})[text] || "" });
    if (gen !== sayGen) return;
    player.onended = () => { if (gen === sayGen && vstate === "speaking") speechEnded(onDone); };
    player.src = "data:audio/mpeg;base64," + audio;
    await player.play();
    if (gen === sayGen) speechStarted(text); else player.pause();
  } catch (e) {
    if (gen !== sayGen) return;
    sarvamOff(); render(); speak(text, onDone);
  }
}
/** Records one answer and has it written down by Sarvam. Used like the browser's SpeechRecognition; as it gives no words
 * while the person talks, it finds the silence at the end by loudness. */
class SarvamSR {
  constructor() { this.silence = 1400; }
  async start() {
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    } catch (e) { return this.finish("not-allowed"); }
    if (this.dead) return this.close();
    const chunks = [];
    this.recorder = new MediaRecorder(this.stream);
    this.recorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
    this.recorder.onstop = () => this.write(new Blob(chunks, { type: this.recorder.mimeType || "audio/webm" }));
    this.recorder.start();
    this.ctx = new (window.AudioContext || window.webkitAudioContext)();
    const an = this.ctx.createAnalyser(); an.fftSize = 1024;
    this.ctx.createMediaStreamSource(this.stream).connect(an);
    const buf = new Uint8Array(an.fftSize), t0 = Date.now();
    let floor = 0.01, loud = 0, last = 0;
    this.timer = setInterval(() => {
      an.getByteTimeDomainData(buf);
      let sum = 0; for (const v of buf) sum += ((v - 128) / 128) ** 2;
      const level = Math.sqrt(sum / buf.length), now = Date.now();
      const el = $("#vmeter"); if (el) el.style.setProperty("--lvl", Math.min(1, level * 5).toFixed(2));
      if (level > Math.max(0.02, floor * 3)) { last = now; if (++loud === 3) { this.spoke = true; if (this.onvoice) this.onvoice(); } } // ~150 ms of voice
      else { if (!this.spoke) loud = 0; floor = floor * 0.95 + level * 0.05; }
      if ((this.spoke && now - last > this.silence) || now - t0 > 28000) this.stop(); // Sarvam takes up to 30 seconds
    }, 50);
  }
  stop() {
    if (this.dead || this.stopping) return;
    this.stopping = true; clearInterval(this.timer);
    if (this.recorder && this.recorder.state !== "inactive") this.recorder.stop(); else this.finish();
  }
  abort() { this.dead = true; this.close(); }
  close() {
    clearInterval(this.timer);
    if (this.recorder && this.recorder.state !== "inactive") { this.recorder.onstop = null; this.recorder.stop(); }
    if (this.stream) this.stream.getTracks().forEach((t) => t.stop());
    if (this.ctx && this.ctx.state !== "closed") this.ctx.close();
  }
  async write(blob) {
    this.close();
    if (this.dead || !this.spoke) return this.finish(); // nothing was said: nothing is sent
    setV("thinking");
    try {
      const res = await fetch(`/api/speech/hear?lang=${S.lang}`, { method: "POST", headers: { "Content-Type": blob.type }, body: blob });
      if (!res.ok) throw new Error(String(res.status));
      const { text } = await res.json();
      if (!this.dead && text && this.onresult) this.onresult({ results: [[{ transcript: text }]] });
      this.finish();
    } catch (e) { sarvamOff(); this.finish(SR ? "" : "network"); } // asked again, with the browser's own recognition
  }
  finish(error) {
    if (this.dead) return;
    this.dead = this.over = true;
    if (error && this.onerror) this.onerror({ error });
    if (this.onend) this.onend();
  }
}
function speak(text, onDone) {
  hush();
  if (text && sarvamOn()) return sarvamSay(text, onDone);
  if (!window.speechSynthesis || !text) { if (onDone) onDone(); else if (handsFree()) listen(); return; }
  let started = false;
  const gen = ++sayGen, parts = sentences(text), v = pickVoice(S.lang);
  parts.forEach((part, i) => {
    const u = new SpeechSynthesisUtterance(part);
    u.lang = S.lang === "hi" ? "hi-IN" : "en-IN";
    if (v) { u.voice = v; u.lang = v.lang; }
    u.rate = (S.lang === "hi" ? 1.05 : 1.12) + (v && voiceScore(v, S.lang) < 30 ? 0.08 : 0); // natural pace; basic voices a little quicker
    // A person's voice rises on a question and moves a little between sentences; a flat pitch sounds robotic.
    const ask = /[?？]\s*$/.test(part);
    u.pitch = ask ? 1.1 : [1.02, 0.97, 1.04, 0.99][i % 4];
    if (ask) u.rate -= 0.04; // questions a touch slower, so they are easy to follow
    if (i === 0) u.onstart = () => { if (gen !== sayGen) return; started = true; speechStarted(text); };
    if (i === parts.length - 1) u.onend = () => {
      if (gen === sayGen && vstate === "speaking") speechEnded(onDone);
    };
    speechSynthesis.speak(u); // one sentence each: starts sooner, and long speech isn't cut off
  });
  // a device with no working voice must not leave the person waiting: carry on as if it had been said (it is on screen)
  setTimeout(() => { if (started || gen !== sayGen) return; sayGen++; hush(); if (onDone) onDone(); else if (handsFree()) listen(); }, HF.noVoiceMs);
}
/** Say the current question, then listen for the answer. */
function sayQuestion() {
  const last = S.intake.msgs.filter((m) => m.role === "agent").pop();
  if (last && (window.speechSynthesis || sarvamOn())) speak(last.speech || last.text); else if (SR && handsFree()) listen();
}
function stopSpeaking() { sayGen++; stopBargeIn(); hush(); setV("idle"); render(); }

/* ---------- interrupting by voice (Chrome and Edge): stop talking when the person starts talking ----------
 * Only with headphones. On laptop speakers the microphone hears the assistant's own voice (the browser's echo
 * cancelling doesn't cover its own speech synthesis) and mishears it as new words, so it would "interrupt" itself
 * and record its own voice as the answer. On speakers it listens only after it has finished speaking (ADR 026). */
const HP_KEY = "gha-headphones";
let hpChoice = (() => { try { const v = localStorage.getItem(HP_KEY); return v === null ? null : v === "1"; } catch (e) { return null; } })();
let hpDetected = false;
async function detectHeadphones() {
  try {
    const outs = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "audiooutput" && d.label);
    const was = hpDetected;
    hpDetected = outs.some((d) => /head|ear|bud|airpod|bluetooth|hands-?free/i.test(d.label) && !/speaker/i.test(d.label));
    if (was !== hpDetected) render();
  } catch (e) { /* no device list: treat as speakers */ }
}
if (navigator.mediaDevices && navigator.mediaDevices.addEventListener) navigator.mediaDevices.addEventListener("devicechange", detectHeadphones);
/** True when talking over the assistant can interrupt it: headphones on (chosen, or detected). */
function canBarge() { return hpChoice === null ? hpDetected : hpChoice; }
let barge = null;
function words(t) { return String(t).toLowerCase().match(/[\p{L}\p{N}]+/gu) || []; }
/** One word is enough to interrupt when it is an answer or a "stop"; other single words may be the speakers misheard. */
const SHORT_ANSWER = new RegExp("^(?:\\d[\\d,.]*|yes|yeah|no|nope|skip|wait|stop|hello|sorry|wrong|today|yesterday|now|upi|card|wallet|cash|net|banking|link|call|job|police|qr"
  + "|sbi|hdfc|icici|axis|kotak|pnb|gpay|phonepe|paytm|bhim|haan|han|nahi|nahin|ruko|rukiye|galat|aaj|kal|parso|lakh|crore|thousand|hundred|hazaar|hazar"
  + "|हाँ|हां|नहीं|रुको|रुकिए|गलत|ग़लत|आज|कल|परसों|कार्ड|वॉलेट|यूपीआई|लाख|करोड़|हज़ार|हजार)$", "iu");
function startBargeIn(saying) {
  if (!SR || SR === SarvamSR || IS_SAFARI || barge || !handsFree() || !canBarge()) return;
  const own = new Set(words(saying));
  try {
    const b = barge = new SR();
    b.lang = S.lang === "hi" ? "hi-IN" : "en-IN";
    b.interimResults = true; b.continuous = true; b.maxAlternatives = 4;
    b.onresult = (e) => {
      if (barge !== b) return;
      const res = Array.from(e.results);
      const isFresh = (w) => !own.has(w); // the assistant's own voice coming back through the speakers is ignored
      const from = res.findIndex((r) => words(r[0].transcript).some(isFresh)); // before that, only its own words
      if (from < 0) return;
      const heard = words(res.slice(from).map((r) => r[0].transcript).join(" "));
      const fresh = heard.filter(isFresh);
      const short = fresh.length === 1 && heard.length <= 3 && SHORT_ANSWER.test(fresh[0]);
      if (!short && !(fresh.length >= 2 && fresh.length / heard.length > 0.5)) return;
      // Stop talking and go on listening with the same recogniser, so nothing they say is lost.
      barge = null; b.onend = null;
      sayGen++; hush();
      listen("", { adopt: b, own, from, first: e });
    };
    b.onerror = () => {};
    b.onend = () => { if (barge === b && vstate === "speaking") { try { b.start(); } catch (e) { barge = null; } } };
    b.start();
  } catch (e) { barge = null; }
}
function stopBargeIn() { if (!barge) return; const b = barge; barge = null; b.onend = null; try { b.abort(); } catch (e) { /* already stopped */ } }

async function startMeter() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    detectHeadphones();
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const an = ctx.createAnalyser(); an.fftSize = 256;
    ctx.createMediaStreamSource(stream).connect(an);
    const buf = new Uint8Array(an.frequencyBinCount);
    meter = { stream, ctx, raf: 0 };
    const tick = () => {
      an.getByteTimeDomainData(buf);
      let peak = 0; for (const v of buf) peak = Math.max(peak, Math.abs(v - 128));
      const el = $("#vmeter"); if (el) el.style.setProperty("--lvl", Math.min(1, peak / 64).toFixed(2));
      meter.raf = requestAnimationFrame(tick);
    };
    tick();
  } catch (e) { meter = null; } // the meter is only a visual aid; listening still works without it
}
function stopMeter() {
  if (!meter) return;
  cancelAnimationFrame(meter.raf); meter.stream.getTracks().forEach((t) => t.stop()); meter.ctx.close(); meter = null;
}
/** Live captions: what the person is saying, shown as they say it. */
function live(text) {
  text = hideSecrets(text); // an OTP or PIN said out loud is never shown
  ui.liveText = text;
  let el = $("#live-cap");
  if (!el && text && $("#chat")) { el = document.createElement("div"); el.className = "msg user live"; el.id = "live-cap"; el.setAttribute("aria-live", "off"); el.setAttribute("data-no-tr", ""); $("#chat").appendChild(el); }
  if (el) { dirty(el); if (text) el.textContent = text; else el.remove(); }
  scrollChat();
}
/** What was heard so far. Chrome on Android repeats the whole sentence in each result: then only the longest counts. */
function heardText(res) {
  const out = [];
  for (const r of res) {
    const t = r[0].transcript.trim(), last = out[out.length - 1];
    if (/Android/i.test(navigator.userAgent) && last && t.toLowerCase().startsWith(last.toLowerCase())) out[out.length - 1] = t; else if (t) out.push(t);
  }
  return out.join(" ");
}
/** Say what was noted, leave a pause for a correction, then ask the next question. Speaking up at any moment stops it. */
function readBack(r) {
  ui.rest = r.speech_rest;
  speak(r.readback, () => {
    if (!SR || !handsFree() || rec) { ui.rest = null; speak(r.speech_rest); return; }
    ui.fixWindow = true;
    listen("", { waitMs: HF.fixMs });
  });
}
/** After the read-back: "yes" carries on with the next question, anything else is a correction or an answer. */
function answerTo(rest, text, alts) {
  if (rest && SAYS_YES.test(text)) speak(rest);
  else intakeTurn(text, true, alts, rest ? { fix: true } : undefined); // the same path as typing: the server hides any OTP or PIN
}
const SAYS_YES = /^\W*(yes|yeah|yep|right|correct|that'?s right|ok(ay)?|haan|ha|ji|sahi|हाँ|हां|जी|सही)\W*$/i;
/* ---------- hands-free listening (ADR 019) ----------
 * Timings in milliseconds; a test can set window.GHA_HF before the page loads to make them short. */
const HF = Object.assign({ tailMs: 450, silenceMs: 1400, patientMs: 2000, noSpeechMs: 8000, capMs: 60000, fixMs: 3000, noVoiceMs: 4000 }, window.GHA_HF || {});
const MIC_FATAL = ["not-allowed", "service-not-allowed", "audio-capture", "network"]; // voice can't work here: go back to typing
const SORRY = "Sorry, I didn't catch that. Please say it again, or type it.";
let hfMisses = 0, recTimers = [];
function clearRecTimers() { recTimers.forEach(clearTimeout); recTimers = []; }
/** Stop listening without sending anything (the person typed, paused or stopped). */
function cancelListen() {
  clearRecTimers();
  if (rec) { const r = rec; rec = null; r.onend = null; r.onerror = null; r.onresult = null; try { r.abort(); } catch (e) { /* already stopped */ } }
  stopMeter(); ui.fixWindow = false; live("");
}
function quiet() { cancelListen(); ui.rest = null; stopBargeIn(); sayGen++; hush(); setV("idle"); }
/** The cursor goes to the typing box, except on a phone or tablet, where that would open the keyboard by itself. */
function focusBox() { if (!TOUCH) setTimeout(() => { const box = $("#chat-input"); if (box) box.focus(); }, 0); }
function pauseHandsFree(note) { quiet(); ui.hfPaused = true; ui.hfNote = note || ""; render(); focusBox(); }
function stopHandsFree(note) { quiet(); S.intake.mode = "text"; ui.hfPaused = false; ui.hfNote = note || ""; hfMisses = 0; save(); render(); focusBox(); }
/** Nothing was heard: say so once and listen again; the second time, pause and let the person type. */
function heardNothing() {
  if (ui.editing && S.intake.done) { ui.editing = false; render(); return; } // back from the review, and nothing more to change
  hfMisses++;
  if (hfMisses >= 2) return pauseHandsFree("I couldn't hear you, so hands-free is paused. Type your answer, or tap Resume.");
  ui.hfNote = SORRY; render();
  speak(S.lang === "hi" ? "माफ़ कीजिए, मैं सुन नहीं पाई। कृपया फिर से बोलिए, या लिख दीजिए।" : SORRY); // when it ends, hands-free listens again
}
/** Listen for one answer. It is sent only after a silence of about 1.4 s (2 s where numbers are read out), whichever
 * pauses the browser makes on its own: if the browser stops early, it listens again and adds to what was heard.
 * opts: adopt/from/first = go on with the recogniser that heard the interruption; waitMs = give up after this silence. */
function listen(heardSoFar = "", opts = {}) {
  if (rec) { rec.over = true; rec.stop(); return; }
  stopBargeIn(); sayGen++;
  hush();
  clearRecTimers();
  const rest = opts.rest !== undefined ? opts.rest : ui.rest; // set while a read-back is being said or checked
  ui.rest = null;
  const since = opts.since || Date.now();
  let said = "", alts = opts.alts || [], missed = false, failed = "";
  const join = (t) => (heardSoFar ? heardSoFar + " " : "") + t;
  const r = rec = opts.adopt || (sarvamOn() ? new SarvamSR() : new SR());
  r.lang = S.lang === "hi" ? "hi-IN" : "en-IN";
  r.interimResults = true;
  r.maxAlternatives = 4; // other guesses at what was said; the assistant tries them if the first makes no sense
  r.continuous = true; // a short pause doesn't end the answer
  const asking = String((S.intake.msgs.filter((m) => m.role === "agent").pop() || {}).slot || "").replace(/^re:/, "");
  const silence = ["utr", "payee", "amount"].includes(asking) ? HF.patientMs : HF.silenceMs;
  const done = () => { if (rec === r) { r.over = true; try { r.stop(); } catch (e) { /* already stopped */ } } };
  // An interruption can start with the assistant's own last words in it ("Got it 5,000 rupees no it's 6,000"): leave those out.
  const theirs = (t) => {
    if (!opts.own) return t;
    const parts = t.split(/\s+/), i = parts.findIndex((w) => words(w).some((x) => !opts.own.has(x)));
    return i >= 3 ? parts.slice(i).join(" ") : t;
  };
  let pause = 0;
  const waitForSilence = () => { clearTimeout(pause); pause = setTimeout(done, silence); recTimers.push(pause); };
  recTimers.push(setTimeout(done, Math.max(0, HF.capMs - (Date.now() - since)))); // never listen for more than about a minute
  if (heardSoFar) waitForSilence();
  else {
    const nothing = setTimeout(() => { if (rec === r && !said.trim()) { missed = true; done(); } }, opts.waitMs || HF.noSpeechMs);
    recTimers.push(nothing);
    r.onvoice = () => clearTimeout(nothing);
  }
  r.silence = silence;
  r.onresult = (e) => {
    const res = Array.from(e.results).slice(opts.from || 0);
    said = theirs(heardText(res));
    const last = res[res.length - 1], before = heardText(res.slice(0, -1));
    alts = last ? Array.from(last).slice(1).map((a) => join(theirs((before ? before + " " : "") + a.transcript)).trim()).filter(Boolean) : [];
    live(join(said));
    waitForSilence();
  };
  r.onerror = (e) => {
    if (e.error === "aborted") return;
    if (e.error === "no-speech") { missed = true; return; }
    if (MIC_FATAL.includes(e.error)) { failed = e.error; return; }
    toast(MIC_ERRORS[e.error] || "I couldn't hear that. Try again, or type.");
  };
  r.onend = () => {
    if (rec !== r) return;
    const all = join(said).trim();
    clearRecTimers(); rec = null; stopMeter();
    // the browser stopped at a pause, but the person may not have finished: keep listening for the rest of the silence
    if (said.trim() && !r.over && !failed && Date.now() - since < HF.capMs) return listen(all, { since, rest, alts });
    ui.fixWindow = false; setV("idle"); live(""); render();
    if (failed) return stopHandsFree(MIC_ERRORS[failed]);
    if (all) { hfMisses = 0; ui.hfNote = ""; answerTo(rest, all, alts); }
    else if (rest) speak(rest); // nothing to correct: the next question
    else if (handsFree()) heardNothing();
    else if (missed) toast(MIC_ERRORS["no-speech"]);
  };
  if (opts.adopt) r.onresult(opts.first);
  else try { r.start(); } catch (e) { rec = null; ui.fixWindow = false; clearRecTimers(); if (handsFree()) stopHandsFree("I couldn't hear that. Try again, or type."); else toast("I couldn't hear that. Try again, or type."); return; }
  setV("listening");
  render();
  if (join(said).trim()) live(join(said));
  if (!IS_SAFARI && !TOUCH && !rest && !(r instanceof SarvamSR)) startMeter(); // a second microphone user stops recognition in Safari, and can move the sound to the earpiece on Android
}
/** The confirmed answers fill in steps 2 and 4, so nobody types them twice. */
function applyIntake() {
  const a = S.about, d = S.details, I = S.intake;
  const v = (k) => iv(k).trim();
  if (CFG.scam_types.includes(v("scam_type"))) a.scam_type = v("scam_type");
  if (["yes", "no", "not_sure"].includes(v("coerced"))) a.coerced = v("coerced");
  a.name = v("name"); a.phone = v("phone"); a.story = scrub(v("story")).slice(0, 1000);
  a.payment_method = v("payment"); a.payment_app = v("app");
  const dt = v("datetime");
  if (dt) {
    const day = dt.slice(0, 10), today = CFG.today.slice(0, 10);
    const hrs = dt.includes("T") ? (new Date(CFG.today) - new Date(dt)) / 36e5 : null;
    a.when = hrs !== null && hrs >= 0 && hrs < 1 ? "just_now" : hrs !== null && hrs >= 0 && hrs <= 2 ? "1_2_hours" : day === today ? "today" : day < today ? "earlier" : "";
    a.when_date = a.when === "earlier" ? day : "";
  }
  const utr = v("utr").replace(/\D/g, "");
  I.told = {
    amount: v("amount").replace(/[^\d.]/g, ""), datetime: dt ? (dt.includes("T") ? dt : dt + "T00:00") : "", time_missing: Boolean(dt) && !dt.includes("T"),
    bank: CFG.banks.includes(v("bank")) ? v("bank") : "", utr, utr_missing: !utr && Boolean(I.fields.utr?.none) && !("utr" in I.edits), payee: mask(v("payee"), [], true),
  };
  for (const k of ["amount", "datetime", "bank", "utr", "payee"]) if (I.told[k]) d[k] = I.told[k];
  if (I.told.utr_missing) d.utr_missing = true;
  S.start.details_confirmed = true;
}
/** After the proof is read: what the person told us fills gaps, and a clash is shown for them to settle. */
function mergeTold() {
  const t = S.intake.told || {}, d = S.details;
  const same = (k, a, b) => k === "amount" ? Number(a) === Number(b) : k === "utr" ? a.replace(/\D/g, "") === b.replace(/\D/g, "") : a.trim().toLowerCase() === b.trim().toLowerCase();
  for (const k of ["amount", "datetime", "bank", "utr", "payee"]) {
    if (!t[k]) continue;
    const read = String(d[k] || "");
    if (!read.trim()) {
      d[k] = t[k];
      S.fstate[k] = k === "datetime" && t.time_missing ? { status: "missing", resolved: false, note: "You gave the date but not the time. Please set the time." } : { status: "clear", resolved: true, note: "" };
    } else if (!same(k, read, t[k])) {
      const show = (x) => k === "datetime" ? fmtDt(x) : k === "amount" ? `₹${fmtInr(amountNum(x))}` : k === "bank" ? bankShort(x) : x;
      S.fstate[k] = { status: "check", resolved: false, note: `You told us ${show(t[k])}. Your proof says ${show(read)}. Check which is right.` };
    }
  }
  if (t.utr_missing && !String(d.utr || "").trim()) { d.utr_missing = true; S.fstate.utr = { status: "clear", resolved: true }; }
}

function chips(group, options, value, label) {
  return `<div class="chips" role="radiogroup" aria-label="${esc(label)}">${options.map(([v, l]) =>
    `<button class="chip" role="radio" aria-checked="${v === value}" data-act="chip" data-group="${group}" data-value="${esc(v)}">${esc(l)}</button>`).join("")}</div>`;
}
function view2() {
  const a = S.about;
  return `${topbar()}${progress()}${heading(2)}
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
      <textarea class="input" id="story" data-in="about.story" maxlength="1000" placeholder="I got an SMS that my account would be blocked and clicked the link…">${esc(scrub(a.story))}</textarea>
      <p class="hint" style="margin-bottom:0">Leave these empty and the letters show blanks for you to fill in.</p>
    </details>
    ${adviceCard()}
    ${hint(a.coerced === "yes" ? "<b>Forced to pay? Your case is marked urgent.</b>" : "Forced to pay? The case is marked urgent.")}
    ${footer(2, t("c2"))}`;
}

function view3() {
  const p = S.proof;
  if (ui.phase === "reading") {
    return `${topbar()}${progress()}<h1 id="title" tabindex="-1">Reading your proof…</h1><p class="sub">This takes a few seconds.</p>
      <div class="card center"><div class="spinner" role="img" aria-label="Reading"></div><p>Finding the amount, date, bank, UTR and UPI ID.</p>
      ${p.kind === "image" ? `<p class="hint" style="justify-content:center">Reading your screenshot on this computer… <span id="ocr-progress"></span></p>` : ""}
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
  return `${topbar()}${progress()}${heading(3)}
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
      <textarea class="input" id="sms" data-in="sms" placeholder="₹25,000 आपके खाते XX1234 से UPI द्वारा डेबिट…">${esc(p.kind === "sms" || p.kind === "sample" ? scrub(p.text) : "")}</textarea>
      ${p.kind === "sample" ? `<p class="field-msg good">Example: ${esc(p.sample_id)}</p>` : ""}
      <p class="hint">Hide your OTP and account balance before you upload anything.</p>
      <button class="btn secondary" data-act="samples">Try an example</button>
    </div>
    ${docsCard()}
    ${hint("No screenshot or SMS? Tap “Type instead” to type the details yourself.")}
    ${footer(3, t("c3"), `<button class="btn secondary" data-act="manual">${esc(t("c3b"))}</button>`)}`;
}

function docsCard() {
  const list = S.advice?.documents || [];
  const files = S.attachments || [];
  return `<section class="card docs"><h2>Keep these ready</h2>
    ${list.length ? `<ul class="ticks">${list.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}
    <p class="fl" style="margin:14px 0 6px">Supporting files <span class="opt">(optional)</span></p>
    ${files.length ? `<ul class="files">${files.map((f, i) => `<li data-no-tr>${ICON.file}<span>${esc(f.name)}</span><small>${fmtSize(f.size)}</small><button class="link" data-act="remove-file" data-i="${i}" aria-label="Remove ${esc(f.name)}">Remove</button></li>`).join("")}</ul>` : ""}
    ${files.length < 6 ? `<label class="drop small-drop" for="attach">${ICON.upload}<span><strong>Add a file</strong><small>Photo or PDF, up to 5 MB each, up to 6 files</small></span></label>
    <input type="file" id="attach" accept="image/png,image/jpeg,image/webp,application/pdf" data-in="attach" class="sr-only" multiple>` : ""}
    <p class="hint" style="margin:8px 0 0">Files stay with your case on this device so you have them when you report. They are not checked or sent to anyone.</p>
  </section>`;
}
async function addFiles(fileList) {
  for (const file of Array.from(fileList)) {
    if ((S.attachments || []).length >= 6) { toast("Up to 6 files can be added."); break; }
    if (!/^(image\/(png|jpeg|webp)|application\/pdf)$/.test(file.type)) { toast("Only photos (PNG, JPEG, WebP) and PDF files can be added."); continue; }
    if (file.size > 5 * 1024 * 1024) { toast("That file is too large. Files can be up to 5 MB."); continue; }
    const data = await new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(String(r.result).split(",")[1]); r.onerror = rej; r.readAsDataURL(file); });
    try {
      const att = await api("POST", "/api/upload", { name: file.name, data });
      S.attachments = [...(S.attachments || []), att];
      save(); render(); toast("File added");
    } catch (e) { toast(e.message); }
  }
}
function rowValue(k) {
  const d = S.details;
  if (k === "amount") return d.amount ? `₹${fmtInr(amountNum(d.amount))}` : "";
  if (k === "datetime") return fmtDt(d.datetime);
  if (k === "bank") return d.bank ? bankShort(d.bank) : "";
  if (k === "utr") return d.utr_missing ? "I don't have it yet" : d.utr.replace(/\s/g, "").replace(/(\d{4})(?=\d)/g, "$1 ");
  if (k === "payee") return d.payee_unknown ? "I don't know" : mask(d.payee, [], true);
  if (k === "account_last4") return d.account_last4 ? `•••• ${d.account_last4}` : "";
  return "";
}
function rowClass(k) {
  const fs = S.fstate[k] || {};
  if (k !== "account_last4" && !fs.resolved && ["check", "missing"].includes(fs.status)) return fs.status;
  return fieldError(k) ? "bad" : "";
}
function rowWhy(k) {
  const fs = S.fstate[k] || {};
  const err = fieldError(k);
  if (k === "account_last4") return err;
  if (!fs.resolved && fs.note) return fs.note;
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
  return { clear: "›", check: "check", missing: "missing" }[fs.status] || "›";
}
function editor(k) {
  const d = S.details;
  const fs = S.fstate[k] || {};
  const err = fieldError(k);
  let input = "";
  if (k === "amount") input = `<input class="input" id="f-amount" data-in="field" data-k="amount" inputmode="decimal" placeholder="e.g. 25000" value="${esc(d.amount)}">`;
  if (k === "datetime") input = `<input class="input" id="f-datetime" type="datetime-local" data-in="field" data-k="datetime" max="${CFG.today}" value="${esc(d.datetime)}">`;
  if (k === "bank") input = `<select class="input" id="f-bank" data-in="field" data-k="bank"><option value="">Choose your bank</option>${CFG.banks.map((b) => `<option ${b === d.bank ? "selected" : ""}>${esc(b)}</option>`).join("")}</select>`;
  if (k === "utr") input = d.utr_missing ? `<p class="field-msg">The call script will say “I don't have the UTR yet.” Add it later if you find it.</p>`
    : `<input class="input" id="f-utr" data-in="field" data-k="utr" inputmode="numeric" placeholder="12 digits" autocomplete="off" value="${esc(d.utr)}">`;
  if (k === "payee") input = d.payee_unknown ? `<p class="field-msg">Marked as not known.</p>`
    : `<input class="input" id="f-payee" data-in="field" data-k="payee" placeholder="e.g. name@ybl" autocomplete="off" value="${esc(mask(d.payee, [], true))}">`;
  if (k === "account_last4") input = `<input class="input" id="f-account_last4" data-in="field" data-k="account_last4" inputmode="numeric" maxlength="4" placeholder="last 4 digits only" value="${esc(d.account_last4)}">`;
  const okLabel = fs.resolved || !["check", "missing"].includes(fs.status) ? "Done" : fs.status === "check" ? "Looks right" : "Save";
  const extra = k === "utr" ? `<button class="btn small secondary" data-act="toggle-flag" data-flag="utr_missing">${d.utr_missing ? "I have the UTR" : "I don't have it yet"}</button>`
    : k === "payee" ? `<button class="btn small secondary" data-act="toggle-flag" data-flag="payee_unknown">${d.payee_unknown ? "I know it" : "I don't know"}</button>` : "";
  return `<div class="editor">
    <label class="sr-only" for="f-${k}">${esc(fieldLabel(FIELDS.find((f) => f.k === k)))}</label>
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
    : p.kind === "manual" ? "" : `<div class="box evidence" aria-label="Your SMS (account numbers hidden)">${esc(r?.evidence_text || "")}</div>`;
  const rows = FIELDS.map((f) => {
    const open = ui.open === f.k;
    const cls = rowClass(f.k);
    const val = rowValue(f.k);
    const why = open ? "" : rowWhy(f.k);
    return `<div class="frow ${cls}" id="row-${f.k}">
      <button class="head" data-act="row" data-k="${f.k}" aria-expanded="${open}">
        <span class="lbl">${esc(fieldLabel(f))}</span><span class="val ${val ? "" : "empty"}">${esc(val || (f.optional ? "—" : "Not found"))}</span>
        <span class="tag">${esc(open ? "close" : rowTag(f.k))}</span></button>
      ${why ? `<p class="why" style="padding:0 14px 10px;margin:0">${esc(why)}</p>` : ""}
      ${open ? editor(f.k) : ""}</div>`;
  }).join("");
  const se = S.serverErrors || {};
  const seList = Object.entries(se).filter(([k]) => k !== "unresolved");
  return `${topbar()}${progress()}
    ${p.kind === "manual" ? `<h1 id="title" tabindex="-1">Type the details</h1><p class="sub">Copy them from your bank app or SMS. Tap a row to fill it in.</p>` : heading(4)}
    ${r?.note ? `<div class="box check">${esc(r.note)}</div>` : ""}
    <div class="card">${ev}${rows}
      <div class="legend">${pill("done", "Clear")}${pill("check", "Check")}${pill("urgent", "Missing")}</div>
      ${p.kind === "manual" || p.kind === "image" ? `<div class="box urgent" style="margin-top:12px">Never type your OTP, PIN or full card number here.</div>` : ""}
    </div>
    ${seList.length ? `<div class="box urgent" role="alert">${seList.map(([, m]) => esc(m)).join("<br>")}</div>` : ""}
    ${hint("Highlighted fields were hard to read. Confirm them before we draft. Leave “Your account” empty if you like.")}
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
    ? `<div class="box urgent"><b>You were forced to pay, so this is urgent.</b> Report it as soon as you can.</div>`
    : tri.urgency === "high" ? `<div class="box urgent"><b>Your payment was ${ago} ago.</b> Reporting it now gives the best chance to have the money put on hold while it is still in an account.</div>`
    : `<div class="box check">Your payment was ${ago} ago. Reporting it still helps: money can be on hold further along the chain.</div>`;
  const c = ackCheck(S.ack);
  return `${topbar()}${progress()}${heading(5)}
    ${banner}
    <div class="box blue" id="report-optional"><b>Trying the app with a made-up case? Please don't call 1930 or file a complaint. Just continue.</b><br><span>Calling 1930 or filing online is your choice, any time. The app never needs it: you can continue without.</span></div>
    <div class="card report-ways">
      <h2>Two official ways to report</h2>
      <div class="helpline"><span><b>Call 1930</b><small>National cyber crime helpline · free · 24 hours</small></span><a class="btn small" href="tel:1930">${esc(t("call"))}</a></div>
      <div class="helpline"><span><b>File online</b><small>cybercrime.gov.in → Report Cyber Crime → Financial Fraud. Your complaint fields are ready on the next step.</small></span><a class="btn small secondary" href="https://cybercrime.gov.in" target="_blank" rel="noopener">Open portal</a></div>
    </div>
    <div class="card">
      <div class="doc-head"><h2>If you call 1930, say this</h2>${d.passed ? pill("done", "Checked") : pill("urgent", "Check failed")}</div>
      ${lines.map((l) => `<div class="line"><span class="tagb ${l.tag}">${esc(t(l.tag))}</span><span>${esc(l.text)}</span></div>`).join("")}
      <div class="row" style="margin-top:12px"><button class="btn secondary small" data-act="copy-script">${esc(t("copyScript"))}</button>
      </div>
    </div>
    <div class="card companion">
      <h2>On the call</h2>
      <p class="sub" style="margin:4px 0 8px">Tick each detail once you have said it, so you don't lose your place. Only to help you; nothing here is required.</p>
      ${CALL_DETAILS.map(([k, label]) => `<label class="tick ${S.said[k] ? "is-on" : ""}" for="said-${k}">
        <input type="checkbox" id="said-${k}" data-in="said" data-k="${k}" ${S.said[k] ? "checked" : ""}>
        <span><b>${esc(label)}</b><br><span class="said-v">${esc(rowValue(k) || "—")}</span></span></label>`).join("")}
    </div>
    <div class="card">
      <label class="fl" for="ack" style="margin-top:0">${esc(t("ackLabel"))} <span class="opt">(optional)</span></label>
      <input class="input ${S.ack ? (c.ok ? "good" : "bad") : ""}" id="ack" data-in="ack" inputmode="numeric" autocomplete="off" placeholder="e.g. 3120 1260 0123 45" value="${esc(S.ack)}" aria-describedby="ack-msg">
      <p class="field-msg ${S.ack ? (c.ok ? "good" : "bad") : ""}" id="ack-msg">${esc(S.ack ? (c.ok ? "✓ " + c.msg : c.msg) : "")}</p>
      <p class="hint" style="margin:0">Already reported? Add the 14-digit number from the SMS (it starts with 3 for a 1930 call, or 2 for cybercrime.gov.in). Not yet? Leave it empty and continue; you can still report later.</p>
      <label class="fl" for="officer">What did the officer tell you to do? <span class="opt">(optional)</span></label>
      <textarea class="input" id="officer" data-in="officer" maxlength="1000" placeholder="e.g. Visit the cyber cell with your bank statement">${esc(S.officer)}</textarea>
      <p class="hint" style="margin:0">Saved with your case. Long numbers are hidden except the last 4 digits. The call is not recorded.</p>
    </div>
    ${footer(5, t("c5"))}`;
}

const CALL_DETAILS = [["amount", "Amount"], ["datetime", "Date & time"], ["utr", "UTR number"], ["bank", "Bank"], ["payee", "Where the money went"]];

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
      <div class="doc-head"><h2>NCRP complaint</h2>${r.ncrp_viewed ? pill("done", "Read ✓") : pill("check", "Ready · not opened")}</div>
      <p class="sub" style="margin:6px 0 10px">Every field for cybercrime.gov.in, in order.</p>
      <div class="row"><button class="btn secondary small" data-act="copy-ncrp">Copy fields</button><button class="btn small" data-act="view-ncrp">View</button></div>
    </div>
    <div class="card">
      <div class="doc-head"><h2>${esc(bs)} dispute letter</h2>${r.letter_viewed ? pill("done", "Read ✓") : pill("check", "Ready · not opened")}</div>
      <p class="sub" style="margin:6px 0 10px">To ${esc(bs)}, asking to block and reverse.</p>
      <div class="row"><button class="btn secondary small" data-act="download-letter">Download</button><button class="btn small" data-act="view-letter">View</button></div>
    </div>
    <div class="card locked">
      <div class="doc-head"><h2>🔒 Restoration claim and escalation letters</h2>${pill("locked", "Locked")}</div>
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
      ${v.ack ? `<label class="fl">Acknowledgement number from 1930 / NCRP</label>
      <div class="input" style="display:flex;align-items:center;font-weight:700">${esc(v.ack.replace(/(\d{4})(?=\d)/g, "$1 "))}</div>`
      : `<div class="box check">Not reported yet. Call 1930 or file at cybercrime.gov.in, then add the acknowledgement number with “Update case”.</div>`}
      ${v.regime_note ? `<div class="box check">${esc(v.regime_note)}</div>` : ""}
      ${v.deadlines.map((d) => `<div class="drow ${d.tone}"><span><b>${esc(d.title)}</b><small>${esc(d.sub)}</small></span><span class="right">${esc(d.right)}</span></div>`).join("")}
      <p style="margin:6px 0"><button class="link" data-act="rules" style="font-size:.9rem">${esc(v.rules_line)} · see source ›</button></p>
      <div class="drow"><span><b>Next check</b><small>status, reminder</small></span><span class="right">${esc(v.next_check_label)}</span></div>
      <p class="center" style="margin:4px 0"><button class="link" data-act="calendar">+ Add to calendar</button></p>
      <div class="box">No reply from ${esc(v.bank_short)} by ${esc(v.escalation_from_label)}? We draft an escalation for you to approve.</div>
    </div>
    <div class="card">
      <div class="doc-head"><h2>Restoration claim</h2>${pill("done", "Ready")}</div>
      <p class="sub" style="margin:6px 0 2px">Asks police to restore any money put on hold (${esc(v.summary.Amount)}).</p>
      <p style="font-size:.88rem;margin:0 0 10px;color:var(--amber)">${esc(v.letters.restoration.rule)}</p>
      <div class="row"><button class="btn secondary small" data-act="view-doc" data-doc="restoration">View</button><button class="btn small" data-act="approve" data-doc="restoration">Approve</button></div>
    </div>
    <div class="card">
      <div class="doc-head"><h2>Escalation letter</h2>${esc_.ready ? pill("done", "Ready") : pill("check", "From " + v.escalation_from_label)}</div>
      <p class="sub" style="margin:6px 0 2px">${esc_.ready ? `Ready: ${esc(v.bank_short)} has not resolved your complaint.` : `Ready on ${esc(v.escalation_from_label)} if ${esc(v.bank_short)} has not replied.`}</p>
      <p style="font-size:.88rem;margin:0 0 10px;color:var(--amber)">${esc(esc_.rule)}</p>
      <div class="row"><button class="btn secondary small" data-act="view-doc" data-doc="escalation">View</button><button class="btn small" data-act="approve" data-doc="escalation" ${esc_.ready ? "" : "disabled"}>Approve</button></div>
      <p class="hint" style="margin-bottom:0">Approve downloads the letter. You send it yourself.</p>
    </div>
    <section class="card"><div class="doc-head"><h2>Case summary</h2>${pill("done", "Confirmed by you")}</div>
      <dl class="summary">${Object.entries(v.summary).map(([k, x]) => `<dt>${esc(k)}</dt><dd>${esc(x)}</dd>`).join("")}</dl>
      ${v.attachments && v.attachments.length ? `<p class="fl" style="margin-bottom:4px">Supporting files (kept, not verified)</p><ul class="files">${v.attachments.map((a) => `<li data-no-tr>${ICON.file}<span>${esc(a.name)}</span><small>${fmtSize(a.size)}</small></li>`).join("")}</ul>` : ""}
      <div class="row" style="margin-top:12px"><button class="btn secondary small" data-act="download-summary">Download summary</button><button class="btn secondary small" data-act="print-summary">Print</button></div>
      <p class="center" style="margin:8px 0 0"><button class="link" data-act="view-ncrp">NCRP fields</button> · <button class="link" data-act="view-letter">Bank letter</button></p>
    </section>
    <div class="card"><b>Getting money back</b>
      <ul style="margin:6px 0 0;padding-left:20px"><li>${esc(v.restoration_note)}</li>
      <li>Only money that was put on hold can be restored. A 1930 call does not reverse the payment, and nobody can promise the money comes back.</li></ul></div>
    ${v.officer_notes ? `<div class="card"><b>What the officer told you to do</b><p class="officer-notes" data-no-tr>${esc(v.officer_notes)}</p></div>` : ""}
    <details class="card"><summary>Case history</summary><ul>${v.history.map((h) => `<li>${esc(h)}</li>`).join("")}</ul></details>
    ${hint(`${esc(v.bank_short)} replied? Update the case to close it or escalate.`)}
    <div class="row"><button class="btn secondary" data-act="start-over">Start over</button><button class="btn" data-act="update">Update case</button></div>`;
}

/* ---------------- ask a question (#109) ---------------- */

/** The person's own values the server may fill into an answer (it works out the deadline; the AI never sees them). */
function askCase() {
  const amount = Number(String(S.details.amount || iv("amount")).replace(/[^\d]/g, "")) || null;
  const when = String(S.details.datetime || iv("datetime") || "").slice(0, 10);
  return { amount, bank: S.details.bank || iv("bank") || null, txn_date: /^\d{4}-\d{2}-\d{2}$/.test(when) ? when : null };
}
/** One question to /api/ask: secrets hidden and account numbers masked before it leaves the page. */
async function askQuestion(question) {
  const q = scrub(String(question || "").trim()).slice(0, 500);
  if (!q) throw new Error("Type a question first.");
  return api("POST", "/api/ask", { question: q, lang: S.lang, case: askCase() });
}
function answerHtml(a) {
  if (!a) return "";
  const src = (a.sources || []).map((s) => s.url
    ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.document)}</a>` : esc(s.document)).join(" · ");
  return `<div class="box answer" data-no-tr>
    ${a.label ? `<p class="answer-label">${esc(a.label)}</p>` : ""}
    <p>${esc(a.answer)}</p>${a.follow_up ? `<p>${esc(a.follow_up)}</p>` : ""}
    ${src ? `<small class="answer-src">${esc(S.lang === "hi" ? "स्रोत" : "Source")}: ${src}</small>` : ""}</div>`;
}
function askBox() {
  const A = ui.ask || {};
  const ai = Boolean(CFG && CFG.ai_agents && CFG.ai_agents.rag && CFG.ai_agents.rag.on);
  return `<section class="ask" aria-labelledby="ask-h"><h3 id="ask-h">Ask a question</h3>
    <p class="sub">${ai ? "Answers come from the official rules and this app's reviewed advice, worded by Google's AI. Any OTP or account number is hidden before your question is sent."
      : "Answers come from the official rules and this app's reviewed advice."}</p>
    <div class="ask-row"><input id="ask-q" maxlength="500" autocomplete="off" aria-labelledby="ask-h" value="${esc(A.q || "")}"
      placeholder="For example: how many days do I have to tell my bank?">
    <button class="btn small" data-act="ask" ${A.busy ? "disabled" : ""}>${A.busy ? "…" : "Ask"}</button></div>
    <div id="ask-out" aria-live="polite">${A.error ? `<p class="gate-msg">${esc(A.error)}</p>` : answerHtml(A.answer)}</div></section>`;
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
    return sheet(`<h2>Talk to a person</h2><p class="sub">If PaiseBodyguard can't solve your problem, these people can help.</p>
      ${askBox()}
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
    return sheet(`<h2>Try an example</h2><p class="sub">Made-up cases, no real bank data. Tap one to load it.</p>
      ${list.map((s, i) => `<button class="sample" data-act="pick-sample" data-id="${esc(s.id)}"><span>${i + 1} · ${esc(s.label)}</span><small>${esc(s.meta)} ›</small></button>`).join("")}
      <p style="font-weight:700;margin:12px 0 4px">More examples</p>
      <div class="chips">${hard.map((s) => `<button class="chip" data-act="pick-sample" data-id="${esc(s.id)}">${esc(s.label)}</button>`).join("")}</div>
      <button class="btn secondary" data-act="close">Close</button>`, "Try an example");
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
    return sheet(`<h2>Where the rules come from</h2><p class="sub">From rules/rulebook.json, checked against the official documents on 19 Dec 2026.</p>
      ${CFG.rules.map((r) => `<div class="box"><b>${esc(r.text)}</b><small>${esc(r.source)} · in force from ${esc(r.effective_date)} · ${r.verified ? "checked" : "not yet checked"}</small></div>`).join("")}
      <button class="btn" data-act="close">Back</button>`, "Rule sources");
  }
  if (o.kind === "update") {
    const u = o.form;
    const bs = S.caseView.bank_short;
    const opts = [
      ...(S.caseView.ack ? [] : [["reported_official", "I reported it to 1930 or cybercrime.gov.in", "Add the 14-digit acknowledgement number"]]),
      ["reported_to_bank", `I reported to ${bs}`, "Add the date, so we can count the 45 days"],
      ["returned", "Money returned", "Close the case"],
      ["refused", `${bs} refused`, "We draft an escalation for you to approve"],
      ["waiting", "No reply yet", `Keep waiting. We remind you on ${S.caseView.escalation_from_label}.`],
    ];
    const ok = updOk(u);
    return sheet(`<h2>Update your case</h2><p class="sub">Choose what happened.</p>
      <div role="radiogroup">${opts.map(([v, l, s]) => `<label class="radio-card ${u.outcome === v ? "on" : ""}"><input type="radio" name="outcome" value="${v}" data-in="upd-outcome" ${u.outcome === v ? "checked" : ""}><span><b>${esc(l)}</b><small>${esc(s)}</small></span></label>`).join("")}</div>
      ${u.outcome === "reported_official" ? `<label class="fl" for="upd-ack">Acknowledgement number</label><input class="input" id="upd-ack" data-in="upd-ack" inputmode="numeric" autocomplete="off" placeholder="14 digits" value="${esc(u.ack || "")}">
      <label class="fl" for="upd-officer">What did the officer tell you to do? <span class="opt">(optional)</span></label>
      <textarea class="input" id="upd-officer" data-in="upd-officer" maxlength="1000">${esc(u.officer || "")}</textarea>` : ""}
      ${u.outcome === "reported_to_bank" ? `<label class="fl" for="upd-date">Date you reported to ${esc(bs)}</label><input class="input" type="date" id="upd-date" data-in="upd-date" max="${CFG.today.slice(0, 10)}" value="${esc(u.date || "")}">` : ""}
      <label class="fl" for="upd-ref">${esc(bs)} complaint reference (optional)</label>
      <input class="input" id="upd-ref" data-in="upd-ref" placeholder="e.g. ${esc(bs)}/CMS/…" value="${esc(u.ref || "")}">
      <p class="field-msg bad" id="upd-msg"></p>
      ${hint("You can change this later.")}
      <div class="row"><button class="btn secondary" data-act="close">Cancel</button><button class="btn" id="upd-save" data-act="save-update" ${ok ? "" : "disabled"}>Save update</button></div>`, "Update your case");
  }
  if (o.kind === "study-consent") {
    return sheet(`<h2>Timed test</h2><p class="sub">Help us see how long the app takes for a real person.</p>
      <ul><li>Use the made-up case on your test card, or tap “Try a sample case”. Never use your own bank details.</li>
      <li>We record only how long each step takes, how often you tap Back or Help, and how easy it felt (1–7).</li>
      <li>No names, numbers you type, or case details are sent. You can stop at any time.</li></ul>
      <div class="box">There is no right or wrong. We are testing the app, not you.</div>
      <div class="row"><button class="btn secondary" data-act="study-decline">No thanks</button><button class="btn" data-act="study-agree">I agree, start</button></div>`, "Timed test");
  }
  if (o.kind === "study-done") {
    const secs = Math.round((STUDY.done - STUDY.t0) / 1000);
    const scale = [1, 2, 3, 4, 5, 6, 7].map((n) => `<button class="chip" role="radio" aria-checked="${o.ease === n}" data-act="study-ease" data-value="${n}">${n}</button>`).join("");
    return sheet(`<h2>Thank you!</h2><p class="sub">You finished in ${Math.floor(secs / 60)} min ${secs % 60} s.</p>
      <p><b>Overall, how easy was this?</b><br><small>1 = very hard, 7 = very easy</small></p>
      <div class="chips" role="radiogroup" aria-label="How easy was this?">${scale}</div>
      <div class="row" style="margin-top:12px"><button class="btn secondary" data-act="study-send" data-skip="1">Skip</button><button class="btn" data-act="study-send" ${o.ease ? "" : "disabled"}>Send</button></div>`, "Thank you");
  }
  if (o.kind === "start-over") {
    return sheet(`<h2>Start over?</h2><p class="sub">Only needed if you are reporting a different scam.</p>
      <button class="btn secondary" data-act="new-case" style="margin:8px 0">Start a new case (keep this one saved)</button>
      <div class="box urgent"><b>Delete this case?</b><br>Your details, documents and deadlines will be deleted from the app's saved cases. This cannot be undone.</div>
      <div class="row"><button class="btn secondary" data-act="close">Cancel</button><button class="btn danger" data-act="delete-case">Delete</button></div>`, "Start over");
  }
  return "";
}
function updOk(u) {
  if (!u.outcome) return false;
  if (u.outcome === "reported_to_bank") return Boolean(u.date && u.date <= CFG.today.slice(0, 10));
  if (u.outcome === "reported_official") return ackCheck(u.ack || "").ok;
  return true;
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

/* The chat is updated in place: only what changed is touched, so the scroll position, the typing box (its focus and
 * the phone's keyboard) and the screen reader's place all stay. Each node remembers the source it was drawn from, so
 * the Hindi put in afterwards doesn't look like a change. */
function stamp(el) {
  el.__src = el.outerHTML;
  el.childNodes.forEach((n) => { if (n.nodeType === 1) stamp(n); else n.__src = n.nodeValue; });
}
/** A script changed this element itself: compare it afresh next time. */
function dirty(el) { for (; el; el = el.parentElement) el.__src = null; }
const sameNode = (a, b) => a.nodeName === b.nodeName && (a.nodeType !== 1 || (a.id === b.id && (a.classList.contains("msg") ? a.className === b.className : a.classList[0] === b.classList[0]) && a.dataset.act === b.dataset.act));
function patch(el, next) {
  const src = next.outerHTML;
  if (el.__src === src) return;
  for (const { name } of [...el.attributes]) if (!next.hasAttribute(name)) el.removeAttribute(name);
  for (const { name, value } of next.attributes) if (el.getAttribute(name) !== value) el.setAttribute(name, value);
  if (el.nodeName === "TEXTAREA") { if (el.value !== next.value) el.value = next.value; el.__src = src; return; }
  const want = [...next.childNodes];
  want.forEach((n, i) => {
    let cur = el.childNodes[i];
    if (cur && !sameNode(cur, n)) { // something was removed before it?
      const later = [...el.childNodes].slice(i + 1).find((x) => x.nodeType === 1 && sameNode(x, n));
      if (later && !want.slice(i + 1).some((x) => sameNode(cur, x))) { while (el.childNodes[i] !== later) el.childNodes[i].remove(); cur = later; }
    }
    if (cur && sameNode(cur, n)) {
      if (n.nodeType === 1) patch(cur, n);
      else if ((cur.__src ?? cur.nodeValue) !== n.nodeValue) { cur.nodeValue = n.nodeValue; cur.__src = n.nodeValue; }
      return;
    }
    if (n.nodeType === 1) stamp(n); else n.__src = n.nodeValue;
    if (cur && cur.nodeType === 1 && want.slice(i + 1).some((x) => sameNode(cur, x))) cur.before(n); // something new before it
    else if (cur) cur.replaceWith(n); else el.append(n);
  });
  while (el.childNodes.length > want.length) el.lastChild.remove();
  el.__src = src;
}
let chatShown = ""; // the language the chat is on screen in, or "" for any other screen
function render(focusTitle = false) {
  const tag = STUDY && !STUDY.sent ? (S.lang === "hi" ? "समय वाला टेस्ट चल रहा है" : "Timed test in progress") : "";
  $("#banner").textContent = tag;
  $("#banner").hidden = !tag;
  document.documentElement.lang = S.lang;
  const app = $("#app");
  const html = S.screen === "welcome" ? viewWelcome() : S.screen === "home" ? viewHome() : [null, view1, view2, view3, view4, view5, view6, view7][S.step]();
  const chat = S.screen === "flow" && S.step === 1 && S.intake.view === "chat" ? S.lang : "";
  if (chat && chat === chatShown && $("#chat")) {
    const c = $("#chat"), atEnd = c.scrollHeight - c.scrollTop - c.clientHeight < 60;
    const next = app.cloneNode(false);
    next.innerHTML = html;
    app.__src = null;
    patch(app, next);
    if (atEnd) scrollChat();
  } else {
    app.innerHTML = html;
    if (chat) { stamp(app); scrollChat(); }
  }
  chatShown = chat;
  if (focusTitle) { const h = $("#title"); if (h) h.focus({ preventScroll: true }); window.scrollTo(0, 0); }
  save();
  bridgeListeners.forEach((cb) => { try { cb(); } catch (e) { /* a listener must never break the app */ } });
}

/* ---------------- booth timed test (opt-in with ?study=1) ----------------
 * Records only how long each step takes, back and help taps, and a 1–7 ease score. No names, case details or
 * typed text are sent. Saved by the server in study/results.csv (git-ignored); see docs/testing/usability-test.md. */
const STUDY_KEY = "gha-study";
let STUDY = (() => { try { return JSON.parse(sessionStorage.getItem(STUDY_KEY)); } catch (e) { return null; } })();
function studySave() { if (STUDY) sessionStorage.setItem(STUDY_KEY, JSON.stringify(STUDY)); else sessionStorage.removeItem(STUDY_KEY); }
function studyStart() {
  const id = Array.from(crypto.getRandomValues(new Uint8Array(4)), (b) => b.toString(16).padStart(2, "0")).join("");
  STUDY = { session: id, t0: Date.now(), at: Date.now(), cur: 1, spent: [0, 0, 0, 0, 0, 0, 0], ready: null, backs: 0, help: 0, sent: false };
  studySave();
}
function studyStep(n) {
  if (!STUDY || STUDY.sent) return;
  const now = Date.now();
  STUDY.spent[STUDY.cur - 1] += (now - STUDY.at) / 1000;
  STUDY.cur = n; STUDY.at = now;
  if (n >= 5 && STUDY.ready == null) STUDY.ready = (now - STUDY.t0) / 1000;
  studySave();
}
function studyPayload(finished, ease) {
  const now = Date.now();
  const spent = STUDY.spent.slice();
  if (!finished) spent[STUDY.cur - 1] += (now - STUDY.at) / 1000;
  return {
    session: STUDY.session, lang: S.lang, device: innerWidth < 700 ? "phone" : "computer",
    proof_kind: S.proof.kind === "sample" || S.proof.kind === "manual" ? S.proof.kind : "none",
    finished, ready_to_call_s: STUDY.ready == null ? null : Math.round(STUDY.ready * 10) / 10,
    total_s: Math.round((finished ? STUDY.done - STUDY.t0 : now - STUDY.t0) / 100) / 10,
    step_s: spent.map((x, i) => (i < STUDY.cur ? Math.round(x * 10) / 10 : null)),
    backs: STUDY.backs, help_opens: STUDY.help, ease: ease || null,
  };
}
function studyFinish() {
  if (!STUDY || STUDY.sent || STUDY.done) return;
  STUDY.done = Date.now();
  studySave();
  openOverlay({ kind: "study-done", ease: 0 });
}
addEventListener("pagehide", () => {
  if (!STUDY || STUDY.sent || STUDY.done) return;
  try { navigator.sendBeacon("/api/study", JSON.stringify(studyPayload(false))); } catch (e) { /* best effort */ }
});

function goStep(n) {
  studyStep(n);
  S.screen = "flow";
  S.step = n;
  ui.open = null;
  ui.phase = null;
  S.serverErrors = {};
  render(true);
  if (n === 2 || n === 3 || n === 5) fetchAdvice();
  if (n === 6) maybeCheck();
  if (n === 7 && S.caseId && !S.caseView) loadCase(S.caseId);
  if (n === 7 && S.caseId) studyFinish();
}
/** Guidance (what to do now) and the documents checklist for this case, from the confirmed answers. */
async function fetchAdvice() {
  const a = S.about;
  const body = { lang: S.lang, about: { scam_type: a.scam_type, coerced: a.coerced, story: a.story, payment_method: a.payment_method,
    datetime: S.details.datetime || S.intake.told?.datetime || "", when_date: a.when_date } };
  const key = JSON.stringify(body);
  if (key === S.adviceKey && S.advice) return;
  try {
    S.advice = await api("POST", "/api/advice", body);
    S.adviceKey = key; save();
    if ([2, 3, 5].includes(S.step) && !ui.phase) { const y = scrollY; render(); scrollTo(0, y); }
  } catch (e) { /* advice is extra help; the step still works without it */ }
}
function adviceCard() {
  const g = S.advice?.guidance;
  if (!g) return "";
  return `<section class="card guide ${g.urgent ? "urgent" : ""}"><h2>${esc(g.headline)}</h2><ol>${g.steps.map((x) => `<li>${esc(x)}</li>`).join("")}</ol><p class="hint" style="margin:8px 0 0">${esc(g.note)}</p></section>`;
}
function next(from) {
  S.max = Math.max(S.max, from + 1);
  goStep(from + 1);
}

/* ---------------- step actions ---------------- */

function payload() {
  const d = { ...S.details, utr: S.details.utr.replace(/\s/g, ""), unresolved: unresolved() };
  const p = S.proof;
  return { start: S.start, about: S.about, proof: { kind: p.kind, text: p.text, has_image: p.has_image }, details: d };
}

/* Read a payment screenshot in the browser with tesseract.js (Apache-2.0): free, no account, and the
   image never leaves this computer. Loaded only when someone uploads a screenshot. */
const OCR_SRC = "https://cdn.jsdelivr.net/npm/tesseract.js@7.0.0/dist/tesseract.min.js";
function loadOcr() {
  if (window.Tesseract) return Promise.resolve(window.Tesseract);
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = OCR_SRC;
    s.onload = () => (window.Tesseract ? resolve(window.Tesseract) : reject(new Error("no Tesseract")));
    s.onerror = () => reject(new Error("couldn't load the screenshot reader"));
    document.head.appendChild(s);
  });
}
async function ocrImage(dataUrl) {
  const T = await loadOcr();
  const worker = await T.createWorker(["eng", "hin"], 1, {
    logger: (m) => {
      if (m.status === "recognizing text") {
        const el = document.getElementById("ocr-progress");
        if (el) el.textContent = `${Math.round((m.progress || 0) * 100)}%`;
      }
    },
  });
  try {
    const { data } = await worker.recognize(dataUrl);
    return data.text || "";
  } finally {
    await worker.terminate();
  }
}

async function readProof() {
  const p = S.proof;
  const key = JSON.stringify([p.kind, p.text, p.sample_id, p.image_name, p.has_image]);
  ui.phase = "reading";
  render(true);
  try {
    let ocrText = "";
    if (p.kind === "image" && IMG && key !== S.readKey) {
      try { ocrText = await Promise.race([ocrImage(IMG), new Promise((_, rej) => setTimeout(() => rej(new Error("timeout")), 90000))]); }
      catch (e) { ocrText = ""; } // no internet or unreadable: the person types the details
    }
    const body = p.kind === "sample" ? { kind: "sample", sample_id: p.sample_id }
      : { kind: p.kind, text: p.kind === "image" ? ocrText : p.kind === "sms" && RAW_SMS.shown === p.text ? RAW_SMS.raw : p.text, has_image: p.has_image };
    const [res] = await Promise.all([api("POST", "/api/read", body), new Promise((r) => setTimeout(r, 700))]);
    if (key !== S.readKey) {
      S.read = res;
      S.readKey = key;
      S.signsAck = false;
      const f = res.fields;
      S.details = { amount: f.amount.value, datetime: f.datetime.value, bank: f.bank.value, utr: f.utr.value, utr_missing: false,
        payee: f.payee.value, payee_unknown: false, account_last4: S.details.account_last4 || "" };
      S.fstate = {};
      Object.entries(f).forEach(([k, v]) => { S.fstate[k] = { status: v.status, resolved: false, note: v.note || "" }; });
      S.fstate.account_last4 = { status: "clear", resolved: true };
      if (S.start.details_confirmed) mergeTold();
      S.drafts = null; S.draftsKey = "";
    }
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
    if (step === 1) { applyIntake(); return next(1); }
    if (step === 2) return next(step);
    if (step === 3) return readProof();
    if (step === 4) {
      await fetchDrafts(false);
      return next(4);
    }
    if (step === 5) {
      if (S.ack.trim()) {
        const chk = await api("POST", "/api/ack", { ack: S.ack });
        if (!chk.ok) { toast(chk.message); return render(); }
      }
      await fetchDrafts(true);
      return next(5);
    }
    if (step === 6) {
      const view = await api("POST", "/api/case", { ...payload(), ack: S.ack.replace(/\s/g, ""), officer_notes: S.officer, reviewed: S.reviewed, attachments: S.attachments });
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
function fmtSize(n) { return n > 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`; }
function fullSummary() {
  const v = S.caseView;
  const g = S.advice?.guidance || S.intake.guidance;
  const L = [`GOLDEN HOUR ASSISTANT · CASE SUMMARY`, `Case ID: ${v.case_id}`, `Status: ${v.pill.text}`,
    `1930 / NCRP acknowledgement: ${v.ack || "not reported yet"}`, "", "DETAILS (confirmed by you)",
    ...(S.about.name ? [`  Name: ${S.about.name}`] : []), ...(S.about.phone ? [`  Phone: ${S.about.phone}`] : []),
    ...Object.entries(v.summary).map(([k, x]) => `  ${k}: ${x}`),
    ...(S.about.story ? ["", "WHAT HAPPENED", ...scrub(S.about.story).split("\n").map((x) => "  " + x.trim())] : []), // secrets hidden; a follow-up answer is its own line
    ...(v.officer_notes ? ["", "WHAT THE OFFICER TOLD YOU TO DO", ...v.officer_notes.split("\n").map((x) => "  " + x)] : []),
    "", "DEADLINES", ...v.deadlines.map((d) => `  ${d.title} (${d.sub}): ${d.right}`), `  Next check: ${v.next_check_label}`,
    ...(v.attachments?.length ? ["", "SUPPORTING FILES (kept by you, not verified)", ...v.attachments.map((a) => `  ${a.name}`)] : []),
    ...(g ? ["", "WHAT TO DO NOW", ...g.steps.map((x) => "  • " + x)] : []),
    "", "OFFICIAL HELP: 1930 (cyber crime helpline) · cybercrime.gov.in · 112 (police emergency)",
    "Golden Hour Assistant helps you prepare. It has not filed a complaint or contacted anyone for you, and it can't promise that money will be recovered."];
  return L.join("\n");
}
function summaryText() {
  const v = S.caseView;
  if (v) return [`Golden Hour case ${v.case_id}`, `1930 acknowledgement: ${v.ack}`, ...Object.entries(v.summary).map(([k, x]) => `${k}: ${x}`)].join("\n");
  const d = S.details;
  return [`Fraud report summary`, `Amount: ${d.amount ? "₹" + fmtInr(amountNum(d.amount)) : "?"}`, `Date & time: ${fmtDt(d.datetime, "en") || "?"}`,
    `Bank: ${d.bank || "?"}`, `UTR: ${d.utr_missing ? "not yet known" : d.utr || "?"}`, `Paid to: ${d.payee_unknown ? "not known" : mask(d.payee, [], true) || "?"}`,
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
  back() { if (STUDY) { STUDY.backs++; studySave(); } if (S.step > 1) goStep(S.caseId && S.step === 7 ? 7 : S.step - 1); },
  steps() { openOverlay({ kind: "steps" }); },
  help() { if (STUDY) { STUDY.help++; studySave(); } openOverlay({ kind: "help" }); },
  "study-agree"() {
    const lang = S.lang;
    sessionStorage.removeItem(STORE);
    S = freshState(); S.lang = lang; IMG = null;
    studyStart();
    ui.overlay = null; renderOverlay();
    goStep(1);
  },
  "study-decline"() { history.replaceState(null, "", location.pathname); closeOverlay(); },
  "study-ease"(el) { ui.overlay.ease = +el.dataset.value; renderOverlay(); },
  async "study-send"(el) {
    const ease = el.dataset.skip ? 0 : ui.overlay.ease;
    try {
      await api("POST", "/api/study", studyPayload(true, ease));
      STUDY.sent = true; studySave();
      toast("Saved. Thank you!");
    } catch (e) { toast(e.message); return; }
    STUDY = null; studySave();
    history.replaceState(null, "", location.pathname);
    closeOverlay(); render();
  },
  lang() {
    S.lang = S.lang === "en" ? "hi" : "en";
    const I = S.intake;
    const mid = I.msgs.some((m) => m.role === "user");
    if (!mid) I.msgs = []; // greet again in the new language
    render();
    // mid-conversation: ask the current question again, in the new language
    if (mid && S.screen !== "home" && S.screen !== "welcome" && S.step === 1 && I.view === "chat" && !I.done && !I.busy) { cancelListen(); stopSpeaking(); intakeTurn(""); }
  },
  close() { closeOverlay(); },
  "close-bg"(el, ev) { if (ev.target === el && !String(ui.overlay?.kind).startsWith("study")) closeOverlay(); },
  goto(el) {
    const n = +el.dataset.step;
    if (S.caseId ? n !== 7 : n > S.max) return;
    closeOverlay();
    goStep(n);
  },
  continue() { onContinue(); },
  welcome() { S.screen = "welcome"; render(true); },
  start() { S.screen = "flow"; goStep(1); },
  home() { hush(); if (EMBED) return goStep(1); S.screen = "home"; render(true); },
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
  "chat-send"() {
    const box = $("#chat-input"); const text = (box ? box.value : "").trim();
    if (!text || S.intake.busy) return;
    if (S.intake.mode === "voice") { quiet(); ui.hfNote = ""; hfMisses = 0; } // typing wins over listening; hands-free carries on after the reply
    if (S.intake.mode === "voice") box.blur(); // back to talking: close the phone's keyboard
    intakeTurn(text, false, null, { typed: true });
  },
  "chat-mic"() { hfMisses = 0; if (vstate === "speaking") stopSpeaking(); if (SR) listen(); },
  "hf-pause"() { pauseHandsFree(""); },
  "hf-resume"() { ui.hfPaused = ui.hfReload = false; ui.hfNote = ""; hfMisses = 0; render(); sayQuestion(); },
  "hf-stop"() { stopHandsFree(""); },
  quick(el) {
    if (S.intake.busy) return;
    quiet();
    intakeTurn(el.dataset.v, S.intake.mode === "voice");
  },
  replay(el) { const m = S.intake.msgs[+el.dataset.i]; if (m) { sayGen++; speak(m.speech || m.text); } },
  "lang-offer-no"() { S.intake.langOffer = ""; render(); },
  "intake-review"() {
    quiet(); ui.hfNote = ""; ui.editing = false;
    S.intake.view = "review"; S.intake.review = null; render(true);
  },
  "stop-speaking"() { stopSpeaking(); if (SR && S.intake.mode === "voice") listen(); },
  "hp-toggle"() {
    hpChoice = !canBarge();
    try { localStorage.setItem(HP_KEY, hpChoice ? "1" : "0"); } catch (e) { /* private mode: this visit only */ }
    if (!hpChoice) stopBargeIn(); else if (vstate === "speaking") startBargeIn(ui.saying || "");
    render();
  },
  "set-mode"(el) {
    if (el.dataset.v === "text") return stopHandsFree("");
    // "Talk hands-free": this one real tap lets the browser use the microphone and speech; from here the
    // assistant speaks, listens, sends and replies by itself until it has what it needs (ADR 019)
    S.intake.mode = "voice"; ui.hfPaused = false; ui.hfNote = ""; hfMisses = 0;
    ui.hfReload = false;
    unlockPlayer();
    save(); render();
    if (!S.intake.busy && !rec) sayQuestion(); // inside the tap, so iPhones allow it to speak
  },
  "set-lang"(el) { S.intake.langOffer = ""; if (S.lang !== el.dataset.v) ACTIONS.lang(); else render(); },
  "intake-back"() {
    const I = S.intake;
    I.view = "chat";
    I.msgs.push({ role: "agent", slot: "more", text: S.lang === "hi" ? "आप क्या जोड़ना या बदलना चाहते हैं? लिखें या बोलें, फिर “मेरी जानकारी देखें” दबाएँ।" : "What would you like to add or change? Type or say it, then tap “Review my details”." });
    ui.editing = true; // hands-free listens for changes, although every question has been answered (issue #84)
    render(true); scrollChat();
    if (I.mode === "voice" && !ui.hfPaused) sayQuestion();
  },
  dialled() { /* the link opens the phone dialler; the victim still ticks the box themselves */ },
  chip(el) {
    const g = el.dataset.group, v = el.dataset.value;
    S.about[g] = v;
    if (g === "when" && v !== "earlier") S.about.when_date = "";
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
      const v = await api("POST", `/api/case/${encodeURIComponent(S.caseId)}/update`, { outcome: f.outcome, bank_reported_on: f.date, bank_reference: f.ref, ack: (f.ack || "").replace(/\s/g, ""), officer_notes: f.officer || "" });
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
  "remove-file"(el) { S.attachments.splice(+el.dataset.i, 1); save(); render(); },
  "share-summary"() { copyText(summaryText(), "Summary copied"); },
  "download-summary"() { download(`golden-hour-case-${S.caseView.case_id}.txt`, fullSummary()); toast("Downloaded"); },
  "print-summary"() {
    const w = window.open("", "_blank", "noopener=no");
    if (!w) { toast("Allow pop-ups to print, or use Download."); return; }
    w.document.write(`<title>Case ${esc(S.caseView.case_id)}</title><pre style="font:14px/1.6 system-ui;white-space:pre-wrap;padding:24px">${esc(fullSummary())}</pre>`);
    w.document.close(); w.focus(); w.print();
  },
  recheck() { S.checkedKey = ""; fetchDrafts(true).then(() => goStep(6)).catch((e) => toast(e.message)); },
  async ask() {
    const input = $("#ask-q");
    ui.ask = { q: input ? input.value : "", busy: true };
    const paint = () => { const out = $("#ask-out"), btn = $("#layer [data-act=ask]"); if (!out) return;
      out.innerHTML = ui.ask.error ? `<p class="gate-msg">${esc(ui.ask.error)}</p>` : answerHtml(ui.ask.answer);
      if (S.lang === "hi") hiTree(out);
      if (btn) { btn.disabled = ui.ask.busy; btn.textContent = ui.ask.busy ? "…" : (S.lang === "hi" ? hiLine("Ask") : "Ask"); } };
    paint();
    try { ui.ask.answer = await askQuestion(ui.ask.q); }
    catch (e) { ui.ask.error = e.message || "Couldn't get an answer. Call 1930 or your bank."; }
    ui.ask.busy = false;
    paint();
  },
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
  if (ev.key === "Enter" && ev.target.id === "ask-q") { ev.preventDefault(); if (!(ui.ask && ui.ask.busy)) ACTIONS.ask(); }
  if (ev.key === "Enter" && !ev.shiftKey && ev.target.id === "chat-input") { ev.preventDefault(); ACTIONS["chat-send"](); }
});

const ON_CHANGE = (el) => ["checkbox", "radio", "file"].includes(el.type) || el.tagName === "SELECT";
function onInput(ev) {
  const el = ev.target;
  const key = el.dataset?.in;
  if (!key) return;
  if ((ev.type === "change") !== ON_CHANGE(el)) return; // handle each control once
  if (key === "chat") {
    S.intake.draft = el.value;
    if (S.intake.mode === "voice" && (rec || vstate === "speaking")) { // typing at any moment stops the listening (and speaking)
      quiet(); const mic = $("#mic"); if (mic) { mic.classList.remove("on"); dirty(mic); }
      dirty($("#vhint"));
      const h = $("#vhint"); if (h) h.textContent = S.lang === "hi" ? "लिखकर भेजें, फिर मैं फिर से सुनूँगी।" : "Send what you typed, and I'll listen again after my reply.";
    }
    return;
  }
  if (key === "voice") {
    try { localStorage.setItem(VOICE_KEY + S.lang, el.value); } catch (e) { /* private mode: this visit only */ }
    delete voicePick[S.lang];
    speak(S.lang === "hi" ? "नमस्ते, मैं इस आवाज़ में बात करूँगी।" : "Hello, this is how I'll sound.");
    return;
  }
  if (key === "intake" || key === "intake-date" || key === "intake-time") {
    const I = S.intake;
    if (key === "intake") I.edits[el.dataset.k] = maskedBox(el) === undefined ? el.value : safeValue(el);
    else {
      const [d, tm] = [$('[data-in="intake-date"]').value, $('[data-in="intake-time"]').value];
      I.edits.datetime = d ? d + (tm ? "T" + tm : "") : "";
    }
    const k = key === "intake" ? el.dataset.k : "datetime";
    const row = el.closest(".irow");
    if (row) row.className = `irow s-${istatus(k) === "missing" ? (INTAKE_OPTIONAL.includes(k) ? "opt" : "missing") : istatus(k)}`;
    if (row && istatus(k) === "ok") row.querySelector(".ipill").innerHTML = "";
    unconfirm();
    checkReview();
    return;
  }
  if (key === "called") {
    S.start.called_1930 = el.checked;
    el.closest(".tick").classList.toggle("is-on", el.checked);
    touched(1);
  } else if (key.startsWith("about.")) {
    S.about[key.slice(6)] = maskedBox(el) === undefined ? el.value : safeValue(el);
    touched(2);
  } else if (key === "sms") {
    if (S.proof.kind === "sample" && (el.value === S.proof.text || el.value === scrub(S.proof.text))) return;
    if (S.proof.kind === "sms" && el.value === S.proof.text) return; // the box now shows the masked form: nothing new typed
    // Only the masked SMS is stored and shown (after a paste, and on leaving the box); the reader gets the raw one from memory.
    const shown = scrub(el.value);
    RAW_SMS = { shown, raw: el.value };
    S.proof = { kind: el.value.trim() ? "sms" : "", text: shown, sample_id: "", has_image: false, image_name: "" };
    if (ev.inputType === "insertFromPaste" && shown !== el.value) el.value = shown;
    IMG = null;
    touched(3);
  } else if (key === "attach") {
    if (el.files && el.files.length) addFiles(el.files);
    el.value = "";
    return;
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
  } else if (key === "field") {
    const k = el.dataset.k;
    S.details[k] = maskedBox(el) === undefined ? el.value : safeValue(el);
    const err = fieldError(k);
    S.fstate[k] = { ...(S.fstate[k] || { status: "missing" }), resolved: !err && S.fstate[k]?.resolved };
    const msg = $(`#msg-${k}`);
    if (msg) { msg.textContent = err; msg.className = `field-msg ${err ? "bad" : ""}`; }
    el.classList.toggle("bad", !!err);
    const ok = $(`[data-act="field-ok"][data-k="${k}"]`);
    if (ok) ok.disabled = !!err;
    const row = $(`#row-${k}`);
    if (row) {
      row.className = `frow ${rowClass(k)}`; const val = $(".val", row); const v = rowValue(k); val.textContent = v || "Not found"; val.classList.toggle("empty", !v);
      $(".lbl", row).textContent = fieldLabel(FIELDS.find((f) => f.k === k));
    }
    touched(4);
  } else if (key === "ack") {
    S.ack = el.value;
    const c = ackCheck(S.ack);
    const msg = $("#ack-msg");
    msg.textContent = S.ack ? (c.ok ? "✓ " + c.msg : c.msg) : "";
    msg.className = `field-msg ${S.ack ? (c.ok ? "good" : "bad") : ""}`;
    el.className = `input ${S.ack ? (c.ok ? "good" : "bad") : ""}`;
    touched(5);
  } else if (key === "said") { // call companion: a helper only, not a gate
    S.said[el.dataset.k] = el.checked;
    el.closest(".tick").classList.toggle("is-on", el.checked);
    save();
  } else if (key === "officer") {
    S.officer = el.value;
    save();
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
    if (key === "upd-ack") f.ack = el.value;
    if (key === "upd-officer") f.officer = el.value;
    const btn = $("#upd-save");
    if (btn) btn.disabled = !updOk(f);
    return;
  }
  refreshGate();
}
document.addEventListener("input", onInput);
document.addEventListener("change", onInput);
// The story and payee boxes show what is typed, so it can be checked; on leaving the box an account number turns
// into XXXX + its last 4 digits. Only the masked form is ever stored or sent (onInput above).
document.addEventListener("focusout", (ev) => {
  const el = ev.target;
  if (el.dataset?.in === "sms") { if (S.proof.kind === "sms" && el.value !== S.proof.text) el.value = S.proof.text; return; }
  if (maskedBox(el) === undefined) return;
  const masked = safeValue(el);
  if (masked !== el.value) el.value = masked;
});

/* ---------------- bridge for the voice assistant (web/voice.js) ----------------
 * Read-only progress, going back to a step already reached (the same rule as the step menu),
 * and opening Help. Nothing here can fill a field, tick a box or pass a gate.
 */
const STEP_NAMES = ["Your story", "What happened", "Add proof", "Check details", "Report it", "Documents", "Your case"];
const bridgeListeners = [];
window.GHA = {
  progress() {
    if (!S || !CFG) return { ready: false };
    const g = S.screen === "flow" && S.step < 7 ? gate(S.step) : { ok: true };
    return {
      ready: true,
      screen: S.screen === "welcome" ? "welcome back (open a saved case or start a new one)" : "steps",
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
  /** For the voice assistant: an answer from the reviewed knowledge base. Only reads; changes nothing. */
  async ask(question) {
    const a = await askQuestion(question);
    return { ok: true, type: a.type, answer: a.answer, label: a.label, follow_up: a.follow_up,
             sources: (a.sources || []).map((s) => s.document) };
  },
  lang() { return S ? S.lang : "en"; },
  onChange(cb) { bridgeListeners.push(cb); },
};

/* ---------------- start ---------------- */

(async function init() {
  try {
    CFG = await api("GET", "/api/config");
    // The server's time in India, kept moving while the page stays open (a payment "just now" is never "after today").
    if (!SR && sarvamOn()) SR = SarvamSR;
    const start = Date.parse(CFG.today + "Z"), loaded = Date.now();
    Object.defineProperty(CFG, "today", { get: () => new Date(start + Math.max(0, Date.now() - loaded)).toISOString().slice(0, 16) });
  } catch (e) {
    $("#app").innerHTML = `<h1>We can't connect right now</h1><p>Please check your internet connection and try again in a moment.</p>
      <div class="box urgent"><b>Lost money right now? Call 1930</b> or report at <a href="https://cybercrime.gov.in">cybercrime.gov.in</a>.</div>`;
    return;
  }
  const untouched = !S || (S.max === 1 && !S.intake?.msgs?.some((m) => m.role === "user") && !S.caseId);
  if (!S) S = freshState();
  if (untouched) S.screen = EMBED ? "flow" : savedCases().length ? "welcome" : "home";
  if (EMBED) document.documentElement.classList.add("embed");
  if (S.step === 7 && S.caseId) { render(); loadCase(S.caseId); return; }
  if (S.step === 6 && S.checkedKey !== S.draftsKey) { render(); maybeCheck(); return; }
  if (S.step > S.max) S.step = S.max;
  const urlLang = new URLSearchParams(location.search).get("lang");
  if (urlLang === "hi" || urlLang === "en") S.lang = urlLang; // e.g. opened from the booth site in Hindi
  const I = S.intake;
  I.busy = false; // a reply that was on its way when the page was closed won't come
  if (S.step === 1 && I.view === "chat" && I.mode === "voice" && !I.done) { // browsers need a tap before the page may speak
    if (SR) { ui.hfPaused = ui.hfReload = true; ui.hfNote = "Tap “Continue talking” and I'll ask again."; } else I.mode = "text";
  }
  render();
  if (S.step === 1 && S.screen === "flow" && I.view === "chat" && I.msgs.length && I.msgs[I.msgs.length - 1].role === "user") intakeTurn(""); // answer it now
  if (new URLSearchParams(location.search).get("study") === "1" && !STUDY) openOverlay({ kind: "study-consent" });
})();
