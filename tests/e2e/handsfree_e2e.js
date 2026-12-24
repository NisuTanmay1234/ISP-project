/* Step 1 hands-free conversation (issue #35, ADR 019), with stand-ins for the browser's speech services.
 * Checks: one tap on "Talk hands-free" and then no more taps: the assistant speaks, listens when it has finished,
 * sends what was heard after a short silence and speaks the next question, turn after turn; an OTP said out loud
 * is hidden; silence gets "Sorry, I didn't catch that" once, then hands-free pauses for typing; Pause stops
 * listening and Resume asks again; typing while it listens sends the typed answer; a blocked microphone or a
 * browser without speech recognition falls back to typing; at the end it stops by itself and the review screen
 * still needs a real "Confirm details" click; Hindi listens in Hindi.
 *   GHA_TEST_NOW=2027-01-06T10:30 python3 server.py   then   node tests/e2e/handsfree_e2e.js
 */
const { chromium } = require("playwright");
const { speechStub } = require("./speech_stub");
const BASE = process.env.BASE || "http://localhost:8000";
const HF = { noVoiceMs: 600, silenceMs: 250, patientMs: 300, noSpeechMs: 1500, capMs: 8000, fixMs: 300 };
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };

async function open(b, stub = {}, query = "") {
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
  // interrupting by voice is for headphones (ADR 026); these tests use it unless they ask for laptop speakers
  if (!stub.speakers) await ctx.addInitScript(() => localStorage.setItem("gha-headphones", "1"));
  await ctx.addInitScript(speechStub, { hf: HF, ...stub });
  const p = await ctx.newPage();
  p.errors = [];
  p.on("pageerror", (e) => p.errors.push(e.message));
  await p.goto(BASE + "/app/" + query);
  await p.click('[data-act="start"]');
  await p.waitForSelector(".msg.agent");
  return p;
}
const st = (p) => p.evaluate(() => document.querySelector(".assistant").dataset.st);
const spokenText = (p, from = 0) => p.evaluate((f) => window.__utter.slice(f).map((u) => u.text).join(" "), from);
const userMsgs = (p) => p.$$eval(".msg.user:not(.live)", (ms) => ms.map((m) => m.textContent));
const listens = (p) => p.evaluate(() => window.__starts.filter((s) => !s.barge && !s.fix).length);

(async () => {
  await require("./fixed_date")(BASE); // GHA_TEST_NOW=2027-01-06T10:30
  const b = await chromium.launch();

  /* ---------- a whole conversation, hands-free ---------- */
  const p = await open(b);
  await p.evaluate(() => window.__plan.push(
    { say: "I got a fake KYC call and paid 48,500 rupees from my HDFC account by Google Pay" },
    { say: "OTP 482913" },
    { silence: true },
    { say: "yesterday at 11:05 am", end: true }, { silence: true }, // the browser ends by itself; nothing more is said
    { say: "633820147755" },
    { say: "no" }, { say: "no" }, { say: "no" },
    { say: "My name is Asha Verma" }));
  ok(await p.isVisible('[data-act="set-mode"][data-v="voice"]') && /Talk hands-free/.test(await p.textContent('[data-act="set-mode"][data-v="voice"]')), "a “Talk hands-free” button starts it");
  await p.click('[data-act="set-mode"][data-v="voice"]');
  const taps = await p.evaluate(() => window.__taps);
  ok(await p.isVisible('[data-act="hf-pause"]') && await p.isVisible('[data-act="hf-stop"]') && await p.isVisible("#chat-input"), "Pause, Stop and the typing box are always there");

  // live captions while listening, with the OTP hidden as it is heard
  await p.waitForFunction(() => /OTP/.test((document.querySelector("#live-cap") || {}).textContent || ""), null, { timeout: 15000 });
  ok(!/482913/.test(await p.textContent("#live-cap")), "the live caption hides an OTP said out loud");

  // the sorry line after a silence, then it listens again
  await p.waitForFunction(() => /didn't catch that\. Please say it again, or type it/.test(window.__utter.map((u) => u.text).join(" ")), null, { timeout: 15000 })
    .then(() => ok(true, "silence: “Sorry, I didn't catch that — please say it again, or type it.”"), () => ok(false, "silence: the sorry line is said"));

  await p.waitForFunction(() => /check the summary/.test([...document.querySelectorAll(".msg.agent:not(.typing)")].pop().textContent), null, { timeout: 30000 });
  const users = await userMsgs(p);
  ok(users.length === 8, `eight answers were sent by voice alone (${users.length})`);
  ok(users.some((u) => /OTP ••••/.test(u)) && !(await p.textContent("#chat")).includes("482913"), "the spoken OTP went through the same path as typing and is hidden in the chat");
  ok(users.some((u) => /633820147755/.test(u)) && users.some((u) => /Asha Verma/.test(u)), "long numbers and the name were heard after a short silence");
  ok(await p.evaluate(() => window.__taps) === taps, "no taps after “Talk hands-free”: every turn ran by itself");
  const starts = await p.evaluate(() => window.__starts.filter((s) => !s.barge));
  ok(starts.length >= 9 && starts.every((s) => s.afterSpeech), "the microphone only opened after the assistant finished speaking");
  ok(starts.every((s) => s.lang === "en-IN"), "it listens in English");
  ok(/₹48,500/.test(await p.textContent(".noted")), "what it understood is shown above the chat");

  // it stops by itself at the end
  await p.waitForFunction(() => window.__utter.length && window.__utter[window.__utter.length - 1].__ended);
  const n = await listens(p);
  await p.waitForTimeout(800);
  ok(await listens(p) === n && await st(p) === "idle", "when it has everything, hands-free stops by itself");
  ok(/That's everything I need/.test(await p.textContent(".vhint")) && !(await p.$('[data-act="hf-pause"]')), "it says to check the details");

  // "Go back and edit" from the review goes on hands-free: it asks what to change, listens, and stops when nothing more is said
  await p.click('[data-act="intake-review"]');
  await p.waitForSelector("#primary:not([disabled])");
  const e0 = await p.evaluate(() => { window.__plan = [{ say: "the bank was SBI not HDFC" }, { silence: true }]; return window.__utter.length; });
  await p.click('[data-act="intake-back"]');
  await p.waitForFunction(() => /SBI|State Bank/.test(document.querySelector(".noted").textContent), null, { timeout: 10000 })
    .then(() => ok(true, "after “Go back and edit” a spoken change is heard and applied"), () => ok(false, "after “Go back and edit” a spoken change is heard and applied"));
  ok(/What would you like to add or change/.test(await spokenText(p, e0)), "it asks what to change");
  await p.waitForFunction(() => /That's everything I need/.test((document.querySelector(".vhint") || {}).textContent || ""), null, { timeout: 15000 })
    .then(() => ok(true, "nothing more to change: it stops by itself"), () => ok(false, "nothing more to change: it stops by itself"));
  ok(!/didn't catch that\. Please say/.test(await spokenText(p, e0)), "without an error message");

  // the review screen still needs a real "Confirm details" click
  await p.click('[data-act="intake-review"]');
  await p.waitForSelector("#primary:not([disabled])");
  await p.evaluate(() => document.querySelector("#primary").click()); // a script's click, like a voice widget's
  await p.waitForTimeout(400);
  ok(!(await p.$("#q-scam")) && await p.evaluate(() => !S.start.details_confirmed), "a scripted Confirm click is ignored");
  await p.click("#primary");
  await p.waitForSelector("#q-scam");
  ok(await p.getAttribute('.chip[data-value="Fake KYC call"]', "aria-checked") === "true", "a real Confirm click moves on with the details");
  ok(p.errors.length === 0, `no page errors ${p.errors.join("; ")}`);

  /* ---------- it waits for the person, and can be interrupted (issue #76) ---------- */
  const w = await open(b, { charMs: 15 });
  await w.evaluate(() => {
    window.__plan.push({ say: "I paid 25000 rupees", end: true }, { say: "by UPI from SBI to a fake refund link" }); // the browser ends at the pause
    window.__bargePlan.push(null, { say: "no it was 30000 rupees" }, null, { say: "yesterday" }, null, { hold: true });
  });
  await w.click('[data-act="set-mode"][data-v="voice"]');
  const sent = (n) => w.waitForFunction((k) => document.querySelectorAll(".msg.user:not(.live)").length >= k && !document.querySelector(".typing"), n, { timeout: 15000 }).then(() => true, () => false);
  await sent(1);
  ok((await userMsgs(w))[0] === "I paid 25000 rupees by UPI from SBI to a fake refund link", `a pause in the middle doesn't cut the answer: ${(await userMsgs(w))[0]}`);
  await sent(2);
  ok((await userMsgs(w))[1] === "no it was 30000 rupees" && await w.evaluate(() => window.__utter.some((u) => u.__cancelled)), "speaking up during the read-back stops it");
  await w.waitForFunction(() => /₹30,000/.test(document.querySelector(".noted").textContent)).then(() => ok(true, "and the correction is applied"), () => ok(false, "and the correction is applied"));
  await sent(3);
  ok((await userMsgs(w))[2] === "yesterday" && /5 Jan 2027/.test(await w.textContent(".noted")), "one word is enough to interrupt a question, and it is kept as the answer");
  ok(w.errors.length === 0, `no page errors ${w.errors.join("; ")}`);

  /* ---------- the first tap speaks; after a refresh one button goes on (issue #80) ---------- */
  const g = await open(b);
  ok(await g.evaluate(() => window.__utter.length) === 0, "Type mode is silent");
  await g.evaluate(() => window.__plan.push({ hold: true }));
  await g.click('[data-act="set-mode"][data-v="voice"]');
  ok(await g.evaluate(() => window.__utter.length) > 0, "the tap on “Talk hands-free” itself starts the speech (iPhones need that)");
  await g.waitForFunction(() => document.querySelector(".assistant").dataset.st === "listening");
  ok(/What happened/.test(await spokenText(g)) && await g.evaluate(() => window.__starts.filter((s) => !s.barge)[0].afterSpeech), "it says the question, then listens");
  await g.evaluate(() => window.__plan.push({ hold: true }));
  await g.type("#chat-input", "I paid 5000 rupees to a fake refund link"); await g.keyboard.press("Enter");
  await g.waitForFunction(() => document.querySelectorAll(".msg.user").length === 1 && document.querySelector(".assistant").dataset.st === "listening", null, { timeout: 10000 });
  await g.reload();
  await g.waitForSelector('[data-act="hf-resume"]');
  await g.waitForTimeout(300);
  ok(/Continue talking/.test(await g.textContent('[data-act="hf-resume"]')) && await listens(g) === 0 && await g.evaluate(() => window.__utter.length) === 0, "after a refresh: one “Continue talking” button, and silence until it is tapped");
  await g.evaluate(() => window.__plan.push({ hold: true }));
  await g.click('[data-act="hf-resume"]');
  await g.waitForFunction(() => document.querySelector(".assistant").dataset.st === "listening");
  ok(/when did the money leave/i.test(await spokenText(g)), "it asks the same question again and listens");
  ok(g.errors.length === 0, `no page errors ${g.errors.join("; ")}`);
  const nv = await open(b, { noVoice: true });
  await nv.evaluate(() => window.__plan.push({ hold: true }));
  await nv.click('[data-act="set-mode"][data-v="voice"]');
  await nv.waitForFunction(() => document.querySelector(".assistant").dataset.st === "listening", null, { timeout: 5000 }).then(() => ok(true, "a device with no working voice still listens"), () => ok(false, "a device with no working voice still listens"));

  /* ---------- two silences: it pauses and offers typing ---------- */
  const a = await open(b);
  await a.evaluate(() => window.__plan.push({ silence: true }, { error: "no-speech" }));
  await a.click('[data-act="set-mode"][data-v="voice"]');
  await a.waitForSelector('[data-act="hf-resume"]', { timeout: 15000 });
  ok(/didn't catch that/.test(await spokenText(a)) && (await spokenText(a)).match(/didn't catch that/g).length === 1, "the first miss is said once");
  ok(/hands-free is paused/i.test(await a.textContent("#hf-note")) && await a.evaluate(() => document.activeElement && document.activeElement.id === "chat-input"), "the second miss pauses hands-free and puts the cursor in the typing box");
  const na = await listens(a);
  await a.waitForTimeout(800);
  ok(await listens(a) === na, "paused: it does not listen again by itself");
  ok(a.errors.length === 0, `no page errors ${a.errors.join("; ")}`);

  /* ---------- Pause, Resume and typing while it listens ---------- */
  const c = await open(b);
  await c.evaluate(() => window.__plan.push({ hold: true }));
  await c.click('[data-act="set-mode"][data-v="voice"]');
  await c.waitForFunction(() => document.querySelector(".assistant").dataset.st === "listening");
  await c.click('[data-act="hf-pause"]');
  const held = await c.evaluate(() => window.__recs.filter((r) => r.plan && r.plan.hold).pop().aborted);
  ok(held && await st(c) === "idle" && await c.isVisible('[data-act="hf-resume"]'), "Pause stops listening");
  const nc = await listens(c);
  await c.waitForTimeout(600);
  ok(await listens(c) === nc, "paused: nothing listens");
  const u0 = await c.evaluate(() => window.__utter.length);
  await c.evaluate(() => window.__plan.push({ hold: true }));
  await c.click('[data-act="hf-resume"]');
  await c.waitForFunction(() => document.querySelector(".assistant").dataset.st === "listening");
  ok(/what happened/i.test(await spokenText(c, u0)), "Resume asks the question again, then listens");
  await c.type("#chat-input", "I paid 2000 to a fake loan app");
  ok(await st(c) !== "listening" && await c.evaluate(() => window.__recs.filter((r) => r.plan && r.plan.hold).pop().aborted), "typing stops the listening");
  await c.evaluate(() => window.__plan.push({ hold: true }));
  await c.keyboard.press("Enter");
  await c.waitForFunction(() => document.querySelectorAll(".msg.user").length >= 1 && !document.querySelector(".typing"));
  ok((await userMsgs(c)).pop() === "I paid 2000 to a fake loan app", "the typed answer is sent");
  await c.waitForFunction(() => document.querySelector(".assistant").dataset.st === "listening", null, { timeout: 10000 })
    .then(() => ok(true, "after the reply, hands-free listens again"), () => ok(false, "after the reply, hands-free listens again"));
  await c.click('[data-act="hf-stop"]');
  ok(await c.isVisible('[data-act="set-mode"][data-v="text"].on') && await st(c) === "idle" && !(await c.$(".mic-big")), "Stop goes back to typing");
  ok(c.errors.length === 0, `no page errors ${c.errors.join("; ")}`);

  /* ---------- the microphone is blocked ---------- */
  const d = await open(b);
  await d.evaluate(() => window.__plan.push({ error: "not-allowed" }));
  await d.click('[data-act="set-mode"][data-v="voice"]');
  await d.waitForSelector("#hf-note");
  ok(/Allow the microphone/.test(await d.textContent("#hf-note")) && await d.isVisible('[data-act="set-mode"][data-v="text"].on') && await d.isVisible("#chat-input"), "a blocked microphone falls back to typing, with a one-line note");
  ok(d.errors.length === 0, `no page errors ${d.errors.join("; ")}`);

  /* ---------- a browser without speech recognition (Firefox) ---------- */
  const f = await open(b, { noRecognition: true });
  ok(!(await f.$('[data-act="set-mode"]')) && /Voice isn't available in this browser/.test(await f.textContent("#app")) && await f.isVisible("#chat-input"), "no speech recognition: typing, with a note");
  await f.fill("#chat-input", "I lost 5000 rupees to a fake refund link"); await f.keyboard.press("Enter");
  await f.waitForFunction(() => document.querySelectorAll(".msg.agent").length >= 2 && !document.querySelector(".typing"));
  ok(/₹5,000/.test(await f.textContent("#chat")), "typing works");
  ok(f.errors.length === 0, `no page errors ${f.errors.join("; ")}`);

  /* ---------- Hindi ---------- */
  const h = await open(b, {}, "?lang=hi");
  await h.evaluate(() => window.__plan.push({ silence: true }, { hold: true }));
  ok(/हैंड्स-फ़्री/.test(await h.textContent('[data-act="set-mode"][data-v="voice"]')), "the button is in Hindi");
  await h.click('[data-act="set-mode"][data-v="voice"]');
  await h.waitForFunction(() => /माफ़ कीजिए, मैं सुन नहीं पाई/.test(window.__utter.map((u) => u.text).join(" ")), null, { timeout: 10000 })
    .then(() => ok(true, "the sorry line is said in Hindi"), () => ok(false, "the sorry line is said in Hindi"));
  ok(await h.evaluate(() => window.__starts.filter((s) => !s.barge).every((s) => s.lang === "hi-IN")), "it listens in Hindi");
  ok(h.errors.length === 0, `no page errors ${h.errors.join("; ")}`);

  /* ---------- on laptop speakers it never hears itself: it doesn't listen while it speaks (ADR 026) ---------- */
  const sp = await open(b, { speakers: true });
  await sp.evaluate(() => window.__plan.push({ hold: true }));
  await sp.click('[data-act="set-mode"][data-v="voice"]');
  await sp.waitForFunction(() => window.__utter.length > 0);
  ok(/Tap “Stop speaking” to talk/.test(await sp.textContent("#vhint")), "on speakers it says to tap “Stop speaking” to talk");
  await sp.waitForFunction(() => document.querySelector(".assistant").dataset.st === "listening", null, { timeout: 8000 });
  ok(await sp.evaluate(() => window.__starts.every((s) => !s.barge)), "on speakers nothing listens while it speaks, so it can't record its own voice");
  ok(await sp.evaluate(() => window.__starts[0].afterSpeech), "it listens only after it has finished speaking");
  ok(/Using headphones\?/.test(await sp.textContent(".hp-toggle")), "a switch offers interrupting by voice for headphones");
  await sp.click(".hp-toggle");
  ok(await sp.evaluate(() => localStorage.getItem("gha-headphones")) === "1" && /Headphones: on/.test(await sp.textContent(".hp-toggle")), "turning it on is remembered");
  ok(!sp.errors.length, `speakers: no page errors ${sp.errors.join("; ")}`);

  await b.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
