/* Walk the whole app (every step, error message and sheet) and list the text shown.
 *   GHA_TEST_NOW=2027-01-06T10:30 python3 server.py   then   node scripts/i18n/walk.js [en|hi] > out.json
 * In "hi" mode it switches to Hindi first, so the output is whatever is still not translated.
 */
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
const LANG = process.argv[2] || "en";
const seen = new Map();

async function grab(p, where) {
  const items = await p.evaluate(() => {
    const out = [];
    const SKIP = "textarea,script,style,.letter,.evidence,.kv .v,.line > span:not(.tagb),.case-id,[data-no-tr]";
    for (const root of [document.querySelector("#banner"), document.querySelector("#app"), document.querySelector("#layer"), document.querySelector("#toast")]) {
      if (!root) continue;
      const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      let n;
      while ((n = w.nextNode())) {
        const s = n.nodeValue.trim();
        if (s && !n.parentElement.closest(SKIP)) out.push(s);
      }
      root.querySelectorAll("[placeholder],[aria-label],[alt],[title]").forEach((el) => {
        for (const a of ["placeholder", "aria-label", "alt", "title"]) if (el.getAttribute(a)) out.push(el.getAttribute(a).trim());
      });
    }
    return out;
  });
  for (const s of items) if (!seen.has(s)) seen.set(s, where);
}

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 420, height: 900 } });
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  const g = (w) => grab(p, w);
  await p.goto(BASE + "/app/"); await p.waitForSelector('[data-act="start"]');
  if (LANG === "hi") { await p.click('[data-act="lang"]'); }
  await g("home"); await p.click('[data-act="start"]'); // the landing page
  await p.waitForSelector("#chat-input");
  await p.click('[data-act="set-mode"][data-v="voice"]').catch(() => {}); await g("step1 voice"); await p.click('[data-act="set-mode"][data-v="text"]').catch(() => {});
  const sheet = async (sel, w) => { await p.click(sel); await p.waitForTimeout(150); await g(w); await p.click('#layer [data-act="close"]'); };
  await g("step1");
  await sheet('[data-act="help"]', "help");
  await sheet('[data-act="steps"]', "steps");
  await p.waitForSelector("#chat-input"); await p.fill("#chat-input", "I paid 25,000 rupees through a fake refund link today at 9 am"); await p.keyboard.press("Enter");
  await p.waitForSelector('[data-act="intake-review"]:not([disabled])'); await p.click('[data-act="intake-review"]'); // step 1: conversation, then review
  await p.waitForSelector("#primary:not([disabled])"); await g("step1 review"); await p.click("#primary");
  await g("step2 empty");
  await p.click('.chip[data-value="Other"]'); await g("step2");
  await p.click('.chip[data-value="earlier"]'); await g("step2 earlier");
  await p.click('.chip[data-value="today"]');
  await p.click('.chip[data-value="yes"]'); await g("step2 yes");
  await p.click('.chip[data-value="no"]');
  await p.evaluate(() => { document.querySelector('details').open = true; }); await g("step2 details");
  await p.fill("input#phone", "12"); await g("step2 bad phone"); await p.fill("input#phone", "");
  await p.click("#primary"); await g("step3 empty");
  await p.fill("#sms", "hello there, nothing here"); await g("step3 typed");
  await p.click("#primary"); await p.waitForTimeout(1500); await g("step3 unreadable");
  await p.click('[data-act="manual"]'); await p.waitForSelector(".frow", { timeout: 20000 }); await g("step4 manual");
  for (const k of ["amount", "datetime", "bank", "utr", "payee", "account_last4"]) {
    const row = p.locator(`#row-${k} .head`); if (await row.count()) { await row.click(); await g("step4 manual " + k); await row.click(); }
  }
  // back to step 3 with a sample
  await p.click('[data-act="back"]'); await p.waitForSelector('[data-act="samples"]');
  await p.click('[data-act="samples"]'); await g("samples");
  await p.click('#layer [data-act="pick-sample"] >> nth=0'); await g("step3 sample");
  await p.click("#primary"); await p.waitForSelector(".frow"); await g("step4");
  for (const k of ["amount", "datetime", "bank", "utr", "payee", "account_last4"]) {
    await p.click(`#row-${k} .head`); await g("step4 " + k);
    const ok = p.locator(`#row-${k} [data-act="field-ok"]`); if (await ok.isEnabled()) await ok.click(); else await p.click(`#row-${k} .head`);
  }
  await p.click(`#row-utr .head`); await p.click('[data-act="toggle-flag"]'); await g("utr missing"); await p.click('[data-act="toggle-flag"]');
  await p.fill("#f-utr", "123"); await g("utr bad"); await p.fill("#f-utr", "412809375521"); await p.click('#row-utr [data-act="field-ok"]');
  await g("step4 done");
  await p.click("#primary"); await p.waitForSelector("#ack"); await g("step5");
  await p.fill("#ack", "123"); await g("ack bad"); await p.fill("#ack", "31201260012345"); await g("ack ok"); await p.fill("#ack", ""); // continue without a 1930 number
  await p.click("#primary"); await p.waitForSelector('[data-act="view-ncrp"]', { timeout: 60000 }); await g("step6");
  await p.click('[data-act="view-ncrp"]'); await g("ncrp"); await p.click('#layer [data-act="close"]');
  await p.click('[data-act="view-letter"]'); await g("letter"); await p.click('#layer [data-act="close"]');
  await p.click('label[for="reviewed"]'); await g("step6 ticked");
  await p.click("#primary"); await p.waitForSelector('[data-act="update"]', { timeout: 30000 }); await g("step7");
  await sheet('[data-act="rules"]', "rules");
  await p.click('[data-act="view-doc"][data-doc="restoration"]'); await g("restoration"); await p.click('#layer [data-act="close"]');
  await p.click("details.card summary >> nth=0"); await g("step7 open");
  await p.click('[data-act="update"]'); await g("update");
  for (const v of ["reported_official", "reported_to_bank", "returned", "refused", "waiting"]) { await p.click(`#layer input[value="${v}"]`); await g("update " + v); }
  await p.click('#layer [data-act="close"]');
  await p.click('[data-act="start-over"]'); await g("start-over"); await p.click('#layer [data-act="close"]');
  await p.click('[data-act="calendar"]').catch(() => {}); await p.waitForTimeout(200); await g("toast");
  await p.click('[data-act="start-over"]'); await p.click('#layer [data-act="new-case"]'); await p.waitForTimeout(300); await g("new case");
  await p.goto(BASE + "/app/"); await p.waitForTimeout(500); await g("reload");
  const wel = p.locator('[data-act="welcome"]'); if (await wel.count()) { await wel.click(); await g("welcome"); await p.fill("#open-id", "GH-XXXX"); await p.click('[data-act="open-case"] >> nth=0'); await p.waitForTimeout(500); await g("welcome bad id"); }
  console.log(JSON.stringify(Object.fromEntries(seen), null, 1));
  if (errors.length) console.error("page errors:", errors);
  await b.close();
})().catch((e) => { console.error(e); console.log(JSON.stringify(Object.fromEntries(seen), null, 1)); process.exit(1); });
