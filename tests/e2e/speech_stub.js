/* Stand-ins for the browser's speech services, for hands-free tests (headless browsers have no microphone or voices).
 * Use:  await context.addInitScript(speechStub, { wordMs: 30, charMs: 2, hf: { silenceMs: 250 } });
 *
 * speechSynthesis plays utterances one after another: onstart, then onend after a time that grows with the text.
 * SpeechRecognition answers from window.__plan (the read-back pause after "Got it…" takes window.__fixPlan):
 *   { say: "text" }        the words arrive as interim results, then a final one; the app decides when they stopped
 *   { say, end: true }     the same, and then the browser ends recognition by itself
 *   { silence: true }      nothing is heard (the default when the plan is empty)
 *   { hold: true }         stays open, hears nothing (the test does something meanwhile)
 *   { error: "no-speech" | "not-allowed" | … }
 * A recogniser started while the assistant is speaking is its "interrupt by voice" listener: it takes window.__bargePlan
 * (null = hears nothing, the default); after an interruption the app goes on listening with it.
 * Every start is logged in window.__starts with whether the assistant's last sentence had finished.
 */
function speechStub(opts) {
  const o = Object.assign({ wordMs: 30, charMs: 2, minMs: 60, hf: {}, noRecognition: false, noVoice: false }, opts || {});
  window.GHA_HF = o.hf; // short timings for hands-free (web/app.js reads these on load)
  window.__plan = []; window.__fixPlan = []; window.__bargePlan = []; window.__starts = []; window.__recs = []; window.__utter = []; window.__taps = 0;
  window.__speaking = false;
  document.addEventListener("click", (e) => { if (e.isTrusted) window.__taps++; }, true);

  const q = []; let cur = null;
  const next = () => {
    cur = q.shift() || null;
    window.__speaking = Boolean(cur);
    if (!cur) return;
    const u = cur;
    setTimeout(() => {
      if (cur !== u) return;
      u.onstart && u.onstart();
      setTimeout(() => {
        if (cur !== u) return;
        cur = null; u.__ended = true; window.__speaking = q.length > 0;
        u.onend && u.onend();
        if (!cur) next();
      }, Math.max(o.minMs, String(u.text).length * o.charMs));
    }, 10);
  };
  const voices = [{ name: "Google English (India)", lang: "en-IN" }, { name: "Google हिन्दी", lang: "hi-IN" }];
  Object.defineProperty(window, "speechSynthesis", { configurable: true, value: {
    getVoices: () => voices,
    cancel() { q.length = 0; if (cur) cur.__cancelled = true; cur = null; window.__speaking = false; },
    speak(u) { window.__utter.push(u); if (o.noVoice) return; q.push(u); if (!cur) next(); },
  } });
  window.SpeechSynthesisUtterance = class { constructor(t) { this.text = t; } };

  if (o.noRecognition) { delete window.SpeechRecognition; delete window.webkitSpeechRecognition; return; }
  window.SpeechRecognition = window.webkitSpeechRecognition = class {
    constructor() { window.__recs.push(this); }
    start() {
      /* global ui */
      const fix = typeof ui !== "undefined" && Boolean(ui.fixWindow);
      const barge = window.__speaking && this.continuous;
      const lastU = window.__utter[window.__utter.length - 1];
      window.__starts.push({ fix, barge, lang: this.lang, continuous: Boolean(this.continuous), afterSpeech: !lastU || Boolean(lastU.__ended) });
      const plan = barge ? window.__bargePlan.shift() : (fix ? window.__fixPlan.shift() : window.__plan.shift()) || { silence: true };
      if (!plan) return;
      this.plan = plan;
      setTimeout(() => {
        if (this.stopped) return;
        if (plan.error) { this.onerror && this.onerror({ error: plan.error }); this.stopped = true; this.onend && this.onend(); return; }
        if (!plan.say) return;
        const words = plan.say.split(" ");
        words.forEach((_, i) => setTimeout(() => {
          if (this.stopped) return;
          const text = words.slice(0, i + 1).join(" ");
          this.onresult && this.onresult({ results: [Object.assign([{ transcript: text }], { isFinal: i === words.length - 1 })] });
          if (i === words.length - 1 && plan.end) setTimeout(() => { if (!this.stopped) { this.stopped = true; this.onend && this.onend(); } }, 20);
        }, i * o.wordMs));
      }, 60);
    }
    stop() { if (this.stopped) return; this.stopped = true; this.onend && this.onend(); }
    abort() { this.stopped = true; this.aborted = true; }
  };
}
module.exports = { speechStub };
