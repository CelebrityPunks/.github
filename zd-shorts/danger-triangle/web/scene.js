// Danger triangle Short: stylised 3D head (three.js), deterministic renderAt(t) driven by the renderer.
import * as THREE from './lib/three.module.js';

const W = 540, H = 960;
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(2);
renderer.setSize(W, H, false);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(36, W / H, 0.05, 100);

// background: soft studio gradient (big inverted sphere)
const bgMat = new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false,
  uniforms: { top: { value: new THREE.Color('#2b5d73') }, bot: { value: new THREE.Color('#0d1c24') } },
  vertexShader: 'varying vec3 p; void main(){ p = position; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
  fragmentShader: 'uniform vec3 top; uniform vec3 bot; varying vec3 p; void main(){ float k = smoothstep(-20.,25.,p.y); gl_FragColor = vec4(mix(bot,top,k),1.); }',
});
scene.add(new THREE.Mesh(new THREE.SphereGeometry(40, 32, 16), bgMat));

scene.add(new THREE.HemisphereLight(0xdfefff, 0x3a2a22, 1.1));
const key = new THREE.DirectionalLight(0xfff1e0, 2.2); key.position.set(2.5, 3, 4); scene.add(key);
const rim = new THREE.DirectionalLight(0x9fd8ff, 1.4); rim.position.set(-3, 2, -3); scene.add(rim);
const fill = new THREE.DirectionalLight(0xffd2b0, 0.5); fill.position.set(-3, -1, 3); scene.add(fill);

// ---------------------------------------------------------------- head
const RX = 1, RY = 1.25, RZ = 1.05;
const surfZ = (x, y) => RZ * Math.sqrt(Math.max(0.0001, 1 - (x / RX) ** 2 - (y / RY) ** 2));
const S = (x, y, out = 0) => new THREE.Vector3(x, y, surfZ(x, y) + out);

const skinMat = new THREE.MeshStandardMaterial({ color: '#e7b08e', roughness: 0.55, metalness: 0, transparent: true });
const skinMats = [skinMat];
function skinLike(color, rough = 0.6) { const m = new THREE.MeshStandardMaterial({ color, roughness: rough, transparent: true }); skinMats.push(m); return m; }
const head = new THREE.Group(); scene.add(head);

const skull = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 48), skinMat); skull.scale.set(RX, RY, RZ); head.add(skull);
// jaw / chin
const jaw = new THREE.Mesh(new THREE.SphereGeometry(0.62, 48, 32), skinMat); jaw.scale.set(1.15, 0.75, 1.0); jaw.position.set(0, -0.72, 0.38); head.add(jaw);
// nose
const nose = new THREE.Mesh(new THREE.ConeGeometry(0.15, 0.42, 32), skinMat); nose.rotation.x = Math.PI / 2 + 0.35; nose.position.set(0, -0.02, 1.13); head.add(nose);
const tip = new THREE.Mesh(new THREE.SphereGeometry(0.105, 32, 24), skinMat); tip.position.set(0, -0.15, 1.28); head.add(tip);
for (const s of [-1, 1]) {
  const wing = new THREE.Mesh(new THREE.SphereGeometry(0.075, 24, 16), skinMat); wing.position.set(s * 0.1, -0.17, 1.17); head.add(wing);
  const nos = new THREE.Mesh(new THREE.SphereGeometry(0.03, 16, 12), new THREE.MeshStandardMaterial({ color: '#4a2418' })); nos.position.set(s * 0.06, -0.21, 1.25); head.add(nos);
}
// ears
for (const s of [-1, 1]) { const ear = new THREE.Mesh(new THREE.SphereGeometry(0.2, 24, 16), skinMat); ear.scale.set(0.45, 1, 0.8); ear.position.set(s * 0.98, 0.05, 0.05); head.add(ear); }
// eyes
const eyes = [];
for (const s of [-1, 1]) {
  const g = new THREE.Group(); g.position.set(s * 0.33, 0.2, 0.82); head.add(g);
  const white = new THREE.Mesh(new THREE.SphereGeometry(0.17, 32, 24), new THREE.MeshStandardMaterial({ color: '#f4f1ec', roughness: 0.25 })); g.add(white);
  const iris = new THREE.Mesh(new THREE.SphereGeometry(0.085, 32, 24), new THREE.MeshStandardMaterial({ color: '#3d6b4f', roughness: 0.3 })); iris.position.z = 0.12; iris.scale.z = 0.4; g.add(iris);
  const pupil = new THREE.Mesh(new THREE.SphereGeometry(0.045, 24, 16), new THREE.MeshStandardMaterial({ color: '#0b0b0b', roughness: 0.2 })); pupil.position.z = 0.155; pupil.scale.z = 0.4; g.add(pupil);
  const lid = new THREE.Mesh(new THREE.SphereGeometry(0.18, 32, 16, 0, Math.PI * 2, 0, Math.PI * 0.3), skinLike('#e2a684')); lid.rotation.x = -0.35; g.add(lid);
  const brow = new THREE.Mesh(new THREE.CapsuleGeometry(0.035, 0.22, 6, 12), new THREE.MeshStandardMaterial({ color: '#3b2418' })); brow.rotation.z = Math.PI / 2 + s * 0.12; brow.position.set(0, 0.25, 0.08); g.add(brow);
  eyes.push({ g, lid, iris, pupil, side: s });
}
// lips
const lipMat = skinLike('#c46f6a', 0.45);
const upper = new THREE.Mesh(new THREE.TorusGeometry(0.2, 0.045, 16, 48, Math.PI), lipMat); upper.rotation.z = Math.PI; upper.scale.set(1.1, 0.35, 1); upper.position.set(0, -0.44, 1.0); head.add(upper);
const lower = new THREE.Mesh(new THREE.CapsuleGeometry(0.05, 0.3, 8, 16), lipMat); lower.rotation.z = Math.PI / 2; lower.position.set(0, -0.5, 0.98); head.add(lower);
// hair cap
const hair = new THREE.Mesh(new THREE.SphereGeometry(1.03, 48, 32, 0, Math.PI * 2, 0, Math.PI * 0.36), new THREE.MeshStandardMaterial({ color: '#2a1a12', roughness: 0.8 }));
hair.scale.set(RX * 1.02, RY * 1.02, RZ * 1.02); hair.rotation.x = -0.28; head.add(hair);
// neck + shoulders + shirt
const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.48, 1.0, 32), skinMat); neck.position.set(0, -1.55, -0.05); head.add(neck);
const shirt = new THREE.Mesh(new THREE.CapsuleGeometry(0.75, 1.6, 12, 32), new THREE.MeshStandardMaterial({ color: '#3f7fb0', roughness: 0.7 }));
shirt.rotation.z = Math.PI / 2; shirt.position.set(0, -2.35, -0.1); shirt.scale.set(1, 1, 0.8); head.add(shirt);

// pimple (viewer's left = character's right cheek, beside the nose)
const PIM = S(-0.21, -0.17, 0.0);
const pimple = new THREE.Group(); pimple.position.copy(PIM); pimple.lookAt(PIM.clone().multiplyScalar(2)); head.add(pimple);
const pBase = new THREE.Mesh(new THREE.SphereGeometry(0.075, 24, 16), new THREE.MeshStandardMaterial({ color: '#d4534b', roughness: 0.5 })); pBase.scale.set(1, 1, 0.5); pimple.add(pBase);
const pHead = new THREE.Mesh(new THREE.SphereGeometry(0.035, 16, 12), new THREE.MeshStandardMaterial({ color: '#fff4cf', roughness: 0.3 })); pHead.position.z = 0.03; pimple.add(pHead);
const redness = new THREE.Mesh(new THREE.CircleGeometry(0.16, 32), new THREE.MeshBasicMaterial({ color: '#ff3b3b', transparent: true, opacity: 0, depthWrite: false }));
redness.position.z = 0.005; pimple.add(redness);

// ---------------------------------------------------------------- danger triangle (overlay, always on top)
function onFace(x, y) { return S(x, y, 0.04); }
const TRI = [[0, 0.26], [-0.34, -0.5], [0.34, -0.5]];
const triPts = [];
for (let e = 0; e < 3; e++) {
  const [x0, y0] = TRI[e], [x1, y1] = TRI[(e + 1) % 3];
  for (let i = 0; i <= 20; i++) { const k = i / 20; triPts.push(onFace(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k)); }
}
const triCurve = new THREE.CatmullRomCurve3(triPts, true);
const triMat = new THREE.MeshBasicMaterial({ color: '#ff2a2a', depthTest: false, transparent: true });
let triMesh = null;
const fillGeo = new THREE.BufferGeometry().setFromPoints([onFace(...TRI[0]), onFace(...TRI[1]), onFace(...TRI[2])]);
const triFill = new THREE.Mesh(fillGeo, new THREE.MeshBasicMaterial({ color: '#ff2a2a', transparent: true, opacity: 0, depthTest: false, side: THREE.DoubleSide }));
triFill.renderOrder = 9; head.add(triFill);
function setTriangle(p) {
  if (triMesh) { head.remove(triMesh); triMesh.geometry.dispose(); triMesh = null; }
  if (p <= 0.001) return;
  const n = Math.max(2, Math.floor(120 * p));
  const pts = []; for (let i = 0; i <= n; i++) pts.push(triCurve.getPoint((i / 120)));
  triMesh = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), n, 0.018, 8, false), triMat);
  triMesh.renderOrder = 10; head.add(triMesh);
}

// ---------------------------------------------------------------- inside: brain, sinuses, veins
const inside = new THREE.Group(); head.add(inside);
const brain = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), new THREE.MeshStandardMaterial({ color: '#f2a6b4', roughness: 0.45, transparent: true, emissive: '#5a1022', emissiveIntensity: 0 }));
brain.scale.set(0.82, 0.68, 0.88); brain.position.set(0, 0.42, -0.08); inside.add(brain);
const sinusMat = new THREE.MeshStandardMaterial({ color: '#7b4fd8', emissive: '#3b1d8f', emissiveIntensity: 0.4, transparent: true, roughness: 0.4 });
const sinuses = [];
for (const s of [-1, 1]) { const m = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), sinusMat); m.scale.set(0.09, 0.07, 0.2); m.position.set(s * 0.1, 0.06, 0.08); inside.add(m); sinuses.push(m); }
const veinMat = new THREE.MeshStandardMaterial({ color: '#2f63ff', emissive: '#1236c9', emissiveIntensity: 0.6, roughness: 0.35, transparent: true });
const UP = new THREE.CatmullRomCurve3([PIM.clone().add(new THREE.Vector3(0, 0, -0.04)), new THREE.Vector3(-0.17, 0.02, 1.02), new THREE.Vector3(-0.18, 0.24, 0.96),
  new THREE.Vector3(-0.27, 0.27, 0.62), new THREE.Vector3(-0.2, 0.17, 0.3), new THREE.Vector3(-0.1, 0.07, 0.1)]);
const DOWN = new THREE.CatmullRomCurve3([PIM.clone().add(new THREE.Vector3(0, 0, -0.04)), new THREE.Vector3(-0.38, -0.55, 0.85), new THREE.Vector3(-0.5, -0.95, 0.55),
  new THREE.Vector3(-0.38, -1.45, 0.15), new THREE.Vector3(-0.35, -2.0, 0.0)]);
const UP_R = new THREE.CatmullRomCurve3(UP.points.map(p => new THREE.Vector3(-p.x, p.y, p.z)));
const veins = {};
function setVein(name, curve, p, r = 0.028) {
  if (veins[name]) { inside.remove(veins[name]); veins[name].geometry.dispose(); veins[name] = null; }
  if (p <= 0.001) return;
  const n = Math.max(2, Math.floor(80 * p)); const pts = []; for (let i = 0; i <= n; i++) pts.push(curve.getPoint(p * i / n));
  const m = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), n * 2, r, 10, false), veinMat); inside.add(m); veins[name] = m;
}
// bacteria
const bact = new THREE.InstancedMesh(new THREE.SphereGeometry(0.022, 12, 8), new THREE.MeshStandardMaterial({ color: '#58e05a', emissive: '#1f8f22', emissiveIntensity: 0.7, roughness: 0.4 }), 40);
inside.add(bact); const dummy = new THREE.Object3D();
function setBacteria(mode, p) {
  for (let i = 0; i < 40; i++) {
    let pos;
    const r = (k) => Math.sin(i * 12.9898 + k) * 43758.5453 % 1;
    if (mode === 0) { dummy.scale.setScalar(0); }
    else if (mode === 1) {            // pushed inward under the skin around the pimple
      const a = i * 2.4, rad = 0.02 + 0.09 * p * Math.abs(r(1));
      pos = PIM.clone().add(new THREE.Vector3(Math.cos(a) * rad, Math.sin(a) * rad, -0.03 - 0.12 * p * Math.abs(r(2))));
      dummy.scale.setScalar(Math.min(1, p * 3));
    } else {                           // travelling up the vein
      const k = Math.min(0.999, Math.max(0, p * 1.15 - (i / 40) * 0.35));
      pos = UP.getPoint(k).add(new THREE.Vector3(r(3) * 0.03, r(4) * 0.03, r(5) * 0.03));
      dummy.scale.setScalar(k > 0 ? 1 : 0);
    }
    if (pos) dummy.position.copy(pos);
    dummy.updateMatrix(); bact.setMatrixAt(i, dummy.matrix);
  }
  bact.instanceMatrix.needsUpdate = true;
}
const clot = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), new THREE.MeshStandardMaterial({ color: '#8d0d12', emissive: '#550000', emissiveIntensity: 0.5, roughness: 0.6 }));
clot.position.copy(sinuses[0].position); inside.add(clot);
const swell = new THREE.Mesh(new THREE.SphereGeometry(0.22, 32, 24), skinLike('#d98575', 0.5)); swell.position.set(-0.33, 0.16, 0.9); swell.scale.set(1, 0.7, 0.55); head.add(swell);

// fingers
function finger() {
  const g = new THREE.Group();
  const f = new THREE.Mesh(new THREE.CapsuleGeometry(0.085, 0.6, 10, 20), skinLike('#e4a888')); f.position.y = -0.38; g.add(f);
  const nail = new THREE.Mesh(new THREE.SphereGeometry(0.06, 16, 12), new THREE.MeshStandardMaterial({ color: '#f5d6cc', roughness: 0.25 })); nail.scale.set(1, 1.3, 0.4); nail.position.set(0, -0.12, 0.07); g.add(nail);
  scene.add(g); return g;
}
const fA = finger(), fB = finger();
// pills
const pills = [];
for (let i = 0; i < 9; i++) {
  const g = new THREE.Group();
  const a = new THREE.Mesh(new THREE.CapsuleGeometry(0.07, 0.12, 8, 16, 1), new THREE.MeshStandardMaterial({ color: i % 2 ? '#ffffff' : '#ffd23c', roughness: 0.3 }));
  g.add(a); scene.add(g); pills.push(g);
}

// ---------------------------------------------------------------- helpers
const ease = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
const seg = (t, a, b) => ease((t - a) / (b - a));
const lerpV = (a, b, k) => new THREE.Vector3().lerpVectors(a, b, k);
function setXray(k) {
  for (const m of skinMats) { m.opacity = 1 - 0.78 * k; m.depthWrite = k < 0.5; }
  hair.material.transparent = true; hair.material.opacity = 1 - 0.8 * k;
  inside.visible = k > 0.02;
  brain.material.opacity = 0.45 * k; sinusMat.opacity = k; veinMat.opacity = k;
}
// camera shots: [time, position, target]
const SHOTS = [
  [0.0, [-1.2, 0.0, 3.0], [-0.12, -0.12, 0.9]],
  [2.6, [-0.55, -0.05, 2.1], [-0.18, -0.15, 1.0]],
  [3.4, [0, 0.0, 4.6], [0, -0.1, 0.6]],
  [5.8, [0, 0.0, 4.4], [0, -0.1, 0.6]],
  [6.6, [-1.6, -0.6, 4.2], [-0.2, -0.5, 0.3]],
  [9.2, [-2.6, 0.4, 3.0], [-0.2, 0.1, 0.4]],
  [11.4, [-3.4, 0.6, 1.2], [-0.1, 0.15, 0.2]],
  [13.5, [-3.0, 1.6, 2.0], [0, 0.35, 0.1]],
  [15.0, [-0.9, -0.2, 2.4], [-0.2, -0.17, 1.0]],
  [18.6, [-0.7, -0.15, 2.0], [-0.2, -0.17, 0.9]],
  [19.2, [-2.8, 0.2, 2.4], [-0.15, 0.05, 0.5]],
  [22.7, [-3.0, 0.5, 1.0], [-0.1, 0.1, 0.15]],
  [25.2, [-1.4, 0.3, 3.0], [-0.2, 0.1, 0.6]],
  [28.3, [0.4, 0.2, 5.4], [0, -0.3, 0.4]],
  [30.5, [-0.6, -0.1, 3.2], [-0.15, -0.15, 0.8]],
  [33.8, [-0.2, -0.05, 4.2], [0, -0.2, 0.6]],
  [40.0, [-0.1, -0.05, 4.5], [0, -0.2, 0.6]],
];
const PULL = 1.55;
function cam(t) {
  let i = 0; while (i < SHOTS.length - 2 && t >= SHOTS[i + 1][0]) i++;
  const [t0, p0, l0] = SHOTS[i], [t1, p1, l1] = SHOTS[i + 1];
  const k = ease(Math.min(1, (t - t0) / Math.min(1.1, t1 - t0)));
  const l = lerpV(new THREE.Vector3(...l0), new THREE.Vector3(...l1), k);
  const pa = new THREE.Vector3(...p0).sub(new THREE.Vector3(...l0)).multiplyScalar(PULL).add(new THREE.Vector3(...l0));
  const pb = new THREE.Vector3(...p1).sub(new THREE.Vector3(...l1)).multiplyScalar(PULL).add(new THREE.Vector3(...l1));
  const p = lerpV(pa, pb, k);
  const drift = 0.04 * Math.sin(t * 0.9);
  camera.position.copy(p).add(new THREE.Vector3(drift, drift * 0.5, 0));
  camera.lookAt(l);
}

// captions: 2-4 words at a time, key words highlighted
const T = await (await fetch('timing.json')).json();
const HI = new Set(['PIMPLE', 'DANGER', 'TRIANGLE.', 'BRAIN.', 'BACTERIA', 'BLOOD', 'CLOT', 'FATAL.', 'RARE.', 'DOCTOR', 'NEVER', 'CAVERNOUS', 'SINUS,', 'SWOLLEN,', 'TREATABLE,']);
const groups = []; {
  let cur = [];
  T.words.forEach((w, i) => {
    cur.push(w);
    const next = T.words[i + 1];
    const end = !next || next.line !== w.line || cur.length >= 3 || /[,.]$/.test(w.w);
    if (end) { groups.push({ t0: cur[0].t, t1: next ? next.t : w.t + 0.8, words: cur }); cur = []; }
  });
}
const cap = document.getElementById('cap');
function captions(t) {
  const g = groups.find(g => t >= g.t0 - 0.05 && t < g.t1 + 0.02);
  if (!g) { cap.innerHTML = ''; return; }
  cap.innerHTML = g.words.map(w => {
    const u = w.w.toUpperCase(); const said = t >= w.t - 0.05;
    const cls = (HI.has(u) ? 'hi ' : '') + (said && t < w.t + 0.12 ? 'pop' : '');
    return `<span class="${cls}" style="opacity:${said ? 1 : 0.0}">${u}</span>`;
  }).join(' ');
}

// ---------------------------------------------------------------- the timeline
window.renderAt = function (t) {
  cam(t);
  head.rotation.y = 0.06 * Math.sin(t * 0.6);
  // blink
  const bl = (t % 4.2) < 0.12 ? 1 : 0;
  for (const e of eyes) e.g.scale.y = bl ? 0.15 : 1;
  // x-ray: veins 6-15, infection 19.2-28.3
  const xr = Math.max(seg(t, 6.3, 7.2) * (1 - seg(t, 14.6, 15.3)), seg(t, 19.0, 19.8) * (1 - seg(t, 29.8, 30.6)));
  setXray(xr);
  // triangle draws on "danger triangle", stays visible while discussed
  const tri = seg(t, 3.9, 5.4) * (1 - seg(t, 6.2, 6.7)) + seg(t, 30.9, 31.6);
  setTriangle(Math.min(1, tri)); triFill.material.opacity = 0.22 * Math.min(1, tri);
  triMat.opacity = Math.min(1, tri) * (0.75 + 0.25 * Math.sin(t * 6));
  // veins
  setVein('down', DOWN, seg(t, 6.6, 8.6) * (xr > 0 ? 1 : 0));
  setVein('up', UP, seg(t, 9.3, 12.8) * (xr > 0 ? 1 : 0));
  setVein('upR', UP_R, seg(t, 9.8, 13.0) * (xr > 0 ? 0.999 : 0), 0.02);
  for (const s of sinuses) s.scale.set(0.09 * (1 + 0.25 * seg(t, 11.8, 12.6) * Math.sin(t * 8) ** 2), 0.07, 0.2);
  brain.material.emissiveIntensity = 0.6 * seg(t, 13.6, 14.2) * (1 - seg(t, 14.6, 15.0)) + 0.5 * seg(t, 23.0, 24.0) * (1 - seg(t, 29.5, 30.5));
  // fingers: approach (0-2.8), squeeze (15.3-18.6), approach + retreat (30.6-35)
  const PIMw = PIM.clone(); head.localToWorld(PIMw);
  const restA = PIMw.clone().add(new THREE.Vector3(-1.6, -1.4, 1.2)), restB = PIMw.clone().add(new THREE.Vector3(1.6, -1.6, 1.2));
  const nearA = PIMw.clone().add(new THREE.Vector3(-0.16, -0.08, 0.12)), nearB = PIMw.clone().add(new THREE.Vector3(0.15, -0.1, 0.12));
  let kA = Math.max(seg(t, 0.5, 2.4) * (1 - seg(t, 2.6, 3.3)), seg(t, 15.2, 16.3) * (1 - seg(t, 18.7, 19.3)), seg(t, 30.8, 32.0) * (1 - seg(t, 32.8, 33.8)));
  let kB = Math.max(seg(t, 15.2, 16.3) * (1 - seg(t, 18.7, 19.3)));
  const squeeze = seg(t, 16.4, 17.0) * (1 - seg(t, 18.2, 18.7));
  fA.position.copy(lerpV(restA, nearA, kA)).add(new THREE.Vector3(0.05 * squeeze, 0, -0.03 * squeeze));
  fB.position.copy(lerpV(restB, nearB, kB)).add(new THREE.Vector3(-0.05 * squeeze, 0, -0.03 * squeeze));
  fA.lookAt(PIMw); fA.rotateX(Math.PI / 2); fB.lookAt(PIMw); fB.rotateX(Math.PI / 2);
  fA.visible = kA > 0.01; fB.visible = kB > 0.01;
  pimple.scale.set(1 - 0.3 * squeeze, 1 + 0.25 * squeeze, 1 + 0.6 * squeeze);
  redness.material.opacity = 0.35 * seg(t, 15.5, 17.5) * (1 - seg(t, 29.5, 30.5)) + 0.25 * seg(t, 30.8, 31.5) + 0.1 * Math.sin(t * 3) ** 2 * seg(t, 15.5, 17.5);
  // bacteria: pushed in (16.6-18.6), travel up (19.4-22.6)
  if (t < 16.6) setBacteria(0, 0);
  else if (t < 19.4) setBacteria(1, seg(t, 16.6, 18.4));
  else if (t < 29.5) setBacteria(2, seg(t, 19.6, 22.6));
  else setBacteria(0, 0);
  // clot + swollen eye (22.8-28.3), shrinks with antibiotics (28.4-30.4)
  const cl = seg(t, 22.9, 24.3) * (1 - seg(t, 28.6, 30.0));
  clot.scale.setScalar(0.001 + 0.17 * cl * (1 + 0.08 * Math.sin(t * 9)));
  const sw = seg(t, 23.6, 25.0) * (1 - seg(t, 28.8, 30.2));
  swell.scale.set(1 * sw + 0.001, 0.7 * sw + 0.001, 0.55 * sw + 0.001); swell.visible = sw > 0.01;
  // pills rain (28.4-30.4)
  pills.forEach((g, i) => {
    const k = (t - 28.4 - i * 0.12) / 1.6;
    g.visible = k > 0 && k < 1.4;
    g.position.set(-1.4 + (i % 5) * 0.7, 2.4 - 3.6 * k + (i % 2) * 0.3, 1.4 + (i % 3) * 0.2);
    g.rotation.set(t * 3 + i, t * 2 + i * 0.5, i);
  });
  // "before antibiotics": old-film look
  const old = seg(t, 25.0, 25.5) * (1 - seg(t, 28.2, 28.6));
  canvas.style.filter = old > 0 ? `sepia(${0.85 * old}) contrast(${1 + 0.15 * old}) brightness(${1 - 0.12 * old})` : 'none';
  const tag = document.getElementById('tag');
  const tags = [[11.6, 14.9, 'CAVERNOUS SINUS'], [25.1, 28.3, 'BEFORE ANTIBIOTICS'], [33.9, 36.6, 'RED + SWOLLEN + SPREADING = DOCTOR']];
  const on = tags.find(([a, b]) => t >= a && t < b);
  tag.textContent = on ? on[2] : ''; tag.style.opacity = on ? 1 : 0;
  captions(t);
  renderer.render(scene, camera);
  return true;
};
window.sceneReady = true;
