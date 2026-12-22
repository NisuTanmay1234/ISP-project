/* The app on the real clock (issue #79, ADR 020): today in India, examples never "after today", and a time that
 * hasn't come yet is asked about in the chat.
 *   python3 server.py   then   node tests/e2e/real_date_e2e.js      (without GHA_TEST_NOW)
 */
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };
const india = () => new Date(Date.now() + 5.5 * 36e5).toISOString().slice(0, 16);

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));

  await p.clock.install();
  await p.goto(BASE + "/app/");
  await p.waitForSelector('[data-act="start"]');
  const today = () => p.evaluate(() => CFG.today); // eslint-disable-line no-undef
  const first = await today();
  ok(Math.abs(Date.parse(first) - Date.parse(india())) <= 120e3, `the app's time is the time in India: ${first}`);
  await p.clock.fastForward("03:00:00");
  ok(Date.parse(await today()) - Date.parse(first) >= 3 * 36e5, "the time keeps moving while the page stays open");

  const samples = await p.evaluate(() => CFG.samples.map((s) => ({ id: s.id, sms: s.sms }))); // eslint-disable-line no-undef
  for (const s of samples) {
    const r = await (await p.request.post(BASE + "/api/read", { data: { kind: "sample", sample_id: s.id } })).json();
    const d = r.fields.datetime.value;
    ok(d && d < first, `example "${s.id}" is in the past: ${d}`);
  }

  await p.goto(BASE + "/app/");
  await p.click('[data-act="start"]');
  const say = async (t) => {
    const n = await p.locator(".msg.agent:not(.typing)").count();
    await p.fill("#chat-input", t); await p.keyboard.press("Enter");
    await p.waitForFunction((k) => document.querySelectorAll(".msg.agent:not(.typing)").length > k, n);
    return p.locator(".msg.agent:not(.typing)").last().innerText();
  };
  await p.waitForSelector("#chat-input");
  await say("I paid 5000 rupees through a fake refund link");
  const later = await say("today at 11:59 pm");
  ok(/hasn't come yet/.test(later) && !/didn't catch/.test(later), `a time later today is asked about: ${later}`);
  const next = await say("yesterday at 7 pm");
  ok(!/hasn't come yet|When did/.test(next), "the corrected time is accepted");

  // The website's "Try it" uses the same examples and must not be refused by the server.
  await p.goto(BASE + "/");
  await p.waitForFunction(() => /\d\d-\d\d-\d\d/.test(document.querySelector("#sb-text")?.value || ""));
  const want = samples.find((s) => s.id === "Fake KYC call").sms;
  await p.waitForFunction((t) => document.querySelector("#sb-text").value === t, want);
  await p.evaluate(() => document.querySelector("#sb-run").click());
  await p.waitForFunction(() => document.querySelector("#sb-steps")?.children.length > 2);
  const out = await p.locator("#sb-steps").evaluate((e) => e.textContent);
  ok(!/after today|Server gate/.test(out) && /All checks passed/.test(out), "the website's example runs through the real app");
  ok(!errors.length, `no page errors ${errors.join(" | ")}`);
  await b.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})();
