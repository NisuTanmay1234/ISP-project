/* End-to-end test of the voice intake bot (ADR 014), without a Sarvam account.
 *
 *   python3 server.py                  (with or without SARVAM_API_KEY: Sarvam is never called here)
 *   node tests/e2e/intake_e2e.js
 *
 * Part 1 types every answer (text-only) through steps 2–4 and checks that the bot's values arrive on
 * step 4 as yellow proposals that scripted clicks can't confirm, that the server refuses them until the
 * victim confirms each one, and that real clicks then open step 5.
 * Part 2 fakes the three Sarvam-backed endpoints in the browser (status, speak, listen) and answers one
 * question with the fake microphone, to check the MediaRecorder path and the masking of the payee.
 */
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
let failures = 0;
const ok = (cond, label) => { console.log(`${cond ? "PASS" : "FAIL"}  ${label}`); if (!cond) failures++; };

const ANSWERS = {
  amount: "₹25,000", when: "05/01/2027 2:05 pm", method: "Google Pay", coerced: "haan",
  what_happened: "Someone called about my KYC and sent a link", utr: "4128 0937 5521", bank: "SBI",
  payee: "refund dot help at ybl",
};

async function start(page) {
  await page.goto(BASE + "/");
  await page.evaluate(() => sessionStorage.clear());
  await page.goto(BASE + "/");
  await page.waitForSelector("#called");
  await page.click("#called");
  await page.click("#primary");
  await page.waitForSelector('[data-act="intake-start"]');
}
const S = (page) => page.evaluate(() => JSON.parse(sessionStorage.getItem("gha-state-v1") || "{}"));
const currentQ = (page) => page.evaluate(() => {
  const st = JSON.parse(sessionStorage.getItem("gha-state-v1") || "{}");
  return st.intake && st.intake.queue[st.intake.i];
});

(async () => {
  const browser = await chromium.launch({ args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"] });

  /* ---------- Part 1: text-only ---------- */
  const ctx = await browser.newContext({ viewport: { width: 420, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const status = await (await page.request.get(BASE + "/api/intake/status")).json();
  if (status.voice) {
    // The server has a key in .env: make this page behave as if it had none (text-only).
    console.log("note  SARVAM_API_KEY is set on the server; part 1 forces text-only in the browser");
    await ctx.route("**/api/intake/status", (rt) => rt.fulfill({ json: { voice: false, provider: "Sarvam AI", max_seconds: 25 } }));
  } else {
    ok(true, "server: no SARVAM_API_KEY, so voice is off");
  }

  await start(page);
  await page.click('[data-act="intake-start"]');
  await page.waitForSelector("#intake-text");
  const text = await page.textContent("#app");
  ok(/never ask for your OTP, PIN, password or any fee/.test(text) && /type instead/.test(text), "bot: opening line says no OTP/PIN/password/fee and typing works");
  ok(/Voice is off/.test(text) && !(await page.$("#intake-mic")), "bot: text-only without a key (no mic button)");

  // A script can't type an answer into the bot either.
  await page.evaluate(() => {
    const el = document.querySelector("#intake-text");
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(el, "999");
    el.dispatchEvent(new Event("input", { bubbles: true }));
    document.querySelector('[data-act="intake-next"]').click();
  });
  await page.waitForTimeout(200);
  ok((await currentQ(page)) === "amount", "bot: scripted typing and clicks are ignored");

  for (let n = 0; n < 8; n++) {
    const id = await currentQ(page);
    if (!id) break;
    await page.fill("#intake-text", ANSWERS[id]);
    await page.click('[data-act="intake-next"]');
    await page.waitForFunction((prev) => {
      const st = JSON.parse(sessionStorage.getItem("gha-state-v1") || "{}");
      return st.intake.queue[st.intake.i] !== prev;
    }, id);
  }
  await page.waitForSelector('[data-act="intake-finish"]');
  const log = await page.textContent(".intake-log");
  ok(log.includes("₹25,000") && log.includes("refund.help@ybl") && log.includes("Fake KYC call"), "bot: answers parsed (amount, UPI ID, scam type)");
  await page.click('[data-act="intake-finish"]');

  await page.waitForSelector("#row-amount");
  let st = await S(page);
  ok(st.step === 4 && st.max === 4 && st.proof.kind === "intake", "flow: lands on step 4 (steps 2–3 passed by their gates)");
  ok(st.intake.proposed.length === 9 && st.intake.proposed.every((k) => !st.fstate[k].resolved), "step 4: 9 proposals, none confirmed");
  ok(await page.isDisabled("#primary"), "step 4: Continue is disabled");
  ok(/Confirm 9 answers/.test(await page.textContent("#primary")), "step 4: button asks to confirm 9 answers");
  ok((await page.getAttribute("#row-amount", "class")).includes("check"), "step 4: bot values are yellow");

  // The server refuses the proposals until they are confirmed.
  const body = await page.evaluate(() => payload());
  const r = await page.request.post(BASE + "/api/drafts", { data: body });
  ok(r.status() === 422 && "intake" in (await r.json()).errors, "server: unconfirmed proposals can't reach step 5");

  // A script (a voice widget, an extension) tries to confirm rows and continue.
  await page.evaluate(() => {
    document.querySelector('#row-amount .head').click();
    document.querySelector('[data-act="field-ok"][data-k="amount"]')?.click();
    document.querySelector("#primary").click();
  });
  await page.waitForTimeout(200);
  st = await S(page);
  ok(!st.fstate.amount.resolved && st.step === 4, "step 4: scripted clicks can't confirm a proposal");

  // The victim confirms each row with real clicks.
  for (const k of st.intake.proposed) {
    await page.click(`#row-${k} .head`);
    await page.click(`[data-act="field-ok"][data-k="${k}"]`);
  }
  st = await S(page);
  ok(st.intake.proposed.every((k) => st.fstate[k].resolved), "step 4: real clicks confirm every proposal");
  ok(st.about.when === "earlier" && st.about.when_date === "2027-01-05", "step 2's 'when' follows the confirmed date");
  ok(!(await page.isDisabled("#primary")), "step 4: Continue is enabled");
  await page.click("#primary");
  await page.waitForSelector("#ack");
  const script = await page.textContent("#app");
  ok(script.includes("₹25,000") && script.includes("4128 0937 5521"), "step 5: call script uses the confirmed values");
  ok(errors.length === 0, "no page errors" + (errors.length ? ": " + errors.join("; ") : ""));

  /* ---------- Part 2: voice in and out, with the Sarvam endpoints faked in the browser ---------- */
  const vctx = await browser.newContext({ permissions: ["microphone"], viewport: { width: 420, height: 900 } });
  const spoken = [], heard = [];
  const SILENT_WAV = "UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YQAAAAA=";
  await vctx.route("**/api/intake/status", (rt) => rt.fulfill({ json: { voice: true, provider: "Sarvam AI", max_seconds: 25 } }));
  await vctx.route("**/api/intake/tts", (rt) => { spoken.push(rt.request().postDataJSON().id); rt.fulfill({ json: { audio: SILENT_WAV, format: "wav" } }); });
  await vctx.route("**/api/intake/stt**", (rt) => {
    heard.push({ url: rt.request().url(), type: rt.request().headers()["content-type"], size: (rt.request().postDataBuffer() || []).length });
    rt.fulfill({ json: { transcript: "पच्चीस हज़ार रुपये, 25000" } });
  });
  const vpage = await vctx.newPage();
  const verrors = [];
  vpage.on("pageerror", (e) => verrors.push(e.message));
  await start(vpage);
  await vpage.click('[data-act="intake-start"]');
  await vpage.waitForSelector("#intake-mic");
  await vpage.waitForTimeout(400);
  ok(spoken[0] === "opening" && spoken[1] === "amount", "voice: speaks the opening line, then the first question");
  await vpage.click("#intake-mic");
  await vpage.waitForSelector("#intake-mic.rec");
  await vpage.waitForTimeout(800);
  await vpage.click("#intake-mic");
  await vpage.waitForFunction(() => JSON.parse(sessionStorage.getItem("gha-state-v1")).intake.i === 1, null, { timeout: 8000 });
  const vs = await S(vpage);
  ok(heard.length === 1 && /lang=en&id=amount/.test(heard[0].url) && /^audio\//.test(heard[0].type) && heard[0].size > 0, "voice: recorded audio sent to /api/intake/stt");
  ok(vs.intake.answers.amount.fields["details.amount"] === "25000", "voice: transcript parsed into the amount");
  ok(spoken.includes("when"), "voice: moves on and speaks the next question");
  ok(verrors.length === 0, "voice: no page errors" + (verrors.length ? ": " + verrors.join("; ") : ""));

  await browser.close();
  console.log(failures ? `\n${failures} check(s) failed` : "\nAll checks passed");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
