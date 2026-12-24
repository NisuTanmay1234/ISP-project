/* Step 1 talk mode: how the assistant takes turns, with stand-ins for the browser's speech services.
 * Checks: the best installed voice is chosen and replies are spoken a sentence at a time; its own voice
 * coming back through the speakers doesn't interrupt it; the person talking does; silence gets one short
 * "didn't catch that"; live captions show while listening.
 *   GHA_TEST_NOW=2027-01-06T10:30 python3 server.py   then   node tests/e2e/voice_turns_e2e.js
 */
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };

(async () => {
  await require("./fixed_date")(BASE); // GHA_TEST_NOW=2027-01-06T10:30
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 420, height: 900 } });
  await ctx.addInitScript(() => localStorage.setItem("gha-headphones", "1")); // interrupting by voice is for headphones (ADR 026)
  await ctx.addInitScript(() => {
    window.__recs = []; window.__utter = []; window.__plan = [];
    // Each recogniser takes the next plan: {say} ends with that text, {silence} errors "no-speech", {hold} stays open.
    window.SpeechRecognition = window.webkitSpeechRecognition = class {
      constructor() { window.__recs.push(this); }
      start() {
        /* global vstate */
        this.barge = typeof vstate !== "undefined" && vstate === "speaking"; // started to catch an interruption
        const plan = this.barge ? { hold: true } : (window.__plan.shift() || { say: "" });
        this.plan = plan;
        setTimeout(() => {
          if (plan.silence) { this.onerror && this.onerror({ error: "no-speech" }); this.onend && this.onend(); return; }
          if (plan.hold) return;
          this.onresult && this.onresult({ results: [[{ transcript: plan.say }]] }); this.onend && this.onend();
        }, 40);
      }
      stop() { this.onend && this.onend(); }
      abort() { this.aborted = true; }
      hear(t) { (this.heard ||= []).push([{ transcript: t }]); this.onresult && this.onresult({ results: this.heard }); }
    };
    const voices = [{ name: "Rishi", lang: "en-IN" }, { name: "Google English (India)", lang: "en-IN" }, { name: "Lekha", lang: "hi-IN" }];
    Object.defineProperty(window, "speechSynthesis", { value: { cancel() { window.__cancelled = (window.__cancelled || 0) + 1; }, getVoices: () => voices,
      speak(u) { window.__utter.push(u); setTimeout(() => u.onstart && u.onstart(), 10); } } });
    window.SpeechSynthesisUtterance = class { constructor(t) { this.text = t; } };
  });
  const p = await ctx.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto(BASE + "/app/");
  await p.click('[data-act="start"]');
  await p.waitForSelector(".msg.agent");
  const n0 = await p.locator(".msg").count();

  // Talk: the tap makes it say the question, then it listens (issue #80); after the answer it reads back what it noted, in Lekha's voice
  await p.evaluate(() => window.__plan.push({ say: "I clicked a refund link and lost 5000 rupees" }));
  await p.click('[data-act="set-mode"][data-v="voice"]');
  await p.waitForFunction(() => window.__utter.length > 0 && document.querySelector(".assistant").dataset.st === "speaking");
  ok(/What happened/.test(await p.evaluate(() => window.__utter.map((u) => u.text).join(" "))), "the tap makes it say the question");
  await p.evaluate(() => { const u = window.__utter[window.__utter.length - 1]; window.__utter = []; u.onend(); });
  await p.waitForFunction((n) => document.querySelectorAll(".msg").length >= n + 2 && !document.querySelector(".typing"), n0);
  await p.waitForFunction(() => window.__utter.length > 0);
  let spoken = await p.evaluate(() => window.__utter.map((u) => ({ text: u.text, voice: u.voice && u.voice.name, rate: u.rate })));
  ok(spoken[0].voice === "Lekha" && spoken[0].rate > 1, "Lekha (the chosen female voice) speaks, at a natural pace");
  ok(spoken.some((u) => /5,000 rupees/.test(u.text)) && !spoken.some((u) => /₹|Noted:/.test(u.text)), "it reads back what it understood the way a person would");
  ok(!spoken.some((u) => /\?\s*$/.test(u.text)), "first only the read-back: the next question waits for the pause");

  // the pause after the read-back: a correction is applied
  await p.evaluate(() => window.__plan.push({ say: "no it's 6000" }));
  const n1 = await p.locator(".msg").count();
  await p.evaluate(() => { const u = window.__utter[window.__utter.length - 1]; u.onend && u.onend(); });
  await p.waitForFunction((n) => document.querySelectorAll(".msg").length >= n + 2 && !document.querySelector(".typing"), n1);
  ok(/Thanks for correcting me/.test(await p.locator(".msg.agent").last().textContent()) && /₹6,000/.test(await p.textContent(".noted")),
    "a correction said in the pause after the read-back is applied");

  // nothing said in the pause: after about 3 seconds it asks the next question, a sentence at a time
  const before = await p.evaluate(() => window.__utter.length);
  await p.waitForFunction((b) => window.__utter.length > b, before - 1);
  const b1 = await p.evaluate(() => window.__utter.length);
  await p.evaluate(() => { window.__plan.push({ hold: true }); const u = window.__utter[window.__utter.length - 1]; u.onend && u.onend(); });
  await p.waitForFunction((b) => window.__utter.slice(b).some((u) => /\?\s*$/.test(u.text)), b1, { timeout: 6000 });
  spoken = await p.evaluate((b) => window.__utter.slice(b).map((u) => u.text), b1);
  ok(spoken.length >= 1 && spoken.every((u) => !/[.!?].+[.!?]$/.test(u.trim().slice(0, -1))), "after a short silence it asks the next question, a sentence at a time");
  ok(await p.waitForFunction(() => document.querySelector(".assistant").dataset.st === "speaking", null, { timeout: 3000 }).then(() => true, () => false), "speaking is shown while it talks");

  // its own voice coming back through the speakers does not interrupt it
  const barge = await p.evaluate(() => { const r = window.__recs.at(-1); return r.barge && !r.aborted; });
  ok(barge, "while speaking, it listens for the person");
  const said = await p.evaluate((b) => window.__utter.slice(b).map((u) => u.text).join(" "), b1); // what it is saying now
  await p.evaluate((t) => window.__recs.filter((r) => r.barge).pop().hear(t.split(" ").slice(0, 6).join(" ")), said);
  await p.waitForTimeout(200);
  ok(await p.evaluate(() => document.querySelector(".assistant").dataset.st === "speaking"), "its own words echoing back don't stop it");

  // the person talking does
  await p.evaluate(() => window.__plan.push({ hold: true }));
  await p.evaluate(() => window.__recs.filter((r) => r.barge).pop().hear("wait it was yesterday evening"));
  await p.waitForFunction(() => document.querySelector(".assistant").dataset.st === "listening");
  ok(true, "the person speaking interrupts the assistant, and it listens");
  ok(/wait it was yesterday evening/.test(await p.textContent("#live-cap")), "live captions keep what they already said");
  const rec = await p.evaluate(() => window.__recs.length);
  await p.evaluate((i) => { const r = window.__recs[i - 1]; r.hear("around 7 pm"); r.onend(); }, rec);
  await p.waitForFunction(() => /2027|Jan/.test([...document.querySelectorAll(".msg.agent:not(.typing)")].pop().textContent));
  ok(/wait it was yesterday evening around 7 pm/.test(await p.textContent("#chat")), "the whole answer is sent once they stop");

  // silence: the read-back pause passes, then after the question one gentle nudge
  await p.waitForFunction(() => document.querySelector(".assistant").dataset.st === "speaking");
  const b2 = await p.evaluate(() => window.__utter.length);
  await p.evaluate(() => { window.__plan.push({ say: "" }); const u = window.__utter[window.__utter.length - 1]; u.onend && u.onend(); });
  await p.waitForFunction((b) => window.__utter.length > b && document.querySelector(".assistant").dataset.st === "speaking", b2);
  await p.evaluate(() => { window.__plan.push({ silence: true }); const u = window.__utter[window.__utter.length - 1]; u.onend && u.onend(); });
  await p.waitForFunction(() => /didn't catch that\. Please say it again, or type it/.test(window.__utter.map((u) => u.text).join(" ")), null, { timeout: 5000 }).then(() => ok(true, "silence: it says it didn't catch that and asks again (ADR 019)"), () => ok(false, "silence: it says it didn't catch that and asks again (ADR 019)"));

  // the person can choose another voice; it is remembered and used from then on
  await p.waitForSelector('[data-in="voice"]');
  const opts = await p.$$eval('[data-in="voice"] option', (os) => os.map((o) => o.value));
  ok(opts[0] === "Lekha" && opts[1] === "Google English (India)" && opts.includes("Rishi"), "the voice list starts with Lekha, then the best other voices");
  await p.focus('[data-in="voice"]'); await p.keyboard.press("ArrowDown"); // chosen like a person would (a scripted choice is ignored)
  await p.waitForFunction(() => window.__utter.some((u) => /this is how I'll sound/.test(u.text) && u.voice && u.voice.name === "Google English (India)"));
  ok(await p.evaluate(() => localStorage.getItem("gha-voice-en")) === "Google English (India)", "the chosen voice is previewed and remembered");

  ok(errors.length === 0, `no page errors ${errors.join("; ")}`);
  await b.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
