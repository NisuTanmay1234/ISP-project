/* The booth timed test: consent first, the run is timed, only numbers are saved.
 *   GHA_TEST_NOW=2027-01-06T10:30 python3 server.py   then   node tests/e2e/study_e2e.js
 */
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const BASE = process.env.BASE || "http://localhost:8000";
const CSV = path.join(__dirname, "..", "..", "study", "results.csv");
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };

(async () => {
  await require("./fixed_date")(BASE); // GHA_TEST_NOW=2027-01-06T10:30
  const before = fs.existsSync(CSV) ? fs.readFileSync(CSV, "utf8").trim().split(/\r?\n/).length : 0;
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 420, height: 900 } });
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto(BASE + "/app/?study=1");
  await p.waitForSelector('#layer [data-act="study-agree"]');
  ok(true, "consent sheet shown first");
  await p.evaluate(() => document.querySelector('#layer [data-act="study-agree"]').click());
  ok(await p.isVisible('#layer [data-act="study-agree"]'), "a scripted click cannot give consent");
  await p.click('#layer [data-act="study-agree"]');
  ok(/Timed test/.test(await p.textContent("#banner")), "banner says it is a timed test");
  await p.waitForSelector("#chat-input"); await p.fill("#chat-input", "I paid 25,000 rupees through a fake refund link today at 9 am"); await p.keyboard.press("Enter");
  await p.waitForSelector('[data-act="intake-review"]:not([disabled])'); await p.click('[data-act="intake-review"]'); // step 1: conversation, then review
  await p.waitForSelector("#primary:not([disabled])"); await p.click("#primary");
  await p.click('.chip[data-value="Fake KYC call"]'); await p.click('.chip[data-value="today"]'); await p.click('.chip[data-value="no"]'); await p.click("#primary");
  await p.fill("#sms", "Rs.500 debited from A/c XX1111 on 05-01-27 10:00 UPI Ref 123456789012 -SBI");
  ok(await p.isDisabled("#primary") && /test card/.test(await p.textContent("#gate-msg")), "own SMS is refused in the test");
  await p.fill("#sms", "");
  await p.click('[data-act="samples"]'); await p.click('#layer [data-act="pick-sample"] >> nth=1');
  await p.click("#primary"); await p.waitForSelector(".frow");
  for (const k of ["amount", "datetime", "bank", "utr", "payee"]) {
    const r = p.locator(`#row-${k}.check .head, #row-${k}.missing .head`);
    if (await r.count()) { await r.click(); await p.click(`#row-${k} [data-act="field-ok"]`); }
  }
  await p.click("#primary"); await p.waitForSelector("#ack");
  await p.click('[data-act="help"]'); await p.click('#layer [data-act="close"]');
  await p.click("#primary"); // the acknowledgement number is optional
  await p.waitForSelector('[data-act="view-ncrp"]', { timeout: 60000 });
  await p.click('[data-act="view-ncrp"]'); await p.click('#layer [data-act="close"]');
  await p.click('[data-act="view-letter"]'); await p.click('#layer [data-act="close"]');
  await p.click('label[for="reviewed"]'); await p.click("#primary");
  await p.waitForSelector('#layer [data-act="study-ease"]', { timeout: 30000 });
  ok(/You finished in \d+ min \d+ s/.test(await p.textContent("#layer")), "thank-you sheet shows the time");
  await p.click('#layer [data-act="study-ease"][data-value="6"]'); await p.click('#layer [data-act="study-send"]:not([data-skip])');
  await p.waitForTimeout(500);
  const lines = fs.readFileSync(CSV, "utf8").trim().split(/\r?\n/);
  // this was a test, not a person: take its row out again
  fs.writeFileSync(CSV, lines.length <= 2 ? "" : lines.slice(0, -1).join("\r\n") + "\r\n");
  if (lines.length <= 2) fs.unlinkSync(CSV);
  const last = lines[lines.length - 1].split(",");
  const head = lines[0].split(",");
  const row = Object.fromEntries(head.map((h, i) => [h, last[i]]));
  ok(lines.length === Math.max(before, 1) + 1, "one row saved");
  ok(row.finished === "yes" && row.proof_kind === "sample" && row.ease === "6" && row.help_opens === "1", `row: ${lines[lines.length - 1]}`);
  ok(+row.ready_to_call_s > 0 && +row.total_s >= +row.ready_to_call_s, "ready-to-call and total times recorded");
  ok(!/KYC|HDFC|31201260012345|633820147755/.test(lines[lines.length - 1]), "no case details in the row");
  ok(!/Timed test/.test(await p.textContent("#banner")), "test ends after sending");
  ok(errors.length === 0, `no page errors ${errors.join("; ")}`);
  await b.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
