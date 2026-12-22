/* The website's 3D redesign: every page, menu and form works with the 3D scene, without it, and with motion off.
 *   python3 server.py   then   node tests/e2e/site_3d_e2e.js        (add SHOTS=folder to keep screenshots)
 */
const { chromium, devices } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };
async function open(b, ctx, q = "") {
  const c = await b.newContext({ viewport: { width: 1440, height: 900 }, ...ctx }), p = await c.newPage();
  p.errors = [];
  p.on("pageerror", (e) => p.errors.push(e.message));
  p.on("console", (m) => m.type() === "error" && p.errors.push(m.text()));
  p.on("response", (r) => r.status() >= 400 && p.errors.push(`${r.status()} ${r.url()}`));
  await p.route("https://*.supabase.co/**", (r) => r.fulfill({ json: { external: { google: true, email: true } } }));
  await p.goto(BASE + q, { waitUntil: "load" });
  return p;
}
const wide = (p) => p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);

const browser = () => chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });

async function laptop() {
  const b = await browser();
  /* ---------- laptop ---------- */
  const p = await open(b, {}, "/");
  ok(await p.evaluate(() => document.documentElement.classList.contains("booting")), "the opening plays on the first visit");
  const tappable = () => p.evaluate(() => { const r = document.querySelector("#call-1930-now").getBoundingClientRect(); return Boolean(document.elementFromPoint(r.x + r.width - 12, r.y + r.height / 2)?.closest("#call-1930-now")); });
  let covered = 0; for (let i = 0; i < 12; i++) { if (!(await tappable())) covered++; await p.waitForTimeout(100); }
  ok(!covered, "“Call 1930” can be tapped all through the opening");
  await p.waitForFunction(() => !document.documentElement.classList.contains("booting") && !document.querySelector("#loader"), null, { timeout: 6000 }).then(() => ok(true, "and is gone by itself"), () => ok(false, "and is gone by itself"));
  await p.waitForFunction(() => document.documentElement.classList.contains("no-3d") || document.documentElement.classList.contains("has-3d"), null, { timeout: 15000 });
  ok(await p.evaluate(() => document.documentElement.classList.contains("has-3d") || getComputedStyle(document.querySelector(".stage-still")).opacity === "1"), "no fast 3D here: the still picture is shown");
  for (const v of ["how", "try", "evidence", "team", "overview"]) {
    await p.click(`.tabs [data-nav="${v}"]`);
    await p.waitForFunction((x) => document.body.dataset.view === x, v, { timeout: 3000 });
    await p.waitForTimeout(950);
    const s = await p.evaluate((x) => ({ y: scrollY, shown: [...document.querySelectorAll(".view")].filter((e) => !e.hidden).map((e) => e.dataset.view), active: document.querySelector(".tabs .active").dataset.nav, h1: getComputedStyle(document.querySelector(`#view-${x} h1`)).clipPath }), v);
    ok(s.y === 0 && s.shown.join() === v && s.active === v && !/100%/.test(s.h1), `menu: ${v} opens at its top, with its heading visible`);
    ok(await wide(p) === 0, `${v}: nothing sticks out sideways`);
  }
  // the story: buttons, keys, and plain scrolling
  await p.click('#s3-nav [data-s3="2"]', { force: true }).catch(() => {});
  await p.evaluate(() => document.querySelector("#story3d").scrollIntoView()); await p.waitForTimeout(500);
  await p.click('#s3-nav [data-s3="3"]');
  await p.waitForFunction(() => document.querySelector('#s3-nav [data-s3="3"]').getAttribute("aria-current") === "step", null, { timeout: 5000 }).then(() => ok(true, "story: a chapter button goes to its chapter"), () => ok(false, "story: a chapter button goes to its chapter"));
  await p.waitForTimeout(2600);
  ok(await p.evaluate(() => +getComputedStyle(document.querySelector(".ch-case .ch-phone")).opacity > 0.95 && getComputedStyle(document.querySelector(".ch-intro")).visibility === "hidden"), "story: only that chapter is on screen, fully arrived");
  await p.keyboard.press("ArrowRight");
  await p.waitForFunction(() => document.querySelector('#s3-nav [data-s3="4"]').getAttribute("aria-current") === "step", null, { timeout: 5000 }).then(() => ok(true, "story: the arrow keys work"), () => ok(false, "story: the arrow keys work"));
  // how it works: the step being read is lit
  await p.click('.tabs [data-nav="how"]'); await p.waitForTimeout(900);
  await p.evaluate(() => { const n = document.querySelectorAll(".node")[4].getBoundingClientRect(); scrollTo({ top: n.top + scrollY + n.height / 2 - innerHeight / 2, behavior: "instant" }); }); await p.waitForTimeout(500);
  ok(await p.evaluate(() => [...document.querySelectorAll(".node")].findIndex((n) => n.classList.contains("here"))) === 4, "how it works: the step you are reading is lit");
  // try it: tabs, replay, sandbox
  await p.click('.tabs [data-nav="try"]'); await p.waitForTimeout(900);
  ok(await p.locator("#run-steps .step").count() > 5 && await p.locator("#run-output .doc").count() >= 4, "try it: the example run is shown");
  await p.click("#replay"); await p.waitForTimeout(400); ok(await p.locator("#run-steps .step").count() > 5, "try it: Replay works");
  await p.click('[data-mode="video"]'); ok(await p.isVisible(".device video"), "try it: the video tab");
  await p.click('[data-mode="sandbox"]'); ok(await p.isVisible("#sandbox-gate") && (await p.getAttribute("#sandbox-gate a", "href")) === "login.html?next=%23try", "try it: the sandbox asks to sign in");
  await p.click('.tabs [data-nav="team"]'); await p.waitForTimeout(900);
  ok(await p.locator("#members li").count() === 4 && await p.locator("#qr svg").count() === 1 && await p.locator("#links a").count() === 2, "team: names, QR code and links");
  ok((await p.textContent("#qr-url")) === "isp-project-sable.vercel.app", "team: the QR code is for the main site");
  // the assistant over the whole screen, and back
  await p.click('.tabs [data-nav="help"]');
  await p.waitForFunction(() => document.body.classList.contains("app-max"), null, { timeout: 8000 });
  const box = await p.locator("#app-frame").boundingBox();
  ok(box.width > 900 && box.height > 700 && await p.frameLocator("#app-frame").locator("#chat-input").isVisible({ timeout: 10000 }), "get help: the assistant fills the screen");
  await p.keyboard.press("Escape"); ok(!(await p.evaluate(() => document.body.classList.contains("app-max"))), "Esc leaves it");
  ok(!p.errors.length, `laptop: no console errors ${p.errors.join(" | ")}`);

  ok((await fonts(p, ".hero .lede, .hero p:not(.eyebrow)")).every((f) => f === true), "the site's own font is used for ordinary text");
  await b.close();
}

async function phone() {
  const b = await browser();
  /* ---------- the 3D scene itself, on a phone: it draws, rests when hidden, and never blocks scrolling ---------- */
  const m = await open(b, { ...devices["Pixel 5"] }, "/?3d");
  await m.waitForFunction(() => window.GHA_3D && window.GHA_3D.on, null, { timeout: 30000 });
  const info = await m.evaluate(() => window.GHA_3D.info());
  ok(info.lite && info.triangles > 1000 && info.triangles < 130000 && info.calls < 170, `phone: the light scene is drawn (${info.triangles} triangles, ${info.calls} draws)`);
  ok(await m.evaluate(() => getComputedStyle(document.querySelector("#stage")).pointerEvents === "none" && /pan-y|auto/.test(getComputedStyle(document.querySelector("#s3-pin")).touchAction)), "phone: the scene can't catch a finger");
  const cdp = await m.context().newCDPSession(m);
  const touch = (type, y) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: y ? [{ x: 200, y }] : [] });
  await touch("touchStart", 650); for (let y = 610; y >= 130; y -= 40) { await touch("touchMove", y); await m.waitForTimeout(16); } await touch("touchEnd");
  await m.waitForTimeout(800);
  ok(await m.evaluate(() => scrollY) > 400, "phone: a finger scrolls the page");
  ok(await wide(m) === 0, "phone: nothing sticks out sideways");
  ok(!m.errors.length, `phone: no console errors ${m.errors.join(" | ")}`);
  await b.close();
}

async function sizes() {
  const b = await browser();
  for (const w of [360, 414, 768, 1024, 1280, 1920]) {
    const s = await open(b, { viewport: { width: w, height: w < 700 ? 740 : 900 } }, "/#how"); await s.waitForTimeout(500);
    let bad = await wide(s); for (const v of ["try", "evidence", "team", "overview"]) { await s.evaluate((x) => { location.hash = x; }, v); await s.waitForTimeout(250); bad = Math.max(bad, await wide(s)); }
    const tabs = await s.evaluate(() => Math.max(...[...document.querySelectorAll(".tabs a")].map((a) => a.getBoundingClientRect().right)) <= innerWidth);
    ok(bad === 0 && tabs, `${w} px: every page fits, with the whole menu on screen`); await s.context().close();
  }
  await b.close();
}

async function plain() {
  const b = await browser();

  /* ---------- motion off ---------- */
  const r = await open(b, { reducedMotion: "reduce" }, "/");
  ok(await r.evaluate(() => !document.documentElement.classList.contains("booting") && !document.querySelector("#story3d").classList.contains("live") && [...document.querySelectorAll(".ch")].every((c) => c.offsetHeight > 60 && getComputedStyle(c).visibility === "visible")), "reduced motion: no opening, and the story is simply listed");
  ok(!r.errors.length, `reduced motion: no console errors ${r.errors.join(" | ")}`);

  /* ---------- sign in ---------- */
  const l = await open(b, {}, "/login.html");
  await l.click("#submit"); ok(/at least 6 characters/.test(await l.textContent("#msg")), "sign in: an empty form says what is missing");
  await l.click('[data-tab="signup"]'); ok((await l.textContent("#submit")) === "Create account", "sign in: the other tab");
  await l.click(".back"); await l.waitForURL(/index\.html/); ok(true, "sign in: back to the site");
  ok(!l.errors.length, `sign in: no console errors ${l.errors.join(" | ")}`);
  await b.close();

  const off = await chromium.launch({ args: ["--disable-3d-apis"] });
  const n = await open(off, {}, "/"); await n.waitForFunction(() => document.documentElement.classList.contains("no-3d"), null, { timeout: 10000 }).catch(() => {}); await n.waitForTimeout(800);
  ok(await n.evaluate(() => document.documentElement.classList.contains("no-3d") && getComputedStyle(document.querySelector(".stage-still")).opacity === "1"), "no WebGL at all: the still picture is shown");
  ok(!n.errors.filter((e) => !/WebGL/i.test(e)).length, `no WebGL: nothing else breaks ${n.errors.filter((e) => !/WebGL/i.test(e)).join(" | ")}`);
  await off.close();
}

// are the letters of this element drawn with a font we ship, not one that happens to be installed?
async function fonts(p, sel) {
  const c = await p.context().newCDPSession(p); await c.send("DOM.enable"); await c.send("CSS.enable");
  const { root } = await c.send("DOM.getDocument"), { nodeId } = await c.send("DOM.querySelector", { nodeId: root.nodeId, selector: sel });
  return (await c.send("CSS.getPlatformFontsForNode", { nodeId })).fonts.map((f) => f.isCustomFont);
}

(async () => {
  await Promise.all([laptop(), sizes().then(phone), plain()]); // each has its own browser
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
