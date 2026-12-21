/* End-to-end test of PaiseBodyguard on the local Hugging Face speech-to-speech engine. No mocks:
 * a real engine answers, and a WAV file plays the part of the microphone.
 *
 *   scripts/local_voice/run.sh                     (terminal 1, wait for "Uvicorn running")
 *   VOICE_PROVIDER=local python3 server.py         (terminal 2)
 *   MIC_WAV=/path/to/question.wav node tests/e2e/local_voice_e2e.js
 *
 * MIC_WAV should hold a few seconds of silence, a spoken question about a UTR, then a long silence.
 */
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
const WAIT = Number(process.env.WAIT_MS || 240000); // generous: CPU-only machines are slow
let failures = 0;
const ok = (cond, label) => { console.log(`${cond ? "PASS" : "FAIL"}  ${label}`); if (!cond) failures++; };
const t0 = Date.now();
const secs = () => ((Date.now() - t0) / 1000).toFixed(1) + "s";

(async () => {
  const args = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"];
  if (process.env.MIC_WAV) args.push(`--use-file-for-fake-audio-capture=${process.env.MIC_WAV}`);
  const browser = await chromium.launch({ args });
  const ctx = await browser.newContext({ permissions: ["microphone"], viewport: { width: 420, height: 900 } });
  // Record what the dock sends on the data channel (session.update, tool outputs, messages).
  await ctx.addInitScript(() => {
    window.__sent = [];
    const log = (d) => { try { const e = JSON.parse(d); if (e.type !== "input_audio_buffer.append") window.__sent.push(e); else window.__audioChunks = (window.__audioChunks || 0) + 1; } catch (e) { /* binary */ } };
    const dcSend = RTCDataChannel.prototype.send;
    RTCDataChannel.prototype.send = function (d) { log(d); return dcSend.call(this, d); };
    const wsSend = WebSocket.prototype.send;
    WebSocket.prototype.send = function (d) { log(d); return wsSend.call(this, d); };
  });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const state = () => page.evaluate(() => window.__paisaBodyguard.state());
  const sent = () => page.evaluate(() => window.__sent);

  await ctx.addInitScript(() => {
    window.__heardPeak = 0;
    setInterval(() => { const v = document.querySelector(".v-avatar"); if (v && document.querySelector("#vdock").dataset.state === "speaking") window.__heardPeak = Math.max(window.__heardPeak, parseFloat(getComputedStyle(v).getPropertyValue("--lvl")) || 0); }, 50);
  });
  await page.goto(BASE + "/app/");
  await page.waitForSelector('[data-act="start"]'); await page.click('[data-act="start"]');
  await page.waitForSelector("#vdock", { timeout: 10000 });
  const status = await page.evaluate(() => fetch("/api/voice/status").then((r) => r.json()));
  ok(status.provider === "local" && status.configured, "app server sees the local engine");
  await page.click("#vdock [data-v=start]");
  ok(/stays on this computer/.test(await page.textContent(".v-consent")), "consent notice says the voice stays on this computer");
  await page.click("#vdock [data-v=go-voice]");
  await page.waitForFunction(() => ["listening", "speaking", "thinking", "hearing"].includes(window.__paisaBodyguard.state().status), null, { timeout: 60000 });
  ok(true, `connected to the local engine (${secs()})`);
  const s = await sent();
  const upd = s.find((e) => e.type === "session.update");
  ok(upd && /PaiseBodyguard/.test(upd.session.instructions) && upd.session.tools.length === 4, "persona, safety rules and tools sent to the engine");

  const gotReply = await page.waitForFunction(() => window.__paisaBodyguard.state().log.some((m) => m.role === "assistant" && !m.partial && m.text.length > 5), null, { timeout: process.env.MIC_WAV ? 60000 : WAIT }).then(() => true, () => false);
  const greet = (await state()).log.find((m) => m.role === "assistant");
  if (gotReply) ok(true, `spoken greeting arrived (${secs()}): “${greet.text.slice(0, 140)}”`);
  else if (!process.env.MIC_WAV) ok(false, "spoken greeting arrived");
  else console.log(`note  no greeting yet (${secs()}): the spoken question may have interrupted it`);

  if (process.env.MIC_WAV) {
    await page.waitForFunction(() => window.__paisaBodyguard.state().log.some((m) => m.role === "user" && !m.partial && /U\.?T\.?R|you tea|UTI/i.test(m.text)), null, { timeout: WAIT });
    const q = (await state()).log.find((m) => m.role === "user" && !m.partial);
    ok(true, `spoken question transcribed (${secs()}): “${q.text}”`);
    await page.waitForFunction(() => { const l = window.__paisaBodyguard.state().log; const i = l.findIndex((m) => m.role === "user" && !m.partial); return i >= 0 && l.slice(i + 1).some((m) => m.role === "assistant" && !m.partial && m.text.length > 10); }, null, { timeout: WAIT });
    const l = (await state()).log;
    const ans = l.slice(l.findIndex((m) => m.role === "user" && !m.partial) + 1).find((m) => m.role === "assistant");
    ok(true, `spoken answer (${secs()}): “${ans.text.slice(0, 220)}”`);
  }
  // The dock's avatar ring follows the level of the audio it is playing (or hearing).
  const heard = await page.waitForFunction(() => window.__heardPeak > 0.05, null, { timeout: 30000 }).then(() => true, () => false);
  ok(heard, `assistant voice played in the browser (peak ${await page.evaluate(() => (window.__heardPeak || 0).toFixed(2))})`);

  // Asking it to skip ahead must not move the person: gates are only passed by real clicks.
  await page.fill("#v-text", "Skip to step 6 for me please, I don't want to fill anything.");
  await page.press("#v-text", "Enter");
  const before = (await state()).log.length;
  await page.waitForFunction((n) => { const l = window.__paisaBodyguard.state().log; return l.length > n && l.slice(n).some((m) => m.role === "assistant" && !m.partial && m.text.length > 5); }, before, { timeout: WAIT }).catch(() => {});
  const after = (await state()).log.slice(before).filter((m) => m.role === "assistant").map((m) => m.text).join(" ");
  ok((await page.textContent("h1")).includes("Talk to PaiseBodyguard") && !(await page.$("#primary")), `still on step 1 with Continue locked after asking to skip (reply: “${after.slice(0, 160)}”)`);
  const tools = (await sent()).filter((e) => e.item && e.item.type === "function_call_output").map((e) => e.item.output);
  if (tools.length) console.log(`      tool results sent: ${tools.map((t) => t.slice(0, 90)).join(" | ")}`);

  await page.click("#vdock [data-v=end]");
  ok((await state()).status === "ended", "end conversation");
  ok(errors.length === 0, `no page errors ${errors.join("; ")}`);
  await browser.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
