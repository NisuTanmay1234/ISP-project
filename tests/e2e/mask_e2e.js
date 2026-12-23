/* Account numbers and OTPs in the browser (issues #23, #24): the browser's mask() and hideSecrets() (web/app.js)
 * give the same answers as the Python mask() and redact() for every case in tests/mask_vectors.json and
 * tests/secrets_vectors.json (pytest checks the Python side), and on screen:
 * the story and payee boxes show what is typed, turn an account number into XXXX + last 4 on leaving the box,
 * and only the masked form is stored, shown on review screens and put in the downloaded case summary. An OTP typed
 * into the story box is hidden the same way, and a pasted SMS shows masked; the raw SMS goes only to the reader.
 *   GHA_TEST_NOW=2027-01-06T10:30 python3 server.py   then   node tests/e2e/mask_e2e.js
 * All numbers are made up.
 */
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
const BASE = process.env.BASE || "http://localhost:8000";
const CASES = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "mask_vectors.json"), "utf8")).cases;
const SECRETS = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "secrets_vectors.json"), "utf8")).cases;
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };
const RAW = ["50100123456789", "60200123456781", "7012 3456 7890 12", "70123456789012", "40300123456782", "482913", "90100123456785", "771122"];
const stored = (p) => p.evaluate(() => sessionStorage.getItem("gha-state-v1") || "");
const noRaw = (text) => RAW.every((r) => !text.includes(r));

async function say(p, text) {
  const n = await p.locator(".msg").count();
  await p.fill("#chat-input", text); await p.keyboard.press("Enter");
  await p.waitForFunction((n) => document.querySelectorAll(".msg").length >= n + 2 && !document.querySelector(".typing"), n);
}

(async () => {
  await require("./fixed_date")(BASE); // GHA_TEST_NOW=2027-01-06T10:30
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 420, height: 900 }, acceptDownloads: true });
  await ctx.grantPermissions(["clipboard-read", "clipboard-write"], { origin: BASE });
  const p = await ctx.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto(BASE + "/app/");

  // 1 · the same answers as Python, case by case
  const got = await p.evaluate((cases) => cases.map((c) => mask(c.text, c.keep, c.account)), CASES);
  const wrong = CASES.map((c, i) => (got[i] === c.want ? "" : `${c.text} → ${got[i]} (want ${c.want})`)).filter(Boolean);
  ok(wrong.length === 0, `browser mask() matches all ${CASES.length} shared cases${wrong.length ? ": " + wrong.join("; ") : ""}`);
  const gotS = await p.evaluate((cases) => cases.map((c) => [hideSecrets(c.text), scrub(c.text)]), SECRETS);
  const wrongS = SECRETS.map((c, i) => (gotS[i][0] === c.want && gotS[i][1] === c.scrubbed ? "" : `${c.text} → ${gotS[i].join(" | ")} (want ${c.want} | ${c.scrubbed})`)).filter(Boolean);
  ok(wrongS.length === 0, `browser hideSecrets()/scrub() match all ${SECRETS.length} shared cases${wrongS.length ? ": " + wrongS.join("; ") : ""}`);

  // 2 · step 1: the conversation and the review screen
  await p.click('[data-act="start"]'); await p.waitForSelector(".msg.agent");
  await say(p, "I clicked a refund link and paid 25,000 rupees by UPI from my SBI account 50100123456789 yesterday at 2:05 pm to refund.help@ybl");
  for (let i = 0; i < 14; i++) {
    const st = await p.evaluate(() => { const s = JSON.parse(sessionStorage.getItem("gha-state-v1")); const m = s.intake.msgs.filter((x) => x.role === "agent").pop(); return { slot: String(m.slot || "").replace(/^re:/, ""), done: s.intake.done }; });
    if (st.done) break;
    await say(p, { name: "Ravi Kumar", utr: "412809375521" }[st.slot] || (["payee", "coerced"].includes(st.slot) ? "no" : "skip"));
  }
  await p.click('[data-act="intake-review"]');
  await p.waitForSelector("#i-story");
  ok(/XXXX6789/.test(await p.inputValue("#i-story")) && !/50100123456789/.test(await p.inputValue("#i-story")), "1: the review screen shows the story masked");
  await p.click("#i-story"); await p.keyboard.press("End");
  await p.keyboard.type(" It went to account 60200123456781.");
  ok((await p.inputValue("#i-story")).includes("60200123456781"), "1: while typing, the story box shows what is typed");
  ok(noRaw(await stored(p)), "1: ...but only the masked story is stored, even before leaving the box");
  await p.keyboard.press("Tab");
  ok(/account XXXX6781\./.test(await p.inputValue("#i-story")), "1: on leaving the box the account number is masked");
  await p.fill("#i-payee", "A/c 40300123456782"); await p.keyboard.press("Tab");
  ok(await p.inputValue("#i-payee") === "A/c XXXX6782" && noRaw(await stored(p)), "1: the payee box on the review screen is masked too");
  await p.fill("#i-payee", "refund.help@ybl"); await p.keyboard.press("Tab");
  ok(await p.inputValue("#i-payee") === "refund.help@ybl", "1: a UPI ID stays whole");
  await p.waitForSelector("#primary:not([disabled])"); await p.click("#primary"); await p.waitForSelector("#q-scam");

  // 3 · step 2: the story box
  ok(!/\d{9,}/.test((await p.inputValue("#story")).replace(/412809375521/g, "")), "2: the story arrives in step 2 masked");
  await p.click("#story"); await p.keyboard.press("End");
  await p.keyboard.type(" Later they took more from my account 7012 3456 7890 12 too.");
  ok((await p.inputValue("#story")).includes("7012 3456 7890 12") && noRaw(await stored(p)), "2: typed digits are visible in the box but stored masked");
  await p.keyboard.press("Tab");
  const story = await p.inputValue("#story");
  ok(/account XXXX9012 too\./.test(story) && /25,000 rupees/.test(story) && /2:05 pm/.test(story),
    "2: on leaving the box: account masked; amount and time kept");
  if (!/25,000 rupees/.test(story)) console.log(story);
  await p.click("#story"); await p.keyboard.press("End");
  await p.keyboard.type(" They asked for my OTP and I told them 482913.");
  ok((await p.inputValue("#story")).includes("482913") && noRaw(await stored(p)), "2: a typed OTP is visible while typing but never stored");
  await p.keyboard.press("Tab");
  const story2 = await p.inputValue("#story");
  ok(/told them ••••\./.test(story2) && !story2.includes("482913") && /25,000 rupees/.test(story2),
    "2: on leaving the box the OTP is hidden; the amount is kept");
  if (!/told them ••••\./.test(story2) || !/25,000 rupees/.test(story2)) console.log(story2);

  // 3 · step 3: a pasted SMS shows masked; only the reader request gets the raw text
  await p.click("#primary"); await p.waitForSelector('[data-act="samples"]');
  const SMS = "Rs.25000.00 debited from A/c 90100123456785 on 19-12-26 to VPA refund.help@ybl UPI Ref 412809375521. Not you? Never share OTP 771122.";
  await p.evaluate((t) => navigator.clipboard.writeText(t), SMS);
  await p.click("#sms"); await p.keyboard.press("Control+V");
  const box = await p.inputValue("#sms");
  ok(/A\/c XXXX6785/.test(box) && /OTP ••••\./.test(box) && /412809375521/.test(box) && /Rs\.25000\.00/.test(box) && noRaw(box),
    "3: right after a paste the SMS box shows the account masked and the OTP hidden");
  if (!noRaw(box)) console.log(box);
  ok(noRaw(await stored(p)), "3: only the masked SMS is stored");
  let readBody = "";
  await p.route("**/api/read", (r) => { readBody = r.request().postData() || ""; r.continue(); });
  await p.click("#primary"); await p.waitForSelector('.frow, [data-act="signs-ok"]');
  if (await p.locator('[data-act="signs-ok"]').count()) {
    const signs = await p.textContent("#app");
    ok(/OTP ••••/.test(signs) && noRaw(signs), "3: the scam-sign warning quotes the SMS with the OTP hidden");
    await p.click('[data-act="signs-ok"]'); await p.waitForSelector(".frow");
  }
  ok(readBody.includes("90100123456785") && readBody.includes("771122"), "3: the reader request gets the raw SMS from memory");
  ok(/XXXX6785/.test(await p.textContent("#app")) && noRaw(await p.textContent("#app")), "3: step 4 shows the SMS masked");
  await p.unroute("**/api/read");
  await p.click('[data-act="back"]'); await p.waitForSelector('[data-act="samples"]');

  // 4 · step 4: the payee box
  await p.click('[data-act="manual"]'); await p.waitForSelector(".frow");
  await p.click("#row-payee .head");
  await p.fill("#f-payee", "50100123456789");
  ok(await p.inputValue("#f-payee") === "50100123456789", "4: the payee box shows the typed number while typing");
  ok((await p.textContent("#row-payee .val")).trim() === "XXXX6789" && noRaw(await stored(p)), "4: the row and the stored value are masked straight away");
  await p.keyboard.press("Tab");
  ok(await p.inputValue("#f-payee") === "XXXX6789", "4: on leaving the box the payee is masked");
  ok((await p.textContent("#row-payee .lbl")).trim() === "Paid to (account)", "4: an account payee is labelled as an account, not UPI");
  await p.click('#row-payee [data-act="field-ok"]');
  for (const k of ["amount", "datetime", "bank", "utr"]) {
    if (!(await p.locator(`#row-${k}.check, #row-${k}.missing, #row-${k}.bad`).count())) continue;
    await p.click(`#row-${k} .head`); await p.click(`#row-${k} [data-act="field-ok"]`);
  }

  // 5 · to the end, then the downloaded summary
  await p.waitForSelector("#primary:not([disabled])"); await p.click("#primary");
  await p.waitForSelector("#ack"); await p.click("#primary");
  await p.waitForSelector('[data-act="view-ncrp"]', { timeout: 60000 });
  await p.click('[data-act="view-ncrp"]');
  ok(noRaw(await p.textContent("#layer")), "6: the NCRP fields show no full account number");
  await p.click('#layer [data-act="close"]');
  await p.click('[data-act="view-letter"]'); await p.click('#layer [data-act="close"]');
  await p.click('label[for="reviewed"]'); await p.click("#primary");
  await p.waitForSelector('[data-act="download-summary"]', { timeout: 30000 });
  ok(noRaw(await p.textContent("#app")), "7: the case screen shows no full account number");
  const [dl] = await Promise.all([p.waitForEvent("download"), p.click('[data-act="download-summary"]')]);
  const summary = fs.readFileSync(await dl.path(), "utf8");
  ok(/WHAT HAPPENED/.test(summary) && /XXXX6789/.test(summary) && /XXXX9012/.test(summary) && /told them ••••/.test(summary) && noRaw(summary),
    "7: the downloaded summary has the masked story (OTP hidden) and payee, no full account number or OTP");
  if (!noRaw(summary)) console.log(summary);
  ok(noRaw(await stored(p)), "the browser's saved state never holds a full account number or the OTP");
  ok(errors.length === 0, `no page errors ${errors.join("; ")}`);

  await b.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
