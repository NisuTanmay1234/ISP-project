/* Motion for "How it works" and "Try it" (styles in css/motion.css).
 * How it works: text rises in as it scrolls into view, key words get a gold highlighter, the agents are dealt
 * onto the table like paper forms and a gold "case" tag is passed from agent to agent, screenshots drop in.
 * Try it: the three columns slide in, the SMS arrives with typing dots, the timeline turns gold step by step,
 * and the outputs are dealt, typed in and stamped. Everything plays once; with reduce-motion on, nothing moves. */
(function () {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches || !("IntersectionObserver" in window)) return;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  document.documentElement.classList.add("mo");

  const io = new IntersectionObserver((es) => es.forEach((e) => {
    if (!e.isIntersecting) return;
    e.target.classList.add("in"); io.unobserve(e.target);
    e.target.dispatchEvent(new CustomEvent("mo-in"));
  }), { threshold: 0.18 });
  const reveal = (els, step = 0.08, start = 0) => els.forEach((el, i) => { el.classList.add("rv"); el.style.setProperty("--d", `${start + i * step}s`); io.observe(el); });
  const stagger = (el, kids, step) => { kids.forEach((k, i) => k.style.setProperty("--d", `${i * step}s`)); io.observe(el); };

  // ── How it works ──
  const how = $("#view-how");
  if (how) {
    $$(".page-head", how).forEach((h) => { reveal([...h.children], 0.1); io.observe(h); });
    $$("b, em", $(".two-col", how) || how).filter((x) => /^(1930|UTR|golden hour)$/i.test(x.textContent.trim())).forEach((x) => x.classList.add("mark"));
    reveal($$(".two-col > div > *, .two-col .callout-k", how), 0.07);
    const gloss = $(".gloss", how); if (gloss) stagger(gloss, $$("dt, dd", gloss).map((x, i) => x), 0.05);
    reveal($$(".h3.mt-xl, .h3.mt-xl + p, .three-col .card, .three-col h3, .three-col ul", how), 0.08);

    const flow = $("#flow");
    if (flow) {
      const nodes = $$(".node", flow);
      stagger(flow, nodes, 0.12);
      const token = document.createElement("div");
      token.className = "case-token"; token.setAttribute("aria-hidden", "true");
      token.innerHTML = '<svg class="ic"><use href="assets/icons.svg#i-doc"/></svg>CASE';
      flow.appendChild(token);
      flow.addEventListener("mo-in", () => {
        const dealt = nodes.length * 120 + 800;
        nodes.forEach((n, i) => setTimeout(() => {
          token.style.left = `${n.offsetLeft + 14}px`; token.style.top = `${n.offsetTop - 15}px`; token.classList.add("on");
          nodes.forEach((m, j) => { m.classList.toggle("here", j === i); m.classList.toggle("done-step", j < i); });
        }, dealt + i * 750));
        setTimeout(() => { token.classList.remove("on"); nodes.forEach((m) => { m.classList.remove("here"); m.classList.add("done-step"); }); }, dealt + nodes.length * 750 + 600);
      }, { once: true });
    }
    const screens = $("#screens"); if (screens) stagger(screens, $$(".shot", screens), 0.12);
  }

  // ── Try it ──
  const tr = $("#view-try");
  if (tr) {
    $$(".page-head", tr).forEach((h) => { reveal([...h.children], 0.1); io.observe(h); });
    reveal($$(".warning, .try-bar", tr), 0.1);
    const grid = $(".run-grid", tr); if (grid) stagger(grid, $$(".run-col", grid), 0.14);

    // the SMS arrives: typing dots first, then the message
    const input = $("#run-input");
    let quiet = false;
    if (input) new MutationObserver(() => {
      if (quiet || !input.textContent.trim()) return;
      quiet = true;
      const html = input.innerHTML;
      input.innerHTML = '<span class="typing" aria-label="Message arriving"><i></i><i></i><i></i></span>';
      setTimeout(() => { input.innerHTML = html; input.classList.remove("arrived"); void input.offsetWidth; input.classList.add("arrived"); setTimeout(() => (quiet = false), 50); }, 900);
    }).observe(input, { childList: true });

    // outputs are dealt after the agent steps have played
    const out = $("#run-output");
    if (out) new MutationObserver(() => {
      if (out.classList.contains("out-wait")) return;
      const steps = $$("#run-steps .step").length;
      const base = 0.6 + steps * 0.42;
      out.classList.remove("out-go"); out.classList.add("out-wait");
      $$(":scope > .doc", out).forEach((d, i) => { d.style.setProperty("--d", `${base + i * 0.25}s`); d.style.setProperty("--d2", `${base + i * 0.25 + 0.35}s`); });
      const go = () => requestAnimationFrame(() => requestAnimationFrame(() => { out.classList.add("out-go"); out.classList.remove("out-wait"); }));
      if (out.offsetParent) go(); else { const o = new IntersectionObserver((es) => { if (es[0].isIntersecting) { o.disconnect(); go(); } }); o.observe(out); }
    }).observe(out, { childList: true });
  }
})();
