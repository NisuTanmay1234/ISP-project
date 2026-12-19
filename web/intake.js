/* Voice intake bot (ADR 014): steps 2 and 3 by talking instead of filling in forms.
 *
 * The bot asks the fixed questions from prompts/intake_questions.json (served by
 * GET /api/intake/questions), speaks each one with Sarvam text-to-speech, records the spoken answer
 * (MediaRecorder, at most 25 seconds) and sends it to the server to be transcribed. The server parses
 * each answer into PROPOSED values (agents/intake.py). Typing always works instead of speaking.
 *
 * What the bot can't do: confirm anything, tick a box, skip a step or submit. When it finishes, its
 * values go into the app state as proposals (S.intake.proposed). Step 4 shows each one as a yellow row
 * that the victim confirms or fixes with a real click; app.js ignores clicks and input that aren't
 * isTrusted, and the server re-checks that every proposal was confirmed (agents/validation.py step4).
 * Sarvam is only called by server.py; this page never sees the API key.
 *
 * Shares app.js's globals (S, CFG, render, api, ACTIONS, ...): load it after app.js.
 */
"use strict";

(function () {
const IB = {
  status: null, qs: {}, loading: null,
  audio: null, sayToken: 0, tts: new Map(),
  rec: null, chunks: [], timer: null, tick: null, started: 0, micBlocked: false,
  busy: "", msg: "",
};
const MAX_SECONDS = 25; // Sarvam's REST speech-to-text is for audio under 30 seconds

const IW = {
  en: {
    title: "Answer by talking", of: (i, n) => `Question ${i} of ${n}`, speak: "🎙 Tap to speak", stop: (s) => `■ Stop (${s}s)`,
    type: "Or type your answer", next: "Next", skip: "Skip", prev: "‹ Previous question", hear: "🔊 Hear it again",
    exit: "Stop and fill in the form instead", listening: "Turning your answer into text…", reading: "Reading your answer…",
    heard: "I heard", got: "Got it", noted: (x) => `Noted: “${x}”. You can fix it on the check screen.`,
    voiceOff: "Voice is off on this computer, so please type your answers.", micOff: "The microphone is blocked, so please type your answers.",
    doneT: "That's all", doneS: "Now check each answer. Nothing counts until you confirm it.", finish: "Check my answers",
    empty: "Say or type an answer, or tap Skip.", nothing: "I didn't hear anything. Try again, or type your answer.",
    only: "Everything is already filled in.", safe: "Nothing you say counts until you confirm it on the next screen.",
    answers: "Your answers so far",
  },
  hi: {
    title: "बोलकर बताएँ", of: (i, n) => `सवाल ${i} / ${n}`, speak: "🎙 बोलने के लिए टैप करें", stop: (s) => `■ रोकें (${s} सेकंड)`,
    type: "या अपना जवाब लिखें", next: "आगे", skip: "छोड़ें", prev: "‹ पिछला सवाल", hear: "🔊 फिर से सुनें",
    exit: "रोकें और फ़ॉर्म ख़ुद भरें", listening: "आपका जवाब लिखा जा रहा है…", reading: "आपका जवाब पढ़ा जा रहा है…",
    heard: "मैंने सुना", got: "ठीक है", noted: (x) => `लिख लिया: “${x}”। जाँच वाली स्क्रीन पर इसे ठीक कर सकते हैं।`,
    voiceOff: "इस कंप्यूटर पर आवाज़ बंद है, कृपया जवाब लिखें।", micOff: "माइक्रोफ़ोन बंद है, कृपया जवाब लिखें।",
    doneT: "बस इतना ही", doneS: "अब हर जवाब जाँचें। आपकी पुष्टि के बिना कुछ नहीं गिना जाता।", finish: "मेरे जवाब जाँचें",
    empty: "जवाब बोलें या लिखें, या ‘छोड़ें’ दबाएँ।", nothing: "कुछ सुनाई नहीं दिया। फिर से बोलें या लिखें।",
    only: "सब कुछ पहले से भरा है।", safe: "आप जो कहते हैं वह तब तक नहीं गिना जाता जब तक आप अगली स्क्रीन पर उसकी पुष्टि न करें।",
    answers: "अब तक के जवाब",
  },
};
const iw = (k, ...a) => { const v = (IW[S.lang] || IW.en)[k] ?? IW.en[k]; return typeof v === "function" ? v(...a) : v; };
const ANSWER_LABEL = { amount: "Amount", when: "When", method: "How it was sent", coerced: "Forced to pay",
  what_happened: "What happened", utr: "UTR", bank: "Bank", payee: "Paid to" };
// Step-4 row -> the question whose answer filled it (same as CONFIRM_KEYS in agents/intake.py)
const ROW_QUESTION = { amount: "amount", datetime: "when", method: "method", coerced: "coerced", scam_type: "what_happened",
  story: "what_happened", utr: "utr", bank: "bank", payee: "payee" };

const canSpeak = () => Boolean(IB.status && IB.status.voice);
const canListen = () => canSpeak() && !IB.micBlocked && Boolean(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder);
const currentId = () => S.intake.queue[S.intake.i];
function intakeFilled(path) {
  const [g, k] = path.split(".");
  const v = S[g] && S[g][k];
  return typeof v === "string" ? Boolean(v.trim()) : Boolean(v);
}

function intakeLoad() {
  if (!IB.loading) {
    IB.loading = Promise.all([
      api("GET", "/api/intake/status").catch(() => ({ voice: false })),
      api("GET", "/api/intake/questions?lang=en"),
      api("GET", "/api/intake/questions?lang=hi"),
    ]).then(([st, en, hi]) => { IB.status = st; IB.qs = { en, hi }; })
      .catch((e) => { IB.loading = null; throw e; });
  }
  return IB.loading;
}

/* ---------------- screen ---------------- */

function viewIntake() {
  const qs = IB.qs[S.lang] || IB.qs.en;
  const head = `${topbar()}${progress()}<h1 id="title" tabindex="-1">${esc(iw("title"))}</h1>`;
  if (!qs) {
    intakeLoad().then(() => { if (S.screen === "intake") render(); }).catch((e) => toast(e.message));
    return `${head}<div class="card center"><div class="spinner" role="img" aria-label="Loading"></div></div>`;
  }
  const it = S.intake, n = it.queue.length, id = currentId();
  const done = it.queue.slice(0, it.i).filter((q) => it.answers[q]);
  const log = done.length ? `<div class="card"><b>${esc(iw("answers"))}</b><ul class="intake-log">${done.map((q) => {
    const a = it.answers[q];
    return `<li><span>${esc(ANSWER_LABEL[q])}</span><span>${esc(a.heard || `“${a.text}”`)}</span></li>`;
  }).join("")}</ul></div>` : "";
  const msg = `<p class="field-msg" id="intake-msg" role="status" aria-live="polite">${esc(IB.busy || IB.msg)}</p>`;
  if (!id) {
    return `${head}<p class="sub">${esc(iw("doneS"))}</p>
      <div class="card"><p style="margin-top:0">${esc(qs.closing)}</p>${msg}</div>${log}
      ${hint(esc(iw("safe")))}<div class="spacer"></div>
      <div class="row">${it.i > 0 ? `<button class="btn secondary" data-act="intake-prev">${esc(iw("prev"))}</button>` : ""}
      <button class="btn" data-act="intake-finish">${esc(iw("finish"))}</button></div>`;
  }
  const q = qs.questions.find((x) => x.id === id);
  const recording = Boolean(IB.rec);
  const secs = recording ? Math.max(0, MAX_SECONDS - Math.floor((Date.now() - IB.started) / 1000)) : MAX_SECONDS;
  const voiceNote = !canSpeak() ? iw("voiceOff") : !canListen() ? iw("micOff") : "";
  return `${head}<p class="sub">${esc(iw("of", it.i + 1, n))}</p>
    ${it.i === 0 ? `<div class="box blue">${esc(qs.opening)}</div>` : ""}
    <div class="card">
      <p class="intake-q" id="intake-q">${esc(q.text)}</p>
      ${canSpeak() ? `<button class="link" data-act="intake-hear">${esc(iw("hear"))}</button>` : ""}
      ${canListen() ? `<button class="btn mic ${recording ? "rec" : ""}" id="intake-mic" data-act="intake-mic" ${IB.busy ? "disabled" : ""}
        aria-pressed="${recording}">${esc(recording ? iw("stop", secs) : iw("speak"))}</button>` : `<div class="box check">${esc(voiceNote)}</div>`}
      <label class="fl" for="intake-text">${esc(iw("type"))}</label>
      <input class="input" id="intake-text" data-in="intake-text" autocomplete="off" placeholder="${esc(q.example)}"
        value="${esc(it.draft)}" ${recording || IB.busy ? "disabled" : ""}>
      ${msg}
      <div class="row"><button class="btn secondary small" data-act="intake-skip" ${IB.busy || recording ? "disabled" : ""}>${esc(iw("skip"))}</button>
      <button class="btn small" data-act="intake-next" ${IB.busy || recording ? "disabled" : ""}>${esc(iw("next"))}</button></div>
      ${it.i > 0 ? `<p style="margin:10px 0 0"><button class="link" data-act="intake-prev">${esc(iw("prev"))}</button></p>` : ""}
    </div>
    ${log}
    ${hint(esc(iw("safe")))}
    <p class="center" style="margin:0"><button class="link" data-act="intake-exit">${esc(iw("exit"))}</button></p>`;
}

function setMsg(text) {
  IB.msg = text;
  const el = $("#intake-msg");
  if (el) el.textContent = IB.busy || text;
}

/* ---------------- speaking (Sarvam text-to-speech, via server.py) ---------------- */

function stopAudio() {
  IB.sayToken++;
  if (IB.audio) { try { IB.audio.pause(); } catch (e) { /* ignore */ } IB.audio = null; }
}
async function say(id, token) {
  const key = `${id}|${S.lang}`;
  let b64 = IB.tts.get(key);
  if (!b64) {
    b64 = (await api("POST", "/api/intake/tts", { id, lang: S.lang })).audio;
    IB.tts.set(key, b64);
  }
  if (token !== IB.sayToken || S.screen !== "intake") return;
  await new Promise((done) => {
    const a = new Audio(`data:audio/wav;base64,${b64}`);
    IB.audio = a;
    a.onended = done; a.onerror = done;
    a.play().catch(done);
  });
}
async function speakCurrent(withOpening) {
  if (!canSpeak()) return;
  stopAudio();
  const token = IB.sayToken;
  try {
    if (withOpening) await say("opening", token);
    if (token !== IB.sayToken) return;
    await say(currentId() || "closing", token);
  } catch (e) { setMsg(e.message); }
}

/* ---------------- listening (MediaRecorder -> Sarvam speech-to-text, via server.py) ---------------- */

function stopRecording() {
  clearTimeout(IB.timer); clearInterval(IB.tick);
  const r = IB.rec;
  IB.rec = null;
  if (r && r.state !== "inactive") r.stop();
}
async function startRecording() {
  stopAudio();
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch (e) {
    IB.micBlocked = true;
    IB.msg = iw("micOff");
    return render();
  }
  const rec = new MediaRecorder(stream);
  IB.chunks = [];
  rec.ondataavailable = (e) => { if (e.data && e.data.size) IB.chunks.push(e.data); };
  rec.onstop = () => {
    stream.getTracks().forEach((tr) => tr.stop());
    sendAudio(new Blob(IB.chunks, { type: rec.mimeType || "audio/webm" }));
  };
  IB.rec = rec;
  IB.started = Date.now();
  IB.msg = "";
  rec.start();
  IB.timer = setTimeout(stopRecording, MAX_SECONDS * 1000);
  IB.tick = setInterval(() => {
    const b = $("#intake-mic");
    if (b && IB.rec) b.textContent = iw("stop", Math.max(0, MAX_SECONDS - Math.floor((Date.now() - IB.started) / 1000)));
  }, 500);
  render();
}
async function sendAudio(blob) {
  const id = currentId();
  IB.busy = iw("listening");
  render();
  try {
    const res = await fetch(`/api/intake/stt?lang=${S.lang}&id=${encodeURIComponent(id)}`, {
      method: "POST", headers: { "Content-Type": blob.type || "audio/webm" }, body: blob,
    });
    let data = {};
    try { data = await res.json(); } catch (e) { /* empty */ }
    if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
    if (!data.transcript) throw new Error(iw("nothing"));
    IB.busy = "";
    if (currentId() === id) await submit(data.transcript, "voice");
  } catch (e) {
    IB.busy = "";
    IB.msg = e.message;
    render();
  }
}

/* ---------------- answers ---------------- */

async function submit(text, how) {
  const id = currentId();
  text = String(text || "").trim();
  if (!id) return;
  if (!text) { setMsg(iw("empty")); return; }
  IB.busy = iw("reading");
  render();
  try {
    const res = await api("POST", "/api/intake/parse", { id, text });
    S.intake.answers[id] = { text: res.text, heard: res.heard, fields: res.fields, keys: res.keys, parsed: res.parsed, how };
    IB.busy = "";
    IB.msg = res.parsed ? `${how === "voice" ? iw("heard") : iw("got")}: ${res.heard}` : iw("noted", res.text);
    advance(1);
  } catch (e) {
    IB.busy = "";
    IB.msg = e.message;
    render();
  }
}
function advance(step) {
  S.intake.i = Math.max(0, Math.min(S.intake.queue.length, S.intake.i + step));
  S.intake.draft = "";
  save();
  render(true);
  speakCurrent(false);
}

/** The victim pressed "Check my answers": the answers become proposals for step 4 (never confirmed here). */
function finish() {
  stopAudio(); stopRecording();
  const it = S.intake;
  const keys = new Set(it.proposed);
  for (const id of it.queue) {
    const a = it.answers[id];
    if (!a) continue;
    for (const [path, value] of Object.entries(a.fields)) {
      if (intakeFilled(path)) continue; // never overwrite what the victim or the proof already gave
      const [g, k] = path.split(".");
      S[g][k] = value;
      if (path === "about.when") it.whenFromBot = true;
    }
    a.keys.forEach((k) => keys.add(k));
  }
  it.proposed = [...keys];
  it.active = false;
  it.proposed.forEach((k) => {
    const a = it.answers[ROW_QUESTION[k]];
    if (a) S.fstate[k] = { status: "proposed", resolved: false, heard: a.text }; // a new answer: confirm it again
    else if (!S.fstate[k]) S.fstate[k] = { status: "proposed", resolved: false, heard: "" };
  });
  if (!S.read) S.read = { fields: {}, evidence_text: "", scam_signs: [], readable: false, note: "" };
  FIELDS.forEach((f) => {
    if (S.fstate[f.k]) return;
    S.fstate[f.k] = f.k === "account_last4" ? { status: "clear", resolved: true }
      : { status: String(S.details[f.k] || "").trim() ? "clear" : "missing", resolved: false };
  });
  const p = S.proof;
  const hasProof = ((p.kind === "sms" || p.kind === "sample") && p.text.trim()) || (p.kind === "image" && p.has_image);
  if (!hasProof && it.proposed.length) S.proof = { kind: "intake", text: "", sample_id: "", has_image: false, image_name: "" };
  S.drafts = null; S.draftsKey = "";
  // Steps 2 and 3 open only if their gates pass; step 4 (confirm every proposal) is where the victim goes next.
  S.max = 2;
  if (gate(2).ok) { S.max = 3; if (gate(3).ok) S.max = 4; }
  IB.msg = ""; IB.busy = "";
  goStep(S.max);
}

/* ---------------- actions (all are clicks, so app.js's isTrusted guard applies) ---------------- */

Object.assign(ACTIONS, {
  async "intake-start"(el) {
    if (el) el.disabled = true;
    try {
      await intakeLoad();
      const p = S.proof;
      if ((p.kind === "sms" || p.kind === "sample") && p.text.trim() && S.readKey !== proofKey()) {
        await readProofData(); // what the proof already says is not asked again
      }
    } catch (e) {
      if (el) el.disabled = false;
      return toast(e.message);
    }
    const queue = IB.qs.en.questions.filter((q) => !q.skip_if.some(intakeFilled)).map((q) => q.id);
    if (!queue.length) { if (el) el.disabled = false; return toast(iw("only")); }
    Object.assign(S.intake, { active: true, queue, i: 0, answers: {}, draft: "" });
    S.screen = "intake";
    IB.msg = ""; IB.busy = "";
    render(true);
    speakCurrent(true);
  },
  "intake-mic"() { if (IB.rec) stopRecording(); else if (!IB.busy) startRecording(); },
  "intake-next"() { submit(S.intake.draft, "typed"); },
  "intake-skip"() { delete S.intake.answers[currentId()]; IB.msg = ""; advance(1); },
  "intake-prev"() { IB.msg = ""; advance(-1); },
  "intake-hear"() { speakCurrent(false); },
  "intake-finish"() { finish(); },
  "intake-exit"() {
    stopAudio(); stopRecording();
    S.intake.active = false;
    IB.msg = ""; IB.busy = "";
    goStep(S.step);
  },
});

document.addEventListener("keydown", (ev) => {
  if (ev.key === "Enter" && ev.isTrusted && ev.target && ev.target.id === "intake-text") { ev.preventDefault(); submit(ev.target.value, "typed"); }
});

window.viewIntake = viewIntake;
})();
