/* Home hero (redesign steps 3–4): the measured reading score in the numbers strip, a one-time entrance
 * (the pen underline draws, the paper settles, the stamp lands) and numbers that count up once seen.
 * With "reduce motion" on, everything is simply in place. */
(function () {
  const hero = document.getElementById("view-overview");
  if (!hero) return;
  // the score comes from the same measured data as the Evidence page
  const m = window.RESULTS && window.RESULTS.metrics && window.RESULTS.metrics[0];
  const read = document.getElementById("strip-read");
  const parts = m && /^(\d+)\s*\/\s*(\d+)$/.exec(m.measured || "");
  if (read && parts) { read.textContent = `${parts[1]} / ${parts[2]}`; read.dataset.count = parts[1]; read.dataset.of = parts[2]; }

  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  hero.classList.add("anim");
  requestAnimationFrame(() => requestAnimationFrame(() => hero.classList.add("in")));

  const nums = [...hero.querySelectorAll(".hero-strip [data-count]")];
  const count = (el) => {
    const end = +el.dataset.count, of = el.dataset.of, t0 = performance.now();
    const step = (now) => {
      const k = Math.min(1, (now - t0) / 1100), v = Math.round(end * (1 - Math.pow(1 - k, 3)));
      el.textContent = of ? `${v} / ${of}` : String(v);
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  };
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { count(e.target); io.unobserve(e.target); } }), { threshold: 0.6 });
    nums.forEach((n) => io.observe(n));
  }
})();
