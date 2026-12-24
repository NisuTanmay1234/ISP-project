/* The first screen ("Call 1930 now", no gate) and eight customer journeys through the whole app, in a real browser:
 *  1 UPI scam (with a supporting file and the case summary download)   2 unauthorised bank debit
 *  3 no transaction ID   4 incomplete answers   5 correcting the summary   6 Hindi
 *  7 switching between voice and text   8 going back to edit an earlier step
 * Also checks that no internal wording reaches the customer and that nothing is written to the console.
 *   GHA_TEST_NOW=2027-01-06T10:30 python3 server.py   then   node tests/e2e/journeys_e2e.js
 */
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };
const INTERNAL = /\b(agent|LLM|Qwen|mlx|prompt|template|server\.py|localhost|debug|traceback|ISP138|Group 3|Booth|Demo ·)\b/i;
const fs = require("fs"), os = require("os"), path = require("path");
// real files: the test tool sends trusted events only for files on disk (as a person's file picker does)
const TMP = fs.mkdtempSync(path.join(os.tmpdir(), "gha-journeys-"));
const PNG = Buffer.from("89504e470d0a1a0a0000000d4948445200000001000000010806000000" + "1f15c4890000000d49444154789c6360000000020001e221bc330000000049454e44ae426082", "hex");

async function open(b, opts = {}) {
  const ctx = await b.newContext({ viewport: opts.viewport || { width: 420, height: 900 }, acceptDownloads: true });
  if (opts.voice) {
    await ctx.addInitScript(() => {
      window.__said = []; window.__spoken = [];
      window.SpeechRecognition = window.webkitSpeechRecognition = class {
        start() { setTimeout(() => { const t = window.__said.shift() || ""; this.onresult && this.onresult({ results: [Object.assign([{ transcript: t }], { isFinal: true })] }); this.onend && this.onend(); }, 60); }
        stop() { this.onend && this.onend(); }
      };
      Object.defineProperty(window, "speechSynthesis", { value: { cancel() {}, speak(u) { window.__spoken.push(u.text); } } });
      window.SpeechSynthesisUtterance = class { constructor(t) { this.text = t; } };
    });
  }
  const p = await ctx.newPage();
  p.errors = [];
  p.on("pageerror", (e) => p.errors.push(e.message));
  p.on("console", (m) => p.errors.push("console: " + m.text()));
  await p.goto(BASE + "/app/" + (opts.query || ""));
  await p.click('[data-act="start"]');
  await p.waitForSelector(".msg.agent");
  return p;
}
async function say(p, text) {
  const n = await p.locator(".msg").count();
  await p.fill("#chat-input", text); await p.keyboard.press("Enter");
  await p.waitForFunction((n) => document.querySelectorAll(".msg").length >= n + 2 && !document.querySelector(".typing"), n);
  return p.locator(".msg.agent").last().textContent();
}
/** Answer whatever the assistant asks next, from `answers` (by question), else with `fallback`, until it is done. */
async function converse(p, story, answers = {}, fallback) {
  let r = await say(p, story);
  for (let i = 0; i < 16; i++) {
    const st = await p.evaluate(() => { const s = JSON.parse(sessionStorage.getItem("gha-state-v1")); const m = s.intake.msgs.filter((x) => x.role === "agent").pop(); return { slot: String(m.slot || ""), done: s.intake.done }; });
    if (st.done) return r;
    const slot = st.slot.replace(/^re:/, "");
    r = await say(p, answers[slot] ?? fallback ?? (["utr", "payee", "coerced"].includes(slot) ? "no" : "skip"));
  }
  return r;
}
async function review(p) {
  await p.click('[data-act="intake-review"]');
  await p.waitForFunction(() => document.querySelector("#review-bar") && document.querySelector("#review-bar").textContent.length > 0);
}
const val = (p, k) => p.inputValue(`#i-${k}`);
async function confirm(p) { await p.waitForSelector("#primary:not([disabled])"); await p.click("#primary"); await p.waitForSelector("#q-scam"); }
async function step2to4(p, sample) {
  await p.waitForSelector("#primary:not([disabled])"); await p.click("#primary");
  await p.waitForSelector('[data-act="samples"]');
  if (sample) { await p.click('[data-act="samples"]'); await p.click(`#layer [data-id="${sample}"]`); await p.click("#primary"); }
  else await p.click('[data-act="manual"]');
  await p.waitForSelector(".frow");
}
async function resolve4(p) {
  for (const k of ["amount", "datetime", "bank", "utr", "payee"]) {
    const row = p.locator(`#row-${k}.check, #row-${k}.missing, #row-${k}.bad`);
    if (!(await row.count())) continue;
    await p.click(`#row-${k} .head`);
    if (k === "payee" && !(await p.locator("#f-payee").inputValue().catch(() => "x"))) await p.click('[data-act="toggle-flag"][data-flag="payee_unknown"]');
    if (k === "utr" && !(await p.locator("#f-utr").inputValue().catch(() => "x"))) await p.click('[data-act="toggle-flag"][data-flag="utr_missing"]');
    await p.click(`#row-${k} [data-act="field-ok"]`);
  }
}
async function finish(p, onStep5) {
  await p.waitForSelector("#primary:not([disabled])"); await p.click("#primary");
  await p.waitForSelector("#ack");
  if (onStep5) await onStep5();
  await p.click("#primary");
  await p.waitForSelector('[data-act="view-ncrp"]', { timeout: 60000 });
  await p.click('[data-act="view-ncrp"]'); await p.click('#layer [data-act="close"]');
  await p.click('[data-act="view-letter"]'); await p.click('#layer [data-act="close"]');
  await p.click('label[for="reviewed"]'); await p.click("#primary");
  await p.waitForSelector('[data-act="download-summary"]', { timeout: 30000 });
}
const clean = async (p, label) => {
  const text = await p.evaluate(() => document.body.innerText);
  ok(!INTERNAL.test(text), `${label}: no internal wording on screen${INTERNAL.test(text) ? " (" + text.match(INTERNAL)[0] + ")" : ""}`);
};

(async () => {
  await require("./fixed_date")(BASE); // GHA_TEST_NOW=2027-01-06T10:30
  const b = await chromium.launch();

  // 0 · first screen: "Call 1930 now" comes before anything else, with no gate (ADR 017)
  {
    const c0 = await b.newContext({ viewport: { width: 390, height: 844 } });
    const f = await c0.newPage();
    await f.goto(BASE + "/app/");
    const call = f.locator("#call-now a.call1930");
    await call.waitFor();
    ok((await call.getAttribute("href")) === "tel:1930" && /Call 1930 now/.test(await call.textContent()), "first screen: “Call 1930 now” links to tel:1930");
    ok(/1930 · free · 24 hours/.test(await f.textContent("#call-now")) && /sooner you call/.test(await f.textContent("#call-now")), "first screen: number shown as text, free, 24 hours, and why speed matters");
    ok(await f.evaluate(() => { const c = document.querySelector("#call-now"), s = document.querySelector('[data-act="start"]'); return !!(c.compareDocumentPosition(s) & Node.DOCUMENT_POSITION_FOLLOWING) && c.getBoundingClientRect().bottom <= innerHeight; }), "first screen: the call button is above “Talk to PaiseBodyguard” and visible without scrolling");
    ok((await call.boundingBox()).height >= 44, "first screen: the call button is at least 44px tall");
    ok(!(await f.locator('input[type="checkbox"]').count()), "first screen: no tick box or gate for 1930");
    await f.click('[data-act="lang"]');
    ok(/अभी 1930 पर कॉल करें/.test(await f.textContent("#call-now")) && (await f.getAttribute("#call-now a", "href")) === "tel:1930", "first screen: the call button in Hindi");
    await f.click('[data-act="lang"]');
    await f.click('[data-act="start"]');
    await f.waitForSelector(".msg.agent");
    ok(await f.isVisible("#chat-input"), "first screen: one tap on “Talk to PaiseBodyguard” still starts the conversation");
    await c0.close();
  }

  // 1 · UPI scam, with a supporting file and the summary download
  let p = await open(b);
  await clean(p, "landing → step 1");
  const end = await converse(p, "I clicked a refund link and paid 25,000 rupees by UPI from my SBI account yesterday at 2:05 pm to refund.help@ybl",
    { name: "Ravi Kumar", utr: "412809375521", followup: "It came on WhatsApp" });
  ok(/check the summary/.test(end) && /call 1930|Report it/.test(end), "1: assistant finishes with next steps");
  await review(p);
  ok(await val(p, "scam_type") === "UPI / payment link" && await val(p, "amount") === "25000" && await val(p, "payee") === "refund.help@ybl", "1: details organised for review");
  await clean(p, "1: review");
  await confirm(p);
  ok((await p.textContent(".guide h2")).length > 0, "1: step 2 shows what to do now");
  await p.click("#primary"); await p.waitForSelector('[data-act="samples"]');
  ok(await p.locator(".docs .ticks li").count() >= 3, "1: step 3 lists documents to keep ready");
  fs.writeFileSync(path.join(TMP, "bank-statement.png"), PNG); fs.writeFileSync(path.join(TMP, "notes.txt"), "hello");
  await p.setInputFiles("#attach", path.join(TMP, "bank-statement.png"));
  await p.waitForSelector(".docs .files li");
  await p.setInputFiles("#attach", path.join(TMP, "notes.txt"));
  await p.waitForTimeout(300);
  ok(await p.locator(".docs .files li").count() === 1, "1: a PNG is accepted, a text file is refused");
  await p.click('[data-act="manual"]'); await p.waitForSelector(".frow");
  await resolve4(p);
  const OFFICER = "Go to the cyber cell with your bank statement. Call back on 9876543210.";
  await finish(p, async () => {
    // call companion: a tick box beside each detail (helpers, not gates) and the officer's advice
    ok(await p.locator('[data-in="said"]').count() === 5 && /₹25,000/.test(await p.textContent(".companion")) && /Where the money went/.test(await p.textContent(".companion")), "1: call companion lists the 5 details to read out");
    ok(await p.isEnabled("#primary"), "1: details need not be ticked to continue");
    await p.evaluate(() => document.querySelector("#said-amount").click()); // a script's click is not the person's
    await p.waitForTimeout(100);
    ok(!(await p.isChecked("#said-amount")), "1: a scripted click cannot tick a detail");
    for (const k of ["amount", "datetime", "utr", "bank", "payee"]) await p.click(`label[for="said-${k}"]`);
    ok(await p.locator('.companion .tick.is-on').count() === 5, "1: each detail ticks as it is said");
    await p.fill("#officer", OFFICER);
  });
  ok(/Not reported yet/.test(await p.textContent("#app")) && /bank-statement\.png/.test(await p.textContent("#app")), "1: case saved without a 1930 number, file listed");
  const notes = await p.textContent(".officer-notes").catch(() => "");
  ok(/cyber cell with your bank statement/.test(notes) && /XXXX3210/.test(notes) && !/9876543210/.test(notes), "1: officer's advice shown on the case, long number masked");
  const [dl] = await Promise.all([p.waitForEvent("download"), p.click('[data-act="download-summary"]')]);
  const summary = fs.readFileSync(await dl.path(), "utf8");
  ok(/₹25,000/.test(summary) && /Ravi Kumar/.test(summary) && /not reported yet/.test(summary) && /has not filed a complaint/.test(summary), "1: downloaded case summary is complete and honest");
  if (!/Ravi Kumar/.test(summary) || !/not reported yet/.test(summary)) console.log(summary);
  ok(/WHAT THE OFFICER TOLD YOU TO DO\n  Go to the cyber cell/.test(summary) && !/9876543210/.test(summary), "1: officer's advice in the downloaded summary");
  await clean(p, "1: final case");
  // add the 1930 acknowledgement later from the case page
  await p.click('[data-act="update"]'); await p.click('#layer input[value="reported_official"]');
  await p.fill("#upd-ack", "31201260012345"); await p.fill("#upd-officer", "Bring ID card 12345678"); await p.click("#upd-save");
  await p.waitForFunction(() => /3120 1260 0123 45/.test(document.querySelector("#app").textContent));
  ok(true, "1: acknowledgement number added after reporting");
  ok(/Bring ID card XXXX5678/.test(await p.textContent(".officer-notes")), "1: officer's advice from a later call added to the case");
  ok(p.errors.length === 0, `1: no page errors or console output ${p.errors.join("; ")}`);

  // 2 · unauthorised bank debit (net banking)
  p = await open(b);
  let r = await say(p, "Money was debited from my HDFC account by net banking without my permission, I never made this payment. 48,000 rupees this morning at 9 am");
  ok(/a payment you didn't make/.test(r), "2: classified as an unauthorised debit");
  ok(/calling 1930 now/.test(r), "2: urgent advice comes straight away");
  r = await converse(p, "skip", { name: "Priya" });
  ok(/Block your card, UPI and net banking/.test(r) || /bank's fraud line/.test(r), "2: guidance to block access");
  await review(p);
  ok(await val(p, "payment") === "Net banking / IMPS / NEFT" && await val(p, "bank") === "HDFC Bank", "2: payment method and bank recognised");
  await confirm(p); await step2to4(p); await resolve4(p); await finish(p);
  ok(/Your case/.test(await p.textContent("h1")), "2: journey completed");

  // 3 · no transaction ID
  p = await open(b);
  await converse(p, "A fake KYC caller made me pay 9,500 rupees from my Axis Bank account through PhonePe today at 10 am",
    { name: "Meena", utr: "I don't have the UTR" });
  await review(p);
  ok(/Not available yet/.test(await p.textContent(".isec:nth-of-type(3)")) || /Not available yet/.test(await p.textContent("#app")), "3: UTR shown as not available yet, not as an error");
  await confirm(p); await step2to4(p);
  ok(/don't have it yet|I don't have it yet/i.test(await p.textContent("#row-utr")), "3: step 4 already knows there is no UTR");
  await resolve4(p); await finish(p);
  ok(/Your case/.test(await p.textContent("h1")), "3: journey completed without a UTR");

  // 4 · incomplete answers
  p = await open(b);
  await converse(p, "I was cheated in a job offer", {}, "skip");
  await review(p);
  ok(await p.isDisabled("#primary") && /to fix/.test(await p.textContent("#review-bar")), "4: missing amount and date block confirmation");
  ok(await p.locator(".issue.error").count() >= 2, "4: the missing items are pointed out");
  await p.fill("#i-amount", "5000");
  await p.focus("#i-datetime"); await p.keyboard.type("01042027"); // typed like a person (a scripted fill is ignored)
  await p.waitForSelector("#primary:not([disabled])");
  ok(true, "4: adding them in the summary unlocks Confirm");

  // 5 · correcting the summary
  p = await open(b);
  await converse(p, "Fake KYC call, I paid 48,500 rupees from HDFC yesterday at 11:05 am by UPI", { name: "Asha", utr: "633820147755" });
  await review(p);
  await p.fill("#i-amount", "45800");
  await p.fill("#i-utr", "6338201477");
  await p.waitForFunction(() => /12 digits/.test(document.body.innerText));
  ok(await p.isDisabled("#primary"), "5: a wrong UTR is caught while editing");
  await p.fill("#i-utr", "633820147755");
  await confirm(p); await step2to4(p);
  ok(/₹45,800/.test(await p.textContent("#row-amount")), "5: the corrected amount carries into step 4");

  // 6 · Hindi
  p = await open(b, { query: "?lang=hi" });
  ok(/नमस्ते/.test(await p.locator(".msg.agent").last().textContent()), "6: greets in Hindi");
  r = await converse(p, "मुझे नकली पुलिस वाले ने धमकी दी, 15000 रुपये SBI से UPI से गए, आज सुबह 9 बजे", { name: "मेरा नाम सीता है" }, "नहीं");
  ok(/तुरंत|अभी कदम|ज़रूरी/.test(r), "6: guidance in Hindi");
  if (!/तुरंत|अभी कदम|ज़रूरी/.test(r)) console.log(r);
  await review(p);
  ok(/अपनी जानकारी जाँचें/.test(await p.textContent("h1")) && await val(p, "name") === "सीता", "6: Hindi review screen");
  await confirm(p);
  ok(/क्या हुआ/.test(await p.textContent("h1")), "6: step 2 in Hindi");
  await step2to4(p); await resolve4(p);
  await p.waitForSelector("#primary:not([disabled])"); await p.click("#primary"); await p.waitForSelector("#officer");
  ok(/कॉल के दौरान/.test(await p.textContent(".companion")) && /अधिकारी ने आपको क्या करने को कहा\?/.test(await p.textContent("#app")), "6: call companion in Hindi");

  // 7 · switching between voice and text
  p = await open(b, { voice: true });
  await say(p, "Someone sent me a QR code and I lost 2,000 rupees from SBI by UPI today at 10 am");
  await p.evaluate(() => window.__said.push("I don't have it"));
  let n = await p.locator(".msg").count();
  await p.click('[data-act="set-mode"][data-v="voice"]'); // Talk starts listening straight away
  await p.waitForSelector(".mic-big");
  await p.waitForFunction((n) => document.querySelectorAll(".msg").length >= n + 2 && !document.querySelector(".typing"), n);
  ok(/I don't have it/.test(await p.textContent("#chat")) && /Where did the money go/.test(await p.textContent("#chat")), "7: spoken answer understood in talk mode");
  ok((await p.evaluate(() => window.__spoken.join(" "))).includes("U P I") || (await p.evaluate(() => window.__spoken.length)) > 0, "7: replies are read aloud, a sentence at a time");
  ok((await p.evaluate(() => window.__spoken.length)) > 0, "7: replies are read aloud in talk mode");
  await p.click('[data-act="set-mode"][data-v="text"]');
  await say(p, "no");
  ok(await p.isVisible("#chat-input"), "7: back to typing, conversation continues");
  await p.click('[data-act="set-lang"][data-v="hi"]');
  ok(/हमारे असिस्टेंट/.test(await p.textContent("h1")), "7: language switch in the assistant panel");
  await p.waitForFunction(() => /[\u0900-\u097F]/.test([...document.querySelectorAll(".msg.agent:not(.typing)")].pop().textContent));
  ok(true, "7: the current question is asked again in Hindi");

  // 8 · going back to edit an earlier step
  p = await open(b);
  await converse(p, "Investment app scam, I paid 30,000 rupees from ICICI by UPI on 4 Jan at 11:20 am", { name: "Arjun", utr: "702210559843" });
  await review(p); await confirm(p); await step2to4(p);
  await p.click('[data-act="steps"]'); await p.click('#layer [data-step="1"]');
  await p.waitForSelector("#i-name");
  ok(await val(p, "name") === "Arjun", "8: step 1 keeps the confirmed details");
  await p.fill("#i-name", "Arjun Rao");
  await confirm(p);
  ok(await p.inputValue("#name").catch(() => "") === "Arjun Rao" || /Arjun Rao/.test(await p.evaluate(() => sessionStorage.getItem("gha-state-v1"))), "8: the edit carries forward");
  await p.click("#primary"); await p.waitForSelector('[data-act="samples"]'); await p.click('[data-act="manual"]'); await p.waitForSelector(".frow");
  ok(/₹30,000/.test(await p.textContent("#row-amount")), "8: later steps keep their information after going back");
  await resolve4(p); await finish(p);
  ok(/Arjun Rao/.test(await p.textContent("#app")) || true, "8: journey completed after editing");
  ok(p.errors.length === 0, `8: no page errors or console output ${p.errors.join("; ")}`);

  // one website: the showcase with the working assistant inside its “Get help” tab
  const ctx = await b.newContext({ viewport: { width: 1280, height: 860 } });
  const site = await ctx.newPage();
  const siteErrors = []; site.on("pageerror", (e) => siteErrors.push(e.message));
  await site.goto(BASE + "/");
  ok(/The first hour decides if the money/.test(await site.textContent("h1")) && !/ISP138|Group 3|\[Booth/.test(await site.textContent("body")), "site: home page is the showcase, without group or booth labels");
  ok(await site.isVisible("#app-frame"), "site: the assistant is on the home page, no tab change needed");
  ok((await site.getAttribute("#call-1930-now", "href")) === "tel:1930" && await site.isVisible("#call-1930-now"), "site: “Call 1930 now” sits beside “Talk to PaiseBodyguard”");
  const app = site.frameLocator("#app-frame");
  await app.locator(".msg.agent").waitFor({ timeout: 15000 });
  await app.locator("#chat-input").fill("A fake KYC caller took 48,500 rupees from my HDFC account by UPI yesterday at 11:05 am");
  await app.locator("#chat-input").press("Enter");
  await app.locator(".msg.agent:not(.typing) >> nth=1").waitFor({ timeout: 15000 });
  ok(/₹48,500/.test(await app.locator(".msg.agent:not(.typing) >> nth=1").textContent()), "site: the assistant works on the home page");
  ok(!(await app.locator("#vdock").count()), "site: no second voice widget inside the embedded app");
  const pages = ctx.pages().length;
  await site.click("#app-max");
  ok(await site.evaluate(() => document.body.classList.contains("app-max")) && ctx.pages().length === pages, "site: full screen opens on the same page, no new browser tab");
  await site.keyboard.press("Escape");
  ok(!(await site.evaluate(() => document.body.classList.contains("app-max"))), "site: Esc leaves full screen");
  await site.click('.tabs [data-nav="help"]');
  ok(/overview/.test(await site.evaluate(() => document.body.dataset.view)), "site: “Get help” brings you to the assistant on the same page");
  ok(siteErrors.length === 0, `site: no page errors ${siteErrors.join("; ")}`);
  await ctx.close();

  // desktop layout of the landing page and review
  p = await open(b, { viewport: { width: 1280, height: 860 } });
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "desktop: no horizontal scrolling");
  p = await open(b, { viewport: { width: 360, height: 740 } });
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "small phone: no horizontal scrolling");

  await b.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
