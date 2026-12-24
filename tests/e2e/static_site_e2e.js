/* The website on a static host with no app server (GitHub Pages): "Talk to PaiseBodyguard" goes to the live site, or
 * shows the recorded walkthrough when that can't be reached. The static host is played here from site/; the live app is BASE.
 *   python3 server.py   then   node tests/e2e/static_site_e2e.js
 */
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
const BASE = process.env.BASE || "http://localhost:8000", HOST = "https://static.example", SITE = path.join(__dirname, "../../site");
const LIVE = /liveAppUrl: "([^"]+)"/.exec(fs.readFileSync(path.join(SITE, "js/config.js"), "utf8"))[1];
const TYPE = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".webp": "image/webp", ".mp4": "video/mp4" };
// The page gives up on the live app after 8 s (liveSite in site/js/main.js); every wait on that decision allows for it.
const PAGE_GIVES_UP = 8000, WAIT = PAGE_GIVES_UP + 10000;
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };

async function open(b, up, query = "") {
  const p = await b.newPage({ viewport: { width: 1280, height: 850 } });
  await p.route(HOST + "/**", (r) => {
    const f = path.join(SITE, new URL(r.request().url()).pathname.replace(/\/$/, "/index.html"));
    return fs.existsSync(f) ? r.fulfill({ body: fs.readFileSync(f), contentType: TYPE[path.extname(f)] || "application/octet-stream" }) : r.fulfill({ status: 404, body: "" });
  });
  await p.route(LIVE + "/**", async (r) => {
    if (!up) return r.abort();
    const q = r.request();
    const res = await fetch(BASE + q.url().slice(LIVE.length), { method: q.method(), headers: { "Content-Type": "application/json" }, body: q.postData() || undefined });
    return r.fulfill({ status: res.status, contentType: res.headers.get("content-type"), body: Buffer.from(await res.arrayBuffer()) });
  });
  await p.goto(HOST + "/" + query);
  await p.locator('.cta-row a[data-nav="help"]').click();
  return p;
}

(async () => {
  const b = await chromium.launch();
  const p = await open(b, true);
  await p.waitForURL(LIVE + "/#help", { timeout: 15000 }).then(() => ok(true, "it goes to the live site"), () => ok(false, `it goes to the live site: ${p.url()}`));
  const f = p.frameLocator("#app-frame");
  await f.locator("#chat-input").fill("I paid 5000 rupees to a fake refund link", { timeout: 15000 });
  await f.locator("#chat-input").press("Enter");
  ok(await f.locator(".msg.agent", { hasText: "₹5,000" }).first().waitFor({ timeout: 10000 }).then(() => true, () => false), "the assistant opens there by itself and answers");
  const frame = p.frames().find((x) => /\/app\//.test(x.url()));
  ok(new URL(frame.url()).origin === new URL(p.url()).origin, "the assistant is on the same site as sign-in");
  await p.goBack(); await p.waitForTimeout(1500);
  ok(p.url() === HOST + "/", "Back returns to the first site and stays there");
  ok(/use “Talk to PaiseBodyguard”/.test(await p.textContent("#app-offline-note")), "its video is marked as a recording");
  await p.close(); // each page left open keeps its 3D scene running and starves the next one of CPU

  const h = await open(b, true, "?lang=hi");
  await h.waitForURL(LIVE + "/?lang=hi#help", { timeout: WAIT }).then(() => ok(true, "in Hindi, it stays in Hindi"), () => ok(false, `in Hindi, it stays in Hindi: ${h.url()}`));
  await h.close();

  const d = await open(b, false);
  ok(await d.waitForSelector("#app-offline-note:not([hidden])", { timeout: WAIT }).then(() => true, () => false) && await d.isVisible("#app-offline"), "live app unreachable: the recorded walkthrough, and a note saying so");
  await b.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
