(function () {
  const cfg = window.SITE_CONFIG;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  // Values still in [brackets] are unfilled placeholders: never show them to visitors.
  const isTodo = (v) => /^\[.*\]$/.test(String(v));
  const fmt = (v) => (isTodo(v) ? "" : esc(v));
  // The customer site (index.html) shows results only. The project notes page (project.html) also shows the
  // technical view: each agent step, timings and test results.
  const PROJECT = document.body.dataset.audience === "project";
  const on = (sel) => document.querySelector(sel); // optional element: null when this page doesn't have it

  // ── Config into the page ───────────────────────────────────
  $$("[data-cfg]").forEach((el) => { el.innerHTML = fmt(cfg[el.dataset.cfg] ?? ""); });

  // ── Router ─────────────────────────────────────────────────
  const views = $$("[data-view]");
  const viewListeners = [];
  let currentView = "overview";
  function show(name) {
    if (!views.some((v) => v.dataset.view === name)) name = "overview";
    currentView = name;
    views.forEach((v) => (v.hidden = v.dataset.view !== name));
    $$(".tabs a").forEach((a) => a.classList.toggle("active", a.dataset.nav === name));
    document.body.dataset.view = name;
    window.scrollTo({ top: 0 });
    viewListeners.forEach((cb) => { try { cb(); } catch (e) { /* never break the page */ } });
  }
  window.addEventListener("hashchange", () => show(location.hash.slice(1)));

  // ── Demo media: video if configured ─────────────────────────
  if (cfg.demoVideoUrl && on("#demo-media")) {
    const isEmbed = /youtube|youtu\.be|vimeo|loom/.test(cfg.demoVideoUrl);
    $("#demo-media").innerHTML = isEmbed
      ? `<div class="video"><iframe src="${esc(cfg.demoVideoUrl)}" title="Demo video" allow="autoplay; fullscreen" allowfullscreen></iframe></div><figcaption class="media-cap">90-second demo on synthetic data</figcaption>`
      : `<div class="video"><video src="${esc(cfg.demoVideoUrl)}" controls muted playsinline preload="metadata"></video></div><figcaption class="media-cap">Demo on synthetic data</figcaption>`;
  }

  const fmtMs = (ms) => (!ms ? "< 1 ms" : ms < 1000 ? `${ms < 10 ? ms.toFixed(1) : Math.round(ms)} ms` : `${(ms / 1000).toFixed(1)} s`);

  // ── The app's own engine, when this site is served by server.py ──
  let engine = null; // "app" when /api is reachable on this origin
  const appReady = fetch("/api/config", { cache: "no-store" })
    .then((r) => (r.ok ? r.json() : null))
    .then((c) => { if (c && c.scam_types) { engine = c; $$(".app-link").forEach((a) => (a.hidden = false)); } })
    .catch(() => {});

  // ── Start my case: the full seven-step assistant runs inside the website (the app in embedded mode) ──
  // It uses the same server, agents and step gates as the app; only the page around it is the website's.
  // The site's language goes along; the case itself is kept in this browser tab, so a reload resumes it.
  function openAssistant() {
    const frame = on("#app-frame");
    if (!frame || frame.dataset.loaded) return;
    appReady.then(() => {
      if (!engine) { frame.hidden = true; $("#app-offline").hidden = false; return; }
      const lang = window.SiteLang && window.SiteLang.lang === "hi" ? "hi" : "en";
      frame.src = `/?embed=1&lang=${lang}`;
      frame.dataset.loaded = "1";
    });
  }
  viewListeners.push(() => { if (currentView === "start") openAssistant(); });

  // ── 3D tilt that follows the pointer (devices, screenshots, QR card) ──
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches && matchMedia("(pointer: fine)").matches) {
    $$(".tilt").forEach((el) => {
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
        el.style.setProperty("--rx", `${(-y * 10).toFixed(2)}deg`);
        el.style.setProperty("--ry", `${(x * 14).toFixed(2)}deg`);
        el.style.setProperty("--gx", `${((x + 0.5) * 100).toFixed(1)}%`);
        el.style.setProperty("--gy", `${((y + 0.5) * 100).toFixed(1)}%`);
        el.classList.add("is-tilting");
      });
      el.addEventListener("pointerleave", () => { el.classList.remove("is-tilting"); el.style.removeProperty("--rx"); el.style.removeProperty("--ry"); });
    });
  }

  // ── Shared renderers ───────────────────────────────────────
  function renderSteps(list, steps, animate) {
    list.innerHTML = "";
    let total = 0;
    const items = steps.map((s) => {
      total += s.ms || 0;
      const li = document.createElement("li");
      li.className = "step" + (s.human ? " human" : "") + (s.fail ? " fail" : "") + (animate ? " pending" : "");
      li.innerHTML = `<div class="step-h"><b>${esc(s.agent)}</b><span class="step-t">${s.human ? "person" : fmtMs(s.ms)}</span></div><p>${esc(s.note)}</p>` +
        (s.out ? `<table class="mini">${s.out.map(([k, v, c]) => `<tr><td>${esc(k)}</td><td class="mono">${esc(v)}</td><td class="conf"><span style="--c:${c}"></span>${Math.round(c * 100)}%</td></tr>`).join("")}</table>` : "");
      list.appendChild(li);
      return li;
    });
    const sum = document.createElement("li");
    sum.className = "step total" + (animate ? " pending" : "");
    sum.innerHTML = `<div class="step-h"><b>Computer time, total</b><span class="step-t">${fmtMs(total)}</span></div>`;
    list.appendChild(sum);
    items.push(sum);
    if (animate) {
      const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
      items.forEach((li, i) => setTimeout(() => li.classList.remove("pending"), reduce ? 0 : 280 + i * 420));
    }
  }

  // Customer view of what was read: plain labels, no scores.
  function renderFound(el, fields) {
    el.innerHTML = `<table class="found">${fields.map(([k, v, c]) => {
      const missing = !c;
      const state = missing ? `<span class="state miss">Not found</span>` : c < 0.8 ? `<span class="state check">Please check</span>` : `<span class="state ok">Found</span>`;
      return `<tr><td>${esc(k)}</td><td class="${missing ? "muted" : ""}">${missing ? "—" : esc(v)}</td><td>${state}</td></tr>`;
    }).join("")}</table>`;
  }

  function renderOutput(el, out, checks) {
    el.innerHTML =
      (checks ? `<div class="doc"><p class="doc-k">${PROJECT ? "Final check" : "Safety checks"}</p><ul class="checks">${checks.map((c) => `<li class="${c.ok ? "ok" : "no"}">${c.ok ? "✓" : "✗"} ${esc(c.label)}</li>`).join("")}</ul></div>` : "") +
      `<div class="doc"><p class="doc-k">1930 call script</p><ol class="script">${(window.SiteLang && window.SiteLang.lang === "hi" && out.callScriptHi || out.callScript).map((l) => `<li>${esc(l)}</li>`).join("")}</ol></div>` +
      `<div class="doc"><p class="doc-k">${PROJECT ? "NCRP complaint fields" : "Your complaint for cybercrime.gov.in"}</p><table class="kv">${out.ncrp.map(([k, v]) => `<tr><td>${esc(k)}</td><td class="mono">${esc(v)}</td></tr>`).join("")}</table></div>` +
      (out.letter ? `<details class="doc"><summary class="doc-k">${PROJECT ? "Bank dispute letter · open" : "Letter to your bank (tap to open)"}</summary><pre class="letter">${esc(out.letter)}</pre></details>` : "") +
      `<div class="doc"><p class="doc-k">${PROJECT ? "Deadlines" : "Your deadlines"}</p><table class="kv">${out.deadlines.map(([k, v, n]) => `<tr><td>${esc(k)}</td><td><b>${esc(v)}</b> <span class="muted">${esc(n)}</span></td></tr>`).join("")}</table></div>`;
  }

  // ── Recorded run ───────────────────────────────────────────
  const run = window.EXAMPLE_RUN;
  let recordedShown = false;
  function startRecorded(force) {
    if (!on("#run-meta") || (recordedShown && !force)) return;
    recordedShown = true;
    $("#run-meta").innerHTML =
      `<span class="pill pill-syn">Synthetic data</span><span class="pill">${esc(run.scenario)}</span>` +
      (run.isRecorded ? `<span class="pill">Real run of the app · ${fmt(run.recordedOn)}</span>` : `<span class="pill pill-warn">Illustrative run</span>`);
    $("#run-input").innerHTML = `<p class="sms-k">${esc(run.input.kind)}</p><p class="mono">${esc(run.input.text)}</p>`;
    $("#run-chat").innerHTML = `<span class="sms-k">The person told the app</span>${esc(run.input.chat)}`;
    renderSteps($("#run-steps"), run.steps, true);
    renderOutput($("#run-output"), run.output, run.checks);
  }
  if (on("#replay")) $("#replay").addEventListener("click", () => startRecorded(true));

  // ── Mode switch ────────────────────────────────────────────
  $$(".segmented button").forEach((b) =>
    b.addEventListener("click", () => {
      $$(".segmented button").forEach((x) => x.setAttribute("aria-selected", String(x === b)));
      $$("[data-mode-panel]").forEach((p) => (p.hidden = p.dataset.modePanel !== b.dataset.mode));
      $$('[data-mode-panel="video"] video').forEach((v) => { if (b.dataset.mode !== "video") v.pause(); });
      if (b.dataset.mode === "recorded") startRecorded();
    })
  );

  // ── Sandbox ────────────────────────────────────────────────
  const samples = window.SAMPLE_CASES;
  let current = samples.find((x) => x.id === "Fake KYC call") || samples[0];
  const ta = $("#sb-text");
  $("#samples").innerHTML = samples
    .map((s) => `<button class="sample" data-id="${esc(s.id)}"><span class="mono muted">${PROJECT ? `${s.hard ? "harder case" : "sample"} · synthetic` : "Sample case"}</span><b>${esc(s.title)}</b><span>${esc(s.blurb)}</span></button>`)
    .join("");
  function pick(id) {
    current = samples.find((s) => s.id === id);
    ta.value = current.text;
    $$(".sample").forEach((b) => b.classList.toggle("on", b.dataset.id === id));
    $("#sb-guard").hidden = true;
  }
  $$(".sample").forEach((b) => b.addEventListener("click", () => pick(b.dataset.id)));
  pick(current.id);
  ta.addEventListener("input", () => { current = null; $$(".sample").forEach((b) => b.classList.remove("on")); });

  // Refuse anything that looks like real details.
  function guard(text) {
    if (samples.some((x) => x.text.trim() === text.trim())) return ""; // an unedited sample is always allowed
    if (/\b(otp|pin|cvv|password)\b/i.test(text)) return "Remove any OTP, PIN, CVV or password. The app never needs them, and nobody should ask you for them.";
    if (/\b\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4}\b/.test(text)) return "That looks like a card number. Use the sample text only.";
    const handles = text.match(/[a-z0-9._-]+@[a-z0-9.]+/gi) || [];
    const known = new Set(samples.flatMap((x) => x.text.match(/[a-z0-9._-]+@[a-z0-9.]+/gi) || []).map((h) => h.toLowerCase()));
    if (handles.some((h) => !known.has(h.toLowerCase()) && !/demo$/i.test(h))) return "The sandbox only accepts the sample UPI IDs, or made-up ones ending in “demo” (like refund.desk@okdemo). Do not enter a real UPI ID.";
    return "";
  }

  function extract(text) {
    const conf = (ok, c) => (ok ? c : 0);
    const amt = text.match(/(?:Rs\.?|INR|₹)\s*([\d,]+(?:\.\d{1,2})?)/i);
    const utr = text.match(/(?:UTR|Ref(?:\s*No)?\.?|RRN)\s*:?\s*(\d{12})\b/i) || text.match(/\b(\d{12})\b/);
    const dt = text.match(/(\d{2})-(\d{2})-(\d{2}|\d{4})\s+(\d{2}):(\d{2})/);
    const handle = text.match(/[a-z0-9._-]+@[a-z0-9.]+/i);
    const bank = text.match(/-\s*([A-Z][A-Za-z]*(?: [A-Z][A-Za-z]*)* Bank)\b/) || text.match(/\b([A-Z][a-z]+ Bank)\b/);
    const acct = text.match(/XX(\d{4})/i);
    let date = null;
    if (dt) {
      const y = dt[3].length === 2 ? 2000 + +dt[3] : +dt[3];
      date = new Date(y, +dt[2] - 1, +dt[1], +dt[4], +dt[5]);
    }
    const amount = amt ? parseFloat(amt[1].replace(/,/g, "")) : null;
    return {
      amount, utr: utr && utr[1], date, handle: handle && handle[0], bank: bank && bank[1], acct: acct && acct[1],
      fields: [
        ["UTR", utr ? utr[1] : "— not found", conf(utr, 0.97)],
        ["Amount", amount ? inr(amount) : "— not found", conf(amt, 0.99)],
        ["Date and time", date ? fmtDate(date, true) : "— not found", conf(dt, 0.93)],
        ["Bank", bank ? bank[1] : "— not found", conf(bank, 0.88)],
        ["Paid to (UPI)", handle ? handle[0] : "— not found", conf(handle, 0.96)],
      ],
    };
  }
  const inr = (n) => "₹" + n.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  function fmtDate(d, time) {
    let s = `${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()}`;
    if (time) {
      const h = d.getHours(), m = String(d.getMinutes()).padStart(2, "0");
      s += `, ${h % 12 || 12}:${m} ${h < 12 ? "am" : "pm"}`;
    }
    return s;
  }
  const addDays = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };

  function draft(x, scamType) {
    const digits = x.utr ? x.utr.split("").join("-") : "[not found]";
    const amount = x.amount ? inr(x.amount).replace(".00", "") : "[amount]";
    const when = x.date ? fmtDate(x.date, true) : "[date and time]";
    const callScript = [
      `Hello, I want to report a UPI fraud. I lost ${amount} about 3 hours ago.`,
      `The UTR number is ${digits}.`,
      `I paid on ${when} from my ${x.bank || "bank"} account${x.acct ? " ending " + x.acct : ""}.`,
      `The money went to the UPI ID ${x.handle || "[UPI ID]"}.`,
      `Please register my complaint and give me the acknowledgement number.`,
    ];
    const pad = (n) => String(n).padStart(2, "0");
    const ncrp = [
      ["Category", "Online financial fraud → UPI fraud"],
      ["Sub-type", scamType],
      ["Amount lost", x.amount ? String(Math.round(x.amount)) : ""],
      ["Transaction ID / UTR", x.utr || ""],
      ["Date of transaction", x.date ? `${pad(x.date.getDate())}/${pad(x.date.getMonth() + 1)}/${x.date.getFullYear()} ${pad(x.date.getHours())}:${pad(x.date.getMinutes())}` : ""],
      ["Bank / wallet", x.bank || ""],
      ["Suspect UPI ID", x.handle || ""],
    ];
    const letter =
`To the Branch Manager, ${x.bank || "[Bank]"}

Subject: Dispute of unauthorised UPI transaction, UTR ${x.utr || "[UTR]"}

I report a fraudulent UPI payment of ${amount} made on ${when} from my account${x.acct ? " ending " + x.acct : ""} to ${x.handle || "[UPI ID]"}. I was deceived into making this payment. I have reported it to the 1930 helpline.

Please record this dispute, take action on the receiving account, and send me a written acknowledgement with a reference number.

[Your name] · [Date]`;
    const report = x.date ? new Date(x.date.getTime() + 3 * 3600e3) : null;
    const deadlines = x.date
      ? [["Report to your bank", "by " + fmtDate(addDays(x.date, 5)), "5-day window"], ["Bank must resolve", "by " + fmtDate(addDays(report, 45)), "45 days from report"]]
      : [["Deadlines", "need the payment date", ""]];
    return { callScript, ncrp, letter, deadlines };
  }

  // A real check, run in the browser: the same rules the Checker agent enforces.
  function check(x, d) {
    const problems = [];
    const all = d.callScript.join(" ") + " " + d.letter + " " + d.ncrp.map((r) => r[1]).join(" ");
    if (!x.utr) problems.push("UTR missing");
    if (!x.amount) problems.push("Amount missing");
    if (x.utr && !d.letter.includes(x.utr)) problems.push("Letter UTR does not match");
    if (/\b(otp|pin|password|fee)\b/i.test(all)) problems.push("Asks for OTP, PIN, password or a fee");
    if (/\b(guarantee|will get (your )?money back|will be refunded)\b/i.test(all)) problems.push("Promises recovery");
    return problems;
  }

  async function runOnApp(text) {
    const t0 = performance.now();
    const read = await fetch("/api/read", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kind: "sms", text }) }).then((r) => r.json());
    const tRead = performance.now() - t0;
    const f = read.fields || {};
    const label = { amount: "Amount", datetime: "Date and time", bank: "Bank", utr: "UTR", payee: "Paid to (UPI)" };
    const show = (k, v) => {
      if (k === "amount") return "₹" + Number(v).toLocaleString("en-IN");
      if (k === "datetime") { const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}:\d{2})/.exec(v); return m ? `${+m[3]} ${MONTHS[+m[2] - 1]} ${m[1]}, ${m[4]}` : v; }
      return v;
    };
    const out = Object.keys(label).map((k) => [label[k], f[k] && f[k].value ? show(k, f[k].value) : "— not found", f[k] ? f[k].confidence : 0]);
    const missing = Object.keys(label).filter((k) => !(f[k] && f[k].value) && k !== "utr");
    const steps = [
      { agent: read.extractor && read.extractor.agent === "ai" ? "Extractor (code + local AI)" : "Extractor (app engine)", ms: tRead, note: `Read ${out.filter((x) => x[2] > 0).length} of 5 fields.` + (read.scam_signs && read.scam_signs.length ? ` Scam sign flagged: ${read.scam_signs.map((x) => x.label).join("; ")}. Only read, never followed.` : ""), out },
      { agent: "Person confirms", human: true, note: missing.length ? `Missing: ${missing.map((k) => label[k]).join(", ")}. In the app, Continue stays locked until the person types them.` : "In the app, every yellow or red field must be confirmed before Continue unlocks. The sandbox confirms them for you." },
    ];
    if (missing.length) return { steps, out, blocked: PROJECT ? "The app would stop here until the missing fields are typed in."
      : `We couldn't find the ${missing.map((k) => label[k].toLowerCase()).join(", ")} in this message. In the full assistant you would type ${missing.length > 1 ? "them" : "it"} in. Try another sample, or check the message.` };
    const scam = (current && current.scam_type) || "Other";
    const body = {
      about: { scam_type: scam, when: "today", coerced: current && current.coerced ? "yes" : "no" },
      proof: { kind: "sms", text },
      details: { amount: f.amount.value, datetime: f.datetime.value, bank: f.bank.value, utr: f.utr.value, utr_missing: !f.utr.value, payee: f.payee.value, payee_unknown: false, unresolved: [] },
    };
    const t1 = performance.now();
    const res = await fetch("/api/drafts", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const d = await res.json();
    const tDraft = performance.now() - t1;
    if (!res.ok) return { steps: steps.concat([{ agent: "Server gate", fail: true, note: d.error + " " + Object.values(d.errors || {}).join(" ") }]), out,
      blocked: PROJECT ? "The server refused the case, so nothing was drafted." : (Object.values(d.errors || {})[0] || d.error || "Some details need checking. Please try another sample.") };
    const tri = d.triage;
    steps.push(
      { agent: "Triage (rules)", ms: 0, note: `${tri.scam_type} · ${tri.hours_since_loss} h since the payment (demo clock) · urgency ${tri.urgency} · rules ${tri.regime === "from_2027" ? "from 1 Jan 2027" : "before 2027"}.` },
      { agent: "Drafter + check", ms: tDraft, fail: !d.passed, note: d.passed ? "Wrote the script (English and Hindi), complaint fields and bank letter. All checks passed." : "Blocked: " + d.problems.join("; ") },
    );
    return {
      steps, out, checks: d.checks, passed: d.passed,
      output: {
        callScript: d.call_script.en.map((x) => `${x.tag.toUpperCase()}: ${x.text}`),
        callScriptHi: d.call_script.hi && d.call_script.hi.map((x) => `${x.tag.toUpperCase()}: ${x.text}`),
        ncrp: Object.entries(d.ncrp_fields).filter(([k, v]) => v && k !== "Description"),
        letter: d.bank_letter,
        deadlines: PROJECT ? [["Deadlines", "worked out when the case is saved", "after the 1930 call"]]
          : [["When", "Counted from the day you call 1930", ""], ["Where", "Shown in the full assistant, most urgent first", ""]],
      },
    };
  }

  $("#sb-run").addEventListener("click", async () => {
    const text = ta.value.trim();
    const g = guard(text);
    const gEl = $("#sb-guard");
    gEl.hidden = !g;
    gEl.textContent = g;
    if (g || !text) return;
    await appReady;
    if (engine) {
      const btn = $("#sb-run"); btn.disabled = true;
      try {
        if (!PROJECT) btn.textContent = "Preparing your plan…";
        const r = await runOnApp(text);
        $("#sb-result").hidden = false;
        if (PROJECT) renderSteps($("#sb-steps"), r.steps, true);
        else renderFound($("#sb-found"), r.out);
        if (r.blocked || !r.passed) $("#sb-output").innerHTML = `<div class="doc"><p class="doc-k">${PROJECT ? "Held back" : "We need a little more"}</p><p>${esc(r.blocked || (PROJECT ? "The check found problems, so no documents are shown." : "Some details didn't pass our safety checks, so nothing is shown yet. Please try another sample."))}</p></div>`;
        else renderOutput($("#sb-output"), r.output, r.checks);
        if (!PROJECT) $("#sb-result").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
      } catch (e) {
        gEl.hidden = false; gEl.textContent = PROJECT ? "Couldn't reach the app engine. Is server.py still running?" : "Something went wrong while preparing your plan. Please try again in a moment.";
      } finally { btn.disabled = false; if (!PROJECT) btn.textContent = "Show my plan"; }
      return;
    }
    const x = extract(text);
    const scamType = current ? current.title : "Unclassified (custom sample)";
    const d = draft(x, scamType);
    const problems = check(x, d);
    const found = x.fields.filter((f) => f[2] > 0).length;
    const steps = [
      { agent: "Extractor", ms: 0, note: `Read ${found} of 5 payment fields (rule-based stand-in in this sandbox).`, out: x.fields },
      { agent: "Victim confirms", human: true, note: found === 5 ? "In the app, the victim confirms each field beside the evidence." : "Missing fields: in the app, the victim types them in before anything is drafted." },
      { agent: "Triage", ms: 0, note: `${scamType} · sandbox assumes you report 3 h after paying · urgency HIGH.` },
      { agent: "Drafter", ms: 0, note: "Filled the call script, NCRP fields and bank letter from the confirmed fields." },
      { agent: "Checker", ms: 0, fail: problems.length > 0, note: problems.length ? "Blocked: " + problems.join("; ") + "." : "Passed: UTR and amount match in every document; no OTP, PIN or fee request; no promise of recovery." },
      { agent: "Case Tracker", ms: 0, note: "Deadlines computed in plain code from the payment date." },
    ];
    $("#sb-result").hidden = false;
    if (PROJECT) renderSteps($("#sb-steps"), steps, true);
    else renderFound($("#sb-found"), x.fields);
    if (problems.length) {
      $("#sb-output").innerHTML = PROJECT
        ? `<div class="doc"><p class="doc-k">Held back</p><p>The Checker found problems, so no documents are shown. In the app, the Drafter gets one retry, then the victim is asked to fix the details.</p></div>`
        : `<div class="doc"><p class="doc-k">We need a little more</p><p>Some details are missing from this message, so your plan isn't ready yet. In the full assistant you would type them in. Try another sample.</p></div>`;
    } else {
      renderOutput($("#sb-output"), d);
    }
  });

  appReady.then(() => {
    if (!on("#engine")) return;
    $("#engine").innerHTML = engine
      ? `<span class="pill pill-live">● Live</span> Runs the real app engine on this laptop (<code>server.py</code>): the same reader, drafts and checks as the app.`
      : `<span class="pill">Browser stand-in</span> Opened without the app server, so a simplified copy of the reader runs in your browser. At the booth, the live version runs the real app.`;
  });

  function updateGate(user) {
    const locked = cfg.requireLoginForSandbox && window.Auth.configured && !user;
    $("#sandbox-gate").hidden = !locked;
    $("#sandbox").hidden = locked;
  }

  // ── Evidence ───────────────────────────────────────────────
  const R = window.RESULTS;
  if (on("#metrics")) {
  $("#tested-on").innerHTML = "Tested on: " + fmt(R.tested);
  $("#metrics").innerHTML = R.metrics
    .map((m) => `<div class="metric"><p class="metric-l">${esc(m.label)}</p><p class="metric-v ${m.measured == null ? "pending" : ""}">${m.measured == null ? "—" : esc(m.measured)}</p><p class="metric-t"><span>Measured ${esc(R.measuredOn || "")}</span> · Target ${esc(m.target)}</p>${m.note ? `<p class="metric-n">${esc(m.note)}</p>` : ""}</div>`)
    .join("");

  }

  // ── Team ───────────────────────────────────────────────────
  if (on("#members")) {
  $("#members").innerHTML = cfg.members
    .map((m) => `<li><b>${fmt(m.name)}</b><span>${m.id ? `<span class="mono">${esc(m.id)}</span>` : ""}${m.role ? `<br>${esc(m.role)}` : ""}</span></li>`)
    .join("");
  const link = (href, label) => (href ? `<a class="btn btn-ghost" href="${esc(href)}" target="_blank" rel="noopener">${label}</a>` : "");
  $("#links").innerHTML =
    link(cfg.repoUrl, "Code on GitHub") + link(cfg.slidesUrl, "Slides") + link(cfg.posterUrl, "Poster") + link(cfg.wireframesUrl, "Wireframes (PDF)") +
    (cfg.contactEmail && !isTodo(cfg.contactEmail) ? `<a class="btn btn-ghost" href="mailto:${esc(cfg.contactEmail)}">${esc(cfg.contactEmail)}</a>` : "");
  const here = location.origin + location.pathname.replace(/index\.html$/, "");
  const siteUrl = cfg.publicUrl || here;
  if (!cfg.publicUrl && /^(localhost|127\.|0\.0\.0\.0|\[::1\])/.test(location.hostname)) {
    // A QR code for localhost won't open on a visitor's phone: hide it until publicUrl is set in js/config.js.
    $(".qr-card").hidden = true;
    console.info("QR code hidden: set publicUrl in site/js/config.js to show it.");
  }
  try {
    const q = qrcode(0, "M");
    q.addData(siteUrl);
    q.make();
    $("#qr").innerHTML = q.createSvgTag({ cellSize: 6, margin: 2, scalable: true });
  } catch (e) { $("#qr").textContent = "QR unavailable"; }
  $("#qr-url").textContent = siteUrl.replace(/^https?:\/\//, "");
  }

  // ── Account ────────────────────────────────────────────────
  function renderAccount(user) {
    const box = $("#account");
    if (user) {
      box.innerHTML = `<span class="who" title="${esc(user.email)}">${esc(user.email)}</span><button class="btn btn-ghost btn-sm" id="signout">Sign out</button>`;
      $("#signout").addEventListener("click", async () => { await window.Auth.signOut(); renderAccount(null); updateGate(null); });
    } else {
      box.innerHTML = `<a class="btn btn-ghost btn-sm" href="login.html">Sign in</a>`;
    }
    updateGate(user);
  }
  window.Auth.getUser().then(renderAccount);
  window.Auth.onChange(renderAccount);

  // ── Bridge for the PaisaBodyguard voice dock (web/voice.js) ──
  // Read-only: which tab is open, open a tab, and read a tab's text so answers come from the page.
  const TITLES = Object.fromEntries($$(".tabs a[data-nav]").map((a) => [a.dataset.nav, a.textContent.trim()]));
  let signedIn = false;
  window.Auth.getUser().then((u) => { signedIn = Boolean(u); });
  window.BOOTH = {
    page() { return { section: currentView, section_title: TITLES[currentView], sections: Object.keys(TITLES), signed_in: signedIn }; },
    openSection(name) {
      if (!TITLES[name]) return { ok: false, reason: `Tabs are: ${Object.keys(TITLES).join(", ")}.` };
      if (currentView !== name) { show(name); history.pushState(null, "", `#${name}`); } // at once, so a highlight can follow
      return { ok: true, now_on: TITLES[name] };
    },
    readSection(name) {
      const v = views.find((x) => x.dataset.view === (name || currentView));
      if (!v) return { ok: false, reason: `Tabs are: ${Object.keys(TITLES).join(", ")}.` };
      const text = v.textContent.replace(/\s+/g, " ").trim().slice(0, 6000);
      return { ok: true, section: TITLES[v.dataset.view], text };
    },
    onChange(cb) { viewListeners.push(cb); },
  };
  // The voice assistant comes from server.py, which reads the choice and the ids from .env
  // (AnveVoice by default). On a static host there is no server, so no voice assistant is loaded.
  appReady.then(() => {
    if (!engine) return;
    const js = document.createElement("script");
    js.src = "/api/voice/loader.js"; js.defer = true;
    document.body.appendChild(js);
  });

  // Open the tab in the address (e.g. a shared #try link) once everything above is set up.
  show(location.hash.slice(1) || "overview");
})();
