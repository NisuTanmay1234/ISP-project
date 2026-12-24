/* PaiseBodyguard: the voice assistant dock (OpenAI Realtime over WebRTC).
 *
 * Flow: the person taps the mic → we ask for the microphone → the server mints a short-lived
 * client secret (POST /api/voice/session; the permanent key never reaches the browser) → we send
 * our WebRTC offer to OpenAI with that secret → audio flows both ways on media tracks, and
 * events (transcripts, tool calls) on the "oai-events" data channel.
 *
 * The assistant guides; it never acts for the person. Its tools can only read progress, go back
 * to a step already reached, highlight a control, or open Help (all through window.GHA in app.js).
 * Every step gate stays in app.js and is enforced again by the server.
 */
(() => {
  "use strict";

  // "openai": OpenAI Realtime with a short-lived key from the server (ADR 011).
  // "local": the free Hugging Face speech-to-speech engine on this computer, reached through server.py (ADR 013).
  const PROVIDER = window.GHA_VOICE_PROVIDER === "local" ? "local" : "openai";
  const CALLS_URL = PROVIDER === "local" ? "/api/voice/local/calls" : "https://api.openai.com/v1/realtime/calls";
  let localSession = null, localCallId = "", heartbeat = 0, localWsUrl = "";
  // Local engine over WebSocket (as in the engine's own demo): no ICE/UDP, so firewalls and VPNs don't matter.
  let ws = null, wsCtx = null, wsMicNode = null, wsOut = null, nextPlayAt = 0;
  const playing = new Set();
  const post = (url, body) => fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), keepalive: true }).catch(() => {});
  const STORE = "gha-voice-v1";
  const CONNECT_TIMEOUT_MS = 20000;

  const $ = (s, el = document) => el.querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  /* ---------- words ---------- */
  const W = {
    en: {
      name: "PaiseBodyguard", role: "Voice assistant",
      idle: "Ask about any step, in English or हिंदी", off: "Voice assistant is off on this computer",
      talk: "Talk", connecting: "Connecting…", listening: "Listening. Go ahead.", hearing: "Hearing you…",
      thinking: "Thinking…", speaking: "Speaking", muted: "Microphone muted", ended: "Conversation ended",
      textmode: "Text mode. Type below.", error: "Something went wrong",
      mute: "Mute microphone", unmute: "Unmute microphone", end: "End conversation", expand: "Show conversation",
      collapse: "Hide conversation", send: "Send", placeholder: "Type a message…", again: "Start again",
      resume: "Continue the conversation", retry: "Try again", typeInstead: "Type instead",
      consentTitle: "Talk to PaiseBodyguard",
      consent: "PaiseBodyguard listens and answers out loud, in English or Hindi. It helps you with these steps. It can't fill them in for you, and it never asks for codes or bank numbers.",
      privacy: "Your voice goes to OpenAI so PaiseBodyguard can answer. Never say your OTP, PIN, password, card or account number.",
      privacyLocal: "Your voice stays on this computer: a free open-source model here listens and answers. Still, never say your OTP, PIN, password, card or account number.",
      startMic: "Start with microphone", notNow: "Not now",
      sensitive: "Please don't say codes, card or account numbers. PaiseBodyguard never needs them. We hid the digits here.",
      empty: "PaiseBodyguard will greet you. Ask anything: “What is a UTR?”, “What do I do on this screen?”, “मुझे 1930 पर क्या बोलना है?”",
    },
    hi: {
      name: "PaiseBodyguard", role: "वॉइस असिस्टेंट",
      idle: "किसी भी चरण के बारे में पूछें, हिंदी या English में", off: "इस कंप्यूटर पर वॉइस असिस्टेंट बंद है",
      talk: "बोलें", connecting: "जुड़ रही है…", listening: "सुन रही है। बोलिए।", hearing: "आपको सुन रही है…",
      thinking: "सोच रही है…", speaking: "बोल रही है", muted: "माइक बंद है", ended: "बातचीत खत्म",
      textmode: "टेक्स्ट मोड। नीचे लिखें।", error: "कुछ गड़बड़ हुई",
      mute: "माइक बंद करें", unmute: "माइक चालू करें", end: "बातचीत खत्म करें", expand: "बातचीत दिखाएँ",
      collapse: "बातचीत छिपाएँ", send: "भेजें", placeholder: "संदेश लिखें…", again: "फिर से शुरू करें",
      resume: "बातचीत जारी रखें", retry: "फिर कोशिश करें", typeInstead: "लिखकर पूछें",
      consentTitle: "PaiseBodyguard से बात करें",
      consent: "PaiseBodyguard सुनता है और बोलकर जवाब देता है, हिंदी या English में। यह इन चरणों में आपकी मदद करता है, आपकी जगह भरता नहीं, और कभी कोड या बैंक नंबर नहीं माँगता।",
      privacy: "जवाब देने के लिए आपकी आवाज़ OpenAI को जाती है। अपना OTP, PIN, पासवर्ड, कार्ड या खाता नंबर कभी न बोलें।",
      privacyLocal: "आपकी आवाज़ इसी कंप्यूटर पर रहती है: यहीं चलने वाला मुफ़्त ओपन-सोर्स मॉडल सुनता और जवाब देता है। फिर भी अपना OTP, PIN, पासवर्ड, कार्ड या खाता नंबर कभी न बोलें।",
      startMic: "माइक से शुरू करें", notNow: "अभी नहीं",
      sensitive: "कृपया कोड, कार्ड या खाता नंबर न बोलें। PaiseBodyguard को इनकी ज़रूरत नहीं। हमने अंक छिपा दिए हैं।",
      empty: "PaiseBodyguard आपका स्वागत करेगा। कुछ भी पूछें: “UTR क्या है?”, “इस स्क्रीन पर क्या करना है?”",
    },
  };
  // Where the dock lives: "app" (the seven steps, window.GHA) or "website" (the booth site, window.BOOTH).
  const CTX = window.GHA ? "app" : window.BOOTH ? "website" : "app";
  const SITE_W = {
    idle: "Ask me about this project, in English or हिंदी",
    consent: "PaiseBodyguard can explain what this project does, how it works and how we tested it, and show you around. If you have just lost money, call 1930 first.",
    empty: "Ask anything: “What does this app do?”, “How do you know it works?”, “Who built it?”, “यह ऐप क्या करता है?”",
  };
  const lang = () => (window.GHA && window.GHA.lang() === "hi" ? "hi" : "en");
  const w = (k) => (CTX === "website" && SITE_W[k]) || ((W[lang()] || W.en)[k] ?? W.en[k]);

  /* ---------- state ---------- */
  const st = {
    status: "idle", // idle | consent | connecting | listening | hearing | thinking | speaking | muted | textmode | ended | error
    mode: "voice", muted: false, expanded: false, error: "", configured: null, everStarted: false,
    log: [], // {id, role: "user"|"assistant"|"note", text, partial}
  };
  let pc = null, dc = null, mic = null, audioEl = null, actx = null, remoteAn = null, micAn = null, raf = 0;
  let replyDoneAt = 0, lastLoudAt = 0;
  let connectTimer = 0, responding = false, needsFollowup = false, lastCtxKey = "", sentGreeting = false;
  const doneCalls = new Set();

  try {
    const saved = JSON.parse(sessionStorage.getItem(STORE) || "null");
    if (saved && Array.isArray(saved.log)) {
      st.log = saved.log.filter((m) => !m.partial).slice(-40);
      st.everStarted = st.log.length > 0;
      st.expanded = Boolean(saved.expanded);
      if (st.everStarted) st.status = "ended";
    }
  } catch (e) { /* ignore */ }
  const persist = () => { try { sessionStorage.setItem(STORE, JSON.stringify({ log: st.log.filter((m) => !m.partial).slice(-40), expanded: st.expanded })); } catch (e) { /* full */ } };

  /* ---------- DOM ---------- */
  const AVATAR = `<svg viewBox="0 0 64 64" aria-hidden="true" class="v-face">
    <defs><radialGradient id="vg" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#3a64c0"/><stop offset="1" stop-color="#1b3f8b"/></radialGradient></defs>
    <circle cx="32" cy="32" r="30" fill="url(#vg)"/>
    <ellipse class="v-eye" cx="23" cy="28" rx="3.2" ry="4.2" fill="#ffffff"/>
    <ellipse class="v-eye" cx="41" cy="28" rx="3.2" ry="4.2" fill="#ffffff"/>
    
    <path class="v-mouth" d="M22 39 Q32 48 42 39" fill="none" stroke="#ffffff" stroke-width="3.2" stroke-linecap="round"/>
  </svg>`;
  const ICON = {
    mic: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>',
    micOff: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 9V6a3 3 0 0 1 5.8-1M15 11v.5a3 3 0 0 1-4.6 2.5M5 11a7 7 0 0 0 11.5 5.3M19 11a7 7 0 0 1-.6 2.8M12 18v3M3 3l18 18"/></svg>',
    end: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 14.5c5-4.5 13-4.5 18 0l-2.4 2.6-3.6-1.4v-2.6c-2-.6-4-.6-6 0v2.6l-3.6 1.4z"/></svg>',
    up: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 15l6-6 6 6"/></svg>',
    down: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>',
    send: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12l16-8-6 16-2.5-6.5z"/></svg>',
  };

  const dock = document.createElement("section");
  dock.className = "vdock";
  dock.id = "vdock";
  dock.setAttribute("aria-label", "Voice assistant");
  dock.innerHTML = `
    <div class="v-head">
      <div class="v-avatar" data-state="idle">${AVATAR}<span class="v-ring" aria-hidden="true"></span></div>
      <div class="v-who"><b class="v-name"></b><span class="v-status" aria-live="polite"></span></div>
      <div class="v-waves" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div>
      <div class="v-ctl">
        <button type="button" class="v-btn v-talk" data-v="start"></button>
        <button type="button" class="v-icon v-mute" data-v="mute" hidden></button>
        <button type="button" class="v-icon v-toggle" data-v="toggle" hidden></button>
        <button type="button" class="v-icon v-end" data-v="end" hidden></button>
      </div>
    </div>
    <div class="v-body" hidden>
      <div class="v-consent" hidden></div>
      <div class="v-log" role="log" aria-live="polite" aria-relevant="additions"></div>
      <div class="v-alert" role="alert" hidden></div>
      <form class="v-form" autocomplete="off" hidden>
        <label class="v-sr" for="v-text">Message to PaiseBodyguard</label>
        <input id="v-text" class="v-input" maxlength="500" />
        <button type="submit" class="v-icon v-send">${ICON.send}</button>
      </form>
    </div>`;
  if (CTX === "website") { dock.classList.add("vdock-float"); dock.hidden = true; document.body.appendChild(dock); }
  else (document.getElementById("phone") || document.body).appendChild(dock);
  audioEl = document.createElement("audio");
  audioEl.autoplay = true;
  audioEl.setAttribute("playsinline", "");
  audioEl.className = "v-audio";
  dock.appendChild(audioEl);

  const el = {
    avatar: $(".v-avatar", dock), name: $(".v-name", dock), status: $(".v-status", dock), waves: $(".v-waves", dock),
    talk: $(".v-talk", dock), mute: $(".v-mute", dock), toggle: $(".v-toggle", dock), end: $(".v-end", dock),
    body: $(".v-body", dock), consent: $(".v-consent", dock), log: $(".v-log", dock), alert: $(".v-alert", dock),
    form: $(".v-form", dock), input: $(".v-input", dock), send: $(".v-send", dock),
  };
  const bars = Array.from(el.waves.children);

  /* ---------- view ---------- */
  const LIVE = ["connecting", "listening", "hearing", "thinking", "speaking", "muted", "textmode"];
  function paint() {
    const live = LIVE.includes(st.status);
    el.name.innerHTML = `${esc(w("name"))}<small>${esc(w("role"))}</small>`;
    const statusText = {
      idle: st.configured === false ? w("off") : w("idle"),
      consent: w("consentTitle"), connecting: w("connecting"), listening: w("listening"), hearing: w("hearing"),
      thinking: w("thinking"), speaking: w("speaking"), muted: w("muted"), textmode: w("textmode"),
      ended: w("ended"), error: st.error || w("error"),
    }[st.status];
    el.status.textContent = statusText;
    el.status.classList.toggle("v-bad", st.status === "error");
    el.avatar.dataset.state = st.status;
    dock.dataset.state = st.status;
    el.waves.classList.toggle("on", st.status === "speaking");

    el.talk.hidden = live || st.status === "consent";
    el.talk.innerHTML = `${ICON.mic}<span>${esc(st.status === "ended" ? (st.log.length ? w("resume") : w("again")) : st.status === "error" ? w("retry") : w("talk"))}</span>`;
    el.talk.setAttribute("aria-label", el.talk.textContent);

    el.mute.hidden = !live || st.mode !== "voice" || st.status === "connecting";
    el.mute.innerHTML = st.muted ? ICON.micOff : ICON.mic;
    el.mute.setAttribute("aria-pressed", String(st.muted));
    el.mute.setAttribute("aria-label", st.muted ? w("unmute") : w("mute"));
    el.mute.title = el.mute.getAttribute("aria-label");
    el.mute.classList.toggle("is-on", st.muted);

    el.end.hidden = !live;
    el.end.innerHTML = ICON.end;
    el.end.setAttribute("aria-label", w("end"));
    el.end.title = w("end");

    const hasBody = st.status === "consent" || st.everStarted || live;
    el.toggle.hidden = !hasBody || st.status === "consent";
    el.toggle.innerHTML = st.expanded ? ICON.down : ICON.up;
    el.toggle.setAttribute("aria-expanded", String(st.expanded));
    el.toggle.setAttribute("aria-label", st.expanded ? w("collapse") : w("expand"));
    el.toggle.title = el.toggle.getAttribute("aria-label");

    el.body.hidden = !(st.status === "consent" || (st.expanded && hasBody));
    el.consent.hidden = st.status !== "consent";
    el.log.hidden = st.status === "consent";
    el.form.hidden = !live || st.status === "connecting" || st.status === "consent";
    el.input.placeholder = w("placeholder");
    el.send.setAttribute("aria-label", w("send"));
    if (st.status === "consent") paintConsent();
    if (!st.log.length && !el.log.hidden) el.log.innerHTML = `<p class="v-empty">${esc(w("empty"))}</p>`;
  }
  function paintConsent() {
    const canMic = Boolean(window.isSecureContext && navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
    el.consent.innerHTML = `
      <p>${esc(w("consent"))}</p>
      <p class="v-privacy">${esc(w(PROVIDER === "local" ? "privacyLocal" : "privacy"))}</p>
      <div class="v-row">
        <button type="button" class="v-btn" data-v="go-voice" ${canMic ? "" : "disabled"}>${ICON.mic}<span>${esc(w("startMic"))}</span></button>
        <button type="button" class="v-btn v-ghost" data-v="go-text">${esc(w("typeInstead"))}</button>
      </div>
      ${canMic ? "" : `<p class="v-note">The microphone needs a secure page (https or localhost). You can still type.</p>`}
      <button type="button" class="v-link" data-v="cancel">${esc(w("notNow"))}</button>`;
    const first = $("button:not([disabled])", el.consent);
    if (first) first.focus();
  }
  function setStatus(s) { st.status = s; paint(); }
  function showAlert(text) { el.alert.hidden = !text; el.alert.textContent = text || ""; }

  /* ---------- transcript ---------- */
  const SENSITIVE_WORD = /(otp|o\.t\.p|pin|cvv|password|passcode|ओटीपी|पिन|पासवर्ड)/i;
  function guard(text) {
    let hit = false;
    let out = text.replace(/\b(?:\d[ -]?){13,19}\b/g, (m) => { hit = true; return "•••• •••• ••••"; }); // card-like
    out = out.replace(new RegExp(`${SENSITIVE_WORD.source}[^\\d]{0,24}((?:\\d[ -]?){3,8})`, "gi"), (m, word) => { hit = true; return `${word} ••••`; });
    out = out.replace(/((?:account|a\/c|khata|खाता)\s*(?:number|no\.?|नंबर)?[^\d]{0,12})((?:\d[ -]?){8,18})/gi, (m, pre) => { hit = true; return `${pre}••••`; });
    return { text: out, hit };
  }
  function msg(id, role) {
    let m = st.log.find((x) => x.id === id);
    if (!m) {
      m = { id, role, text: "", partial: true };
      st.log.push(m);
      if (st.log.length > 80) st.log.splice(0, st.log.length - 80);
      st.everStarted = true;
    }
    return m;
  }
  function renderLog() {
    if (!st.log.length) { el.log.innerHTML = `<p class="v-empty">${esc(w("empty"))}</p>`; return; }
    el.log.setAttribute("aria-busy", String(st.log.some((m) => m.partial)));
    el.log.innerHTML = st.log.map((m) => m.role === "note"
      ? `<p class="v-msg v-note-msg">${esc(m.text)}</p>`
      : `<p class="v-msg v-${m.role}${m.partial ? " v-partial" : ""}"><span class="v-sr">${m.role === "user" ? "You" : "PaiseBodyguard"}: </span>${esc(m.text || "…")}</p>`).join("");
    el.log.scrollTop = el.log.scrollHeight;
  }
  function addNote(text) { st.log.push({ id: `n${Date.now()}${Math.random()}`, role: "note", text }); renderLog(); persist(); }
  function setText(id, role, text, final) {
    const m = msg(id, role);
    if (role === "user") {
      const g = guard(text);
      m.text = g.text;
      if (g.hit && final) showAlert(w("sensitive"));
    } else m.text = text;
    m.partial = !final;
    renderLog();
    if (final) persist();
  }
  function appendText(id, role, delta) { const m = msg(id, role); setText(id, role, (m.text || "") + delta, false); }

  /* ---------- talking to the server and OpenAI ---------- */
  function send(obj) {
    if (ws && ws.readyState === 1) { ws.send(JSON.stringify(obj)); return true; }
    if (dc && dc.readyState === "open") { dc.send(JSON.stringify(obj)); return true; }
    return false;
  }
  function systemNote(text) {
    send({ type: "conversation.item.create", item: { type: "message", role: "system", content: [{ type: "input_text", text }] } });
  }
  function progressText() {
    if (CTX === "website") {
      const g = window.BOOTH.page();
      return `The visitor is looking at the "${g.section_title}" tab of the booth website (tabs: ${g.sections.join(", ")}).`
        + (g.signed_in ? " They are signed in." : "");
    }
    const p = window.GHA ? window.GHA.progress() : { ready: false };
    if (!p.ready) return "The app is still loading.";
    if (p.screen !== "steps") return `The person is on the ${p.screen} screen.`;
    if (p.case_saved) return `The person's case is saved and they are on step 7 (Your case). Earlier steps are closed.`;
    return `The person is on step ${p.step} of 7 (${p.step_name}); they have reached step ${p.steps_reached}. `
      + (p.current_step_complete ? "This step is complete; they can press Continue." : `Still needed on this step: ${p.still_needed}`)
      + ` App language: ${p.language}.`;
  }
  function syncContext(force) {
    const p = CTX === "website" ? window.BOOTH.page() : window.GHA ? window.GHA.progress() : {};
    const key = CTX === "website" ? p.section : `${p.screen}|${p.step}|${p.case_saved}|${p.language}`;
    if (!force && key === lastCtxKey) return;
    lastCtxKey = key;
    systemNote(`[${CTX === "website" ? "Page" : "App"} update] ${progressText()}`);
  }

  async function mintSecret() {
    const res = await fetch("/api/voice/session", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ context: CTX }) });
    let data = {};
    try { data = await res.json(); } catch (e) { /* empty */ }
    if (!res.ok || !data.client_secret) {
      const err = new Error(data.error || `The server couldn't start a voice session (${res.status}).`);
      err.kind = res.status === 503 ? "config" : "server";
      throw err;
    }
    return data.client_secret;
  }

  // Turn OpenAI's refusal into plain words, keeping its own explanation when it gives one.
  async function refusalText(res) {
    let detail = "", code = "";
    try {
      const body = await res.text();
      const j = JSON.parse(body);
      detail = (j.error && j.error.message) || "";
      code = (j.error && (j.error.code || j.error.type)) || "";
    } catch (e) { /* not JSON */ }
    if (res.status === 429 && /quota|billing|credit/i.test(`${code} ${detail}`)) {
      return "The OpenAI account has no credit left. Add credit under Billing on platform.openai.com, wait a few minutes, then try again.";
    }
    if (res.status === 429) {
      return `OpenAI is limiting requests (429)${detail ? `: ${detail}` : ""}. If this is a new account, add credit under Billing on platform.openai.com. Otherwise wait a minute and try again.`;
    }
    if (res.status === 401 || res.status === 403) return `OpenAI refused the session key (${res.status})${detail ? `: ${detail}` : ""}. Restart the server and try again.`;
    if (res.status === 404 || /model/i.test(`${code} ${detail}`)) return `OpenAI couldn't find the voice model (${res.status})${detail ? `: ${detail}` : ""}. Set OPENAI_REALTIME_MODEL in .env (for example gpt-realtime-2.1-mini) and restart the server.`;
    return `The voice service refused the connection (${res.status})${detail ? `: ${detail}` : ""}.`;
  }

  function micErrorText(e) {
    const n = e && e.name;
    if (n === "NotAllowedError" || n === "SecurityError") return "Microphone access was blocked. Allow it in the browser's address bar (or System Settings → Privacy → Microphone on a Mac), then try again. You can also type instead.";
    if (n === "NotFoundError" || n === "OverconstrainedError") return "No microphone was found. Plug one in, or type instead.";
    if (n === "NotReadableError" || n === "AbortError") return "The microphone is busy in another app. Close that app, or type instead.";
    return "The microphone couldn't start. You can type instead.";
  }

  async function start(mode) {
    stop(true);
    st.mode = mode;
    st.muted = false;
    st.expanded = true;
    st.everStarted = true;
    sentGreeting = false;
    showAlert("");
    setStatus("connecting");
    try {
      if (mode === "voice") {
        try {
          mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
        } catch (e) {
          const err = new Error(micErrorText(e));
          err.kind = "mic";
          throw err;
        }
      }
      let secret = "";
      if (PROVIDER === "local") {
        const r = await fetch("/api/voice/local/session", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ context: CTX }) });
        if (!r.ok) throw Object.assign(new Error("The server couldn't prepare the voice session."), { kind: "server" });
        const j = await r.json();
        localSession = j.session;
        localWsUrl = j.ws_url;
        await connectLocalWs();
        return;
      } else {
        secret = await mintSecret();
      }
      pc = new RTCPeerConnection();
      pc.ontrack = (e) => {
        audioEl.srcObject = e.streams[0];
        const p = audioEl.play();
        if (p && p.catch) p.catch(() => showAlert("Tap anywhere on the page to hear PaiseBodyguard."));
        watchLevels(e.streams[0], "remote");
      };
      if (mic) {
        mic.getTracks().forEach((t) => pc.addTrack(t, mic));
        watchLevels(mic, "mic");
      } else {
        pc.addTransceiver("audio", { direction: "recvonly" });
      }
      dc = pc.createDataChannel("oai-events");
      dc.onopen = onOpen;
      dc.onmessage = (e) => { try { onEvent(JSON.parse(e.data)); } catch (err) { /* ignore malformed */ } };
      dc.onclose = () => { if (LIVE.includes(st.status)) fail("The connection closed.", true); };
      pc.onconnectionstatechange = () => {
        if (!pc) return;
        if (pc.connectionState === "failed") fail("The connection to the voice service was lost.", true);
        if (pc.connectionState === "disconnected") setTimeout(() => { if (pc && pc.connectionState === "disconnected") fail("The connection dropped.", true); }, 4000);
      };
      const offer = await pc.createOffer();
      await pc.setLocalDescription(offer);
      connectTimer = setTimeout(() => fail(PROVIDER === "local"
        ? "Connecting took too long. Is the local voice engine still loading? Try again in a minute."
        : "Connecting took too long. Check the internet connection.", true), PROVIDER === "local" ? CONNECT_TIMEOUT_MS * 2 : CONNECT_TIMEOUT_MS);
      const res = await fetch(CALLS_URL, {
        method: "POST",
        body: offer.sdp,
        headers: PROVIDER === "local" ? { "Content-Type": "application/sdp" } : { Authorization: `Bearer ${secret}`, "Content-Type": "application/sdp" },
      });
      if (!res.ok) {
        if (PROVIDER === "local") {
          let m = "";
          try { m = (await res.json()).error || ""; } catch (e) { /* not JSON */ }
          throw Object.assign(new Error(m || `The local voice engine refused the connection (${res.status}).`), { kind: res.status === 503 && /isn't running/.test(m) ? "config" : "server" });
        }
        throw Object.assign(new Error(await refusalText(res)), { kind: "server" });
      }
      const answer = await res.text();
      if (PROVIDER === "local") {
        localCallId = res.headers.get("X-Call-Id") || "";
        // Tell the server this conversation is still alive, so a dead one can't block the next visitor.
        if (localCallId) heartbeat = setInterval(() => post("/api/voice/local/heartbeat", { call_id: localCallId }), 15000);
      }
      if (!pc) return; // ended while connecting
      await pc.setRemoteDescription({ type: "answer", sdp: answer });
    } catch (e) {
      const text = e && e.message ? e.message : "Couldn't connect.";
      if (e && e.kind === "config") st.configured = false;
      fail(text, e && e.kind !== "config", e && e.kind === "mic");
    }
  }

  /* ---------- local engine over WebSocket ---------- */
  const RATE = 24000;
  function b64FromBytes(bytes) {
    let bin = "";
    for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    return btoa(bin);
  }
  function playbackActive() { return wsCtx && (playing.size > 0 || wsCtx.currentTime < nextPlayAt + 0.25); }
  function playPcm(b64) {
    if (!wsCtx || !b64) return;
    const bin = atob(b64);
    const n = bin.length >> 1;
    if (!n) return;
    const buf = wsCtx.createBuffer(1, n, RATE);
    const ch = buf.getChannelData(0);
    for (let i = 0; i < n; i++) {
      let v = bin.charCodeAt(2 * i) | (bin.charCodeAt(2 * i + 1) << 8);
      if (v >= 0x8000) v -= 0x10000;
      ch[i] = v / 0x8000;
    }
    const srcNode = wsCtx.createBufferSource();
    srcNode.buffer = buf;
    srcNode.connect(wsOut);
    const at = Math.max(wsCtx.currentTime + 0.05, nextPlayAt);
    srcNode.start(at);
    nextPlayAt = at + buf.duration;
    playing.add(srcNode);
    srcNode.onended = () => playing.delete(srcNode);
  }
  function stopPlayback() {
    playing.forEach((n) => { try { n.stop(); } catch (e) { /* already stopped */ } });
    playing.clear();
    nextPlayAt = 0;
  }
  async function connectLocalWs() {
    wsCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (wsCtx.state === "suspended") await wsCtx.resume();
    wsOut = wsCtx.createGain();
    remoteAn = wsCtx.createAnalyser();
    remoteAn.fftSize = 256;
    wsOut.connect(remoteAn);
    remoteAn.connect(wsCtx.destination);
    nextPlayAt = 0;
    if (mic) {
      const src = wsCtx.createMediaStreamSource(mic);
      micAn = wsCtx.createAnalyser();
      micAn.fftSize = 256;
      src.connect(micAn);
      // Capture microphone frames, resample to 24 kHz and send them as PCM16 (100 ms per message).
      const code = "class C extends AudioWorkletProcessor{process(i){const c=i[0]&&i[0][0];if(c)this.port.postMessage(c.slice(0));return true}}registerProcessor('pb-capture',C)";
      await wsCtx.audioWorklet.addModule(URL.createObjectURL(new Blob([code], { type: "text/javascript" })));
      wsMicNode = new AudioWorkletNode(wsCtx, "pb-capture");
      const silent = wsCtx.createGain();
      silent.gain.value = 0;
      src.connect(wsMicNode);
      wsMicNode.connect(silent).connect(wsCtx.destination);
      const ratio = wsCtx.sampleRate / RATE;
      let pending = [], pendingLen = 0, carry = 0;
      wsMicNode.port.onmessage = (e) => {
        if (!ws || ws.readyState !== 1 || st.muted || playbackActive()) { pending = []; pendingLen = 0; return; }
        const f = e.data;
        const out = [];
        let t = carry; // fractional read position, carried across 128-sample worklet frames
        for (; t < f.length; t += ratio) {
          const i = Math.floor(t), frac = t - i;
          const a = f[i], b = i + 1 < f.length ? f[i + 1] : a;
          out.push(a + (b - a) * frac);
        }
        carry = t - f.length;
        pending.push(out);
        pendingLen += out.length;
        if (pendingLen >= RATE / 10) {
          const pcm = new Int16Array(pendingLen);
          let o = 0;
          for (const chunk of pending) for (const x of chunk) { const v = Math.max(-1, Math.min(1, x)); pcm[o++] = v < 0 ? v * 0x8000 : v * 0x7fff; }
          pending = [];
          pendingLen = 0;
          ws.send(JSON.stringify({ type: "input_audio_buffer.append", audio: b64FromBytes(new Uint8Array(pcm.buffer)) }));
        }
      };
    }
    if (!raf) raf = requestAnimationFrame(tick);
    ws = new WebSocket(localWsUrl);
    connectTimer = setTimeout(() => fail("Couldn't reach the local voice engine. Is scripts/local_voice/run.sh still running?", true), 15000);
    ws.onopen = () => onOpen();
    ws.onmessage = (e) => {
      let ev;
      try { ev = JSON.parse(e.data); } catch (err) { return; }
      if (ev.type === "response.output_audio.delta") {
        playPcm(ev.delta);
        if (st.mode === "voice" && st.status !== "speaking") setStatus("speaking");
        return;
      }
      if (ev.type === "input_audio_buffer.speech_started") stopPlayback();
      onEvent(ev);
    };
    ws.onclose = (e) => {
      if (!LIVE.includes(st.status)) return;
      fail(e.code === 1008
        ? "Someone else is talking to PaiseBodyguard on this computer right now. End that conversation, or try again in a moment."
        : "Couldn't reach the local voice engine. Is scripts/local_voice/run.sh still running in its window?", true);
    };
  }

  function onOpen() {
    clearTimeout(connectTimer);
    if (PROVIDER === "local" && localSession) send({ type: "session.update", session: localSession });
    setStatus(st.mode === "voice" ? (st.muted ? "muted" : "listening") : "textmode");
    const earlier = st.log.filter((m) => !m.partial && m.role !== "note").slice(-12);
    if (earlier.length) {
      systemNote("The connection was restarted. Earlier in this conversation:\n"
        + earlier.map((m) => `${m.role === "user" ? "Person" : "PaiseBodyguard"}: ${m.text}`).join("\n"));
    }
    syncContext(true);
    if (!sentGreeting) {
      sentGreeting = true;
      send({
        type: "response.create",
        response: {
          instructions: earlier.length
            ? "Say in one short sentence that you are back, then continue helping from where you left off."
            : CTX === "website"
              ? "Greet the visitor warmly in one or two short sentences: you are PaiseBodyguard, the voice assistant of Golden Hour Assistant. "
                + "Offer to explain the project or show them around, and ask what they would like to know."
              : `Greet the person warmly in one or two short sentences in ${lang() === "hi" ? "Hindi" : "English"}, `
                + "say you can help with this screen, and ask how you can help. If they have not called 1930 yet, gently mention that first.",
        },
      });
    }
    if (st.mode === "text") el.input.focus();
  }

  function onEvent(ev) {
    const t = ev.type || "";
    switch (t) {
      case "input_audio_buffer.speech_started":
        if (st.mode === "voice" && !st.muted) setStatus("hearing");
        if (ev.item_id) msg(ev.item_id, "user"), renderLog();
        break;
      case "input_audio_buffer.speech_stopped":
        if (st.status === "hearing") setStatus("thinking");
        break;
      case "conversation.item.input_audio_transcription.delta":
        appendText(ev.item_id, "user", ev.delta || "");
        break;
      case "conversation.item.input_audio_transcription.completed":
        setText(ev.item_id, "user", (ev.transcript || "").trim() || "…", true);
        break;
      case "conversation.item.input_audio_transcription.failed":
        setText(ev.item_id, "user", "(PaiseBodyguard couldn't catch that)", true);
        break;
      case "response.created":
        responding = true;
        if (st.status !== "speaking") setStatus("thinking");
        break;
      case "response.output_audio_transcript.delta":
        if (st.mode === "voice" && st.status !== "speaking") setStatus("speaking");
        // falls through
      case "response.audio_transcript.delta":
      case "response.output_text.delta":
      case "response.text.delta":
        appendText(`a-${ev.response_id}-${ev.item_id}`, "assistant", ev.delta || "");
        break;
      case "response.output_audio_transcript.done":
      case "response.audio_transcript.done":
      case "response.output_text.done":
      case "response.text.done": {
        const id = `a-${ev.response_id}-${ev.item_id}`;
        const final = ev.transcript ?? ev.text ?? (st.log.find((m) => m.id === id) || {}).text ?? "";
        setText(id, "assistant", final, true);
        break;
      }
      case "output_audio_buffer.started":
        setStatus("speaking");
        break;
      case "output_audio_buffer.stopped":
      case "output_audio_buffer.cleared":
        if (st.status === "speaking") backToListening();
        break;
      case "response.function_call_arguments.done":
        if (ev.call_id && ev.name) runTool(ev.call_id, ev.name, ev.arguments);
        break;
      case "response.output_item.done":
        if (ev.item && ev.item.type === "function_call") runTool(ev.item.call_id, ev.item.name, ev.item.arguments);
        break;
      case "response.done":
        replyDoneAt = performance.now();
        responding = false;
        if (needsFollowup) { needsFollowup = false; send({ type: "response.create" }); }
        else if (st.status === "thinking") backToListening();
        if (ev.response && ev.response.status === "failed") {
          const d = ev.response.status_details && ev.response.status_details.error;
          addNote(`PaiseBodyguard couldn't answer that${d && d.message ? `: ${d.message}` : ""}.`);
        }
        break;
      case "error": {
        const e = ev.error || {};
        if (/cancel|no.*active.*response/i.test(`${e.code} ${e.message}`)) break; // harmless: nothing to cancel
        if (/expired|session.*(ended|limit)/i.test(`${e.code} ${e.message}`)) { fail("The voice session ended (sessions last up to an hour).", true); break; }
        addNote(`Voice service: ${e.message || "error"}`);
        break;
      }
      default:
        break;
    }
  }
  function backToListening() { setStatus(st.mode === "text" ? "textmode" : st.muted ? "muted" : "listening"); }

  /* ---------- tools (read-only, guide-only) ---------- */
  const TARGETS = {
    continue: "#primary",
    chat_box: '#chat-input, #mic',
    review_summary: '#review-bar, .isec',
    call_1930: '#app a[href="tel:1930"]',
    scam_questions: "#q-scam",
    upload: "label.drop",
    sms_box: "#sms",
    type_instead: '[data-act="manual"]',
    highlighted_fields: ".frow.check, .frow.missing, .frow.bad",
    ack_number: "#ack",
    documents: '[data-act="view-ncrp"], [data-act="view-letter"]',
    read_both_checkbox: 'label[for="reviewed"]',
    deadlines: ".drow",
    help: ".help-btn",
  };
  // Booth website: each target and the tab it is on (point_to opens that tab first).
  const SITE_TARGETS = {
    try_button: ["overview", '.hero .btn-primary'], open_app: ["try", ".try-bar .app-link"], demo_video: ["overview", ".hero .app-device"],
    agent_steps: ["how", "#flow"], app_screens: ["how", "#screens"], human_approval: ["how", ".card-amber"],
    example_run: ["try", '[data-mode="recorded"]'], sandbox: ["try", '[data-mode="sandbox"]'], walkthrough_video: ["try", '[data-mode="video"]'],
    synthetic_warning: ["try", ".warning"], results: ["evidence", "#metrics"], what_it_gets_wrong: ["evidence", ".list-x"],
    controls_and_limits: ["evidence", ".list-check"], disclaimer: ["evidence", ".disclaimer"],
    team_members: ["team", "#members"], qr_code: ["team", ".qr-card"], repo_link: ["team", "#links"], sign_in: ["overview", "#account"],
  };
  function highlight(node) {
    node.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "center" });
    node.classList.remove("v-point");
    void node.offsetWidth; // restart the animation
    node.classList.add("v-point");
    setTimeout(() => node.classList.remove("v-point"), 3200);
  }
  function sitePointTo(target) {
    const t = SITE_TARGETS[target];
    if (!t) return { ok: false, reason: "Unknown target." };
    window.BOOTH.openSection(t[0]);
    const node = document.querySelector(t[1]);
    if (!node || node.offsetParent === null) return { ok: false, reason: "That isn't shown right now." };
    setTimeout(() => highlight(node), 120);
    return { ok: true, tab: t[0], highlighted: target };
  }
  function pointTo(target) {
    const sel = TARGETS[target];
    const node = sel && document.querySelector(`#app ${sel}, .topbar ${sel}, ${sel}`);
    if (!node || dock.contains(node)) {
      const p = window.GHA ? window.GHA.progress() : {};
      return { ok: false, reason: `That isn't on this screen. The person is on step ${p.step} (${p.step_name}).` };
    }
    highlight(node);
    return { ok: true, highlighted: target, note: "Highlighted for the person. They must use it themselves." };
  }
  function runTool(callId, name, argsText) {
    if (!callId || doneCalls.has(callId)) return;
    doneCalls.add(callId);
    let args = {};
    try { args = argsText ? JSON.parse(argsText) : {}; } catch (e) { args = {}; }
    let out;
    try {
      if (CTX === "website") {
        if (name === "get_page") out = window.BOOTH.page();
        else if (name === "open_section") out = window.BOOTH.openSection(args.section);
        else if (name === "read_section") out = window.BOOTH.readSection(args.section);
        else if (name === "point_to") out = sitePointTo(args.target);
        else out = { ok: false, reason: `Unknown tool ${name}.` };
      }
      else if (name === "get_progress") out = window.GHA.progress();
      else if (name === "go_to_step") out = window.GHA.goToStep(args.step);
      else if (name === "point_to") out = pointTo(args.target);
      else if (name === "open_help_contacts") out = window.GHA.openHelp();
      else if (name === "ask_knowledge_base") {
        // The answer comes from the server (/api/ask); it only reads, so it can't fill or move anything.
        Promise.resolve(window.GHA.ask(args.question))
          .catch(() => ({ ok: false, reason: "The knowledge base didn't answer. Suggest 1930 or the bank." }))
          .then((res) => reply(callId, res));
        return;
      }
      else out = { ok: false, reason: `Unknown tool ${name}.` };
    } catch (e) { out = { ok: false, reason: "The app couldn't do that." }; }
    reply(callId, out);
  }
  function reply(callId, out) {
    send({ type: "conversation.item.create", item: { type: "function_call_output", call_id: callId, output: JSON.stringify(out) } });
    needsFollowup = true;
    if (!responding) { needsFollowup = false; send({ type: "response.create" }); }
  }

  /* ---------- audio levels → avatar ring and waves ---------- */
  function watchLevels(stream, which) {
    try {
      actx = actx || new (window.AudioContext || window.webkitAudioContext)();
      if (actx.state === "suspended") actx.resume();
      const src = actx.createMediaStreamSource(stream);
      const an = actx.createAnalyser();
      an.fftSize = 256;
      an.smoothingTimeConstant = 0.6;
      src.connect(an);
      if (which === "remote") remoteAn = an; else micAn = an;
      if (!raf) raf = requestAnimationFrame(tick);
    } catch (e) { dock.classList.add("v-css-waves"); }
  }
  const buf = new Uint8Array(128);
  function level(an) {
    if (!an) return 0;
    an.getByteTimeDomainData(buf);
    let sum = 0;
    for (let i = 0; i < buf.length; i++) { const v = (buf[i] - 128) / 128; sum += v * v; }
    return Math.min(1, Math.sqrt(sum / buf.length) * 4);
  }
  function tick() {
    raf = requestAnimationFrame(tick);
    const out = level(remoteAn);
    const inp = st.muted ? 0 : level(micAn);
    // Back to listening once the reply has finished and its audio has gone quiet.
    if (out > 0.03) lastLoudAt = performance.now();
    if (st.status === "speaking" && replyDoneAt && performance.now() - Math.max(replyDoneAt, lastLoudAt) > 700) {
      replyDoneAt = 0;
      backToListening();
    }
    const speaking = st.status === "speaking" || out > 0.04;
    bars.forEach((b, i) => {
      const shape = [0.55, 0.85, 1, 0.8, 0.5][i];
      const h = speaking ? 0.18 + Math.min(1, out * (0.8 + 0.5 * Math.sin(performance.now() / 120 + i * 1.3) ** 2)) * shape : 0.12;
      b.style.transform = `scaleY(${Math.min(1, h).toFixed(3)})`;
    });
    el.avatar.style.setProperty("--lvl", (st.status === "speaking" ? out : inp).toFixed(3));
  }

  /* ---------- lifecycle ---------- */
  function stop(silent) {
    clearTimeout(connectTimer);
    clearInterval(heartbeat);
    heartbeat = 0;
    if (localCallId) {
      // Free the local engine's single conversation slot straight away.
      const body = JSON.stringify({ call_id: localCallId });
      if (!(navigator.sendBeacon && navigator.sendBeacon("/api/voice/local/hangup", new Blob([body], { type: "application/json" })))) post("/api/voice/local/hangup", { call_id: localCallId });
      localCallId = "";
    }
    try { if (ws) { ws.onclose = null; ws.close(); } } catch (e) { /* ignore */ }
    ws = null;
    stopPlayback();
    try { if (wsMicNode) { wsMicNode.port.onmessage = null; wsMicNode.disconnect(); } } catch (e) { /* ignore */ }
    wsMicNode = null;
    try { if (wsCtx) wsCtx.close(); } catch (e) { /* ignore */ }
    wsCtx = null;
    try { if (dc) dc.close(); } catch (e) { /* ignore */ }
    try { if (pc) pc.close(); } catch (e) { /* ignore */ }
    if (mic) mic.getTracks().forEach((t) => t.stop());
    dc = pc = mic = null;
    remoteAn = micAn = null;
    responding = needsFollowup = false;
    lastCtxKey = "";
    if (raf) { cancelAnimationFrame(raf); raf = 0; }
    bars.forEach((b) => { b.style.transform = "scaleY(.12)"; });
    if (audioEl) { audioEl.pause(); audioEl.srcObject = null; }
    st.log.forEach((m) => { if (m.partial) m.partial = false; });
    if (!silent) { setStatus(st.log.length ? "ended" : "idle"); persist(); renderLog(); }
  }
  function fail(text, canRetry, micProblem) {
    stop(true);
    st.error = text;
    showAlert(micProblem ? text : "");
    setStatus("error");
    renderLog();
    if (micProblem) {
      el.alert.insertAdjacentHTML("beforeend", ` <button type="button" class="v-link" data-v="go-text">${esc(w("typeInstead"))}</button>`);
      st.expanded = true;
      paint();
    }
  }
  function toggleMute() {
    if (!mic) return;
    st.muted = !st.muted;
    mic.getAudioTracks().forEach((t) => { t.enabled = !st.muted; });
    if (["listening", "hearing", "muted"].includes(st.status)) setStatus(st.muted ? "muted" : "listening"); else paint();
  }
  function sendText(text) {
    text = text.trim();
    if (!text || !dc || dc.readyState !== "open") return;
    const g = guard(text);
    if (g.hit) { showAlert(w("sensitive")); el.input.value = ""; return; } // never forward codes or card numbers
    if (responding) { send({ type: "response.cancel" }); if (ws) stopPlayback(); else send({ type: "output_audio_buffer.clear" }); }
    const id = `u-${Date.now()}`;
    setText(id, "user", text, true);
    send({ type: "conversation.item.create", item: { type: "message", role: "user", content: [{ type: "input_text", text }] } });
    send({ type: "response.create" });
    setStatus("thinking");
  }

  /* ---------- events ---------- */
  dock.addEventListener("click", (e) => {
    const b = e.target.closest("[data-v]");
    if (!b || b.disabled) return;
    const v = b.dataset.v;
    if (v === "start") {
      if (st.configured === false) { recheckThenStart(); return; }
      if ((st.status === "ended" && st.log.length) || (st.status === "error" && st.everStarted && st.log.length)) return start(st.mode);
      setStatus("consent");
    } else if (v === "go-voice") start("voice");
    else if (v === "go-text") start("text");
    else if (v === "cancel") { setStatus(st.everStarted && st.log.length ? "ended" : "idle"); }
    else if (v === "mute") toggleMute();
    else if (v === "end") stop(false);
    else if (v === "toggle") { st.expanded = !st.expanded; paint(); renderLog(); persist(); }
  });
  // Ask the server again: the key may have been added (and the server restarted) since the page loaded.
  async function recheckThenStart() {
    try { st.configured = Boolean((await (await fetch("/api/voice/status", { cache: "no-store" })).json()).configured); }
    catch (e) { st.configured = false; }
    if (st.configured) { showAlert(""); st.error = ""; setStatus("consent"); return; }
    st.expanded = true; st.everStarted = true; st.status = "error"; st.error = w("off"); paint();
    showAlert(PROVIDER === "local"
      ? "The local voice engine isn't running. In a second Terminal window, in the ISP-project folder, run: scripts/local_voice/run.sh (the first start downloads free models). The steps work without it."
      : "The server has no OpenAI key. Add OPENAI_API_KEY to the .env file in the ISP-project folder, then stop the server (Ctrl+C) and start it again. The steps work without it.");
  }

  el.form.addEventListener("submit", (e) => { e.preventDefault(); sendText(el.input.value); el.input.value = ""; });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && st.status === "consent") setStatus(st.log.length ? "ended" : "idle"); });
  window.addEventListener("pagehide", () => stop(true));

  // Keep the assistant told about where the person is, and the dock in the app's language.
  const bridge = window.GHA || window.BOOTH;
  if (bridge) bridge.onChange(() => { paint(); if (dc && dc.readyState === "open") syncContext(false); });

  fetch("/api/voice/status").then((r) => r.json()).then((s) => {
    st.configured = Boolean(s.configured);
    // Show the dock only when voice is actually switched on: customers never see setup messages.
    if (!st.configured) { dock.remove(); return; }
    dock.hidden = false;
    paint();
  }).catch(() => { st.configured = false; dock.remove(); });
  paint();
  renderLog();

  // For tests: read-only view of the dock's state.
  window.__paisaBodyguard = { state: () => ({ status: st.status, mode: st.mode, muted: st.muted, log: st.log.map((m) => ({ role: m.role, text: m.text, partial: m.partial })) }) };
})();
