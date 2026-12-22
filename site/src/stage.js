/* Directs the movement (src/movement.js) and everything that moves on the page: the opening, the camera flights
 * between pages, the scroll story, the gear train on "How it works", reveals, card tilt and buttons.
 * Nothing here is needed to read or use the site: without WebGL a still picture is shown, with "reduce motion" on
 * nothing moves, and no listener ever blocks scrolling.   Build: npm run build (in site/). */
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
gsap.registerPlugin(ScrollTrigger);

const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const root = document.documentElement, body = document.body;
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
const fine = matchMedia("(hover: hover) and (pointer: fine)").matches;
const phone = () => innerWidth <= 900;
const force = new URLSearchParams(location.search).has("3d"); // draw even on a slow software renderer (for screenshots)
ScrollTrigger.config({ ignoreMobileResize: true });
gsap.ticker.lagSmoothing(0); // a slow phone skips frames; it never makes people wait longer for the text

/* ── where the camera is for each page: [laptop, phone] ──
 * x, y, z camera · tx, ty, tz target · ox, oy place on screen (share of width, height) · turn the watch · open it up */
const base = { x: 0, y: 0, z: 14, tx: 0, ty: 0, tz: 0.4, roll: 0, ox: 0, oy: 0, turn: 0, open: 0, amber: 1, step: 0, inTrain: 0 };
const P = (o) => ({ ...base, ...o });
const POSES = {
  overview: [P({ x: -3.4, y: 1.7, z: 12.8, ox: 0.215, oy: 0.02, turn: 0.1 }), P({ x: -2.6, y: 1.6, z: 17.5, ox: 0.3, oy: 0.22 })],
  how: [P({ x: -5.6, y: -4.4, z: 5.6, tx: 0.2, ty: -0.5, tz: 0.5, ox: 0.2, open: 0.16, amber: 0.8 }), P({ x: -5, y: -4, z: 8.6, tx: 0.3, ty: -0.2, ox: 0.05, oy: 0.2, open: 0.16, amber: 0.8 })],
  try: [P({ x: -4.4, y: -4.6, z: 5, tx: -1.5, ty: -1.5, tz: 0.7, ox: 0.22, open: 0.1, amber: 0.6 }), P({ x: -4, y: -4.4, z: 7.4, tx: -1.4, ty: -1.3, ox: 0.08, oy: 0.2, open: 0.1, amber: 0.6 })],
  evidence: [P({ x: 5.4, y: 4.6, z: 5.4, tx: 0.7, ty: 2.7, tz: 1, ox: 0.2, oy: 0, amber: 1.15 }), P({ x: 4.4, y: 4.6, z: 7.6, tx: 0.7, ty: 2.5, ox: 0.05, oy: 0.2, amber: 1.15 })],
  team: [P({ x: -2.6, y: 2, z: 13.6, turn: Math.PI - 0.35, tz: 0, ox: 0.24, oy: -0.05 }), P({ x: -2, y: 2, z: 18, turn: Math.PI - 0.35, tz: 0, ox: 0.12, oy: 0.2 })],
  login: [P({ x: 3.6, y: -2.4, z: 11.5, ox: -0.27, turn: -0.12 }), P({ x: 2, y: 1.4, z: 17, oy: 0.36 })],
};
const CHAPTERS = [ // the scroll story
  [P({ z: 15.6, oy: 0.1 }), P({ z: 24, oy: 0.16 })],
  [P({ x: -11.4, y: 2.4, z: 11.6, tz: 0.9, open: 1, oy: 0.02, ox: 0.02 }), P({ x: -14, y: 3.4, z: 19, tz: 0.9, open: 1, oy: 0.27, ox: 0.03 })],
  [P({ x: -4.6, y: -4.8, z: 5.4, tx: -1.3, ty: -1.4, tz: 0.8, open: 0.2, amber: 0.7 }), P({ x: -4.4, y: -4.8, z: 9, tx: -1.2, ty: -1.2, open: 0.2, amber: 0.7 })],
  [P({ x: 3.4, y: 6.2, z: 5.4, tx: 0.5, ty: 2.5, tz: 1.1, roll: 0.1, amber: 1.2 }), P({ x: 2.6, y: 6, z: 9, tx: 0.5, ty: 2.2, amber: 1.2 })],
  [P({ z: 14.6, oy: 0.1, amber: 1.5 }), P({ z: 23, oy: 0.16, amber: 1.5 })],
];
const pick = (pair) => pair[phone() ? 1 : 0];

/* ── the 3D scene: loaded after the page is readable, drawn only while a see-through part of the page is visible ── */
const stage = $("#stage"), canvas = $("#stage canvas");
let mv = null, running = false, raf = 0, last = 0, goal = P({}), pageName = body.dataset.view || body.dataset.pose || "overview";
const windows = new Set(); // see-through sections on screen now
const lite = !fine || phone() || (navigator.deviceMemory || 8) <= 4 || (navigator.hardwareConcurrency || 8) <= 4;
let ratio = Math.min(devicePixelRatio || 1, lite ? 1.5 : 2), slow = 0, seen = 0;
const cur = { ...pick(POSES[pageName] || POSES.overview) };

function size() {
  if (!mv) return;
  const w = stage.clientWidth, h = stage.clientHeight, cap = lite ? 1.1e6 : 3.6e6;
  mv.resize(w, h, Math.min(ratio, Math.sqrt(cap / (w * h))));
}
function tick(now) {
  if (!running) return;
  raf = requestAnimationFrame(tick);
  const dt = last ? (now - last) / 1000 : 0.016; last = now;
  // follow the goal smoothly, so scroll, page change and pointer all blend into one movement
  const k = 1 - Math.exp(-Math.min(dt, 0.1) * 5.2);
  for (const n in cur) cur[n] += (goal[n] - cur[n]) * k;
  Object.assign(mv.state, cur);
  mv.frame(Math.min(dt, 0.06));
  // too slow for this device? draw fewer pixels
  if (++seen > 20 && !force) { slow = slow * 0.95 + dt * 1000 * 0.05; if (slow > (lite ? 30 : 19) && ratio > 0.75 && seen > 70) { ratio = Math.max(0.75, ratio * 0.8); size(); seen = 0; slow = 0; } }
}
function wake() {
  const want = Boolean(mv) && windows.size > 0 && !document.hidden && !body.classList.contains("app-max") && !reduce;
  if (want === running) return;
  running = want; last = 0; cancelAnimationFrame(raf);
  if (running) raf = requestAnimationFrame(tick);
}
function still() { if (!mv) return; Object.assign(cur, goal); Object.assign(mv.state, goal); mv.frame(0.016, true); }
async function load3d() {
  try {
    const probe = document.createElement("canvas").getContext("webgl2", { failIfMajorPerformanceCaveat: !force });
    if (!probe) return root.classList.add("no-3d"); // nothing to draw with: don't even download the scene
    probe.getExtension("WEBGL_lose_context")?.loseContext();
    const { createMovement } = await import("./movement.bundle.js");
    if (document.fonts) await Promise.race([document.fonts.load('600 20px "Inter"'), new Promise((r) => setTimeout(r, 1200))]);
    mv = createMovement(canvas, { lite, force });
    canvas.addEventListener("webglcontextlost", () => { running = false; cancelAnimationFrame(raf); mv = null; root.classList.remove("has-3d"); });
    size(); Object.assign(cur, goal); still();
    root.classList.add("has-3d"); // the still picture fades out
    wake();
  } catch (e) { root.classList.add("no-3d"); /* no WebGL, or only a slow software one: the still picture stays */ }
}
if (stage) {
  goal = pick(POSES[pageName] || POSES.overview);
  const io = new IntersectionObserver((es) => { es.forEach((e) => (e.isIntersecting ? windows.add(e.target) : windows.delete(e.target))); wake(); }, { rootMargin: "40px" });
  $$("[data-window]").forEach((w) => io.observe(w));
  document.addEventListener("visibilitychange", wake);
  new MutationObserver(wake).observe(body, { attributes: true, attributeFilter: ["class"] });
  let rw = innerWidth;
  addEventListener("resize", () => { if (innerWidth !== rw || !lite) { rw = innerWidth; size(); direct(); if (reduce) still(); } }, { passive: true });
  if (!reduce) {
    addEventListener("pointermove", (e) => { if (mv) { mv.push.tx = (e.clientX / innerWidth) * 2 - 1; mv.push.ty = (e.clientY / innerHeight) * 2 - 1; } }, { passive: true });
    let sy = scrollY;
    addEventListener("scroll", () => { if (mv) mv.push.spin = Math.min(26, mv.push.spin + Math.abs(scrollY - sy) * 0.05); sy = scrollY; }, { passive: true });
  }
  const start = () => (window.requestIdleCallback ? requestIdleCallback(load3d, { timeout: 1200 }) : setTimeout(load3d, 200));
  document.readyState === "complete" ? start() : addEventListener("load", start, { once: true });
}

/* ── who decides the camera: the story and the gear train while they are on screen, else the page ── */
const mix = (a, b, t) => { const o = {}; for (const k in base) o[k] = a[k] + (b[k] - a[k]) * t; return o; };
const ease = gsap.parseEase("power2.inOut");
let story = null, train = null; // {on, t}
function direct() {
  if (story && story.on) {
    const t = Math.max(0, Math.min(4, story.t)), i = Math.min(3, Math.floor(t)), f = ease(Math.max(0, Math.min(1, (t - i - 0.55) / 0.45)));
    goal = mix(pick(CHAPTERS[i]), pick(CHAPTERS[i + 1]), f);
  } else if (train && train.on) {
    goal = P(phone() ? { inTrain: 1, step: train.t, x: -1.6, y: -2.4, z: 10.5, tz: 0, oy: 0.2 } : { inTrain: 1, step: train.t, x: -2.6, y: -3.2, z: 7.6, tz: 0, ox: 0.2 });
  } else goal = pick(POSES[pageName] || POSES.overview);
  if (reduce) still();
}

/* ── changing page: a watch hand sweeps the new page in while the camera flies ── */
window.GHA_SWAP = (swap) => {
  if (reduce || !document.startViewTransition || document.hidden) return swap();
  document.startViewTransition(swap).finished.catch(() => {});
};
new MutationObserver(() => {
  if (body.dataset.view === pageName) return;
  pageName = body.dataset.view; story && (story.on = false); train && (train.on = false);
  direct(); requestAnimationFrame(() => { ScrollTrigger.refresh(); reveal(); });
}).observe(body, { attributes: true, attributeFilter: ["data-view"] });

/* ── the opening: once per visit, short, and never in the way of "Call 1930" ── */
const loader = $("#loader");
if (loader && root.classList.contains("booting")) {
  try { sessionStorage.setItem("gha-opened", "1"); } catch (e) { /* private mode */ }
  gsap.timeline({ onComplete() { root.classList.remove("booting"); loader.remove(); } })
    .fromTo("#loader .ld-arc", { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 0.85, ease: "power2.inOut" }, 0.05)
    .fromTo("#loader .ld-hand", { rotation: 0 }, { rotation: 390, svgOrigin: "100 100", duration: 0.85, ease: "power2.inOut" }, 0.05)
    .to("#loader .ld-mark", { scale: 5, opacity: 0, duration: 0.55, ease: "power3.in" }, 0.9)
    .to(loader, { "--hole": "150%", duration: 0.6, ease: "power2.in" }, 0.95);
} else if (loader) loader.remove();

/* ── reveals: headings are wiped in from the left like a sweeping hand; cards swing down onto the page like plates being seated ── */
const done = new WeakSet();
function reveal() {
  if (reduce) return;
  $$(".page-head > *, .page .h3, .hero-inner > *:not(.cta-row)" /* "Call 1930" can be tapped from the first moment */).forEach((el) => {
    if (done.has(el) || !el.offsetParent) return; done.add(el);
    if (el.closest(".hero-inner") && !root.classList.contains("booting")) return; // already on screen and readable: leave it
    const hero = el.closest(".hero-inner, .page-head"), i = [...el.parentElement.children].indexOf(el);
    gsap.fromTo(el, { clipPath: "inset(-20% 100% -30% -2%)" }, { clipPath: "inset(-20% -4% -30% -2%)", duration: 0.7, delay: hero ? 0.05 * i + (root.classList.contains("booting") ? 0.95 : 0) : 0, ease: "power3.inOut", clearProps: "clipPath", scrollTrigger: hero ? undefined : { trigger: el, start: "top 90%" } });
  });
  $$(".three-col, .metrics, .members, .screens, .samples, .run-grid").forEach((g) => {
    if (done.has(g) || !g.offsetParent) return; done.add(g);
    gsap.fromTo(g.children, { rotateX: -26, y: 44, opacity: 0.001, transformPerspective: 900, transformOrigin: "50% 0%" }, { rotateX: 0, y: 0, opacity: 1, duration: 0.6, stagger: 0.05, ease: "power3.out", clearProps: "transform,opacity", scrollTrigger: { trigger: g, start: "top 94%" } });
  });
}
reveal();

/* ── the story: five chapters, pinned while the page scrolls ── */
const sec = $("#story3d");
if (sec && !reduce) {
  sec.classList.add("live");
  const ch = $$(".ch", sec), nav = $$("#s3-nav [data-s3]").filter((b) => /^\d$/.test(b.dataset.s3)), N = ch.length;
  gsap.set(ch.slice(1), { autoAlpha: 0 });
  const tl = gsap.timeline({ paused: true, defaults: { ease: "power2.out" } });
  // each chapter owns one unit: parts arrive, hold, then pass the camera
  ch.forEach((c, i) => {
    const parts = $$("[data-part]", c), at = i;
    if (i) tl.set(c, { autoAlpha: 1 }, at - 0.16);
    parts.forEach((p, j) => {
      const from = { left: { x: -110, rotateY: 32 }, right: { x: 110, rotateY: -32 }, up: { y: 110, rotateX: -40 }, deep: { z: -700, rotateX: 14 } }[p.dataset.part || "up"];
      if (i) tl.fromTo(p, { opacity: 0, x: 0, y: 0, z: 0, rotateX: 0, rotateY: 0, ...from }, { opacity: 1, x: 0, y: 0, z: 0, rotateX: 0, rotateY: 0, duration: 0.2 }, at - 0.13 + j * (0.26 / Math.max(3, parts.length)));
    });
    if (i < N - 1) { tl.to(parts, { opacity: 0, z: 130, duration: 0.09, ease: "power1.in" }, at + 0.7); tl.set(c, { autoAlpha: 0 }, at + 0.86); }
  });
  tl.to({}, { duration: 0.01 }, N - 1 + 0.35);
  const total = tl.duration();
  let chap = -1;
  story = { on: false, t: 0 };
  const st = ScrollTrigger.create({
    trigger: sec, start: "top top", end: "bottom bottom", scrub: 0.5, animation: tl,
    onToggle(self) { story.on = self.isActive || (self.progress === 1 && sec.getBoundingClientRect().bottom > innerHeight * 0.3); direct(); },
    onUpdate(self) {
      story.on = true; story.t = self.progress * total; direct();
      const c = Math.min(N - 1, Math.floor(story.t + 0.16));
      if (c !== chap) { chap = c; nav.forEach((b, i) => (i === c ? b.setAttribute("aria-current", "step") : b.removeAttribute("aria-current"))); }
      root.style.setProperty("--story", self.progress);
    },
  });
  nav[0].setAttribute("aria-current", "step");
  const goTo = (i) => {
    i = Math.max(0, Math.min(N - 1, i));
    const o = { y: scrollY }, to = st.start + ((i + (i ? 0.34 : 0.1)) / total) * (st.end - st.start);
    glide = gsap.to(o, { y: to, duration: Math.min(2.4, 0.9 + Math.abs(to - scrollY) / 2600), ease: "power2.inOut", overwrite: true, onUpdate: () => scrollTo({ top: o.y, behavior: "instant" }) });
  };
  let glide = null;
  const stop = () => glide && glide.kill(); // the person takes over
  addEventListener("wheel", stop, { passive: true }); addEventListener("touchstart", stop, { passive: true });
  const step = (d) => goTo(Math.max(0, chap) + d);
  $("#s3-nav").addEventListener("click", (e) => { const b = e.target.closest("[data-s3]"); if (!b) return; const v = b.dataset.s3; v === "prev" ? step(-1) : v === "next" ? step(1) : goTo(+v); });
  const pin = $("#s3-pin"); let x0 = null, y0 = 0; // swipe left or right; up and down always scrolls
  pin.addEventListener("pointerdown", (e) => { if (!e.target.closest("#s3-nav")) { x0 = e.clientX; y0 = e.clientY; } }, { passive: true });
  pin.addEventListener("pointerup", (e) => { if (x0 === null) return; const dx = e.clientX - x0, dy = e.clientY - y0; x0 = null; if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.3) step(dx < 0 ? 1 : -1); }, { passive: true });
  pin.addEventListener("pointercancel", () => { x0 = null; });
  document.addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || /input|textarea|select/i.test(e.target.tagName || "") || !/^Arrow(Left|Right)$/.test(e.key) || !st.isActive) return;
    e.preventDefault(); step(e.key === "ArrowRight" ? 1 : -1);
  });
}

/* ── "How it works": the wheel of the step you are reading comes forward ── */
const flow = $("#flow");
if (flow) {
  const nodes = $$(".node", flow);
  train = { on: false, t: 0 };
  ScrollTrigger.create({ trigger: ".train", start: "top 55%", end: "bottom 45%", onToggle(s) { train.on = s.isActive; direct(); } });
  ScrollTrigger.create({
    trigger: flow, start: "top 60%", end: "bottom 60%",
    onUpdate() {
      const mid = innerHeight * (phone() ? 0.72 : 0.5), c = nodes.map((n) => { const r = n.getBoundingClientRect(); return r.top + r.height / 2; });
      let t = 0; for (let i = 0; i < c.length - 1; i++) if (mid > c[i]) t = i + Math.min(1, (mid - c[i]) / (c[i + 1] - c[i]));
      const near = Math.round(t); // rest on a wheel, move between them
      train.t = near + Math.sign(t - near) * Math.pow(Math.abs(t - near) * 2, 3) / 2;
      nodes.forEach((n, i) => n.classList.toggle("here", i === near));
      direct();
    },
  });
}

/* ── cards tilt and catch the light under the pointer; buttons lean towards it ── */
if (fine && !reduce) {
  document.addEventListener("pointermove", (e) => {
    const b = e.target.closest?.(".btn, .card, .metric, .members li, .doc-lite, .sample"); if (!b) return;
    const r = b.getBoundingClientRect(); b.style.setProperty("--mx", `${e.clientX - r.left}px`); b.style.setProperty("--my", `${e.clientY - r.top}px`);
    if (b.dataset.lean) return; b.dataset.lean = "1";
    const button = b.matches(".btn"), box = b.matches(".metric, .members li, .sample");
    if (!button && !box) return;
    const o = { duration: 0.45, ease: "power3.out" };
    const tx = gsap.quickTo(b, button ? "x" : "rotateY", o), ty = gsap.quickTo(b, button ? "y" : "rotateX", o);
    if (box) gsap.set(b, { transformPerspective: 900 });
    b.addEventListener("pointermove", (v) => { const q = b.getBoundingClientRect(), dx = (v.clientX - q.left) / q.width - 0.5, dy = (v.clientY - q.top) / q.height - 0.5; button ? (tx(dx * 9), ty(dy * 7)) : (tx(dx * 9), ty(-dy * 8)); });
    b.addEventListener("pointerleave", () => { tx(0); ty(0); });
  }, { passive: true });
}

/* the bar turns solid once there is something under it; layouts are measured again when they change */
const bar = $(".topbar");
if (bar) { const f = () => bar.classList.toggle("stuck", scrollY > 24); addEventListener("scroll", f, { passive: true }); f(); }
document.fonts && document.fonts.ready.then(() => ScrollTrigger.refresh());
addEventListener("load", () => ScrollTrigger.refresh());
if (window.ResizeObserver) { let h = 0; new ResizeObserver(() => { const n = document.documentElement.scrollHeight; if (Math.abs(n - h) > 60) { h = n; ScrollTrigger.refresh(); } }).observe($("main") || body); }
window.GHA_3D = { get on() { return Boolean(mv); }, info: () => mv && { ...mv.info(), ratio, lite }, snap() { direct(); if (mv) still(); } }; // for tests and screenshots
