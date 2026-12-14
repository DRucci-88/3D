import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { sections } from "./content.js";

const ORDER = ["home", "about", "projects", "skills", "experience", "contact", "brew"];
// camera direction (three.js axes: x right, y up, z towards viewer) and distance per section
const VIEWS = {
  home: { dir: [0.25, 0.12, 1], dist: 4.2 }, about: { dir: [0.35, 0.35, 1], dist: 1.25 },
  projects: { dir: [0.15, 0.22, 1], dist: 2.5 }, skills: { dir: [0.35, 0.12, 1], dist: 3.6 },
  experience: { dir: [0.15, 0.08, 1], dist: 2.6 }, contact: { dir: [0.8, 0.9, 0.7], dist: 1.7 },
  brew: { dir: [1, 0.3, 0.35], dist: 2.6 },
};
const HOME_TARGET = new THREE.Vector3(0, 1.0, 0);
const isTouch = matchMedia("(hover: none)").matches;
if (isTouch) document.body.classList.add("touch");

// ---------------------------------------------------------------- renderer / scene
const canvas = document.getElementById("scene");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
const homePos = () => {
  const a = innerWidth / innerHeight;
  const d = a < 0.8 ? 27 : a < 1.2 ? 20 : 16.5;
  return new THREE.Vector3(1, 0.82, 1).normalize().multiplyScalar(d).add(HOME_TARGET);
};
camera.position.set(26, 22, 26);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.07;
controls.enablePan = false;
controls.minDistance = 1.0;
controls.maxDistance = 30;
controls.minPolarAngle = 0.35;
controls.maxPolarAngle = 1.42;
controls.minAzimuthAngle = -0.25;
controls.maxAzimuthAngle = Math.PI / 2 + 0.25;
controls.target.copy(HOME_TARGET);
controls.enabled = false;

scene.add(new THREE.HemisphereLight(0xfff1df, 0x6b4430, 1.4));
const dirLight = new THREE.DirectionalLight(0xffe2bf, 1.6);
dirLight.position.set(-4, 6, 3);
scene.add(dirLight);

// ---------------------------------------------------------------- loading
const manager = new THREE.LoadingManager();
const fillEl = document.getElementById("fill"), pctEl = document.getElementById("pct");
manager.onProgress = (_u, done, total) => {
  const p = Math.round((done / total) * 100);
  fillEl.style.height = p + "%";
  pctEl.textContent = p + "%";
};
const texLoader = new THREE.TextureLoader(manager);
const loadBake = (url) => {
  const t = texLoader.load(url);
  t.flipY = false;
  t.colorSpace = THREE.NoColorSpace;   // baked values are already display-ready sRGB
  t.anisotropy = 8;
  return t;
};
const shared = {
  uDay: { value: loadBake("./assets/bake-day.jpg") },
  uNight: { value: loadBake("./assets/bake-night.jpg") },
  uMix: { value: 0 },
  uTime: { value: 0 },
};
const bakedVS = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`;
const bakedFS = `
  uniform sampler2D uDay, uNight; uniform float uMix, uHover, uTime; varying vec2 vUv;
  void main(){
    vec3 c = mix(texture2D(uDay, vUv).rgb, texture2D(uNight, vUv).rgb, uMix);
    float h = uHover * (0.16 + 0.06 * sin(uTime * 6.0));
    c = c + h * vec3(1.0, 0.82, 0.55);
    gl_FragColor = vec4(c, 1.0);
  }`;
const makeBaked = () => new THREE.ShaderMaterial({
  uniforms: { ...shared, uHover: { value: 0 } }, vertexShader: bakedVS, fragmentShader: bakedFS,
});
const baseMat = makeBaked();

// sky behind the window: day/night gradient, sun, clouds, stars
const skyMat = new THREE.ShaderMaterial({
  side: THREE.DoubleSide,
  uniforms: { uMix: shared.uMix, uTime: shared.uTime },
  vertexShader: bakedVS,
  fragmentShader: `
    uniform float uMix, uTime; varying vec2 vUv;
    float hash(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }
    void main(){
      float y = 1.0 - vUv.y; vec2 p = vec2(vUv.x * 1.3, y);
      vec3 day = mix(vec3(1.0, 0.9, 0.76), vec3(0.55, 0.8, 0.93), smoothstep(0.0, 0.9, y));
      float sun = smoothstep(0.13, 0.11, distance(p, vec2(0.95, 0.72)));
      day = mix(day, vec3(1.0, 0.95, 0.75), sun);
      float cl = 0.0;
      for (int i = 0; i < 3; i++) {
        vec2 c = vec2(fract(0.2 + float(i) * 0.37 + uTime * 0.008 * (1.0 + float(i) * 0.3)) * 1.6 - 0.15, 0.45 + float(i) * 0.14);
        cl += smoothstep(0.1, 0.07, distance(p * vec2(1.0, 2.2), c * vec2(1.0, 2.2)));
        cl += smoothstep(0.08, 0.05, distance(p * vec2(1.0, 2.2), (c + vec2(0.08, 0.02)) * vec2(1.0, 2.2)));
      }
      day = mix(day, vec3(1.0), clamp(cl, 0.0, 1.0) * 0.9);
      vec3 night = mix(vec3(0.16, 0.12, 0.28), vec3(0.03, 0.04, 0.12), smoothstep(0.0, 0.9, y));
      vec2 g = floor(p * 60.0); float st = step(0.985, hash(g)) * (0.6 + 0.4 * sin(uTime * 2.0 + hash(g) * 30.0));
      night += st * vec3(1.0);
      float moon = smoothstep(0.09, 0.08, distance(p, vec2(0.35, 0.75))) - smoothstep(0.09, 0.08, distance(p, vec2(0.39, 0.78)));
      night = mix(night, vec3(1.0, 0.95, 0.8), clamp(moon, 0.0, 1.0));
      gl_FragColor = vec4(mix(day, night, uMix), 1.0);
    }`,
});

// monitor: animated code editor on a canvas
const scr = document.createElement("canvas");
scr.width = 1024; scr.height = 552;
const sctx = scr.getContext("2d");
const screenTex = new THREE.CanvasTexture(scr);
screenTex.flipY = false;
screenTex.colorSpace = THREE.SRGBColorSpace;
screenTex.anisotropy = 8;
const CODE = `@Injectable()
export class PaymentService {
  constructor(private readonly hmac: HmacGuard,
              private readonly db: PrismaService) {}

  // settle a merchant batch, safely
  async settle(merchantId: string, batch: Tx[]) {
    const signed = this.hmac.sign(batch);
    await this.db.$transaction(async (tx) => {
      for (const t of batch) await tx.ledger.post(t);
    });
    return { status: 'SETTLED', signed };
  }
}`.split("\n");
const KW = /^(export|class|constructor|private|readonly|async|await|const|for|of|return|this|new)$/;
let typed = 0;
function drawScreen(t) {
  const c = sctx;
  c.fillStyle = "#1e1a24"; c.fillRect(0, 0, 1024, 552);
  c.fillStyle = "#2a2433"; c.fillRect(0, 0, 1024, 44);
  ["#e8735a", "#e2b13c", "#8cc5ae"].forEach((col, i) => { c.fillStyle = col; c.beginPath(); c.arc(26 + i * 24, 22, 8, 0, 7); c.fill(); });
  c.fillStyle = "#f6ede1"; c.font = "600 20px monospace"; c.fillText("manapay / payment.service.ts", 110, 29);
  c.font = "22px monospace";
  let left = typed;
  for (let i = 0; i < CODE.length && left > 0; i++) {
    const line = CODE[i].slice(0, left);
    left -= CODE[i].length + 1;
    c.fillStyle = "#6b6275"; c.fillText(String(i + 1).padStart(2, " "), 16, 80 + i * 32);
    let x = 64;
    const toks = line.match(/\/\/.*|'[^']*'?|[A-Za-z_$@]+|\s+|./g) || [];
    for (const tk of toks) {
      c.fillStyle = tk.startsWith("//") ? "#8a8197" : tk.startsWith("'") ? "#8cc5ae" : tk.startsWith("@") ? "#e2b13c"
        : KW.test(tk) ? "#f3a6a0" : /^[A-Z]/.test(tk) ? "#9fd3e8" : "#f6ede1";
      c.fillText(tk, x, 80 + i * 32);
      x += c.measureText(tk).width;
    }
    if (left <= 0 && Math.floor(t * 2) % 2 === 0) { c.fillStyle = "#e8735a"; c.fillRect(x + 2, 62 + i * 32, 12, 24); }
  }
  c.fillStyle = "rgba(232,115,90,0.95)"; c.beginPath(); c.roundRect(760, 492, 246, 44, 22); c.fill();
  c.fillStyle = "#fff"; c.font = "700 20px sans-serif"; c.fillText("▶  open projects", 790, 521);
  screenTex.needsUpdate = true;
}
const total = CODE.join("\n").length;
let lastType = 0;

// ---------------------------------------------------------------- steam + beans
const puffTex = (() => {
  const c = document.createElement("canvas"); c.width = c.height = 64;
  const x = c.getContext("2d"); const g = x.createRadialGradient(32, 32, 2, 32, 32, 30);
  g.addColorStop(0, "rgba(255,255,255,0.9)"); g.addColorStop(1, "rgba(255,255,255,0)");
  x.fillStyle = g; x.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(c);
})();
class Steam {
  constructor(n, height, spread) {
    this.group = new THREE.Group(); this.height = height; this.spread = spread; this.boost = 0;
    this.p = [...Array(n)].map((_, i) => {
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: puffTex, transparent: true, depthWrite: false, opacity: 0 }));
      s.userData.o = i / n; s.userData.r = Math.random() * 6.28; this.group.add(s); return s;
    });
    scene.add(this.group);
  }
  update(t, dt) {
    this.boost = Math.max(0, this.boost - dt * 0.35);
    const speed = 0.18 + this.boost * 0.5;
    for (const s of this.p) {
      const k = (s.userData.o + t * speed) % 1;
      s.position.set(Math.sin(t * 1.3 + s.userData.r + k * 5) * this.spread * k, k * this.height * (1 + this.boost),
        Math.cos(t * 1.1 + s.userData.r) * this.spread * 0.6 * k);
      const sc = (0.05 + k * 0.12) * (1 + this.boost);
      s.scale.set(sc, sc, sc);
      s.material.opacity = Math.sin(k * Math.PI) * (0.35 + this.boost * 0.4);
    }
  }
}
const steams = [];
const beans = new THREE.InstancedMesh(new THREE.SphereGeometry(0.04, 12, 8), new THREE.MeshStandardMaterial({ color: 0x5a3424, roughness: 0.45 }), 28);
const beanData = [...Array(28)].map(() => ({
  p: new THREE.Vector3((Math.random() - 0.5) * 5, 1.7 + Math.random() * 1.6, (Math.random() - 0.5) * 5),
  r: new THREE.Euler(Math.random() * 6, Math.random() * 6, 0), s: 0.4 + Math.random() * 0.6, ph: Math.random() * 6.28,
}));
scene.add(beans);
const dummy = new THREE.Object3D();

// coffee stream for the brew animation
const stream = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.006, 1, 8), new THREE.MeshBasicMaterial({ color: 0x3b2116 }));
stream.visible = false;
scene.add(stream);

// ---------------------------------------------------------------- room
const anim = {};
const pickables = [];
const groupMats = {};
let room;
new GLTFLoader(manager).load("./assets/room.glb", (gltf) => {
  room = gltf.scene;
  const nodeToKey = Object.fromEntries(Object.entries(sections).map(([k, s]) => [s.node, k]));
  room.traverse((o) => {
    if (o.name.startsWith("Anim_")) anim[o.name] = o;
    if (!o.isMesh) return;
    if (o.name === "Screen") o.material = new THREE.MeshBasicMaterial({ map: screenTex, toneMapped: false });
    else if (o.name === "Sky") o.material = skyMat;
    else if (o.name === "Photo") {
      const t = texLoader.load("./assets/myphoto.jpeg"); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace;
      o.material = new THREE.MeshBasicMaterial({ map: t });
    } else o.material = baseMat;
    let p = o, key = null;
    while (p) { if (nodeToKey[p.name]) { key = nodeToKey[p.name]; break; } p = p.parent; }
    if (key) {
      o.userData.section = key;
      if (o.material === baseMat) o.material = groupMats[key] ||= makeBaked();
    }
    pickables.push(o);
  });
  scene.add(room);
  room.updateMatrixWorld(true);
  const wp = (n, dy) => anim[n].getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(0, dy, 0));
  const mug = new Steam(12, 0.42, 0.05); mug.group.position.copy(wp("Anim_Mug", 0.13));
  const shot = new Steam(10, 0.3, 0.04); shot.group.position.copy(wp("Anim_EspCup", 0.07));
  steams.push(mug, shot);
  brewCup = shot;
  buildHotspots();
});
let brewCup;

manager.onLoad = () => {
  document.getElementById("loader").classList.add("done");
  const hash = location.hash.slice(1);
  tweenTo(homePos(), HOME_TARGET.clone(), 2600, () => {
    controls.enabled = true;
    if (sections[hash]) open(hash);
  });
};

// ---------------------------------------------------------------- hotspots
const hsLayer = document.getElementById("hotspots");
const anchors = {};
function buildHotspots() {
  for (const key of ORDER) {
    const s = sections[key];
    const node = room.getObjectByName(s.node);
    if (!node) continue;
    const box = new THREE.Box3().setFromObject(node);
    const c = box.getCenter(new THREE.Vector3());
    anchors[key] = { pos: new THREE.Vector3(c.x, box.max.y + 0.08, c.z), center: c, size: box.getSize(new THREE.Vector3()) };
    const el = document.createElement("button");
    el.className = "hs";
    el.innerHTML = `<span class="tag">${s.icon} ${s.label}</span><span class="dot"></span>`;
    el.onclick = () => open(key);
    el.onmouseenter = () => setHover(key);
    el.onmouseleave = () => setHover(null);
    hsLayer.appendChild(el);
    anchors[key].el = el;
  }
}
const v = new THREE.Vector3();
function updateHotspots() {
  for (const k in anchors) {
    const a = anchors[k];
    v.copy(a.pos).project(camera);
    const hidden = v.z > 1 || panelKey !== null || !controls.enabled;
    a.el.classList.toggle("hide", hidden);
    a.el.classList.toggle("hot", hoverKey === k);
    a.el.style.left = ((v.x + 1) / 2) * innerWidth + "px";
    a.el.style.top = ((1 - v.y) / 2) * innerHeight + "px";
  }
}

// ---------------------------------------------------------------- hover / click
const ray = new THREE.Raycaster();
const mouse = new THREE.Vector2();
let hoverKey = null, downAt = null;
function setHover(k) {
  if (hoverKey === k) return;
  hoverKey = k;
  canvas.style.cursor = k ? "pointer" : "";
}
function pick(e) {
  mouse.set((e.clientX / innerWidth) * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  ray.setFromCamera(mouse, camera);
  const hit = ray.intersectObjects(pickables, false)[0];
  return hit ? hit.object.userData.section || null : null;
}
canvas.addEventListener("pointermove", (e) => { if (!isTouch) setHover(pick(e)); });
canvas.addEventListener("pointerdown", (e) => { downAt = [e.clientX, e.clientY]; });
canvas.addEventListener("pointerup", (e) => {
  if (!downAt || Math.hypot(e.clientX - downAt[0], e.clientY - downAt[1]) > 6) return;
  const k = pick(e);
  if (k) open(k);
  else if (panelKey) close();
});

// ---------------------------------------------------------------- camera tweens
let tween = null;
const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
function tweenTo(pos, target, ms = 1400, done) {
  tween = { p0: camera.position.clone(), t0: controls.target.clone(), p1: pos, t1: target, start: performance.now(), ms, done };
  controls.enabled = false;
}
function viewFor(key) {
  const a = anchors[key], V = VIEWS[key];
  const target = a.center.clone();
  const dir = new THREE.Vector3(...V.dir).normalize();
  const dist = V.dist * (innerWidth / innerHeight < 0.8 ? 1.6 : 1);
  const pos = target.clone().addScaledVector(dir, dist);
  // push the object to the left of the open panel (desktop) or up (mobile bottom sheet)
  const right = new THREE.Vector3().crossVectors(dir, new THREE.Vector3(0, 1, 0)).normalize().negate();
  if (innerWidth > 760) { target.addScaledVector(right, dist * 0.2); pos.addScaledVector(right, dist * 0.2); }
  else { target.y -= dist * 0.18; pos.y -= dist * 0.18; }
  return [pos, target];
}

// ---------------------------------------------------------------- panel
const panel = document.getElementById("panel");
const nav = document.getElementById("nav");
let panelKey = null;
for (const k of ORDER) {
  const b = document.createElement("button");
  b.textContent = sections[k].label; b.dataset.k = k;
  b.onclick = () => open(k);
  nav.appendChild(b);
}
document.querySelector(".brand").onclick = () => open("home");
function open(key) {
  if (!anchors[key]) return;
  const s = sections[key];
  panelKey = key;
  document.getElementById("pEyebrow").textContent = s.eyebrow;
  document.getElementById("pTitle").textContent = s.title;
  document.getElementById("pBody").innerHTML = s.html;
  panel.scrollTop = 0;
  panel.classList.add("open");
  panel.setAttribute("aria-hidden", "false");
  nav.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b.dataset.k === key));
  history.replaceState(null, "", "#" + key);
  const [p, t] = viewFor(key);
  tweenTo(p, t, 1300, () => { controls.enabled = true; });
  document.getElementById("hint").classList.add("gone");
  if (key === "brew") brew();
}
function close() {
  panelKey = null;
  panel.classList.remove("open");
  panel.setAttribute("aria-hidden", "true");
  nav.querySelectorAll("button").forEach((b) => b.classList.remove("on"));
  history.replaceState(null, "", location.pathname);
  tweenTo(homePos(), HOME_TARGET.clone(), 1300, () => { controls.enabled = true; });
}
document.getElementById("close").onclick = close;
addEventListener("hashchange", () => { const h = location.hash.slice(1); if (sections[h] && h !== panelKey && controls.enabled) open(h); });
const step = (d) => open(ORDER[(ORDER.indexOf(panelKey) + d + ORDER.length) % ORDER.length]);
document.getElementById("prev").onclick = () => step(-1);
document.getElementById("next").onclick = () => step(1);
addEventListener("keydown", (e) => {
  if (e.key === "Escape" && panelKey) close();
  if (panelKey && e.key === "ArrowRight") step(1);
  if (panelKey && e.key === "ArrowLeft") step(-1);
});

let brewUntil = 0;
function brew() {
  const n = (+localStorage.getItem("brewCount") || 0) + 1;
  localStorage.setItem("brewCount", n);
  const el = document.getElementById("brewCount");
  if (el) el.textContent = n;
  brewUntil = clock.elapsedTime + 2.8;
  if (brewCup) brewCup.boost = 1.2;
}

// ---------------------------------------------------------------- day / night
const dn = document.getElementById("dayNight");
let night = (() => { const h = new Date().getHours(); return h >= 18 || h < 6; })();
let mixTarget = night ? 1 : 0;
shared.uMix.value = mixTarget;
function applyNight() {
  document.body.classList.toggle("night", night);
  document.body.classList.toggle("day", !night);
  dn.textContent = night ? "☀️" : "\u{1F319}";
  mixTarget = night ? 1 : 0;
}
applyNight();
dn.onclick = () => { night = !night; applyNight(); };

// ---------------------------------------------------------------- loop
const clock = new THREE.Clock();
function resize() {
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
}
addEventListener("resize", resize);
resize();

renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), 0.05), t = clock.elapsedTime;
  shared.uTime.value = t;
  shared.uMix.value += (mixTarget - shared.uMix.value) * Math.min(1, dt * 2.5);
  const m = shared.uMix.value;
  scene.children[0].intensity = 1.4 - m * 1.0;
  dirLight.intensity = 1.6 - m * 1.3;

  if (tween) {
    const k = Math.min(1, (performance.now() - tween.start) / tween.ms), e = ease(k);
    camera.position.lerpVectors(tween.p0, tween.p1, e);
    controls.target.lerpVectors(tween.t0, tween.t1, e);
    if (k >= 1) { const d = tween.done; tween = null; d && d(); }
  }
  controls.update();

  for (const k in groupMats) {
    const u = groupMats[k].uniforms.uHover;
    u.value += ((hoverKey === k ? 1 : 0) - u.value) * Math.min(1, dt * 10);
  }
  if (t - lastType > 0.045) { lastType = t; typed = typed > total + 60 ? 0 : typed + 1; drawScreen(t); }

  if (anim.Anim_Chair) anim.Anim_Chair.rotation.y = Math.sin(t * 0.45) * 0.35;
  if (anim.Anim_Cat) { anim.Anim_Cat.scale.y = 1 + Math.sin(t * 2.2) * 0.05; anim.Anim_Cat.scale.x = 1 + Math.sin(t * 2.2) * 0.015; }
  if (anim.Anim_Plant) { anim.Anim_Plant.rotation.z = Math.sin(t * 0.9) * 0.025; anim.Anim_Plant.rotation.x = Math.sin(t * 0.7) * 0.02; }
  const now = new Date();
  if (anim.Anim_ClockMin) anim.Anim_ClockMin.rotation.z = -((now.getMinutes() + now.getSeconds() / 60) / 60) * Math.PI * 2;
  if (anim.Anim_ClockHour) anim.Anim_ClockHour.rotation.z = -(((now.getHours() % 12) + now.getMinutes() / 60) / 12) * Math.PI * 2;
  for (const s of steams) s.update(t, dt);

  if (brewCup && t < brewUntil) {
    const top = new THREE.Vector3(-2.52, 1.04, 2.3), cup = brewCup.group.position;
    stream.visible = true;
    stream.position.set(cup.x, (top.y + cup.y - 0.04) / 2, cup.z);
    stream.scale.set(1, top.y - cup.y + 0.04, 1);
  } else stream.visible = false;

  beanData.forEach((b, i) => {
    dummy.position.set(b.p.x + Math.sin(t * 0.3 + b.ph) * 0.2, b.p.y + Math.sin(t * 0.8 + b.ph) * 0.15, b.p.z + Math.cos(t * 0.25 + b.ph) * 0.2);
    dummy.rotation.set(b.r.x + t * 0.4, b.r.y + t * 0.3, 0);
    const near = THREE.MathUtils.clamp((dummy.position.distanceTo(camera.position) - 0.8) / 1.2, 0, 1); // fade out beans close to the lens
    dummy.scale.set(1.25 * b.s * near, 0.85 * b.s * near, 0.7 * b.s * near);
    dummy.updateMatrix();
    beans.setMatrixAt(i, dummy.matrix);
  });
  beans.instanceMatrix.needsUpdate = true;

  updateHotspots();
  renderer.render(scene, camera);
});
