/* Step 1: the conversation (typed and spoken), the review screen, editing, confirming, and the details
 * arriving in steps 2 and 4 without being asked again.
 *   GHA_TEST_NOW=2027-01-06T10:30 python3 server.py   then   node tests/e2e/intake_e2e.js
 * Voice is tested with a stand-in for the browser's speech recognition (headless browsers have no microphone).
 */
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };

(async () => {
  await require("./fixed_date")(BASE); // GHA_TEST_NOW=2027-01-06T10:30
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 420, height: 900 } });
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.addInitScript(() => {
    // stand-in microphone: says the next queued phrase
    window.__said = [];
    window.SpeechRecognition = window.webkitSpeechRecognition = class {
      start() { setTimeout(() => {
        const text = window.__said.shift() || "";
        this.onresult && this.onresult({ results: [Object.assign([{ transcript: text }], { isFinal: true })] });
        this.onend && this.onend();
      }, 50); }
      stop() { this.onend && this.onend(); }
    };
    window.__spoken = [];
    Object.defineProperty(window, "speechSynthesis", { value: { cancel() {}, speak(u) { window.__spoken.push(u.text); } } });
    window.SpeechSynthesisUtterance = class { constructor(t) { this.text = t; } };
  });
  await p.goto(BASE + "/app/");
  await p.waitForSelector('[data-act="start"]');
  ok(/Lost money to a scam/.test(await p.textContent("h1")) && !/ISP138|Booth|Group 3/.test(await p.textContent("body")), "landing page, product branding only");
  await p.click('[data-act="start"]');
  await p.waitForSelector(".msg.agent");
  const say = async (text) => { const n = await p.locator(".msg").count(); await p.fill("#chat-input", text); await p.keyboard.press("Enter"); await p.waitForFunction((n) => document.querySelectorAll(".msg").length >= n + 2 && !document.querySelector(".typing"), n); };
  const last = () => p.locator(".msg.agent").last().textContent();

  ok(/Hello, I'm PaiseBodyguard, here to help/.test(await last()) && /what happened/i.test(await last()) && /OTP, PIN or password/.test(await last()), "welcomes briefly, says it never asks for secrets, asks what happened");
  ok(await p.isVisible('a[href="tel:1930"]') && !(await p.$('#called')), "1930 is offered as information, never required");
  ok(await p.isDisabled('[data-act="intake-review"]'), "nothing to review before the first answer");
  await say("I got a fake KYC call and paid 48,500 rupees from my HDFC account by Google Pay");
  ok(/₹48,500/.test(await last()) && /when did the money leave/i.test(await last()), "understands the story and asks when it happened");
  ok(/48,500/.test(await p.textContent(".noted")), "what was understood is shown above the chat");
  await say("my OTP is 445566");
  ok(/hidden that code/.test(await last()) && !/445566/.test(await p.textContent("#chat")), "hides the OTP and does not keep it");
  await say("the blue one");
  ok(/didn't catch that/.test(await last()) && /today, yesterday, or earlier/i.test(await last()), "asks again, more simply, when the answer is unclear");
  // voice answer
  await p.evaluate(() => window.__said.push("yesterday at 11:05 am"));
  const n = await p.locator(".msg").count();
  await p.click("#mic");
  await p.waitForFunction((n) => document.querySelectorAll(".msg").length >= n + 2 && !document.querySelector(".typing"), n);
  ok(/5 Jan at 11:05 AM/.test(await last()), "a spoken answer is understood");
  ok(/5 Jan 2027, 11:05 AM/.test(await p.textContent(".noted")), "the chip shows the time the same way as the reply");
  ok((await p.evaluate(() => ["2027-01-05T15:00", "2027-01-05T00:30", "2027-01-05"].map((v) => fmtDt(v, "en")).concat(fmtDt("2027-01-05T15:00", "hi")).join("|")))
    === "5 Jan 2027, 3:00 PM|5 Jan 2027, 12:30 AM|5 Jan 2027|5 जनवरी 2027, दोपहर 3:00 बजे", "times on screen in English and Hindi");
  ok((await p.evaluate(() => window.__spoken.length)) > 0, "the reply to a spoken answer is read aloud");
  await say("633820147755");
  await say("no"); // where the money went: not known
  await say("no"); // not threatened
  await say("no"); // nothing more about the caller
  await say("My name is Asha Verma");
  ok(/check the summary/.test(await last()), "finishes and points to the summary");
  ok(!(await p.textContent("#chat")).includes("445566"), "OTP never shown back");

  await p.click('[data-act="intake-review"]');
  await p.waitForSelector("text=Check your details");
  const val = (k) => p.inputValue(`#i-${k}`);
  ok(await val("name") === "Asha Verma" && await val("amount") === "48500" && await val("utr") === "633820147755", "review shows name, amount and UTR");
  ok(await val("scam_type") === "Fake KYC call" && await val("bank") === "HDFC Bank" && await val("payment") === "UPI", "review shows scam type, bank and method");
  ok(await p.locator(".irow.s-check").count() > 0, "details picked up in passing are marked “Needs confirmation”");
  ok(await p.locator(".irow.s-opt").count() >= 1, "optional missing items are shown as not provided");
  ok(!(await p.$("#called")), "no 1930 tick on the review screen");
  // edit, go back, add, review again
  await p.fill("#i-amount", "48000");
  await p.click('[data-act="intake-back"]');
  await say("The money went to kyc.update.help@okaxis");
  await p.click('[data-act="intake-review"]');
  ok(await val("payee") === "kyc.update.help@okaxis" && await val("amount") === "48000", "back to the chat adds details and keeps edits");
  await p.waitForSelector("#primary:not([disabled])");
  ok(/Everything needed/.test(await p.textContent("#review-bar")), "the review check passes, so Confirm unlocks");
  await p.click("#primary");
  await p.waitForSelector("#q-scam");
  ok(await p.getAttribute('.chip[data-value="Fake KYC call"]', "aria-checked") === "true" && await p.getAttribute('.chip[data-value="earlier"]', "aria-checked") === "true", "step 2 is filled in from the conversation");
  ok(await p.inputValue("#date_when, #when_date").catch(() => "") === "2027-01-05", "step 2 date filled in");
  ok(!(await p.isDisabled("#primary")), "step 2 needs nothing more");
  await p.click("#primary");
  await p.click('[data-act="manual"]');
  await p.waitForSelector(".frow");
  const rows = await p.$$eval(".frow", (rs) => rs.map((r) => r.className + " " + r.querySelector(".val").textContent));
  ok(rows.join("|").includes("₹48,000") && rows.join("|").includes("6338 2014 7755") && rows.join("|").includes("HDFC"), `step 4 filled in: ${rows.join(" | ")}`);
  ok(!(await p.isDisabled("#primary")), "step 4 needs no retyping");
  await p.click("#primary");
  await p.waitForSelector("#ack");
  ok(!(await p.isDisabled("#primary")), "step 5: continue without a 1930 acknowledgement number");
  await p.click("#primary");
  await p.waitForSelector('[data-act="view-ncrp"]', { timeout: 60000 });
  await p.click('[data-act="view-ncrp"]'); await p.click('#layer [data-act="close"]');
  await p.click('[data-act="view-letter"]'); await p.click('#layer [data-act="close"]');
  await p.click('label[for="reviewed"]'); await p.click("#primary");
  await p.waitForSelector('[data-act="update"]', { timeout: 30000 });
  ok(/Case ID/.test(await p.textContent("#app")), "the case is saved: the server accepted the confirmed details");

  // Hindi
  const h = await b.newPage({ viewport: { width: 420, height: 900 } });
  await h.goto(BASE + "/app/?lang=hi");
  await h.click('[data-act="start"]');
  await h.waitForSelector(".msg.agent");
  ok(/क्या हुआ/.test(await h.locator(".msg.agent").last().textContent()), "greets in Hindi");
  await h.fill("#chat-input", "मुझे नौकरी के नाम पर ठगा गया, 15000 रुपये गए"); await h.keyboard.press("Enter");
  await h.waitForFunction(() => document.querySelectorAll(".msg").length >= 3 && !document.querySelector(".typing"));
  ok(/₹15,000/.test(await h.locator(".msg.agent").last().textContent()) && /पैसा कब गया/.test(await h.locator(".msg.agent").last().textContent()), "understands Hindi and asks the next question in Hindi");
  ok(errors.length === 0, `no page errors ${errors.join("; ")}`);
  await b.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
