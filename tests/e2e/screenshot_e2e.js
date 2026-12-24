/* Upload a synthetic payment screenshot in the app and check it is read in the browser (tesseract.js)
 * and every detail is shown for the person to confirm.
 *   GHA_TEST_NOW=2027-01-06T10:30 python3 server.py   then   node tests/e2e/screenshot_e2e.js
 * Needs internet the first time (tesseract.js and its English/Hindi data load from jsDelivr).
 */
const { chromium } = require("playwright");
const path = require("path");
const BASE = process.env.BASE || "http://localhost:8000";
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };

(async () => {
  await require("./fixed_date")(BASE); // GHA_TEST_NOW=2027-01-06T10:30
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 420, height: 900 } });
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto(BASE + "/app/"); await p.waitForSelector('[data-act="start"]'); await p.click('[data-act="start"]'); // the landing page
  await p.waitForSelector("#chat-input");
  await p.waitForSelector("#chat-input"); await p.fill("#chat-input", "I paid 25,000 rupees through a fake refund link today at 9 am"); await p.keyboard.press("Enter");
  await p.waitForSelector('[data-act="intake-review"]:not([disabled])'); await p.click('[data-act="intake-review"]'); // step 1: conversation, then review
  await p.waitForSelector("#primary:not([disabled])"); await p.click("#primary");
  await p.click("text=UPI / payment link"); await p.click("text=Today"); await p.click('.chip[data-value="no"]'); await p.click("#primary");
  await p.waitForSelector("#file", { state: "attached" });
  await p.setInputFiles("#file", path.join(__dirname, "..", "..", "scenarios", "screenshots", "receipt_upi_app.png"));
  await p.waitForSelector("label.drop.has");
  const t0 = Date.now();
  await p.click("#primary");
  await p.waitForSelector('h1:has-text("Is this right?")', { timeout: 120000 });
  console.log(`      read in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  const rows = await p.$$eval(".frow", (rs) => rs.map((r) => ({ cls: r.className, val: r.querySelector(".val").textContent })));
  const vals = rows.map((r) => r.val).join(" | ");
  ok(/₹25,000/.test(vals) && /5 Jan 2027, 2:05 PM/.test(vals) && /SBI/.test(vals) && /4128 0937 5521/.test(vals) && /refund\.help@ybl/.test(vals), `all five details read: ${vals}`);
  ok(rows.slice(0, 5).every((r) => /check/.test(r.cls)), "every detail is highlighted for the person to confirm");
  ok(await p.isDisabled("#primary"), "Continue stays locked until they confirm");
  ok(/Check each one against it/.test(await p.textContent("#app")), "the screen says the details came from the screenshot");
  ok(errors.length === 0, `no page errors ${errors.join("; ")}`);
  await b.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
