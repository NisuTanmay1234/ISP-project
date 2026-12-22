/* The movement: a mechanical watch built entirely in code (no 3D files to download).
 * The golden hour is the lit amber sector from 12 to 1. A gold coin rolls through it and is stopped by a lever.
 * js/stage.bundle.js (src/stage.js) decides where the camera is; this file only builds and draws.
 * Build: npm run build (in site/). */
import * as THREE from "three";

const TAU = Math.PI * 2, rad = (d) => (d * Math.PI) / 180;
const polar = (r, deg) => [Math.sin(rad(deg)) * r, Math.cos(rad(deg)) * r]; // 0° = 12 o'clock, clockwise

export function createMovement(canvas, { lite = false, force = false } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, failIfMajorPerformanceCaveat: !force, powerPreference: "high-performance" });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.08;
  renderer.shadowMap.enabled = !lite;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 120);
  const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());

  /* ── light: a low sun on one side, evening sky on the other ── */
  scene.environment = lightTent(renderer);
  scene.environmentIntensity = 0.95;
  const sun = new THREE.DirectionalLight(0xe9f1ff, 3.4);
  sun.position.set(6, 5, 9);
  if (!lite) {
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    Object.assign(sun.shadow.camera, { left: -5.4, right: 5.4, top: 5.4, bottom: -5.4, near: 1, far: 26 });
    sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.02; sun.shadow.radius = 5;
  }
  const sky = new THREE.DirectionalLight(0x7d95ff, 1.5);
  sky.position.set(-8, 3, 4);
  const lamp = new THREE.PointLight(0x40eaee, 26, 7, 1.8); // the amber sector lights the parts next to it
  scene.add(sun, sun.target, sky);

  /* ── materials ── */
  const std = (o) => new THREE.MeshStandardMaterial(o);
  const M = {
    gilt: std({ color: 0x5cd5e2, metalness: 1, roughness: 0.27 }),
    giltBrushed: std({ color: 0x4abacd, metalness: 1, roughness: 0.42, roughnessMap: radialBrush(maxAniso) }),
    rose: std({ color: 0x369ab5, metalness: 1, roughness: 0.3 }),
    steel: std({ color: 0xc9ced8, metalness: 1, roughness: 0.2 }),
    striped: std({ color: 0xbfc6d4, metalness: 1, roughness: 0.34, bumpMap: geneva(maxAniso), bumpScale: 1.1 }),
    blued: std({ color: 0x2338a8, metalness: 1, roughness: 0.2 }),
    plate: std({ color: 0x39436b, metalness: 0.95, roughness: 0.48, bumpMap: perlage(maxAniso), bumpScale: 1.2 }),
    case: std({ color: 0xb9bfcc, metalness: 1, roughness: 0.16 }),
    ruby: new THREE.MeshPhysicalMaterial({ color: 0xc0123c, roughness: 0.06, metalness: 0, clearcoat: 1, emissive: 0x5a0018, emissiveIntensity: 0.55 }),
    teal: new THREE.MeshPhysicalMaterial({ color: 0x0f8f80, roughness: 0.1, metalness: 0, clearcoat: 1, emissive: 0x04574c, emissiveIntensity: 0.6 }),
    capTeal: std({ color: 0x0b6e62, metalness: 0.1, roughness: 0.55 }), capBlue: std({ color: 0x1b2c8c, metalness: 0.1, roughness: 0.55 }),
    amber: new THREE.MeshStandardMaterial({ color: 0x19acbc, emissive: 0x16deeb, emissiveIntensity: 0.62, roughness: 0.55, envMapIntensity: 0.35, transparent: true, opacity: 0.92 }),
  };

  const cast = (m, on = true) => { m.castShadow = on && !lite; m.receiveShadow = !lite; return m; };
  const mesh = (g, m) => cast(new THREE.Mesh(g, m));
  const layers = []; // [group, z closed, z opened]
  const layer = (parent, z0, z1) => { const g = new THREE.Group(); g.position.z = z0; parent.add(g); layers.push([g, z0, z1]); return g; };
  const Q = lite ? 0.55 : 1;

  /* ── the watch ── */
  const watch = new THREE.Group();
  scene.add(watch);

  // main plate, pierced so light comes through
  const plate = layer(watch, -0.35, -3.1);
  {
    const s = new THREE.Shape(); s.absarc(0, 0, 3.55, 0, TAU);
    [[-1.53, 0.89, 0.62], [1.47, -1.03, 0.5], [-1.75, -1.6, 0.66], [2.2, 1.5, 0.45], [0.2, 2.5, 0.38]].forEach(([x, y, r]) => { const h = new THREE.Path(); h.absarc(x, y, r, 0, TAU, true); s.holes.push(h); });
    const p = mesh(extrude(s, 0.16, 0.03, Math.round(90 * Q)), M.plate);
    plate.add(p);
    ring(plate, [[2.95, 45], [2.95, 135], [2.95, 225], [2.95, 315]], 0.19, 0.13);
  }
  // back of the plate: a rotor, so the watch is worth turning over
  const back = layer(watch, -0.62, -4.6);
  const rotor = new THREE.Group(); back.add(rotor);
  {
    const s = sector(0.0, 3.3, 95, 265);
    const w = sector(2.55, 3.3, 95, 265);
    rotor.add(mesh(extrude(s, 0.05, 0.02, 48), M.striped));
    const rim = mesh(extrude(w, 0.18, 0.03, 48), M.gilt); rim.position.z = -0.16; rotor.add(rim);
    const hub = mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.24, 40), M.steel); hub.rotation.x = Math.PI / 2; hub.position.z = -0.05; rotor.add(hub);
    const j = mesh(new THREE.SphereGeometry(0.2, 24, 12), M.ruby); j.scale.z = 0.4; j.position.z = -0.18; rotor.add(j);
  }

  // going train: [name, x, y, wheel radius, teeth, pinion radius, spokes, z, z open, material]
  const wheels = {};
  [
    ["barrel", -1.53, 0.885, 1.35, 66, 0.3, 0, 0.0, -1.9, M.giltBrushed],
    ["centre", 0, 0, 1.5, 74, 0.42, 5, 0.22, -1.0, M.gilt],
    ["third", 1.474, -1.032, 1.05, 60, 0.3, 5, 0.4, -0.35, M.rose],
    ["fourth", 0.734, -2.089, 0.9, 54, 0.24, 4, 0.1, 0.2, M.gilt],
  ].forEach(([n, x, y, r, t, p, sp, z0, z1, mat]) => {
    const g = layer(watch, z0, z1); g.position.x = x; g.position.y = y;
    const spin = wheel(r, t, sp, p, mat); g.add(spin); wheels[n] = spin;
  });
  // mainspring seen in the barrel
  {
    const pts = []; for (let i = 0; i <= 260; i++) { const a = (i / 260) * TAU * 6, r = 0.3 + (i / 260) * 0.8; pts.push(new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r, 0.14)); }
    wheels.barrel.add(mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), Math.round(420 * Q), 0.022, 5), M.blued));
  }
  // escape wheel
  const escape = layer(watch, 0.3, 0.75); escape.position.set(-0.349, -2.28, 0.3);
  const escapeWheel = new THREE.Group(); escape.add(escapeWheel);
  {
    const s = new THREE.Shape(), N = 15;
    for (let i = 0; i < N; i++) {
      const a = (i / N) * TAU, b = ((i + 0.62) / N) * TAU, c = ((i + 0.98) / N) * TAU;
      const f = i ? "lineTo" : "moveTo";
      s[f](Math.cos(a) * 0.62, Math.sin(a) * 0.62); s.lineTo(Math.cos(b) * 0.42, Math.sin(b) * 0.42); s.lineTo(Math.cos(c) * 0.44, Math.sin(c) * 0.44);
    }
    spokes(s, 0.1, 0.34, 4, 0.07);
    escapeWheel.add(mesh(extrude(s, 0.05, 0.012, 24), M.steel), axle(0.05, 0.5, M.steel));
  }
  // balance wheel with its hairspring: the part that beats
  const balance = layer(watch, 0.62, 1.7); balance.position.set(-1.75, -1.6, 0.62);
  const balanceWheel = new THREE.Group(); balance.add(balanceWheel);
  let hair;
  {
    const rim = new THREE.Shape(); rim.absarc(0, 0, 1.05, 0, TAU); const h = new THREE.Path(); h.absarc(0, 0, 0.92, 0, TAU, true); rim.holes.push(h);
    balanceWheel.add(mesh(extrude(rim, 0.14, 0.025, Math.round(72 * Q)), M.gilt));
    [0, 60, 120].forEach((d) => { const b = mesh(new THREE.BoxGeometry(1.88, 0.09, 0.05), M.gilt); b.rotation.z = rad(d); b.position.z = 0.07; balanceWheel.add(b); });
    const screws = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.055, 0.055, 0.11, 12), M.blued, 14), m = new THREE.Matrix4(), q = new THREE.Quaternion();
    for (let i = 0; i < 14; i++) { const a = (i / 14) * TAU + 0.2; q.setFromAxisAngle(new THREE.Vector3(0, 0, 1), a - Math.PI / 2); m.compose(new THREE.Vector3(Math.cos(a) * 1.11, Math.sin(a) * 1.11, 0.07), q, new THREE.Vector3(1, 1, 1)); screws.setMatrixAt(i, m); }
    balanceWheel.add(cast(screws), axle(0.06, 0.8, M.steel));
    const pts = []; for (let i = 0; i <= 300; i++) { const a = (i / 300) * TAU * 7, r = 0.12 + (i / 300) * 0.5; pts.push(new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r, 0)); }
    hair = mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), Math.round(520 * Q), 0.012, 4), M.blued); hair.position.z = 0.26; balance.add(hair);
  }

  // finger bridges, each ending on a ruby
  const bridges = layer(watch, 0.86, 2.5);
  [
    [0, 0, 62, 0.34, 0.27], [1.474, -1.032, 118, 0.29, 0.22], [0.734, -2.089, 158, 0.27, 0.2], [-1.53, 0.885, 300, 0.36, 0.27], [-1.75, -1.6, 232, 0.33, 0.24],
  ].forEach(([x, y, deg, w, jr], i) => {
    const [ex, ey] = polar(2.78, deg);
    const f = mesh(extrude(finger(x, y, ex, ey, w), 0.13, 0.035, Math.round(28 * Q)), M.striped); f.position.z = i * 0.006; bridges.add(f);
    jewel(bridges, x, y, 0.17, jr);
    screw(bridges, ex, ey, 0.17, 0.16);
  });

  // chapter ring: 60 minutes on blue enamel, with the first hour cut out and lit
  const dial = layer(watch, 1.02, 3.5);
  {
    const s = sector(2.98, 3.92, 31.2, 358.8);
    const g = new THREE.ShapeGeometry(s, Math.round(160 * Q));
    planarUV(g, 3.92);
    const face = cast(new THREE.Mesh(g, new THREE.MeshPhysicalMaterial({ map: dialTexture(lite ? 1024 : 2048, maxAniso), roughness: 0.32, metalness: 0.1, clearcoat: 1, clearcoatRoughness: 0.08 })), true);
    face.position.z = 0.09; dial.add(face);
    const body = mesh(extrude(s, 0.05, 0.02, Math.round(140 * Q)), M.steel); body.position.z = 0.01; dial.add(body);
    // applied hour markers
    const mk = new THREE.InstancedMesh(new THREE.BoxGeometry(0.1, 0.44, 0.09), M.gilt, 10), m = new THREE.Matrix4(), q = new THREE.Quaternion();
    for (let i = 0; i < 10; i++) { const d = (i + 2) * 30, [x, y] = polar(3.28, d); q.setFromAxisAngle(new THREE.Vector3(0, 0, 1), -rad(d)); m.compose(new THREE.Vector3(x, y, 0.14), q, new THREE.Vector3(1, 1, 1)); mk.setMatrixAt(i, m); }
    dial.add(cast(mk));
  }
  const amber = new THREE.Mesh(extrude(sector(2.98, 3.92, 1, 29), 0.12, 0.03, 32), M.amber);
  amber.position.z = 0.02; dial.add(amber);
  { const [x, y] = polar(3.2, 15); lamp.position.set(x * 0.86, y * 0.86, 0.9); dial.add(lamp); }
  const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture(), blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, opacity: 0.5 }));
  { const [x, y] = polar(3.4, 15); glow.position.set(x, y, 0.35); glow.scale.set(5.2, 5.2, 1); dial.add(glow); }

  // the money: a gold coin rolls through the first hour until the lever drops
  const coinPivot = new THREE.Group(); dial.add(coinPivot);
  const coin = new THREE.Group(); coin.position.set(0, 2.62, 0.34); coinPivot.add(coin);
  {
    const [top, bump] = coinTexture(maxAniso);
    const c = mesh(new THREE.CylinderGeometry(0.4, 0.4, 0.09, Math.round(64 * Q)), [M.gilt, std({ color: 0xcef3fb, metalness: 1, roughness: 0.3, map: top, bumpMap: bump, bumpScale: 2 }), M.gilt]);
    c.rotation.x = Math.PI / 2; coin.add(c);
  }
  const lever = new THREE.Group(); { const [x, y] = polar(3.02, 41); lever.position.set(x, y, 0.3); } dial.add(lever);
  {
    const l = mesh(extrude(finger(0, 0, -0.18, -1.02, 0.13), 0.07, 0.025, 20), M.blued); lever.add(l); screw(lever, 0, 0, 0.1, 0.11);
    const p = mesh(new THREE.BoxGeometry(0.26, 0.12, 0.13), M.ruby); p.position.set(-0.2, -1.02, 0.05); lever.add(p);
  }

  // hands
  const hands = layer(watch, 1.42, 4.5);
  const minute = new THREE.Group(), hour = new THREE.Group(), second = new THREE.Group();
  hands.add(hour, minute, second);
  hour.add(mesh(extrude(leaf(1.75, 0.2), 0.03, 0.012, 24), M.blued));
  { const h = mesh(extrude(leaf(2.75, 0.15), 0.03, 0.012, 24), M.blued); h.position.z = 0.08; minute.add(h); }
  { const b = mesh(new THREE.BoxGeometry(0.03, 3.9, 0.02), M.gilt); b.position.set(0, 1.05, 0.18); second.add(b); const cap = mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.2, 32), M.gilt); cap.rotation.x = Math.PI / 2; cap.position.z = 0.12; second.add(cap); }
  hour.rotation.z = -rad(12);

  // case: bezel, coin edge, crown, crystal
  const shell = layer(watch, 0, 0);
  {
    const prof = [[3.98, -0.55], [4.3, -0.6], [4.52, -0.34], [4.52, 0.62], [4.4, 1.02], [4.2, 1.2], [4.02, 1.2], [3.96, 1.08]].map(([x, y]) => new THREE.Vector2(x, y));
    const b = mesh(new THREE.LatheGeometry(new THREE.SplineCurve(prof).getPoints(lite ? 20 : 40), Math.round(180 * Q)), M.case); b.rotation.x = Math.PI / 2; b.castShadow = false; shell.add(b);
    const wall = mesh(new THREE.CylinderGeometry(3.97, 3.97, 1.7, Math.round(120 * Q), 1, true), std({ color: 0x4a5474, metalness: 1, roughness: 0.35, side: THREE.BackSide })); wall.rotation.x = Math.PI / 2; wall.position.z = 0.27; wall.castShadow = false; shell.add(wall);
    const n = lite ? 90 : 160, k = new THREE.InstancedMesh(new THREE.BoxGeometry(0.05, 0.09, 0.62), M.case, n), m = new THREE.Matrix4(), q = new THREE.Quaternion();
    for (let i = 0; i < n; i++) { const a = (i / n) * TAU; q.setFromAxisAngle(new THREE.Vector3(0, 0, 1), a - Math.PI / 2); m.compose(new THREE.Vector3(Math.cos(a) * 4.52, Math.sin(a) * 4.52, 0.14), q, new THREE.Vector3(1, 1, 1)); k.setMatrixAt(i, m); }
    shell.add(k);
    const crown = mesh(new THREE.CylinderGeometry(0.46, 0.5, 0.56, 28), M.gilt); crown.rotation.z = Math.PI / 2; crown.position.set(4.98, 0, 0.2); shell.add(crown);
    const flute = new THREE.InstancedMesh(new THREE.BoxGeometry(0.5, 0.05, 0.08), M.gilt, 28);
    for (let i = 0; i < 28; i++) { const a = (i / 28) * TAU; q.setFromAxisAngle(new THREE.Vector3(1, 0, 0), a); m.compose(new THREE.Vector3(4.99, Math.cos(a) * 0.49, 0.2 + Math.sin(a) * 0.49), q, new THREE.Vector3(1, 1, 1)); flute.setMatrixAt(i, m); }
    shell.add(flute);
  }
  const crystal = layer(watch, 1.12, 6);
  {
    const g = new THREE.SphereGeometry(9, 64, 12, 0, TAU, 0, Math.asin(4.0 / 9));
    const c = new THREE.Mesh(g, new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.02, metalness: 0, transparent: true, opacity: 0.07, envMapIntensity: 1.6, depthWrite: false }));
    c.rotation.x = Math.PI / 2; c.position.z = -Math.sqrt(81 - 16); crystal.add(c);
  }

  /* ── eight wheels in a row: one for each step of "How it works" ── */
  const train = new THREE.Group(); train.position.set(40, 0, 0); scene.add(train);
  const steps = [];
  {
    const human = [1, 4, 7], R = [1.25, 1.55, 1.3, 1.6, 1.25, 1.7, 1.35, 1.6], bend = [0, -38, 34, -40, 36, -34, 40, -30];
    let x = 0, y = 0;
    R.forEach((r, i) => {
      if (i) { const d = R[i - 1] + r - 0.03, a = rad(bend[i]); x += Math.cos(a) * d; y += Math.sin(a) * d; }
      const teeth = Math.round(r * 26), g = new THREE.Group(); g.position.set(x, y, 0); train.add(g);
      const mat = (human.includes(i + 1) ? M.steel : i === 7 ? M.rose : M.gilt).clone();
      const s = wheel(r, teeth, 5, 0.34, mat, true); g.add(s);
      const cap = mesh(new THREE.CylinderGeometry(0.44, 0.44, 0.16, 40), human.includes(i + 1) ? M.capTeal : M.capBlue); cap.rotation.x = Math.PI / 2; cap.position.z = 0.24; g.add(cap);
      const num = new THREE.Mesh(new THREE.CircleGeometry(0.4, 32), new THREE.MeshBasicMaterial({ map: numeral(i + 1, maxAniso), transparent: true })); num.position.z = 0.335; g.add(num);
      const lift = new THREE.Mesh(new THREE.TorusGeometry(r + 0.13, 0.03, 10, 90), new THREE.MeshBasicMaterial({ color: 0x75f3ef, transparent: true, opacity: 0 })); lift.position.z = 0.05; g.add(lift);
      steps.push({ g, s, r, x, y, mat, lift, dir: i % 2 ? 1 : -1, on: 0 });
    });
    const bar = mesh(extrude(finger(-2, -3.1, x + 2, y - 3.1, 0.5), 0.14, 0.04, 20), M.striped); bar.position.z = -0.7; train.add(bar);
    const p = new THREE.Mesh(new THREE.PlaneGeometry(60, 30), new THREE.ShadowMaterial({ opacity: 0.4 })); p.position.set(x / 2, 0, -0.75); p.receiveShadow = !lite; if (!lite) train.add(p);
  }

  /* dust in the light */
  const dustN = lite ? 90 : 240, dp = new Float32Array(dustN * 3);
  for (let i = 0; i < dustN; i++) { dp[i * 3] = (Math.random() - 0.5) * 18; dp[i * 3 + 1] = (Math.random() - 0.5) * 12; dp[i * 3 + 2] = Math.random() * 9; }
  const dg = new THREE.BufferGeometry(); dg.setAttribute("position", new THREE.BufferAttribute(dp, 3));
  const dust = new THREE.Points(dg, new THREE.PointsMaterial({ color: 0xa9f7f8, size: 0.05, map: glowTexture(), transparent: true, opacity: 0.55, depthWrite: false, blending: THREE.AdditiveBlending }));
  scene.add(dust);

  /* ── state the page animates ── */
  const state = {
    x: 0, y: 0, z: 14, tx: 0, ty: 0, tz: 0.4, roll: 0, // camera and what it looks at
    ox: 0, oy: 0, // where the subject sits on screen: 0.2 = a fifth of the width to the right
    turn: 0, open: 0, amber: 1, step: 0, inTrain: 0,
  };
  const push = { x: 0, y: 0, tx: 0, ty: 0, spin: 0 }; // pointer and scroll, eased
  let W = 1, H = 1, time = 0, spinT = 0;

  function resize(w, h, ratio) {
    W = Math.max(1, w); H = Math.max(1, h);
    renderer.setPixelRatio(ratio);
    renderer.setSize(W, H, false);
    camera.aspect = W / H;
  }
  function frame(dt, still) {
    time += dt;
    const k = 1 - Math.pow(0.001, dt);
    push.x += (push.tx - push.x) * k; push.y += (push.ty - push.y) * k;
    push.spin *= Math.pow(0.12, dt);
    spinT += dt * (1 + push.spin);
    const t = still ? 3.1 : time, s = still ? 1.4 : spinT;

    // the going train
    wheels.centre.rotation.z = -s * 0.07;
    wheels.barrel.rotation.z = s * 0.022;
    wheels.third.rotation.z = s * 0.35;
    wheels.fourth.rotation.z = -s * 1.2;
    const beat = s * 2.6, b = Math.floor(beat), f = Math.min(1, (beat - b) * 6);
    escapeWheel.rotation.z = (b + f) * (TAU / 30);
    const swing = Math.sin(beat * Math.PI) * 1.9;
    balanceWheel.rotation.z = swing;
    hair.scale.setScalar(1 + Math.sin(beat * Math.PI) * 0.07); hair.rotation.z = swing * 0.25;
    second.rotation.z = -(b + f) * (TAU / 120);
    rotor.rotation.z = Math.sin(t * 0.35) * 0.5 + push.x * 0.6;

    // the coin rolls from 12 towards 1, the lever drops, the money is stopped; then it starts again
    const loop = (t % 13) / 13, roll = smooth(loop / 0.42), held = smooth((loop - 0.34) / 0.07) * (1 - smooth((loop - 0.9) / 0.06));
    coinPivot.rotation.z = -rad(2 + roll * 21.5);
    coin.rotation.z = -roll * 5.4; coin.scale.setScalar(Math.max(0.001, 1 - smooth((loop - 0.93) / 0.05) + smooth((loop - 0.98) / 0.02)));
    lever.rotation.z = rad(-46 + held * 46);
    minute.rotation.z = -rad(1 + roll * 28);

    const pulse = 0.9 + Math.sin(t * 1.7) * 0.1;
    M.amber.emissiveIntensity = 1.15 * state.amber * pulse; lamp.intensity = 13 * state.amber * pulse; glow.material.opacity = 0.46 * state.amber * pulse;

    layers.forEach(([g, a, c]) => { g.position.z = a + (c - a) * state.open; });
    watch.rotation.y = state.turn + push.x * 0.16;
    watch.rotation.x = push.y * 0.12;
    watch.visible = state.inTrain < 0.98; train.visible = state.inTrain > 0.02;

    if (train.visible) {
      let ang = s * 0.32 + state.step * 1.5;
      steps.forEach((w, i) => {
        w.s.rotation.z = (w.dir * ang * 1.5) / w.r + (w.dir > 0 ? 0.06 : 0);
        const on = Math.max(0, 1 - Math.abs(state.step - i)); w.on += (on - w.on) * (still ? 1 : k);
        w.lift.material.opacity = w.on; w.g.position.z = w.on * 0.35; w.mat.emissive.setHex(0x3beaee); w.mat.emissiveIntensity = w.on * 0.1;
      });
      const i = Math.min(6, Math.max(0, Math.floor(state.step))), u = Math.min(1, state.step - i), A = steps[i], B = steps[i + 1];
      trainAt.set(40 + A.x + (B.x - A.x) * u, A.y + (B.y - A.y) * u, 0);
    }
    dust.rotation.z = t * 0.012; dust.position.x = state.inTrain * trainAt.x;

    const f0 = state.inTrain, bx = f0 * trainAt.x, by = f0 * trainAt.y;
    camera.position.set(state.x + bx - push.x * 0.5, state.y + by + push.y * 0.35, state.z);
    camera.up.set(Math.sin(state.roll), Math.cos(state.roll), 0);
    camera.lookAt(state.tx + bx, state.ty + by, state.tz);
    sun.position.set(6 + bx, 5 + by, 9); sun.target.position.set(bx, by, 0);
    camera.setViewOffset(W, H, -state.ox * W, state.oy * H, W, H);
    renderer.render(scene, camera);
  }
  const trainAt = new THREE.Vector3(40, 0, 0);

  return {
    state, push, resize, frame, renderer, info: () => renderer.info.render,
    dispose() { renderer.dispose(); renderer.forceContextLoss(); },
  };

  /* ── parts ── */
  function ring(parent, list, r, z) { list.forEach(([d, a]) => { const [x, y] = polar(d, a); screw(parent, x, y, z, r); }); }
  function screw(parent, x, y, z, r) {
    const g = new THREE.Group(); g.position.set(x, y, z); g.rotation.z = (x * 7 + y * 3) % 3;
    const h = mesh(new THREE.CylinderGeometry(r, r, 0.07, 28), M.blued); h.rotation.x = Math.PI / 2; g.add(h);
    const s = new THREE.Mesh(new THREE.BoxGeometry(r * 1.7, r * 0.22, 0.02), new THREE.MeshBasicMaterial({ color: 0x080c22 })); s.position.z = 0.031; g.add(s); parent.add(g);
  }
  function jewel(parent, x, y, z, r) {
    const c = mesh(new THREE.TorusGeometry(r, r * 0.17, 14, Math.round(48 * Q)), M.gilt); c.position.set(x, y, z); parent.add(c);
    const j = new THREE.Mesh(new THREE.SphereGeometry(r * 0.94, 32, 16, 0, TAU, 0, Math.PI / 2), M.ruby); j.rotation.x = Math.PI / 2; j.scale.y = 0.42; j.position.set(x, y, z - 0.02); parent.add(j);
    const p = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.2, r * 0.2, 0.06, 16), M.steel); p.rotation.x = Math.PI / 2; p.position.set(x, y, z + r * 0.36); parent.add(p);
  }
  function axle(r, h, m) { const a = mesh(new THREE.CylinderGeometry(r, r, h, 14), m); a.rotation.x = Math.PI / 2; a.position.z = 0.1; return a; }
  function wheel(r, teeth, sp, pinion, mat, bare) {
    const g = new THREE.Group(), s = gearShape(r, teeth, lite ? 1 : 2);
    if (sp) spokes(s, pinion * 0.62 + 0.12, r * 0.8, sp, 0.13); else { const h = new THREE.Path(); h.absarc(0, 0, 0.12, 0, TAU, true); s.holes.push(h); }
    g.add(mesh(extrude(s, 0.09, 0.016, 18), mat));
    if (sp) { const lip = mesh(new THREE.TorusGeometry(r * 0.8, 0.022, 8, Math.round(90 * Q)), mat); lip.position.z = 0.1; g.add(lip); }
    if (bare) return g;
    const p = mesh(extrude(gearShape(pinion, 10, 1), 0.24, 0.01, 6), M.steel); p.position.z = 0.09; g.add(p, axle(0.06, 0.75, M.steel));
    return g;
  }
}

/* ── shapes ── */
const smooth = (x) => { const k = Math.min(1, Math.max(0, x)); return k * k * (3 - 2 * k); };
function extrude(s, depth, bevel, seg) {
  return new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -bevel, bevelSegments: 2, curveSegments: Math.max(4, seg) });
}
function gearShape(r, n, detail) {
  const s = new THREE.Shape(), add = Math.min(0.1, (TAU * r) / n / 2.1), a = TAU / n;
  const pt = (rr, t, first) => s[first ? "moveTo" : "lineTo"](Math.cos(t) * rr, Math.sin(t) * rr);
  for (let i = 0; i < n; i++) {
    const t = i * a;
    pt(r - add, t, i === 0); pt(r - add, t + a * 0.2);
    if (detail > 1) pt(r + add * 0.35, t + a * 0.31);
    pt(r + add * 0.85, t + a * 0.42); pt(r + add * 0.85, t + a * 0.58);
    if (detail > 1) pt(r + add * 0.35, t + a * 0.69);
    pt(r - add, t + a * 0.8);
  }
  s.closePath();
  return s;
}
function spokes(s, r0, r1, n, w) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * TAU, b = ((i + 1) / n) * TAU, i0 = Math.min(0.6 * (b - a) / 2, w / r0 / 1.2), i1 = w / r1 / 1.6, h = new THREE.Path();
    h.absarc(0, 0, r1, a + i1, b - i1, false); h.absarc(0, 0, r0, b - i0, a + i0, true); h.closePath(); s.holes.push(h);
  }
}
function sector(r0, r1, d0, d1) { // degrees clockwise from 12
  const s = new THREE.Shape(), a0 = Math.PI / 2 - rad(d0), a1 = Math.PI / 2 - rad(d1);
  s.absarc(0, 0, r1, a0, a1, true);
  if (r0 > 0) s.absarc(0, 0, r0, a1, a0, false); else s.lineTo(0, 0);
  s.closePath();
  return s;
}
function finger(x0, y0, x1, y1, w) {
  const a = Math.atan2(y1 - y0, x1 - x0), s = new THREE.Shape(), w1 = w * 0.78, px = -Math.sin(a), py = Math.cos(a), mx = (x0 + x1) / 2, my = (y0 + y1) / 2, n = w * 0.42;
  s.absarc(x0, y0, w, a + Math.PI / 2, a + Math.PI * 1.5, false);
  s.quadraticCurveTo(mx - px * n, my - py * n, x1 - px * w1, y1 - py * w1);
  s.absarc(x1, y1, w1, a - Math.PI / 2, a + Math.PI / 2, false);
  s.quadraticCurveTo(mx + px * n, my + py * n, x0 + px * w, y0 + py * w);
  return s;
}
function leaf(len, w) {
  const s = new THREE.Shape(); s.moveTo(0, len); s.bezierCurveTo(w * 0.25, len * 0.8, w, len * 0.62, w * 0.9, len * 0.45); s.bezierCurveTo(w * 0.8, len * 0.25, w * 0.35, len * 0.16, w * 0.4, 0);
  s.absarc(0, 0, w * 0.95, 0, Math.PI, true); s.bezierCurveTo(-w * 0.35, len * 0.16, -w * 0.8, len * 0.25, -w * 0.9, len * 0.45); s.bezierCurveTo(-w, len * 0.62, -w * 0.25, len * 0.8, 0, len);
  return s;
}
function planarUV(g, r) { const p = g.attributes.position, uv = g.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / (2 * r) + 0.5, p.getY(i) / (2 * r) + 0.5); }

/* ── textures, painted once ── */
function paint(w, h, draw, aniso, srgb) {
  const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c); t.anisotropy = aniso || 1; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t;
}
function geneva(aniso) { // Côtes de Genève: slanted waves
  const t = paint(256, 256, (g, w, h) => { const im = g.createImageData(w, h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const v = ((x + y) % 64) / 64, n = Math.random() * 14, k = 90 + Math.sin(v * Math.PI) * 130 + n, i = (y * w + x) * 4; im.data[i] = im.data[i + 1] = im.data[i + 2] = k; im.data[i + 3] = 255; } g.putImageData(im, 0, 0); }, aniso);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(0.62, 0.62); return t;
}
function perlage(aniso) { // overlapping polished circles
  const t = paint(512, 512, (g, w, h) => { g.fillStyle = "#777"; g.fillRect(0, 0, w, h); const s = 64; for (let y = -1; y < 9; y++) for (let x = -1; x < 9; x++) { const cx = x * s + (y % 2 ? s / 2 : 0), cy = y * s; for (let r = 40; r > 2; r -= 3) { g.beginPath(); g.arc(cx, cy, r, 0, TAU); g.strokeStyle = r % 2 ? "#9d9d9d" : "#5f5f5f"; g.lineWidth = 2; g.stroke(); } } }, aniso);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(0.62, 0.62); return t;
}
function radialBrush(aniso) {
  const t = paint(512, 512, (g, w) => { g.fillStyle = "#aaa"; g.fillRect(0, 0, w, w); for (let i = 0; i < 260; i++) { g.beginPath(); g.arc(w / 2, w / 2, Math.random() * w * 0.7, 0, TAU); g.strokeStyle = `rgba(${Math.random() > 0.5 ? "255,255,255" : "60,60,60"},.16)`; g.stroke(); } }, aniso);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(0.36, 0.36); t.offset.set(0.5, 0.5); return t;
}
function dialTexture(S, aniso) {
  return paint(S, S, (g) => {
    const c = S / 2, k = c / 3.92, bg = g.createRadialGradient(c, c, 2.9 * k, c, c, c);
    bg.addColorStop(0, "#1a2452"); bg.addColorStop(0.5, "#141c44"); bg.addColorStop(1, "#0b1130"); g.fillStyle = bg; g.fillRect(0, 0, S, S);
    g.translate(c, c); g.strokeStyle = g.fillStyle = "#f2eee4"; g.textAlign = "center"; g.textBaseline = "middle";
    for (let i = 0; i < 300; i++) { const big = i % 5 === 0; g.save(); g.rotate((i / 300) * TAU); g.globalAlpha = big ? 1 : 0.55; g.fillRect(-(big ? 0.012 : 0.005) * k, -3.88 * k, (big ? 0.024 : 0.01) * k, (big ? 0.13 : 0.07) * k); g.restore(); }
    g.font = `600 ${0.2 * k}px "Inter", sans-serif`;
    for (let i = 2; i < 12; i++) { const a = i * 30, r = 3.63 * k; g.save(); g.translate(Math.sin(rad(a)) * r, -Math.cos(rad(a)) * r); g.rotate(rad(a > 90 && a < 270 ? a + 180 : a)); g.fillText(String(i * 5).padStart(2, "0"), 0, 0); g.restore(); }
  }, aniso, true);
}
function coinTexture(aniso) {
  const art = (base, ink) => (g, s) => { g.fillStyle = base; g.fillRect(0, 0, s, s); g.translate(s / 2, s / 2); g.rotate(Math.PI / 2); g.strokeStyle = g.fillStyle = ink; g.lineWidth = 9; g.beginPath(); g.arc(0, 0, s * 0.43, 0, TAU); g.stroke(); for (let i = 0; i < 60; i++) { g.save(); g.rotate((i / 60) * TAU); g.beginPath(); g.arc(0, s * 0.385, 3.4, 0, TAU); g.fill(); g.restore(); } g.font = `700 ${s * 0.56}px "Inter", sans-serif`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("₹", 0, s * 0.03); };
  return [paint(512, 512, art("#d3f3f8", "#287584"), aniso, true), paint(512, 512, art("#555", "#fff"), aniso)];
}
function numeral(n, aniso) { return paint(256, 256, (g, s) => { g.fillStyle = "#fff"; g.font = '700 190px "Inter", sans-serif'; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(String(n), s / 2, s / 2 + 12); }, aniso, true); }
let glowTex;
function glowTexture() { return (glowTex ||= paint(128, 128, (g, s) => { const r = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2); r.addColorStop(0, "rgba(255, 170, 70,.9)"); r.addColorStop(0.3, "rgba(255, 150, 50,.32)"); r.addColorStop(1, "rgba(255, 140, 40,0)"); g.fillStyle = r; g.fillRect(0, 0, s, s); }, 1, true)); }

/* what the metal reflects: a low warm sun, a cool sky panel and thin studio strips in a dark room */
function lightTent(renderer) {
  const s = new THREE.Scene(); s.background = new THREE.Color(0x070a1a);
  const panel = (color, power, w, h, x, y, z) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
  panel(0x91ecf5, 9, 5, 9, 9, 2, 5);
  panel(0xe8f1ff, 14, 1.2, 10, 5, 3, 10);
  panel(0x6f8cff, 3.4, 9, 9, -10, 3, 3);
  panel(0xdfe8ff, 9, 9, 0.8, -2, 9, 6);
  panel(0xffffff, 5, 0.7, 8, -6, 0, 9);
  panel(0x24306e, 2, 14, 6, 0, -9, 4);
  panel(0x58dff0, 3, 8, 3, 2, 1, -10);
  const p = new THREE.PMREMGenerator(renderer), t = p.fromScene(s, 0.02).texture; p.dispose(); return t;
}
