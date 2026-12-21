/* The 3D story under the home hero. The section is tall and its stage stays pinned while the page scrolls:
 * scrolling plays the 29-second story (t = 0…29 s) forwards and backwards. The chapter buttons, ← →,
 * the arrow keys and a left/right swipe scroll to a chapter, so every way of moving plays the same animation.
 * With "reduce motion" on, it shows each chapter's finished frame instead of moving. */
(function () {
  const sec = document.getElementById("story3d");
  if (!sec) return;
  const els = {};
  const $ = (id) => els[id] || (els[id] = document.getElementById(id)); // looked up once, not every frame
  const T = 29;
  let P = false, W = 1280, H = 720; // P: portrait layout on tall, narrow screens
  const CHAPTERS = [[0, 4.3], [5.2, 9.4], [10.4, 15.8], [16.6, 23.4], [24.2, 28.6]]; // [starts, shown fully at]
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");

  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const seg = (t, a, b) => clamp((t - a) / (b - a));
  const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
  const out = (x) => 1 - Math.pow(1 - x, 3);
  const back = (x) => { const c = 1.7; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  const fade = (t, a, b, c, d) => Math.min(seg(t, a, b), 1 - seg(t, c, d));
  const set = (id, o, tf) => { const e = $(id); e.style.opacity = o; if (tf !== undefined) e.style.transform = tf; };

  // stars: their depth is a function of t, so scrolling back plays the zoom backwards.
  // Drawn on one canvas: 150 separately styled elements cost a style recalculation of 300 properties a frame.
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const stars = [];
  for (let i = 0; i < 150; i++) stars.push({ x: (rnd() - 0.5) * 2, y: (rnd() - 0.5) * 2, z: rnd() });
  const sky = document.createElement("canvas");
  sky.className = "s3-sky";
  $("s3-stars").appendChild(sky);
  const g = sky.getContext("2d");
  let pw = 1, ph = 1, dpr = 1; // the pinned stage's size, measured in fit() instead of every frame
  const PEAKS = [5.2, 10.4, 16.6, 24.2];
  const warp = (t) => 0.05 + 0.9 * PEAKS.reduce((s, c) => s + Math.exp(-Math.pow((t - c) / 0.5, 2)), 0) + (t < 2 ? (2 - t) * 0.6 : 0);
  const travel = (t) => 0.36 * (0.05 * t + 0.9 * PEAKS.reduce((s, c) => s + 0.443 * (1 + Math.tanh(2.4 * (t - c))), 0)
    + (t < 2 ? 0.6 * (2 * t - t * t / 2) : 1.2));
  for (let i = 0; i < 7; i++) $("s3c-prog").insertAdjacentHTML("beforeend", '<div class="s3-seg"><i id="s3c-pg' + i + '"></i></div>');

  function arcPath(p) {
    if (p <= 0.001) return "";
    const r = 96, a1 = (-90 + 30 * p) * Math.PI / 180;
    return `M150 54 A${r} ${r} 0 0 1 ${150 + r * Math.cos(a1)} ${150 + r * Math.sin(a1)}`;
  }

  // A scene that is fully transparent is hidden (so the browser skips it) and its parts aren't moved.
  function scene(id, o) {
    const e = $(id);
    e.style.opacity = o;
    e.style.visibility = o > 0 ? "visible" : "hidden";
    return o > 0;
  }

  function render(t) {
    const go = travel(t), w = warp(t);
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, pw, ph);
    g.fillStyle = "#fff";
    stars.forEach((s) => {
      const z = ((s.z - go) % 1 + 1) % 1 || 1, k = 0.35 / Math.max(z, 0.02);
      const x = pw / 2 + s.x * pw * k * 0.5, y = ph / 2 + s.y * ph * k * 0.5;
      if (x < -4 || y < -4 || x > pw + 4 || y > ph + 4) return;
      g.globalAlpha = clamp((1 - z) * 1.2, 0, 0.9) * (0.4 + w * 0.4);
      g.beginPath();
      g.arc(x + 1.5, y + 1.5, 1.5 * clamp(1.6 - z * 1.4, 0.3, 2.2), 0, 6.2832);
      g.fill();
    });
    g.globalAlpha = 1;
    $("s3-flash").style.opacity = Math.exp(-Math.pow((t - 3.3) / 0.22, 2)) * 0.5 + Math.exp(-Math.pow((t - 25.0) / 0.3, 2)) * 0.4;

    intro: { // 1 intro: the clock flies in, the gold arc draws, the camera dives through it
      const zin = -2600 * (1 - out(seg(t, 0, 2.4))), dive = 1600 * Math.pow(seg(t, 4.6, 5.4), 2);
      if (!scene("s3a", fade(t, 0, 0.3, 5.0, 5.4))) break intro;
      $("s3a-clock").style.transform = `translateZ(${zin + dive}px) translateY(${P ? -120 : -60}px) rotateY(${(1 - out(seg(t, 0, 2.6))) * 160}deg) rotateX(${Math.sin(t * 1.2) * 6}deg)`;
      $("s3a-arc").setAttribute("d", arcPath(ease(seg(t, 2.2, 3.3))));
      $("s3a-tile").setAttribute("opacity", out(seg(t, 2.6, 3.6)));
      $("s3a-hand").style.transform = `rotate(${(1 - out(seg(t, 0.4, 3.2))) * -720}deg)`;
      const tt = out(seg(t, 3.0, 4.0));
      set("s3a-t", tt * (1 - seg(t, 4.6, 5.0)), `translateY(${(1 - tt) * 40}px)`);
    }
    about: { // 2 about: three cards orbit in on a carousel, then line up
      if (!scene("s3b", fade(t, 5.2, 5.6, 10.2, 10.6))) break about;
      const inn = out(seg(t, 5.3, 6.6)), spin = (1 - ease(seg(t, 5.3, 7.4))) * 240, exit = Math.pow(seg(t, 9.9, 10.6), 2), row = ease(seg(t, 6.6, 7.6));
      [["s3b-1", -1], ["s3b-2", 0], ["s3b-3", 1]].forEach(([id, i], n) => {
        const ang = (i * 120 + spin) * Math.PI / 180, R = 420 * (1 - row);
        const x = (1 - row) * (Math.sin(ang) * R - (P ? 210 : 150)) + row * (P ? -210 : i * 340 - 150);
        const y = P ? -330 + (i + 1) * 200 * row - 130 * (1 - row) : -130;
        const z = (1 - row) * (Math.cos(ang) * R - R) - 1800 * (1 - inn) + 1400 * exit;
        set(id, clamp(inn * 1.4) * (1 - exit), `translate(${x}px, ${y + Math.sin(t * 2 + n) * 8}px) translateZ(${z}px) rotateY(${(1 - row) * (i * 120 + spin) - i * 8}deg)`);
      });
      const so = out(seg(t, 7.8, 8.6));
      set("s3b-sh", so * (1 - exit), `translate(-50%, ${(P ? 330 : 170) + (1 - so) * 30}px) translateZ(${-200 * (1 - so) + 900 * exit}px)`);
      const to = out(seg(t, 5.5, 6.3)); set("s3b-t", to * (1 - exit), `translateY(${(1 - to) * -30}px)`);
    }
    howto: { // 3 how to try: the website tilts in, a finger taps "Talk to PaiseBodyguard", three steps fly out
      if (!scene("s3c", fade(t, 10.4, 10.8, 16.4, 16.8))) break howto;
      const inn = out(seg(t, 10.4, 11.8)), exit = Math.pow(seg(t, 16.1, 16.8), 2), settle = ease(seg(t, 12.6, 13.6));
      $("s3c-b").style.transform = P
        ? `translate(0px, ${20 - 230 * settle}px) translateZ(${-1500 * (1 - inn) + 1300 * exit}px) rotateY(${(1 - inn) * -50 + settle * 8}deg) rotateX(${(1 - inn) * 20 + 8}deg) scale(${0.9 - 0.12 * settle})`
        : `translate(${-150 * settle}px, 20px) translateZ(${-1500 * (1 - inn) + 1300 * exit}px) rotateY(${(1 - inn) * -50 + settle * 18}deg) rotateX(${(1 - inn) * 20 + 6}deg) scale(${1 - 0.18 * settle})`;
      const cp = ease(seg(t, 11.6, 12.4)), press = Math.exp(-Math.pow((t - 12.55) / 0.12, 2));
      set("s3c-cur", seg(t, 11.4, 11.6) * (1 - seg(t, 12.9, 13.1)), `translate(${300 - 120 * cp}px, ${200 - 90 * cp}px) scale(${1 - 0.25 * press})`);
      $("s3c-talk").style.boxShadow = `0 0 0 ${press * 10}px rgba(240,162,74,.6)`;
      ["s3c-1", "s3c-2", "s3c-3"].forEach((id, i) => {
        const p = back(seg(t, 13.2 + i * 0.55, 13.9 + i * 0.55)), c = clamp(p);
        set(id, c * (1 - exit), `translate(${(P ? -210 : 250) + (1 - p) * 240}px, ${(P ? 60 : -150) + i * 105}px) translateZ(${(1 - c) * -600 + 1200 * exit}px) rotateY(${(1 - c) * -40}deg)`);
      });
      set("s3c-prog", seg(t, 14.6, 15) * (1 - exit), `translate(-290px, ${P ? 395 : 245}px) translateZ(${1000 * exit}px)`);
      for (let i = 0; i < 7; i++) $("s3c-pg" + i).style.transform = `scaleX(${seg(t, 14.8 + i * 0.17, 15.0 + i * 0.17)})`;
      const to = out(seg(t, 10.6, 11.4)); set("s3c-t", to * (1 - exit), `translateY(${(1 - to) * -30}px)`);
    }
    sample: { // 4 sample case: the chat, the details it noted, then the documents
      if (!scene("s3d", fade(t, 16.6, 17, 24.0, 24.4))) break sample;
      const inn = out(seg(t, 16.6, 17.8)), exit = Math.pow(seg(t, 23.7, 24.4), 2), side = ease(seg(t, 21.0, 21.8));
      $("s3d-p").style.transform = `translate(${(P ? -150 : -330) * side}px, ${P ? 20 - 40 * side : 40}px) translateZ(${-1700 * (1 - inn) + 1400 * exit}px) rotateY(${(1 - inn) * 70 + 10 * side - 6}deg) rotateX(4deg) scale(${P ? 0.95 - 0.2 * side : 0.9})`;
      [["s3d-m1", 17.4], ["s3d-m2", 18.0], ["s3d-m3", 18.9], ["s3d-m4", 19.8], ["s3d-m5", 20.3]].forEach(([id, a]) => {
        const p = out(seg(t, a, a + 0.4)); set(id, p, `translateY(${(1 - p) * 14}px)`);
      });
      const st = t < 18.8 ? "● Listening…" : t < 19.8 ? "● Thinking…" : "● Speaking…";
      if ($("s3d-status").textContent !== st) $("s3d-status").textContent = st;
      (P ? [["s3d-k1", 18.5, -270, -340], ["s3d-k2", 18.7, 60, -360], ["s3d-k3", 18.9, -250, 330], ["s3d-k4", 19.1, 20, 350]]
         : [["s3d-k1", 18.5, -330, -150], ["s3d-k2", 18.7, 190, -170], ["s3d-k3", 18.9, -360, 60], ["s3d-k4", 19.1, 180, 40]]).forEach(([id, a, x, y]) => {
        const p = clamp(back(seg(t, a, a + 0.5))), gone = seg(t, 20.6, 21.0);
        set(id, p * (1 - gone), `translate(${x}px, ${y - gone * 40}px) translateZ(${(1 - p) * -500 + 200}px) scale(${0.6 + 0.4 * p})`);
      });
      (P ? [["s3d-d1", 21.6, 40, -330, -4], ["s3d-d2", 22.0, 50, -100, 4], ["s3d-d3", 22.4, 40, 130, -3]]
         : [["s3d-d1", 21.6, -10, -230, -8], ["s3d-d2", 22.0, 260, -150, 6], ["s3d-d3", 22.4, 120, 70, -4]]).forEach(([id, a, x, y, r]) => {
        const p = clamp(back(seg(t, a, a + 0.7)));
        set(id, clamp(p * 1.3) * (1 - exit), `translate(${-200 + (x + 200) * p}px, ${y + Math.sin(t * 2 + x) * 6}px) translateZ(${(1 - p) * -900 + 1300 * exit}px) rotateY(${(1 - p) * 90 - 12}deg) rotateZ(${r}deg)`);
      });
      const to = out(seg(t, 16.8, 17.6)); set("s3d-t", to * (1 - exit), `translateY(${(1 - to) * -30}px)`);
    }
    end: { // 5 end: the logo comes back
      if (!scene("s3e", seg(t, 24.2, 24.6))) break end;
      const p = out(seg(t, 24.2, 25.6));
      $("s3e-clock").style.transform = `translateY(${P ? -130 : -70}px) translateZ(${900 * (1 - p)}px) rotateY(${(1 - p) * -40 + Math.sin(t) * 6}deg) rotateX(${Math.sin(t * 0.8) * 5}deg)`;
      const tt = out(seg(t, 25.4, 26.3)); set("s3e-t", tt, `translateY(${(1 - tt) * 30}px)`);
    }
    $("s3-cap1").style.opacity = fade(t, 13.2, 13.6, 15.8, 16.1);
    $("s3-cap2").style.opacity = fade(t, 21.6, 22.0, 23.4, 23.7);
    $("s3-cap3").style.opacity = fade(t, 26.4, 26.8, 40, 41);
  }

  // ── scroll ↔ time ──
  const span = () => sec.offsetHeight - $("s3-pin").offsetHeight;
  const top = () => sec.getBoundingClientRect().top + window.scrollY - 58;
  const timeNow = () => clamp((window.scrollY - top()) / Math.max(1, span())) * T;
  const chapterAt = (t) => CHAPTERS.reduce((c, [a], i) => (t >= a - 0.01 ? i : c), 0);
  const navBtns = [...document.querySelectorAll("#s3-nav [data-s3]")].filter((b) => /^\d$/.test(b.dataset.s3));

  const TAGS = { "s3a-t": [520, 640], "s3b-t": [70, 30], "s3c-t": [46, 40], "s3d-t": [40, 30], "s3e-t": [500, 640] };
  function fit() {
    const pin = $("s3-pin"), room = pin.clientHeight - (innerWidth <= 900 ? 140 : 70);
    pw = pin.clientWidth || 1; ph = pin.clientHeight || 1; dpr = Math.min(window.devicePixelRatio || 1, 2);
    sky.width = Math.round(pw * dpr); sky.height = Math.round(ph * dpr);
    P = pin.clientWidth < room * 0.95; W = P ? 600 : 1280; H = P ? 1000 : 720;
    sec.classList.toggle("portrait", P);
    Object.entries(TAGS).forEach(([id, v]) => ($(id).style.top = v[+P] + "px"));
    const s = Math.min(pin.clientWidth / W, room / H);
    $("s3-stage").style.transform = `translate(-50%, -50%) scale(${s})`;
    $("s3-stage").style.top = (innerWidth <= 900 ? (room / 2 + 10) + "px" : "46%");
  }
  // The story follows the scroll position with a short ease (about 0.1 s), so a mouse wheel's
  // 100-pixel steps play as smooth motion instead of jumps of a third of a second.
  let last = -1, queued = false, shown = -1, prev = 0, chapter = -1;
  function frame(now) {
    queued = false;
    if (sec.offsetParent === null) return; // another tab is showing
    const target = timeNow();
    const dt = prev && now ? Math.min(now - prev, 100) : 16;
    prev = now || 0;
    if (reduce.matches || shown < 0 || Math.abs(target - shown) > 6) shown = target; // first frame, or a long jump
    else shown += (target - shown) * (1 - Math.pow(0.82, dt / 16.7));
    if (Math.abs(target - shown) < 0.004) shown = target;
    let t = shown;
    if (reduce.matches) t = CHAPTERS[chapterAt(t)][1];
    $("s3-progress").style.transform = `scaleX(${t / T})`;
    const c = chapterAt(t);
    if (c !== chapter) { chapter = c; navBtns.forEach((b, i) => (i === c ? b.setAttribute("aria-current", "step") : b.removeAttribute("aria-current"))); }
    if (Math.abs(t - last) > 0.001) { render(t); last = t; }
    if (shown !== target) tick(); else prev = 0; // keep easing until it arrives
  }
  function tick() { if (!queued) { queued = true; requestAnimationFrame(frame); } }
  function goTo(i) {
    i = clamp(i, 0, CHAPTERS.length - 1);
    const to = top() + (CHAPTERS[i][1] / T) * span(), from = window.scrollY;
    cancelAnimationFrame(glide);
    if (reduce.matches) return window.scrollTo(0, to);
    // a slow glide (about 2–4 s), so the chapter's animation plays at an easy pace on the way
    const ms = clamp(Math.abs(to - from) / span() * T * 450, 1200, 4000), t0 = performance.now();
    const stepGlide = (now) => {
      const k = clamp((now - t0) / ms);
      window.scrollTo(0, from + (to - from) * ease(k));
      if (k < 1) glide = requestAnimationFrame(stepGlide);
    };
    glide = requestAnimationFrame(stepGlide);
  }
  let glide = 0;
  ["wheel", "touchstart", "keydown"].forEach((ev) => window.addEventListener(ev, (e) => {
    if (ev !== "keydown" || /^(Arrow(Up|Down)|Page(Up|Down)|Home|End| )$/.test(e.key)) cancelAnimationFrame(glide); // the person takes over
  }, { passive: true }));
  const step = (d) => goTo(chapterAt(timeNow() + 0.3) + d);

  $("s3-nav").addEventListener("click", (e) => {
    const b = e.target.closest("[data-s3]"); if (!b) return;
    const v = b.dataset.s3;
    if (v === "prev") step(-1); else if (v === "next") step(1); else goTo(+v);
  });
  // swipe left / right on the stage
  let x0 = null, y0 = 0;
  const pin = $("s3-pin");
  pin.addEventListener("pointerdown", (e) => { if (!e.target.closest("#s3-nav")) { x0 = e.clientX; y0 = e.clientY; } });
  pin.addEventListener("pointerup", (e) => {
    if (x0 === null) return;
    const dx = e.clientX - x0, dy = e.clientY - y0; x0 = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.3) step(dx < 0 ? 1 : -1);
  });
  pin.addEventListener("pointercancel", () => { x0 = null; });
  // ← → keys while the story fills the screen
  document.addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || /input|textarea|select/i.test((e.target.tagName || ""))) return;
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    const r = sec.getBoundingClientRect();
    if (sec.offsetParent === null || r.top > 60 || r.bottom < innerHeight) return;
    e.preventDefault(); step(e.key === "ArrowRight" ? 1 : -1);
  });

  window.addEventListener("scroll", tick, { passive: true });
  window.addEventListener("resize", () => { fit(); last = -1; tick(); });
  window.addEventListener("hashchange", () => setTimeout(() => { fit(); last = -1; shown = -1; tick(); }, 60));
  reduce.addEventListener?.("change", () => { last = -1; tick(); });
  $("s3a-hand").style.transformOrigin = "150px 150px";
  fit(); render(0); tick();
  window.GHA_STORY = { render, goTo, timeNow }; // for the browser test
})();
