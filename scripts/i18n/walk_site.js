/* List the booth website's text (every tab, the sandbox run, the sign-in page).
 *   python3 server.py   then   node scripts/i18n/walk_site.js [en|hi] > out.json
 * "hi" switches to Hindi first, so the output is what is still not translated.
 */
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
const LANG = process.argv[2] || "en";
const seen = new Map();

async function grab(p, where) {
  const items = await p.evaluate(() => {
    const out = [];
    const SKIP = "script,style,noscript,.vdock,[data-no-tr],pre,.doc pre,code";
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = w.nextNode())) {
      const s = n.nodeValue.replace(/\s+/g, " ").trim();
      if (s && /[A-Za-z]/.test(s) && !n.parentElement.closest(SKIP)) out.push(s);
    }
    document.querySelectorAll("[placeholder],[aria-label],[alt],[title]").forEach((el) => {
      if (el.closest(".vdock")) return;
      for (const a of ["placeholder", "aria-label", "alt", "title"]) { const v = el.getAttribute(a); if (v && /[A-Za-z]/.test(v)) out.push(v.trim()); }
    });
    return out;
  });
  for (const s of items) if (!seen.has(s)) seen.set(s, where);
}

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 900 } });
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  // the sandbox normally needs a sign-in; open it for this walk only
  await p.route("**/booth/js/config.js", async (r) => {
    const res = await r.fetch(); const body = (await res.text()).replace("requireLoginForSandbox: true", "requireLoginForSandbox: false");
    r.fulfill({ response: res, body });
  });
  await p.goto(BASE + "/booth/"); await p.waitForTimeout(1500);
  if (LANG === "hi") { await p.click("#lang-toggle"); await p.waitForTimeout(300); }
  const tabs = await p.$$eval(".tabs [data-nav]", (as) => as.map((a) => a.dataset.nav));
  for (const tab of tabs) {
    await p.click(`.tabs [data-nav="${tab}"]`); await p.waitForTimeout(400); await grab(p, tab);
  }
  await p.click('.tabs [data-nav="try"]');
  const modes = await p.$$eval("[data-mode]", (bs) => bs.map((x) => x.dataset.mode));
  for (const m of modes.reverse()) { await p.click(`[data-mode="${m}"]`); await p.waitForTimeout(300); await grab(p, "try " + m); }
  const samples = p.locator("#samples .sample");
  const n = await samples.count();
  for (let i = 0; i < n; i++) {
    await samples.nth(i).click().catch(() => {});
    const run = p.locator("#sb-run"); if (await run.count()) await run.click().catch(() => {});
    await p.waitForTimeout(900); await grab(p, "sandbox " + i);
  }
  await p.goto(BASE + "/booth/login.html"); await p.waitForTimeout(800);
  await grab(p, "login");
  console.log(JSON.stringify(Object.fromEntries(seen), null, 1));
  if (errors.length) console.error("page errors:", errors);
  await b.close();
})().catch((e) => { console.error(e); console.log(JSON.stringify(Object.fromEntries(seen), null, 1)); process.exit(1); });
