// Hero 3D scene: a dial for the "golden hour" after a fraud.
// A brushed-metal ring of 60 ticks, a glowing amber arc for the first
// hour, and the three documents the app produces floating in front.
// Source file; build with:  npm run build  (in site/) → js/scene.bundle.js
import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

export function mountScene(canvas) {
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
  } catch (e) {
    canvas.classList.add("no-webgl");
    return () => {};
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.55;

  const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 100);
  camera.position.set(0, 0.4, 13);

  // Warm key light from low left (a sun near the horizon), cool rim from behind.
  const key = new THREE.DirectionalLight(0xf3efe6, 2.6);
  key.position.set(-6, 2, 6);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0x8fb4ff, 1.4);
  rim.position.set(5, 4, -6);
  scene.add(rim);
  scene.add(new THREE.AmbientLight(0x22324d, 1.2));

  const rig = new THREE.Group(); // receives pointer parallax
  scene.add(rig);
  const dial = new THREE.Group();
  dial.rotation.set(-0.42, 0.38, 0);
  rig.add(dial);

  const R = 3;
  const metal = new THREE.MeshStandardMaterial({ color: 0xc9c2b4, metalness: 1, roughness: 0.32 });
  const metalDark = new THREE.MeshStandardMaterial({ color: 0x5b5d63, metalness: 1, roughness: 0.45 });

  // Outer bezel
  const bezel = new THREE.Mesh(new THREE.TorusGeometry(R + 0.42, 0.06, 24, 240), metal);
  dial.add(bezel);
  const bezelInner = new THREE.Mesh(new THREE.TorusGeometry(R - 0.42, 0.018, 12, 240), metalDark);
  dial.add(bezelInner);

  // 60 ticks; every 5th is long
  const tickGeo = new THREE.BoxGeometry(0.035, 0.22, 0.05);
  const tickGeoLong = new THREE.BoxGeometry(0.06, 0.46, 0.07);
  const ticks = new THREE.InstancedMesh(tickGeo, metal, 48);
  const ticksLong = new THREE.InstancedMesh(tickGeoLong, metal, 12);
  const m = new THREE.Matrix4();
  const q = new THREE.Quaternion();
  const zAxis = new THREE.Vector3(0, 0, 1);
  let a = 0, b = 0;
  for (let i = 0; i < 60; i++) {
    const ang = (i / 60) * Math.PI * 2;
    const long = i % 5 === 0;
    const r = long ? R + 0.02 : R + 0.1;
    q.setFromAxisAngle(zAxis, ang);
    m.compose(new THREE.Vector3(Math.sin(ang) * r, Math.cos(ang) * r, 0), q.invert(), new THREE.Vector3(1, 1, 1));
    if (long) ticksLong.setMatrixAt(b++, m); else ticks.setMatrixAt(a++, m);
  }
  dial.add(ticks, ticksLong);

  // Smoked glass face
  const glass = new THREE.Mesh(
    new THREE.CylinderGeometry(R + 0.4, R + 0.4, 0.04, 128),
    new THREE.MeshPhysicalMaterial({
      color: 0x1a1612, metalness: 0, roughness: 0.18, transmission: 0.0, transparent: true, opacity: 0.55,
      clearcoat: 1, clearcoatRoughness: 0.08,
    })
  );
  glass.rotation.x = Math.PI / 2;
  glass.position.z = -0.06;
  dial.add(glass);

  // The golden hour: an amber arc from 12 to 1 o'clock (one twelfth of the dial)
  const arcLen = Math.PI * 2 / 12;
  const glowMat = new THREE.MeshStandardMaterial({ color: 0xd9a35c, emissive: 0xc98d45, emissiveIntensity: 1.1, roughness: 0.4 });
  const arc = new THREE.Mesh(new THREE.TorusGeometry(R - 0.22, 0.05, 16, 120, arcLen), glowMat);
  // Torus arcs start at +X and go counter-clockwise; rotate so it runs clockwise from 12 o'clock.
  arc.rotation.z = Math.PI / 2 - arcLen;
  dial.add(arc);
  const halo = new THREE.Mesh(
    new THREE.TorusGeometry(R - 0.22, 0.22, 16, 120, arcLen),
    new THREE.MeshBasicMaterial({ color: 0xc98d45, transparent: true, opacity: 0.04, depthWrite: false, blending: THREE.AdditiveBlending })
  );
  halo.rotation.z = arc.rotation.z;
  dial.add(halo);

  // Sweep hand
  const handPivot = new THREE.Group();
  const hand = new THREE.Mesh(new THREE.BoxGeometry(0.03, R - 0.3, 0.03), glowMat);
  hand.position.y = (R - 0.3) / 2;
  handPivot.add(hand);
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.12, 32), metal);
  hub.rotation.x = Math.PI / 2;
  handPivot.add(hub);
  handPivot.position.z = 0.06;
  dial.add(handPivot);

  // Floating documents
  const docs = [
    { title: "1930 CALL SCRIPT", lines: [0.9, 0.7, 0.82, 0.55, 0.76, 0.62], stamp: "CHECKED" },
    { title: "NCRP COMPLAINT", lines: [0.5, 0.8, 0.5, 0.65, 0.5, 0.72], stamp: "CHECKED", fields: true },
    { title: "BANK DISPUTE LETTER", lines: [0.4, 0.95, 0.88, 0.92, 0.7, 0.9, 0.5], stamp: "CHECKED" },
  ];
  const docMeshes = docs.map((d, i) => {
    const tex = new THREE.CanvasTexture(drawDoc(d));
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = renderer.capabilities.getMaxAnisotropy();
    const mat = new THREE.MeshStandardMaterial({ map: tex, transparent: true, alphaTest: 0.02, roughness: 0.85, metalness: 0, side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 2.0), mat);
    const base = [
      new THREE.Vector3(-3.9, 1.25, 1.2),
      new THREE.Vector3(-3.3, -0.85, 2.3),
      new THREE.Vector3(-1.75, -1.95, 2.0),
    ][i];
    mesh.position.copy(base);
    mesh.rotation.set(-0.06, 0.42 - i * 0.06, 0.07 - i * 0.06);
    mesh.userData = { base, phase: i * 1.7 };
    rig.add(mesh);
    return mesh;
  });

  // Dust in the light
  const dustCount = 260;
  const pos = new Float32Array(dustCount * 3);
  for (let i = 0; i < dustCount; i++) {
    pos[i * 3] = (Math.random() - 0.5) * 16;
    pos[i * 3 + 1] = (Math.random() - 0.5) * 9;
    pos[i * 3 + 2] = (Math.random() - 0.5) * 8;
  }
  const dustGeo = new THREE.BufferGeometry();
  dustGeo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  const dust = new THREE.Points(dustGeo, new THREE.PointsMaterial({ color: 0xc9d4e6, size: 0.022, transparent: true, opacity: 0.35, depthWrite: false }));
  scene.add(dust);

  // Layout: on wide screens push the object right of the headline.
  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    const wide = w / h > 1.15;
    rig.position.set(wide ? 3.1 : 0, wide ? -0.35 : 0.9, 0);
    rig.scale.setScalar(wide ? 0.74 : 0.7);
    camera.fov = wide ? 32 : 42;
    camera.updateProjectionMatrix();
  }
  const ro = new ResizeObserver(resize);
  ro.observe(canvas);
  resize();

  const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  const onMove = (e) => {
    pointer.tx = (e.clientX / window.innerWidth) * 2 - 1;
    pointer.ty = (e.clientY / window.innerHeight) * 2 - 1;
  };
  window.addEventListener("pointermove", onMove, { passive: true });

  let visible = true, raf = 0;
  const io = new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) loop(); });
  io.observe(canvas);

  const clock = new THREE.Clock();
  function frame() {
    const t = clock.getElapsedTime();
    pointer.x += (pointer.tx - pointer.x) * 0.04;
    pointer.y += (pointer.ty - pointer.y) * 0.04;
    rig.rotation.y = pointer.x * 0.18;
    rig.rotation.x = pointer.y * 0.1;

    if (!reduceMotion) {
      // Sweep from 12 to 1 o'clock and back to 12, eased: the hour that matters.
      const s = (Math.sin(t * 0.35 - Math.PI / 2) + 1) / 2;
      handPivot.rotation.z = -s * arcLen;
      dial.rotation.z = Math.sin(t * 0.12) * 0.03;
      glowMat.emissiveIntensity = 2.1 + Math.sin(t * 1.6) * 0.35;
      docMeshes.forEach((d) => {
        const { base, phase } = d.userData;
        d.position.y = base.y + Math.sin(t * 0.6 + phase) * 0.08;
        d.rotation.z = Math.sin(t * 0.4 + phase) * 0.03;
      });
      dust.rotation.y = t * 0.01;
    } else {
      handPivot.rotation.z = -arcLen * 0.6;
    }
    renderer.render(scene, camera);
  }
  function loop() {
    cancelAnimationFrame(raf);
    const tick = () => {
      if (!visible || document.hidden) return;
      frame();
      raf = requestAnimationFrame(tick);
    };
    tick();
  }
  document.addEventListener("visibilitychange", () => { if (!document.hidden) loop(); });
  loop();

  return () => {
    cancelAnimationFrame(raf);
    ro.disconnect();
    io.disconnect();
    window.removeEventListener("pointermove", onMove);
    renderer.dispose();
  };
}

function drawDoc({ title, lines, stamp, fields }) {
  const W = 600, H = 800, c = document.createElement("canvas");
  c.width = W; c.height = H;
  const g = c.getContext("2d");
  const r = 22;
  g.fillStyle = "#efe9dd";
  g.beginPath();
  g.roundRect(4, 4, W - 8, H - 8, r);
  g.fill();
  // paper grain
  const img = g.getImageData(0, 0, W, H);
  for (let i = 0; i < img.data.length; i += 4) {
    if (img.data[i + 3] === 0) continue;
    const n = (Math.random() - 0.5) * 10;
    img.data[i] += n; img.data[i + 1] += n; img.data[i + 2] += n;
  }
  g.putImageData(img, 0, 0);

  g.fillStyle = "#1b1a17";
  g.font = "600 30px 'JetBrains Mono', ui-monospace, monospace";
  g.fillText(title, 48, 86);
  g.fillStyle = "#b9b1a2";
  g.fillRect(48, 108, W - 96, 2);

  let y = 160;
  lines.forEach((w, i) => {
    if (fields) {
      g.fillStyle = "#8d8576";
      g.fillRect(48, y, 120, 14);
      g.strokeStyle = "#cfc6b5";
      g.lineWidth = 2;
      g.strokeRect(200, y - 12, (W - 248) * w, 38);
      g.fillStyle = "#3a3731";
      g.fillRect(214, y, (W - 290) * w * 0.7, 12);
      y += 70;
    } else {
      g.fillStyle = i === 0 ? "#3a3731" : "#7d766a";
      g.fillRect(48, y, (W - 96) * w, 14);
      y += i % 3 === 2 ? 58 : 38;
    }
  });

  // stamp
  g.save();
  g.translate(W - 170, H - 120);
  g.rotate(-0.14);
  g.strokeStyle = "#2c7a72";
  g.lineWidth = 5;
  g.beginPath();
  g.roundRect(-110, -38, 220, 76, 10);
  g.stroke();
  g.fillStyle = "#2c7a72";
  g.font = "700 34px 'JetBrains Mono', ui-monospace, monospace";
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.fillText("✓ " + stamp, 0, 2);
  g.restore();
  return c;
}
