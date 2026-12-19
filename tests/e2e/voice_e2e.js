/* End-to-end test of the PaisaBodyguard voice dock, with no OpenAI key and no real microphone.
 *
 *   VOICE_PROVIDER=openai python3 server.py   (in one terminal)
 *   node tests/e2e/voice_e2e.js (needs Node and Playwright with Chromium)
 *
 * A fake "OpenAI" runs inside the page: a second RTCPeerConnection answers the dock's real
 * WebRTC offer, plays a tone as the assistant's voice, and sends scripted Realtime events over
 * the "oai-events" data channel. Chromium's fake microphone stands in for a real one.
 */
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
let failures = 0;
const ok = (cond, label) => { console.log(`${cond ? "PASS" : "FAIL"}  ${label}`); if (!cond) failures++; };

const FAKE_OPENAI = () => {
  const F = (window.__fake = { received: [], auth: [], peers: [], n: 0 });
  const realFetch = window.fetch.bind(window);
  const send = (ev) => F.ch && F.ch.readyState === "open" && F.ch.send(JSON.stringify(ev));
  F.emit = send;
  const speak = (text) => {
    const rid = `resp_${++F.n}`, iid = `item_${F.n}`;
    send({ type: "response.created", response: { id: rid } });
    setTimeout(() => send({ type: "output_audio_buffer.started", response_id: rid }), 30);
    const half = Math.ceil(text.length / 2);
    setTimeout(() => send({ type: "response.output_audio_transcript.delta", response_id: rid, item_id: iid, delta: text.slice(0, half) }), 60);
    setTimeout(() => send({ type: "response.output_audio_transcript.delta", response_id: rid, item_id: iid, delta: text.slice(half) }), 120);
    setTimeout(() => send({ type: "response.output_audio_transcript.done", response_id: rid, item_id: iid, transcript: text }), 180);
    setTimeout(() => { send({ type: "output_audio_buffer.stopped", response_id: rid }); send({ type: "response.done", response: { id: rid, status: "completed" } }); }, 900);
  };
  F.reply = "Okay, let's do this together.";
  window.fetch = async (url, opts = {}) => {
    if (String(url).startsWith("https://api.openai.com/v1/realtime/calls")) {
      F.auth.push(opts.headers && opts.headers.Authorization);
      if (F.refuse) return new Response(JSON.stringify(F.refuse.body), { status: F.refuse.status, headers: { "Content-Type": "application/json" } });
      const peer = new RTCPeerConnection();
      F.peers.push(peer);
      const ac = new AudioContext();
      const osc = ac.createOscillator(); const gain = ac.createGain(); gain.gain.value = 0.4;
      const dest = ac.createMediaStreamDestination();
      osc.connect(gain).connect(dest); osc.start();
      dest.stream.getTracks().forEach((t) => peer.addTrack(t, dest.stream));
      peer.ondatachannel = (e) => {
        F.ch = e.channel;
        F.ch.onmessage = (m) => {
          const ev = JSON.parse(m.data);
          F.received.push(ev);
          if (ev.type === "response.create") speak(F.received.filter((x) => x.type === "response.create").length === 1 ? "Hello! I'm PaisaBodyguard. Have you called 1930 yet?" : F.reply);
        };
      };
      await peer.setRemoteDescription({ type: "offer", sdp: opts.body });
      await peer.setLocalDescription(await peer.createAnswer());
      await new Promise((r) => { if (peer.iceGatheringState === "complete") return r(); peer.onicegatheringstatechange = () => peer.iceGatheringState === "complete" && r(); setTimeout(r, 1500); });
      return new Response(peer.localDescription.sdp, { status: 201, headers: { "Content-Type": "application/sdp" } });
    }
    return realFetch(url, opts);
  };
};

async function mockServer(page, { configured = true } = {}) {
  await page.route("**/api/voice/status", (r) => r.fulfill({ json: { configured, model: "gpt-realtime-2.1", voice: "marin" } }));
  await page.route("**/api/voice/session", (r) => r.fulfill({ json: { client_secret: "ek_test_ephemeral", expires_at: 9999999999 } }));
}
const vstate = (page) => page.evaluate(() => window.__paisaBodyguard.state());
const received = (page) => page.evaluate(() => window.__fake.received);
const waitFor = async (page, fn, arg, timeout = 8000) => page.waitForFunction(fn, arg, { timeout });

(async () => {
  const browser = await chromium.launch({
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"],
  });

  // ---------- main flow ----------
  const ctx = await browser.newContext({ permissions: ["microphone"], viewport: { width: 420, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await ctx.addInitScript(FAKE_OPENAI);
  await mockServer(page);
  await page.goto(BASE + "/");
  await page.waitForSelector("#chat-input");

  ok(await page.isVisible("#vdock"), "dock is shown on step 1");
  ok((await vstate(page)).status === "idle", "dock starts idle");
  await page.click("#vdock [data-v=start]");
  ok(await page.isVisible(".v-consent"), "consent notice before the microphone starts");
  ok(/OpenAI/.test(await page.textContent(".v-consent")) && /OTP/.test(await page.textContent(".v-consent")), "notice says voice goes to OpenAI and warns about OTP");
  await page.click("#vdock [data-v=go-voice]");
  await waitFor(page, () => ["listening", "speaking", "thinking"].includes(window.__paisaBodyguard.state().status));
  ok(true, "connected over WebRTC with the microphone");
  ok((await page.evaluate(() => window.__fake.auth[0])) === "Bearer ek_test_ephemeral", "SDP offer sent with the ephemeral key only");
  ok(!(await page.content()).includes("sk-"), "no permanent key anywhere in the page");

  await waitFor(page, () => window.__paisaBodyguard.state().log.some((m) => m.role === "assistant" && /PaisaBodyguard/.test(m.text) && !m.partial));
  ok(true, "greeting arrives as a live transcript");
  await waitFor(page, () => document.querySelector("#vdock").dataset.state === "speaking", null, 3000).then(() => ok(true, "speaking state shown with waves"), () => ok(false, "speaking state shown with waves"));
  const audio = await page.evaluate(() => new Promise((r) => { const a = document.querySelector(".v-audio"); const t0 = a.currentTime; setTimeout(() => r({ has: !!a.srcObject, paused: a.paused, moved: a.currentTime > t0 }), 700); }));
  ok(audio.has && !audio.paused && audio.moved, "assistant audio is playing");
  const wave = await page.evaluate(() => Math.max(...[...document.querySelectorAll(".v-waves i")].map((b) => new DOMMatrix(getComputedStyle(b).transform).d)));
  ok(wave > 0.2, `waves follow the audio level (peak scale ${wave.toFixed(2)})`);

  let rec = await received(page);
  ok(rec.some((e) => e.type === "conversation.item.create" && e.item.role === "system" && /step 1 of 7/.test(e.item.content[0].text)), "assistant is told the person is on step 1");

  // get_progress
  await page.evaluate(() => window.__fake.emit({ type: "response.function_call_arguments.done", call_id: "c1", name: "get_progress", arguments: "{}" }));
  await waitFor(page, () => window.__fake.received.some((e) => e.item && e.item.call_id === "c1"));
  rec = await received(page);
  const prog = JSON.parse(rec.find((e) => e.item && e.item.call_id === "c1").item.output);
  ok(prog.step === 1 && /Review my details/.test(prog.still_needed) && !prog.current_step_complete, "get_progress: step 1, still needs the conversation and review");
  ok(!JSON.stringify(prog).match(/\d{12}/), "get_progress has no payment details");

  // forward move refused
  await page.evaluate(() => window.__fake.emit({ type: "response.function_call_arguments.done", call_id: "c2", name: "go_to_step", arguments: '{"step":3}' }));
  await waitFor(page, () => window.__fake.received.some((e) => e.item && e.item.call_id === "c2"));
  const fwd = JSON.parse((await received(page)).find((e) => e.item && e.item.call_id === "c2").item.output);
  ok(fwd.ok === false && /finish step 1/.test(fwd.reason), "go_to_step forward is refused");
  ok((await page.textContent("h1")).includes("Tell us what happened"), "still on step 1 after the refused jump");

  await page.waitForSelector("#chat-input"); await page.fill("#chat-input", "I paid through a fake refund link"); await page.keyboard.press("Enter");
  await page.waitForSelector('[data-act="intake-review"]:not([disabled])'); await page.click('[data-act="intake-review"]'); // step 1: conversation, then review
  
  // point_to highlights but does not tick
  await page.evaluate(() => window.__fake.emit({ type: "response.function_call_arguments.done", call_id: "c3", name: "point_to", arguments: '{"target":"called_checkbox"}' }));
  await page.waitForSelector('label[for="called"].v-point', { timeout: 3000 });
  ok(true, "point_to highlights the 1930 box");
  ok(!(await page.isChecked("#called")) && (await page.isDisabled("#primary")), "the box stays unticked and Continue stays disabled");
  ok((await received(page)).filter((e) => e.type === "response.create").length >= 2, "tool results are followed by a response");

  // the person does the step; the assistant follows along on the same connection
  await page.click('label[for="called"]');
  await page.click("#primary");
  await page.waitForSelector('h1:has-text("What happened")');
  await waitFor(page, () => window.__fake.received.some((e) => e.item && e.item.role === "system" && /step 2 of 7/.test(e.item.content[0].text)));
  ok(true, "assistant is told about step 2 (same conversation)");
  await page.evaluate(() => window.__fake.emit({ type: "response.function_call_arguments.done", call_id: "c4", name: "go_to_step", arguments: '{"step":1}' }));
  await page.waitForSelector('h1:has-text("Check your details")');
  ok(true, "go_to_step back to a reached step works");
  await page.click("#primary"); // step 1 is already done, so Continue works again
  await page.waitForSelector('h1:has-text("What happened")');

  // user speech: transcript, and sensitive numbers masked
  await page.evaluate(() => {
    const f = window.__fake;
    f.emit({ type: "input_audio_buffer.speech_started", item_id: "u1" });
    f.emit({ type: "conversation.item.input_audio_transcription.delta", item_id: "u1", delta: "What is a U" });
  });
  await waitFor(page, () => window.__paisaBodyguard.state().log.some((m) => m.role === "user" && m.partial && /What is a U/.test(m.text)));
  ok(true, "live partial transcript of the person's speech");
  await page.evaluate(() => {
    const f = window.__fake;
    f.emit({ type: "conversation.item.input_audio_transcription.completed", item_id: "u1", transcript: "What is a UTR? Also my OTP is 482913" });
  });
  await waitFor(page, () => window.__paisaBodyguard.state().log.some((m) => m.role === "user" && /OTP/.test(m.text) && !m.partial));
  const utext = (await vstate(page)).log.find((m) => m.role === "user" && /OTP/.test(m.text)).text;
  ok(!utext.includes("482913") && utext.includes("••••"), "an OTP said aloud is hidden in the transcript");
  ok(await page.isVisible("#vdock .v-alert"), "a warning not to say codes is shown");

  // typed messages
  await page.fill("#v-text", "Kya mujhe bank ko bhi batana hai?");
  await page.press("#v-text", "Enter");
  await waitFor(page, () => window.__fake.received.some((e) => e.item && e.item.role === "user" && /bank ko/.test(e.item.content[0].text)));
  ok(true, "typed message sent (Hinglish)");
  const before = (await received(page)).length;
  await page.fill("#v-text", "my pin is 4821");
  await page.press("#v-text", "Enter");
  await page.waitForTimeout(300);
  ok(!(await received(page)).slice(before).some((e) => e.item && /4821/.test(JSON.stringify(e.item))), "a typed PIN is never sent");

  // mute
  await page.click("#vdock [data-v=mute]");
  ok((await vstate(page)).muted && (await page.getAttribute("#vdock .v-mute", "aria-pressed")) === "true", "mute turns the microphone off");
  await page.click("#vdock [data-v=mute]");
  ok(!(await vstate(page)).muted, "unmute");

  // connection drops → resume with the earlier conversation
  await page.evaluate(() => window.__fake.peers[0].close());
  await waitFor(page, () => window.__paisaBodyguard.state().status === "error", null, 12000);
  ok(true, "dropped connection is reported");
  await page.click("#vdock [data-v=start]");
  await waitFor(page, () => window.__fake.peers.length === 2 && window.__fake.received.some((e) => e.item && e.item.content && e.item.role === "system" && /connection was restarted/.test(e.item.content[0].text)));
  const replay = (await received(page)).find((e) => e.item && e.item.content && /connection was restarted/.test(e.item.content[0].text)).item.content[0].text;
  ok(/I'm PaisaBodyguard/.test(replay) && !replay.includes("482913"), "reconnect replays the earlier conversation (without the OTP)");

  // end
  await page.click("#vdock [data-v=end]");
  ok((await vstate(page)).status === "ended", "end conversation");
  ok((await vstate(page)).log.length > 3, "transcript is kept after ending");

  // the server still refuses a case with steps missing, whatever the assistant said
  const refused = await page.evaluate(async () => (await fetch("/api/case", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })).status);
  ok(refused === 422, "server still refuses an incomplete case");
  ok(errors.length === 0, `no page errors ${errors.join("; ")}`);
  await ctx.close();

  // ---------- microphone blocked → text mode ----------
  const ctx2 = await browser.newContext({ viewport: { width: 420, height: 900 } });
  const p2 = await ctx2.newPage();
  await ctx2.addInitScript(FAKE_OPENAI);
  await ctx2.addInitScript(() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(Object.assign(new Error("denied"), { name: "NotAllowedError" })); });
  await mockServer(p2);
  await p2.goto(BASE + "/"); await p2.waitForSelector("#chat-input");
  await p2.click("#vdock [data-v=start]"); await p2.click("#vdock [data-v=go-voice]");
  await p2.waitForSelector("#vdock .v-alert:not([hidden])");
  ok(/blocked/.test(await p2.textContent("#vdock .v-alert")), "blocked microphone explained");
  await p2.click("#vdock .v-alert [data-v=go-text]");
  await p2.waitForFunction(() => window.__paisaBodyguard.state().status === "textmode" || window.__paisaBodyguard.state().status === "speaking" || window.__paisaBodyguard.state().status === "thinking", null, { timeout: 8000 });
  await p2.waitForFunction(() => window.__paisaBodyguard.state().log.some((m) => m.role === "assistant" && !m.partial), null, { timeout: 8000 });
  ok(true, "text mode works without a microphone (answers as text and audio)");
  await ctx2.close();

  // ---------- booth website ----------
  const ctx5 = await browser.newContext({ permissions: ["microphone"], viewport: { width: 1280, height: 860 } });
  const p5 = await ctx5.newPage();
  const p5errors = [];
  p5.on("pageerror", (e) => p5errors.push(e.message));
  await ctx5.addInitScript(FAKE_OPENAI);
  let sessionBody = null;
  await p5.route("**/api/voice/status", (r) => r.fulfill({ json: { configured: true } }));
  await p5.route("**/api/voice/session", (r) => { sessionBody = r.request().postDataJSON(); r.fulfill({ json: { client_secret: "ek_site" } }); });
  await p5.goto(BASE + "/booth/");
  await p5.waitForSelector("#vdock:not([hidden])", { timeout: 8000 });
  ok(await p5.evaluate(() => getComputedStyle(document.getElementById("vdock")).position === "fixed"), "website: PaisaBodyguard floats on the booth site");
  ok(/project/.test(await p5.textContent("#vdock .v-status")), "website: invites questions about the project");
  await p5.click("#vdock [data-v=start]"); await p5.click("#vdock [data-v=go-voice]");
  await p5.waitForFunction(() => window.__paisaBodyguard.state().log.some((m) => m.role === "assistant" && !m.partial), null, { timeout: 8000 });
  ok(sessionBody && sessionBody.context === "website", "website: asks the server for the website version");
  ok((await p5.evaluate(() => window.__fake.received)).some((e) => e.item && e.item.content && /Overview/.test(e.item.content[0].text)), "website: told which tab the visitor is on");
  await p5.evaluate(() => window.__fake.emit({ type: "response.function_call_arguments.done", call_id: "s1", name: "read_section", arguments: '{"section":"evidence"}' }));
  await p5.waitForFunction(() => window.__fake.received.some((e) => e.item && e.item.call_id === "s1"));
  const ev = JSON.parse((await p5.evaluate(() => window.__fake.received)).find((e) => e.item && e.item.call_id === "s1").item.output);
  ok(ev.ok && /43 \/ 50/.test(ev.text) && /Not financial/.test(ev.text), "website: read_section returns the Evidence tab's real text");
  await p5.evaluate(() => window.__fake.emit({ type: "response.function_call_arguments.done", call_id: "s2", name: "point_to", arguments: '{"target":"results"}' }));
  await p5.waitForSelector("#metrics.v-point", { timeout: 4000 });
  ok((await p5.evaluate(() => location.hash)) === "#evidence", "website: point_to opens the Evidence tab and highlights the results");
  await p5.waitForFunction(() => window.__fake.received.some((e) => e.item && e.item.content && /\[Page update\].*Evidence/.test(e.item.content[0].text)), null, { timeout: 4000 });
  ok(true, "website: told when the tab changes");
  await p5.evaluate(() => window.__fake.emit({ type: "response.function_call_arguments.done", call_id: "s3", name: "open_section", arguments: '{"section":"team"}' }));
  await p5.waitForFunction(() => location.hash === "#team");
  ok(/Kritika Lunkad/.test(await p5.textContent("#members")), "website: open_section shows the Team tab");
  ok(p5errors.length === 0, `website: no page errors ${p5errors.join("; ")}`);
  await ctx5.close();

  const ctx6 = await browser.newContext();
  const p6 = await ctx6.newPage();
  await p6.route("**/api/voice/status", (r) => r.fulfill({ json: { configured: false } }));
  await p6.goto(BASE + "/booth/"); await p6.waitForTimeout(1500);
  ok(!(await p6.$("#vdock")), "website: no dock when voice is switched off");
  await p6.unroute("**/api/voice/status");
  await p6.route("**/api/config", (r) => r.fulfill({ status: 404, body: "" }));
  await p6.reload(); await p6.waitForTimeout(1500);
  ok(!(await p6.$("#vdock")) && !(await p6.$('script[src="/voice.js"]')), "website on a static host: voice isn't loaded at all");
  await ctx6.close();

  // ---------- OpenAI refuses: account has no credit (429) ----------
  const ctx4 = await browser.newContext({ permissions: ["microphone"] });
  const p4 = await ctx4.newPage();
  await ctx4.addInitScript(FAKE_OPENAI);
  await mockServer(p4);
  await p4.goto(BASE + "/"); await p4.waitForSelector("#chat-input");
  await p4.evaluate(() => { window.__fake.refuse = { status: 429, body: { error: { message: "You exceeded your current quota, please check your plan and billing details.", code: "insufficient_quota" } } }; });
  await p4.click("#vdock [data-v=start]"); await p4.click("#vdock [data-v=go-voice]");
  await p4.waitForFunction(() => window.__paisaBodyguard.state().status === "error", null, { timeout: 8000 });
  ok(/no credit/.test(await p4.textContent("#vdock .v-status")), "429 with no quota is explained as 'no credit'");
  await ctx4.close();

  // ---------- not configured ----------
  const ctx3 = await browser.newContext();
  const p3 = await ctx3.newPage();
  await mockServer(p3, { configured: false });
  await p3.goto(BASE + "/"); await p3.waitForSelector("#chat-input");
  await p3.click("#vdock [data-v=start]");
  await p3.waitForSelector("#vdock .v-alert:not([hidden])", { timeout: 5000 });
  ok(/OPENAI_API_KEY/.test(await p3.textContent("#vdock")), "without a key, the dock explains how to switch it on");
  // key added and server restarted while the page stays open: tapping again picks it up
  await p3.unroute("**/api/voice/status");
  await p3.route("**/api/voice/status", (r) => r.fulfill({ json: { configured: true } }));
  await p3.click("#vdock [data-v=start]");
  await p3.waitForSelector(".v-consent:not([hidden])", { timeout: 5000 });
  ok(true, "after the key is added, tapping again works without reloading the page");
  ok(await p3.isVisible("#chat-input"), "the steps still work without voice");
  await ctx3.close();

  await browser.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
