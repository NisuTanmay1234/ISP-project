/* Talk mode with the optional Sarvam voice (issue #89, ADR 022). Sarvam and the server's key are stand-ins: the page is
 * told a better voice is available and its two speech requests are answered here. The microphone plays a made-up sound with the rhythm of
 * speech, then a silence, over and over.
 *   GHA_TEST_NOW=2027-01-06T10:30 python3 server.py   then   node tests/e2e/sarvam_e2e.js
 */
const { chromium } = require("playwright");
const fs = require("fs"), os = require("os"), path = require("path");
const { speechStub } = require("./speech_stub");
const BASE = process.env.BASE || "http://localhost:8000";
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };
function wav(ms) { // a short silence the browser can play
  const n = 8 * ms, b = Buffer.alloc(44 + n, 128);
  b.write("RIFF", 0); b.writeUInt32LE(36 + n, 4); b.write("WAVEfmt ", 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22);
  b.writeUInt32LE(8000, 24); b.writeUInt32LE(8000, 28); b.writeUInt16LE(1, 32); b.writeUInt16LE(8, 34); b.write("data", 36); b.writeUInt32LE(n, 40);
  return b.toString("base64");
}

function voiceFile() { // 0.9 s of buzzing syllables with a moving pitch, 1.6 s of silence, at 16 kHz
  const rate = 16000, n = rate * 2.5, b = Buffer.alloc(44 + n * 2);
  b.write("RIFF", 0); b.writeUInt32LE(36 + n * 2, 4); b.write("WAVEfmt ", 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22);
  b.writeUInt32LE(rate, 24); b.writeUInt32LE(rate * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write("data", 36); b.writeUInt32LE(n * 2, 40);
  let phase = 0;
  for (let i = 0; i < rate * 0.9; i++) {
    const t = i / rate; phase += (2 * Math.PI * (140 + 40 * Math.sin(9 * t))) / rate;
    let v = 0; for (let h = 1; h < 14; h++) v += Math.sin(h * phase) / h ** 0.7;
    b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, v * 0.25 * (0.35 + 0.65 * Math.abs(Math.sin(12 * t))))) * 28000), 44 + i * 2);
  }
  const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "gha-")), "voice.wav"); fs.writeFileSync(f, b); return f;
}

async function open(b, { stub = {}, answers = [], broken = false } = {}) {
  const ctx = await b.newContext({ permissions: ["microphone"], viewport: { width: 390, height: 844 } });
  await ctx.addInitScript(speechStub, { hf: { silenceMs: 250, patientMs: 250, noSpeechMs: 4000, fixMs: 300 }, ...stub });
  const p = await ctx.newPage();
  Object.assign(p, { errors: [], said: [], heard: 0 });
  p.on("pageerror", (e) => p.errors.push(e.message));
  await p.route("**/api/config", async (r) => { const res = await r.fetch(); await r.fulfill({ response: res, json: { ...(await res.json()), better_voice: true } }); });
  await p.route("**/api/speech/say", (r) => {
    p.said.push(r.request().postDataJSON().text);
    return broken ? r.fulfill({ status: 502, json: { error: "x" } }) : r.fulfill({ json: { audio: wav(150) } });
  });
  await p.route("**/api/speech/hear*", (r) => {
    p.heard++; p.bytes = (r.request().postDataBuffer() || "").length;
    const text = answers.shift();
    return text ? r.fulfill({ json: { text } }) : r.fulfill({ status: 502, json: { error: "x" } });
  });
  await p.goto(BASE + "/app/");
  await p.click('[data-act="start"]');
  await p.waitForSelector(".msg.agent:not(.typing)");
  return p;
}
const users = (p, n) => p.waitForFunction((k) => document.querySelectorAll(".msg.user:not(.live)").length >= k, n, { timeout: 20000 }).then(() => true, () => false);

(async () => {
  await require("./fixed_date")(BASE); // GHA_TEST_NOW=2027-01-06T10:30
  const b = await chromium.launch({ args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", `--use-file-for-fake-audio-capture=${voiceFile()}`, "--autoplay-policy=user-gesture-required"] });

  const p = await open(b, { answers: ["I paid 5000 rupees from SBI to a fake refund link", "yesterday at 3 pm"] });
  ok(p.said.length === 0 && p.heard === 0, "Type mode sends nothing to Sarvam");
  await p.click('[data-act="set-mode"][data-v="voice"]');
  ok(await users(p, 2), "two answers recorded, written down and sent, with no more taps");
  ok(/What happened/.test(p.said[0]) && p.bytes > 500, "the question is spoken by Sarvam and a recording is sent");
  ok(/₹5,000/.test(await p.textContent(".noted")) && await p.evaluate(() => window.__utter.length) === 0, "the answer is understood; the browser's own voice stays silent");
  ok(/sent to Sarvam AI/.test(await p.textContent("#app")), "the page says the voice goes to Sarvam AI");
  ok(!p.errors.length, `no page errors ${p.errors.join("; ")}`);

  const f = await open(b, { broken: true });
  await f.evaluate(() => window.__plan.push({ say: "I lost 700 rupees to a fake link" }));
  await f.click('[data-act="set-mode"][data-v="voice"]');
  ok(await users(f, 1) && f.said.length === 1 && f.heard === 0 && await f.evaluate(() => window.__utter.length) > 0, "Sarvam can't speak: the browser's speech takes over, both ways");
  ok(/browser's speech service/.test(await f.textContent("#app")), "and the page says so");

  const g = await open(b); // speaks, but can't write down
  await g.evaluate(() => window.__plan.push({ hold: true })); // the listener for interruptions hears nothing
  await g.click('[data-act="set-mode"][data-v="voice"]');
  await g.waitForFunction(() => sarvamFailed, null, { timeout: 15000 }); // eslint-disable-line no-undef
  await g.evaluate(() => window.__plan.push({ say: "I lost 900 rupees to a fake link" }));
  ok(await users(g, 1) && g.heard === 1, "Sarvam can't write it down: it asks again and the browser listens");

  const n = await open(b, { stub: { noRecognition: true }, answers: ["I paid 800 rupees to a fake link"] });
  ok(await n.isVisible('[data-act="set-mode"][data-v="voice"]'), "a browser without speech recognition can talk too");
  await n.click('[data-act="set-mode"][data-v="voice"]');
  ok(await users(n, 1), "and is understood");
  ok(![f, g, n].some((x) => x.errors.length), `no page errors ${[f, g, n].map((x) => x.errors.join("; ")).join("")}`);

  await b.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
