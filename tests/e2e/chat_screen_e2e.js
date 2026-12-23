/* The Step 1 chat stays where it is (issues #77 and #83): voice states update it in place, so it doesn't jump to the
 * first line, typing isn't interrupted, and a phone's keyboard doesn't open by itself.
 *   GHA_TEST_NOW=2027-01-06T10:30 python3 server.py   then   node tests/e2e/chat_screen_e2e.js
 */
const { chromium, devices } = require("playwright");
const { speechStub } = require("./speech_stub");
const BASE = process.env.BASE || "http://localhost:8000";
const HF = { silenceMs: 250, patientMs: 300, noSpeechMs: 1500, capMs: 8000, fixMs: 300 };
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };

async function open(b, query = "", stub = {}) {
  const ctx = await b.newContext({ ...devices["Pixel 5"] });
  await ctx.addInitScript(speechStub, { hf: HF, ...stub });
  const p = await ctx.newPage();
  p.errors = [];
  p.on("pageerror", (e) => p.errors.push(e.message));
  await p.goto(BASE + "/app/" + query);
  await p.tap('[data-act="start"]');
  await p.waitForSelector(".msg.agent:not(.typing)");
  return p;
}
const focused = (p) => p.evaluate(() => document.activeElement && document.activeElement.id);
const st = (p, v) => p.waitForFunction((x) => document.querySelector(".assistant").dataset.st === x, v, { timeout: 10000 });

(async () => {
  await require("./fixed_date")(BASE); // GHA_TEST_NOW=2027-01-06T10:30
  const b = await chromium.launch();

  /* ---------- the chat never goes back to the first line; the keyboard stays shut ---------- */
  const p = await open(b);
  ok(await focused(p) !== "chat-input", "opening the chat on a phone doesn't open the keyboard");
  await p.evaluate(() => {
    window.__up = []; window.__box = 0;
    document.addEventListener("focusin", (e) => { if (e.target.id === "chat-input") window.__box++; });
    const tick = () => {
      const c = document.querySelector("#chat");
      if (c && c.scrollHeight - c.clientHeight > 80) window.__up.push(c.scrollHeight - c.scrollTop - c.clientHeight);
      requestAnimationFrame(tick);
    };
    tick();
    window.__plan.push({ say: "I got a fake KYC call and paid 48,500 rupees from HDFC" }, { say: "yesterday at 11:05 am" }, { say: "UPI" },
      { say: "633820147755" }, { say: "no" }, { say: "no" }, { hold: true });
  });
  await p.tap('[data-act="set-mode"][data-v="voice"]');
  await p.waitForFunction(() => document.querySelectorAll(".msg.user:not(.live)").length >= 6 && document.querySelector(".assistant").dataset.st === "listening", null, { timeout: 30000 });
  const up = await p.evaluate(() => window.__up);
  // one frame between adding a message and scrolling to it is fine; staying up is not
  const away = up.filter((x) => x > 60).length;
  ok(up.length > 60 && away <= up.length * 0.02, `six voice answers: the chat stayed at the newest message (${away} of ${up.length} frames away)`);
  ok(await p.evaluate(() => window.__box) === 0, "in Talk mode the typing box never takes the cursor");

  // reading back: a voice state change must not pull the person down again
  await p.evaluate(() => { document.querySelector("#chat").scrollTop = 40; render(); });
  ok(await p.evaluate(() => document.querySelector("#chat").scrollTop) === 40, "scrolled up to read: it stays there");
  ok(!p.errors.length, `no page errors ${p.errors.join("; ")}`);

  /* ---------- Type mode on a phone ---------- */
  const t = await open(b);
  await t.tap("#chat-input"); await t.keyboard.type("I paid 5000 rupees to a fake refund link"); await t.keyboard.press("Enter");
  await t.waitForSelector(".qchip");
  ok(await focused(t) === "chat-input" && await t.inputValue("#chat-input") === "", "after a typed answer the box is empty and keeps the cursor");
  await t.evaluate(() => document.activeElement.blur());
  await t.tap('.qchip[data-v="Yesterday"]');
  await t.waitForFunction(() => document.querySelectorAll(".msg.agent:not(.typing)").length >= 3);
  ok(await focused(t) !== "chat-input", "after a tapped answer the keyboard stays shut");

  /* ---------- typing while the assistant talks and listens (issue #83) ---------- */
  const k = await open(b, "", { charMs: 12 });
  await k.evaluate(() => {
    window.__blur = 0; window.__added = [];
    document.addEventListener("focusout", (e) => { if (e.target.id === "chat-input") window.__blur++; });
    new MutationObserver((list) => list.forEach((m) => m.addedNodes.forEach((n) => {
      if (n.nodeType === 1 && n.matches(".msg:not(.typing):not(.live)")) window.__added.push(n.textContent);
    }))).observe(document.querySelector("#chat"), { childList: true, subtree: true });
    window.__plan.push({ hold: true }, { hold: true });
  });
  await k.tap('[data-act="set-mode"][data-v="voice"]'); await st(k, "listening");
  await k.tap("#chat-input");
  await k.keyboard.type("I paid 5000 rupees ", { delay: 10 });
  await k.evaluate(async () => { for (const s of ["speaking", "listening", "thinking", "idle"]) { setV(s); render(); await new Promise((r) => setTimeout(r, 40)); } });
  await k.keyboard.type("to a fake refund link", { delay: 10 });
  ok(await k.inputValue("#chat-input") === "I paid 5000 rupees to a fake refund link" && await focused(k) === "chat-input" && await k.evaluate(() => window.__blur) === 0,
    "typing goes on through every state change: the text and the cursor stay");
  await k.keyboard.press("Enter");
  await k.waitForFunction(() => document.querySelectorAll(".msg.agent:not(.typing)").length >= 2);
  await st(k, "listening"); // it has spoken and listens again: several updates later
  const added = await k.evaluate(() => window.__added), shown = await k.$$eval(".msg:not(.typing):not(.live)", (m) => m.length);
  ok(added.length === shown - 1 && new Set(added).size === added.length, `each new message is added once for a screen reader (${added.length} added, ${shown - 1} new)`);
  ok(await k.evaluate(() => document.querySelectorAll('#chat[role="log"] [aria-live="off"]').length > 0 || !document.querySelector(".quick")), "captions, dots and quick answers are not read out");
  ok(!k.errors.length, `no page errors ${k.errors.join("; ")}`);

  /* ---------- Hindi put in by the translator survives the updates ---------- */
  const h = await open(b, "?lang=hi");
  await h.evaluate(() => window.__plan.push({ hold: true }));
  await h.tap('[data-act="set-mode"][data-v="voice"]'); await st(h, "listening");
  await h.tap('[data-act="hf-pause"]'); await h.waitForTimeout(100);
  const text = await h.evaluate(() => [...document.querySelectorAll(".hf-btns button, .mode button, #vstate")].map((e) => e.textContent).join(" "));
  ok(!/Resume|Stop|Type|Ready|Listening/.test(text), `the controls are in Hindi after each update: ${text}`);

  await b.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
