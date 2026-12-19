import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
// content.js (words) and photos.js (photo list) are imported further down: plain files locally,
// or decrypted from the vault after the secret word on the deployed site.

const $ = (s, r = document) => r.querySelector(s);
const isTouch = matchMedia("(hover: none)").matches;
if (isTouch) document.body.classList.add("touch");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const fmtDate = (d) => (d ? new Date(d + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" }) : "");
function toast(msg, ms = 2600) {
  const t = $("#toast"); t.textContent = msg; t.classList.add("show");
  clearTimeout(toast.h); toast.h = setTimeout(() => t.classList.remove("show"), ms);
}

// ================================================================ photos: plain files, or the encrypted vault (deploy)
// On your own machine the plain files are used even when a vault exists (add ?vault to test the lock screen).
const LOCAL = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname) && !new URLSearchParams(location.search).has("vault");
const VAULT = LOCAL ? null : await fetch("./vault/meta.json", { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
let KEY = null;
const SUFFIX = { full: "", m: "_m", t: "_t" };
const urlCache = new Map();
const b64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
async function deriveKey(pass) {
  const base = await crypto.subtle.importKey("raw", new TextEncoder().encode(pass), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({ name: "PBKDF2", salt: b64(VAULT.salt), iterations: VAULT.iter, hash: "SHA-256" },
    base, { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
}
async function tryKey(pass) {
  try {
    const key = await deriveKey(pass), c = b64(VAULT.check);
    const pt = await crypto.subtle.decrypt({ name: "AES-GCM", iv: c.slice(0, 12) }, key, c.slice(12));
    if (new TextDecoder().decode(pt) !== "sweet tingling") return false;
    KEY = key; return true;
  } catch { return false; }
}
function photoURL(id, size = "m") {
  const k = id + SUFFIX[size];
  if (!urlCache.has(k)) {
    urlCache.set(k, (async () => {
      if (!VAULT) return `./photos/${k}.jpg`;
      await unlocked;
      return URL.createObjectURL(new Blob([await openSealed(`./vault/${k}.bin`)], { type: "image/jpeg" }));
    })());
  }
  return urlCache.get(k);
}
const unlocked = !VAULT ? Promise.resolve() : new Promise((resolve) => {
  const saved = localStorage.getItem("st_pass") || sessionStorage.getItem("st_pass");
  const lock = $("#lock"), form = $("#lockForm"), input = $("#lockInput"), err = $("#lockErr");
  const done = () => { lock.hidden = true; resolve(); };
  (async () => {
    if (saved && (await tryKey(saved))) return done();
    lock.hidden = false; input.focus();
    form.onsubmit = async (e) => {
      e.preventDefault(); err.textContent = "listening…";
      const pass = input.value.trim();
      if (await tryKey(pass)) {
        ($("#lockRemember").checked ? localStorage : sessionStorage).setItem("st_pass", pass);
        err.textContent = ""; done();
      } else {
        err.textContent = "not quite… try again, sayang"; form.classList.remove("shake"); void form.offsetWidth; form.classList.add("shake");
      }
    };
  })();
});
async function openSealed(path) {   // fetch a vault .bin and return its decrypted bytes
  const buf = new Uint8Array(await (await fetch(path)).arrayBuffer());
  return crypto.subtle.decrypt({ name: "AES-GCM", iv: buf.slice(0, 12) }, KEY, buf.slice(12));
}
async function loadModule(name) {
  if (!VAULT?.modules?.includes(name)) return import(`./${name}.js`);
  await unlocked;
  return import(URL.createObjectURL(new Blob([await openSealed(`./vault/${name}.bin`)], { type: "text/javascript" })));
}
const [{ SITE, ORDER, SECTIONS, HOME, COPY, COMPLIMENTS, POEMS, REASONS, LETTER, TEA, TRIPS = { list: [] } }, { PHOTOS, SETS, SLOTS }] =
  await Promise.all([loadModule("content"), loadModule("photos")]);

async function hydrate(root) {
  for (const img of root.querySelectorAll("img[data-pid]")) {
    photoURL(img.dataset.pid, img.dataset.size || "m").then((u) => {
      img.onload = () => img.classList.add("ok");
      img.src = u;
    });
  }
}
const imgTag = (id, size = "m", cls = "ph") => `<img class="${cls}" data-pid="${id}" data-size="${size}" alt="" loading="lazy" />`;

// ================================================================ renderer / scene / camera
const VIEWS = {   // direction from the object toward the camera (three.js axes), distance, and a lift of the look-at point
  home: { dir: [0.22, 0.1, 1], dist: 5.4, ty: -0.05, sx: 0.17 }, moments: { dir: [0.12, 0.04, 1], dist: 2.9, ty: 0 },
  mirror: { dir: [1, 0.14, 0.32], dist: 3.2, ty: 0.32 }, booth: { dir: [1, 0.16, 0.6], dist: 3.3, ty: 0.42 },
  lookbook: { dir: [0.45, 0.12, 1], dist: 3.9, ty: 0.22 }, garden: { dir: [1, 0.08, 0.22], dist: 4.0, ty: 0.48 },
  reasons: { dir: [0.3, 0.45, 1], dist: 1.25, ty: 0 }, letter: { dir: [0.25, 1.3, 0.55], dist: 1.45, ty: 0 },
  trips: { dir: [0.22, 0.58, 1], dist: 3.0, ty: -0.03, sx: 0.13 },
};
const HOME_TARGET = new THREE.Vector3(0, 0.95, 0);
const canvas = $("#scene");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
let pixelRatio = Math.min(devicePixelRatio, 2);
renderer.setPixelRatio(pixelRatio);
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(30, 1, 0.05, 100);
const homePos = () => {   // far enough that the whole room fits the screen width
  const d = Math.max(16, 4.9 / (Math.tan(THREE.MathUtils.degToRad(15)) * (innerWidth / innerHeight)));
  return new THREE.Vector3(1, 0.8, 1).normalize().multiplyScalar(d).add(HOME_TARGET);
};
camera.position.set(28, 22, 28);
const controls = new OrbitControls(camera, canvas);
Object.assign(controls, { enableDamping: true, dampingFactor: 0.07, enablePan: false, minDistance: 0.6, maxDistance: 30,
  minPolarAngle: 0.3, maxPolarAngle: 1.45, minAzimuthAngle: -0.25, maxAzimuthAngle: Math.PI / 2 + 0.25 });
controls.target.copy(HOME_TARGET);
controls.enabled = false;

// ================================================================ loading + shared uniforms
const manager = new THREE.LoadingManager();
let loadFrac = 0, loadedAll = false;
manager.onProgress = (_u, done, total) => { loadFrac = done / total; };
manager.onLoad = () => { loadedAll = true; };
const texLoader = new THREE.TextureLoader(manager);
const plainLoader = new THREE.TextureLoader();
const rawTex = (t) => { t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.anisotropy = 8; return t; };   // values are display-ready sRGB
// phones get the 2K lightmaps; only the current day/night one blocks the intro, the other streams in after
const LM = isTouch || Math.max(screen.width, screen.height) * devicePixelRatio < 1800 ? "-2k" : "";
const startNight = (() => { const h = new Date().getHours(); return h >= 18 || h < 6; })();
const firstTex = rawTex(texLoader.load(`./assets/bake-${startNight ? "night" : "day"}${LM}.jpg`));
const shared = { uDay: { value: firstTex }, uNight: { value: firstTex }, uMix: { value: 0 }, uTime: { value: 0 } };
// screen size of point sprites (glows, sparkles, steam): follows the window and the camera's field of view
const uPointScale = { value: 1 };
function updatePointScale() {
  uPointScale.value = innerHeight * pixelRatio * Math.tan(THREE.MathUtils.degToRad(15)) / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
}
function loadOtherLightmap() {
  plainLoader.load(`./assets/bake-${startNight ? "day" : "night"}${LM}.jpg`, (t) => { shared[startNight ? "uDay" : "uNight"].value = rawTex(t); });
}
const VS = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`;
const makeBaked = () => new THREE.ShaderMaterial({
  uniforms: { ...shared, uHover: { value: 0 } }, vertexShader: VS,
  fragmentShader: `uniform sampler2D uDay, uNight; uniform float uMix, uHover, uTime; varying vec2 vUv;
    void main(){
      vec3 c = mix(texture2D(uDay, vUv).rgb, texture2D(uNight, vUv).rgb, uMix);
      c += uHover * (0.13 + 0.05 * sin(uTime * 5.0)) * vec3(1.0, 0.62, 0.8);
      gl_FragColor = vec4(c, 1.0);
    }`,
});
const baseMat = makeBaked();
const groupMats = {};

// photo prints in the room (cover-fit, dimmer at night)
const blankTex = (() => { const c = document.createElement("canvas"); c.width = c.height = 4; const x = c.getContext("2d");
  x.fillStyle = "#fbe3ea"; x.fillRect(0, 0, 4, 4); return rawTex(new THREE.CanvasTexture(c)); })();
function fitVec(img, aspect, bias = 0.3) {   // repeat.xy, offset.xy so the image covers a plane of this aspect
  const ia = img.width / img.height;
  return ia > aspect ? new THREE.Vector4(aspect / ia, 1, (1 - aspect / ia) / 2, 0) : new THREE.Vector4(1, ia / aspect, 0, (1 - ia / aspect) * bias);
}
const picMat = () => new THREE.ShaderMaterial({
  uniforms: { map: { value: blankTex }, uFit: { value: new THREE.Vector4(1, 1, 0, 0) }, uMix: shared.uMix, uHover: { value: 0 }, uTime: shared.uTime },
  vertexShader: VS,
  fragmentShader: `uniform sampler2D map; uniform vec4 uFit; uniform float uMix, uHover, uTime; varying vec2 vUv;
    void main(){
      vec3 c = texture2D(map, vUv * uFit.xy + uFit.zw).rgb;
      c *= mix(vec3(0.98, 0.96, 0.96), vec3(0.72, 0.58, 0.62), uMix);
      c += uHover * 0.12 * vec3(1.0, 0.7, 0.85);
      gl_FragColor = vec4(c, 1.0);
    }`,
});
// mirrors: crossfade between photos with a soft sheen
const mirrorMat = () => new THREE.ShaderMaterial({
  uniforms: { uA: { value: blankTex }, uB: { value: blankTex }, uFitA: { value: new THREE.Vector4(1, 1, 0, 0) }, uFitB: { value: new THREE.Vector4(1, 1, 0, 0) },
    uFade: { value: 0 }, uMix: shared.uMix, uTime: shared.uTime, uHover: { value: 0 } },
  vertexShader: VS,
  fragmentShader: `uniform sampler2D uA, uB; uniform vec4 uFitA, uFitB; uniform float uFade, uMix, uTime, uHover; varying vec2 vUv;
    void main(){
      vec3 c = mix(texture2D(uA, vUv * uFitA.xy + uFitA.zw).rgb, texture2D(uB, vUv * uFitB.xy + uFitB.zw).rgb, uFade);
      float vig = smoothstep(0.95, 0.25, distance(vUv, vec2(0.5, 0.5)));
      float band = vUv.x * 0.9 + vUv.y * 0.5 - mod(uTime * 0.11, 2.6) + 0.4;
      float sheen = smoothstep(0.07, 0.0, abs(band)) * 0.22 + smoothstep(0.02, 0.0, abs(band - 0.12)) * 0.12;
      c = mix(vec3(1.0, 0.93, 0.96), c, 0.9) * (0.78 + 0.22 * vig) + sheen;
      c *= mix(1.0, 0.9, uMix);
      c += uHover * 0.1 * vec3(1.0, 0.7, 0.85);
      gl_FragColor = vec4(c, 1.0);
    }`,
});
// sheer curtains and canopy: translucent, swaying from the top
const sheerMat = (dir, amp, phase) => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, side: THREE.DoubleSide,
  uniforms: { uTime: shared.uTime, uMix: shared.uMix, uDir: { value: new THREE.Vector3(...dir) }, uAmp: { value: amp }, uPhase: { value: phase } },
  vertexShader: `uniform float uTime, uAmp, uPhase; uniform vec3 uDir; varying vec2 vUv; varying float vF;
    void main(){
      vUv = uv; vec3 p = position;
      float k = pow(1.0 - uv.y, 1.5);
      float w = sin(uTime * 1.05 + uPhase + p.y * 2.0 + uv.x * 3.5) * 0.65 + sin(uTime * 0.63 + uPhase * 2.0 + uv.x * 8.0) * 0.35;
      p += uDir * w * uAmp * k;
      vF = sin(uv.x * 58.0 + w * 0.6);
      gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
    }`,
  fragmentShader: `uniform float uMix; varying vec2 vUv; varying float vF;
    void main(){
      vec3 c = mix(vec3(1.0, 0.96, 0.975), vec3(0.78, 0.62, 0.8), uMix);
      float a = 0.3 + 0.1 * vF + 0.1 * (1.0 - vUv.y);
      gl_FragColor = vec4(c, clamp(a, 0.14, 0.52));
    }`,
});
const glassMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, uniforms: { uMix: shared.uMix },
  vertexShader: `varying vec3 vN; varying vec3 vV;
    void main(){ vN = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position, 1.0); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }`,
  fragmentShader: `uniform float uMix; varying vec3 vN; varying vec3 vV;
    void main(){ float f = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 2.2);
      vec3 c = mix(vec3(1.0, 0.94, 0.97), vec3(1.0), f) * mix(1.0, 0.75, uMix);
      gl_FragColor = vec4(c, 0.07 + 0.55 * f); }`,
});
// painted garden behind the window: pastel sky, clouds, hills, blossom trees; stars, moon and fireflies at night
const skyMat = new THREE.ShaderMaterial({
  side: THREE.DoubleSide, uniforms: { uMix: shared.uMix, uTime: shared.uTime }, vertexShader: VS,
  fragmentShader: `uniform float uMix, uTime; varying vec2 vUv;
    float hash(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }
    float noise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
      return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
    float hill1(float x){ return 0.36 + 0.05 * sin(x * 7.0 + 1.0) + 0.025 * sin(x * 17.0); }
    void main(){
      vec2 p = vec2(vUv.x, 1.0 - vUv.y); float y = p.y;
      vec3 day = mix(vec3(1.0, 0.88, 0.92), vec3(0.6, 0.81, 0.95), smoothstep(0.3, 1.0, y));
      vec3 nig = mix(vec3(0.34, 0.21, 0.42), vec3(0.06, 0.05, 0.17), smoothstep(0.25, 1.0, y));
      vec3 c = mix(day, nig, uMix);
      vec2 sp = vec2(0.74, 0.8); float d = distance(p * vec2(1.0, 1.15), sp * vec2(1.0, 1.15));
      c += (1.0 - uMix) * (smoothstep(0.08, 0.06, d) * vec3(0.3, 0.22, 0.08) + smoothstep(0.4, 0.0, d) * vec3(0.22, 0.15, 0.1));
      float moon = smoothstep(0.055, 0.05, d) - smoothstep(0.055, 0.05, distance(p * vec2(1.0, 1.15), (sp + vec2(0.028, 0.02)) * vec2(1.0, 1.15)));
      c = mix(c, vec3(1.0, 0.96, 0.88), uMix * clamp(moon, 0.0, 1.0));
      c += uMix * smoothstep(0.3, 0.0, d) * vec3(0.12, 0.09, 0.18);
      vec2 g = floor(p * vec2(80.0, 90.0));
      c += uMix * step(0.985, hash(g)) * (0.5 + 0.5 * sin(uTime * 2.0 + hash(g) * 40.0)) * smoothstep(0.4, 0.7, y);
      float cl = noise(vec2(p.x * 3.0 + uTime * 0.02, p.y * 6.0)) * noise(vec2(p.x * 5.0 - uTime * 0.013, p.y * 9.0 + 3.0));
      cl = smoothstep(0.2, 0.46, cl) * smoothstep(0.45, 0.8, y);
      c = mix(c, mix(vec3(1.0, 0.97, 0.985), vec3(0.42, 0.32, 0.52), uMix), cl * 0.85);
      float h1 = hill1(p.x), h2 = 0.25 + 0.06 * sin(p.x * 5.0 + 2.5) + 0.02 * sin(p.x * 21.0);
      c = mix(c, mix(vec3(0.74, 0.85, 0.72), vec3(0.2, 0.16, 0.3), uMix), smoothstep(h1 + 0.004, h1 - 0.004, y));
      for (int i = 0; i < 7; i++) {
        float fx = 0.06 + float(i) * 0.145 + 0.03 * sin(float(i) * 3.1);
        float t = smoothstep(0.034, 0.026, distance(p * vec2(1.0, 1.3), vec2(fx, hill1(fx) + 0.025) * vec2(1.0, 1.3)));
        c = mix(c, mix(vec3(0.99, 0.74, 0.83), vec3(0.45, 0.26, 0.44), uMix), t);
      }
      c = mix(c, mix(vec3(0.6, 0.78, 0.58), vec3(0.13, 0.12, 0.23), uMix), smoothstep(h2 + 0.004, h2 - 0.004, y));
      for (int i = 0; i < 9; i++) {
        vec2 fp = vec2(fract(0.11 * float(i) + 0.04 * sin(uTime * 0.3 + float(i))), 0.08 + 0.16 * fract(0.37 * float(i)) + 0.03 * sin(uTime * 0.8 + float(i) * 2.0));
        c += uMix * smoothstep(0.012, 0.0, distance(p, fp)) * (0.5 + 0.5 * sin(uTime * 3.0 + float(i) * 5.0)) * vec3(1.0, 0.9, 0.5);
      }
      gl_FragColor = vec4(c, 1.0);
    }`,
});

// soft round sprite used by glows, sparkles and petals' shine
const glowTex = (() => {
  const c = document.createElement("canvas"); c.width = c.height = 64;
  const x = c.getContext("2d"); const g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  g.addColorStop(0, "rgba(255,255,255,1)"); g.addColorStop(0.25, "rgba(255,255,255,0.55)"); g.addColorStop(1, "rgba(255,255,255,0)");
  x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c);
})();

// ================================================================ room
const anim = {}, pickables = [], picMeshes = {}, mirrors = {}, tagMeshes = {};
const anchors = {};
let room, glowPoints, jarPos = new THREE.Vector3(1.55, 0.7, -2.72), windowPos = new THREE.Vector3(-2.9, 1.8, -0.8);
const nodeToKey = Object.fromEntries(Object.entries(SECTIONS).map(([k, s]) => [s.node, k]));
nodeToKey.Click_Music = "music";
const draco = new DRACOLoader();
draco.setDecoderPath("https://www.gstatic.com/draco/versioned/decoders/1.5.7/");
const gltfLoader = new GLTFLoader(manager);
gltfLoader.setDRACOLoader(draco);

gltfLoader.load("./assets/room.glb", (gltf) => {
  room = gltf.scene;
  scene.add(room);
  room.updateMatrixWorld(true);
  const sectionOf = (o) => { for (let p = o; p; p = p.parent) if (nodeToKey[p.name]) return nodeToKey[p.name]; return null; };
  const animOf = (o) => { for (let p = o.parent; p; p = p.parent) if (p.name.startsWith("Anim_")) return p; return null; };
  const glows = [];
  const baked = [];
  room.traverse((o) => {
    if (o.name.startsWith("Anim_")) anim[o.name] = o;
    if (!o.isMesh) return;
    const n = o.name, sec = sectionOf(o);
    o.userData.section = sec;
    if (n === "Sky") { o.material = skyMat; o.renderOrder = -1; if (sec) pickables.push(o); }
    else if (n.startsWith("Pic_")) { o.material = picMat(); picMeshes[n] = o; if (sec) pickables.push(o); }
    else if (n.startsWith("Tag_")) { o.material = picMat(); tagMeshes[n] = o; if (sec) pickables.push(o); }
    else if (n.startsWith("Mirror_")) { o.material = mirrorMat(); mirrors[n] = { mesh: o }; if (sec) pickables.push(o); }
    else if (n.startsWith("Sheer_")) {
      o.material = n.includes("Win") ? sheerMat([1, 0, 0], 0.05, n.endsWith("R") ? 1.7 : 0) : sheerMat([0, 0, 1], 0.045, n.endsWith("R") ? 2.4 : 0.6);
      o.renderOrder = 2;
    } else if (n.startsWith("Glass_")) { o.geometry.computeVertexNormals(); o.material = glassMat; o.renderOrder = 3; }
    else {
      if (/^(Bulb_|VBulb_)/.test(n)) glows.push({ p: o.getWorldPosition(new THREE.Vector3()), kind: n[0] === "V" ? 1 : n.includes("_W") ? 2 : 0 });
      if (/^Tea_\d$/.test(n)) tea.cups[+n.slice(4)] = o.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(0, 0.003, 0));
      if (n === "TeapotSpout") tea.tipWorld = highestPoint(o);
      baked.push(o);
    }
  });
  buildHotspots();
  for (const k of ["Eye", "Look"]) { const e = room.getObjectByName("Seat_" + k); if (e) seat[k.toLowerCase()] = e.getWorldPosition(new THREE.Vector3()); }
  mergeBaked(baked, sectionOf, animOf);
  setupTea();
  const jar = room.getObjectByName("Glass_Jar"); if (jar) jar.getWorldPosition(jarPos);
  buildGlows(glows);
  fitPlaneAspects();
  setupTags();
  unlocked.then(loadRoomPhotos);
});

// one draw call per (animated pivot, section) instead of ~1000 tiny meshes
function mergeBaked(meshes, sectionOf, animOf) {
  const buckets = new Map();
  for (const o of meshes) {
    const sec = o.userData.section, a = animOf(o);
    const key = (a ? a.uuid : "root") + "|" + (sec || "static");
    if (!buckets.has(key)) buckets.set(key, { a, sec, geos: [] });
    const g = o.geometry.clone();
    for (const name of Object.keys(g.attributes)) if (name !== "position" && name !== "uv") g.deleteAttribute(name);
    if (!g.index) g.setIndex([...Array(g.attributes.position.count).keys()]);
    const m = a ? a.matrixWorld.clone().invert().multiply(o.matrixWorld) : o.matrixWorld;
    g.applyMatrix4(m);
    buckets.get(key).geos.push(g);
  }
  for (const o of meshes) o.parent.remove(o);
  for (const { a, sec, geos } of buckets.values()) {
    const merged = mergeGeometries(geos, false);
    const mat = sec ? (groupMats[sec] ||= makeBaked()) : baseMat;
    const mesh = new THREE.Mesh(merged, mat);
    mesh.userData.section = sec;
    (a || room).add(mesh);
    if (a) mesh.matrixAutoUpdate = true;
    else { mesh.position.set(0, 0, 0); mesh.matrixAutoUpdate = false; mesh.updateMatrix(); }
    if (sec) pickables.push(mesh);
  }
  room.updateMatrixWorld(true);
}
// width / height of a flat photo plane, measured along its u and v directions
function planeAspect(geo) {
  const pos = geo.attributes.position, uv = geo.attributes.uv, p = new THREE.Vector3(), q = new THREE.Vector3();
  let w = 0, h = 0;
  for (let i = 0; i < pos.count; i++) for (let j = i + 1; j < pos.count; j++) {
    const du = Math.abs(uv.getX(i) - uv.getX(j)), dv = Math.abs(uv.getY(i) - uv.getY(j));
    const d = p.fromBufferAttribute(pos, i).distanceTo(q.fromBufferAttribute(pos, j));
    if (du > 0.3 && dv < 0.02) w = Math.max(w, d / du);
    if (dv > 0.3 && du < 0.02) h = Math.max(h, d / dv);
  }
  return w && h ? w / h : 1;
}
function fitPlaneAspects() {
  for (const m of [...Object.values(picMeshes), ...Object.values(mirrors).map((x) => x.mesh)]) m.userData.aspect = planeAspect(m.geometry);
}

// ================================================================ photos in the room
const texCache = new Map();
function photoTex(id, size) {
  const k = id + size;
  if (!texCache.has(k)) texCache.set(k, photoURL(id, size).then((u) => new Promise((res) => plainLoader.load(u, (t) => res(rawTex(t)), undefined, () => res(null)))));
  return texCache.get(k);
}
async function loadRoomPhotos() {
  for (const [slot, id] of Object.entries(SLOTS)) {
    const mesh = picMeshes[slot]; if (!mesh || !PHOTOS[id]) continue;
    photoTex(id, slot === "Pic_F02" ? "m" : "t").then((t) => {
      if (!t) return;
      mesh.material.uniforms.map.value = t;
      mesh.material.uniforms.uFit.value = fitVec(t.image, mesh.userData.aspect || 1, 0.3);
    });
  }
  startMirror("Mirror_Vanity", SETS.mirror.map((p) => p.id), 5200);
  startMirror("Mirror_Long", SETS.lookbook.map((p) => p.id), 6400, 2600);
}
function startMirror(name, ids, every, delay = 0) {
  const M = mirrors[name]; if (!M || !ids.length) return;
  Object.assign(M, { ids, i: 0, fading: false });
  const u = M.mesh.material.uniforms, aspect = M.mesh.userData.aspect || 0.6;
  M.show = async (id) => {
    const t = await photoTex(id, "m"); if (!t) return;
    u.uB.value = t; u.uFitB.value = fitVec(t.image, aspect, 0.25);
    M.fadeStart = clock.elapsedTime; M.fading = true;
  };
  photoTex(ids[0], "m").then((t) => { if (t) { u.uA.value = t; u.uFitA.value = fitVec(t.image, aspect, 0.25); } });
  setTimeout(() => { M.timer = setInterval(() => { if (!M.hold) { M.i = (M.i + 1) % ids.length; M.show(ids[M.i]); } }, every); }, delay);
  ids.slice(1, 4).forEach((id) => photoTex(id, "m"));
}
function updateMirrors() {
  for (const M of Object.values(mirrors)) {
    if (!M.fading) continue;
    const u = M.mesh.material.uniforms, k = Math.min(1, (clock.elapsedTime - M.fadeStart) / 1.3);
    u.uFade.value = k * k * (3 - 2 * k);
    if (k >= 1) { u.uA.value = u.uB.value; u.uFitA.value = u.uFitB.value; u.uFade.value = 0; M.fading = false; }
  }
}

// ================================================================ ambience: glows, petals, sparkles, butterflies
function buildGlows(list) {
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(list.flatMap((b) => [b.p.x, b.p.y, b.p.z]), 3));
  g.setAttribute("aKind", new THREE.Float32BufferAttribute(list.map((b) => b.kind), 1));
  g.setAttribute("aPh", new THREE.Float32BufferAttribute(list.map(() => Math.random() * 6.28), 1));
  glowPoints = new THREE.Points(g, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uTime: shared.uTime, uMix: shared.uMix, uMap: { value: glowTex }, uScale: uPointScale },
    vertexShader: `attribute float aKind, aPh; uniform float uTime, uMix, uScale; varying float vA; varying float vK;
      void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0);
        float tw = aKind > 1.5 ? 0.55 + 0.45 * sin(uTime * 2.2 + aPh) : (aKind > 0.5 ? 1.0 : 0.6 + 0.4 * sin(uTime * 1.6 + aPh));
        vA = tw * mix(0.22, 1.0, uMix); vK = aKind;
        gl_PointSize = (aKind > 0.5 && aKind < 1.5 ? 0.16 : 0.1) * uScale / -mv.z;
        gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform sampler2D uMap; varying float vA; varying float vK;
      void main(){ vec4 t = texture2D(uMap, gl_PointCoord); vec3 c = vK > 0.5 && vK < 1.5 ? vec3(1.0, 0.92, 0.8) : vec3(1.0, 0.78, 0.55);
        gl_FragColor = vec4(c * t.a * vA, t.a * vA); }`,
  }));
  scene.add(glowPoints);
  // big soft glows: neon sign, ring light, mushroom lamp
  const add = (pos, sx, sy, col, day, night) => {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: col, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    s.position.copy(pos); s.scale.set(sx, sy, 1); s.userData = { day, night }; scene.add(s); bigGlows.push(s);
  };
  add(new THREE.Vector3(-1.7, 2.5, -2.85), 2.6, 1.0, 0xff5fa2, 0.035, 0.2);
  add(new THREE.Vector3(-2.4, 1.62, 0.6), 0.75, 0.75, 0xfff0f6, 0.15, 0.5);
  add(new THREE.Vector3(-1.08, 0.75, -2.79), 0.7, 0.5, 0xffb0c8, 0.05, 0.45);
}
const bigGlows = [];

// falling petals (from the window, drifting across the room)
const PETALS = 56;
const petalGeo = (() => {
  const s = new THREE.Shape(); s.moveTo(0, -0.5); s.bezierCurveTo(0.45, -0.3, 0.42, 0.35, 0.08, 0.5); s.lineTo(0, 0.38); s.lineTo(-0.08, 0.5);
  s.bezierCurveTo(-0.42, 0.35, -0.45, -0.3, 0, -0.5);
  const g = new THREE.ShapeGeometry(s, 6); g.scale(0.045, 0.045, 0.045); return g;
})();
const petalMat = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, transparent: true, opacity: 0.92, depthWrite: false });
const petals = new THREE.InstancedMesh(petalGeo, petalMat, PETALS);
petals.frustumCulled = false;
const petalCols = [0xf7b6c8, 0xfbd2de, 0xf29bb5, 0xffe4ec, 0xf5c1d4].map((c) => new THREE.Color(c));
const petalData = [...Array(PETALS)].map((_, i) => spawnPetal({}, true, i));
function spawnPetal(p, first = false, i = 0) {
  const fromWindow = Math.random() < 0.6;
  p.pos = fromWindow
    ? new THREE.Vector3(-2.85 + Math.random() * 0.3, 1.2 + Math.random() * 1.6, -0.15 - Math.random() * 1.3)
    : new THREE.Vector3(-2.6 + Math.random() * 5.2, 3.0 + Math.random() * 0.6, -2.6 + Math.random() * 5.2);
  if (first) p.pos.y = 0.2 + Math.random() * 2.8;
  p.vel = new THREE.Vector3(fromWindow ? 0.14 + Math.random() * 0.22 : (Math.random() - 0.5) * 0.06, -0.07 - Math.random() * 0.08, (Math.random() - 0.3) * 0.1);
  p.rot = new THREE.Euler(Math.random() * 6, Math.random() * 6, Math.random() * 6);
  p.spin = new THREE.Vector3(Math.random() * 1.4, Math.random() * 1.8, Math.random() * 1.2);
  p.ph = Math.random() * 6.28; p.s = 0.7 + Math.random() * 0.7;
  return p;
}
petalData.forEach((p, i) => petals.setColorAt(i, petalCols[i % petalCols.length]));
scene.add(petals);
let petalBoost = 0;

// sparkles drifting up through the room
const SPARK = 140;
const sparkGeo = new THREE.BufferGeometry();
sparkGeo.setAttribute("position", new THREE.Float32BufferAttribute([...Array(SPARK)].flatMap(() => [-2.8 + Math.random() * 5.6, Math.random() * 3.1, -2.8 + Math.random() * 5.6]), 3));
sparkGeo.setAttribute("aPh", new THREE.Float32BufferAttribute([...Array(SPARK)].map(() => Math.random() * 100), 1));
const sparks = new THREE.Points(sparkGeo, new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  uniforms: { uTime: shared.uTime, uMix: shared.uMix, uMap: { value: glowTex }, uScale: uPointScale },
  vertexShader: `attribute float aPh; uniform float uTime, uMix, uScale; varying float vA; varying float vH;
    void main(){ vec3 p = position; p.y = mod(p.y + uTime * (0.04 + fract(aPh) * 0.05), 3.1); p.x += sin(uTime * 0.4 + aPh) * 0.15; p.z += cos(uTime * 0.3 + aPh) * 0.15;
      vec4 mv = modelViewMatrix * vec4(p, 1.0);
      vA = (0.5 + 0.5 * sin(uTime * 2.5 + aPh * 3.0)) * mix(0.35, 0.95, uMix) * smoothstep(0.0, 0.4, p.y) * smoothstep(3.1, 2.6, p.y);
      vH = fract(aPh * 7.3);
      gl_PointSize = (0.035 + 0.03 * fract(aPh * 3.1)) * uScale / -mv.z; gl_Position = projectionMatrix * mv; }`,
  fragmentShader: `uniform sampler2D uMap; varying float vA; varying float vH;
    void main(){ vec4 t = texture2D(uMap, gl_PointCoord); vec3 c = mix(vec3(1.0, 0.72, 0.85), vec3(1.0, 0.9, 0.62), vH);
      gl_FragColor = vec4(c * t.a * vA, t.a * vA); }`,
}));
scene.add(sparks);

// star burst out of the jar (Little Reasons)
const BURST = 18;
const burstGeo = new THREE.BufferGeometry();
burstGeo.setAttribute("position", new THREE.Float32BufferAttribute(new Array(BURST * 3).fill(0), 3));
const burst = new THREE.Points(burstGeo, new THREE.PointsMaterial({ map: glowTex, size: 0.07, color: 0xffd6e6, transparent: true, depthWrite: false,
  blending: THREE.AdditiveBlending, opacity: 0 }));
const burstData = [...Array(BURST)].map(() => ({ v: new THREE.Vector3() }));
let burstT = 9;
scene.add(burst);
function starBurst() {
  burstT = 0;
  burstData.forEach((b) => b.v.set((Math.random() - 0.5) * 0.5, 0.5 + Math.random() * 0.6, (Math.random() - 0.5) * 0.5));
}

// butterflies
const wingShape = (() => {
  const s = new THREE.Shape(); s.moveTo(0, 0); s.bezierCurveTo(0.3, 0.45, 0.85, 0.5, 0.75, 0.05); s.bezierCurveTo(0.7, -0.2, 0.45, -0.45, 0, -0.08);
  const g = new THREE.ShapeGeometry(s, 8); g.scale(0.07, 0.07, 0.07); g.rotateX(-Math.PI / 2); return g;
})();
const butterflies = [
  { c: 0xf6a3c2, a: new THREE.Vector3(-2.2, 1.7, -0.7), r: [0.55, 0.35, 0.6], sp: 0.45 },
  { c: 0xc9b2f2, a: new THREE.Vector3(2.2, 1.35, -2.2), r: [0.45, 0.3, 0.4], sp: 0.55 },
  { c: 0xffc9a8, a: new THREE.Vector3(0.4, 2.1, -1.9), r: [0.9, 0.25, 0.35], sp: 0.35 },
].map((b) => {
  const m = new THREE.MeshBasicMaterial({ color: b.c, side: THREE.DoubleSide });
  const grp = new THREE.Group(), L = new THREE.Mesh(wingShape, m), R = new THREE.Mesh(wingShape, m);
  R.scale.x = -1;
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.004, 0.035, 2, 6), new THREE.MeshBasicMaterial({ color: 0x6b4a5a }));
  body.rotation.x = Math.PI / 2;
  grp.add(L, R, body); scene.add(grp);
  return { ...b, grp, L, R, ph: Math.random() * 6, m };
});

// ================================================================ Tea for Two: steam over the cups, the pour, the tea stream
const tea = { cups: [], tipWorld: null, tipLocal: null, axis: null, pourT: -1, boost: 0, steam: [] };
function highestPoint(mesh) {   // world-space top of a mesh (the tip of the teapot's spout)
  const pos = mesh.geometry.attributes.position, v = new THREE.Vector3(), best = new THREE.Vector3(0, -1e9, 0);
  for (let i = 0; i < pos.count; i++) { v.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld); if (v.y > best.y) best.copy(v); }
  return best;
}
function makeSteam(origin) {   // two curly wisps on a camera-facing quad, like an illustrated cup of tea
  const u = { uTime: shared.uTime, uMix: shared.uMix, uBoost: { value: 0 }, uOrigin: { value: origin.clone() }, uPh: { value: Math.random() * 6 } };
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: u,
    vertexShader: `uniform vec3 uOrigin; uniform float uBoost; varying vec2 vUv;
      void main(){
        vUv = uv;
        vec2 size = vec2(0.075, 0.14 * (1.0 + 0.45 * uBoost));
        vec4 c = modelViewMatrix * vec4(uOrigin + vec3(0.0, size.y * 0.5 + 0.004, 0.0), 1.0);
        gl_Position = projectionMatrix * (c + vec4(position.xy * size, 0.0, 0.0));
      }`,
    fragmentShader: `uniform float uTime, uBoost, uMix, uPh; varying vec2 vUv;
      float wisp(float x, float y, float ph, float w){
        float c = 0.5 + 0.16 * sin(y * 7.5 - uTime * 2.4 + ph) * (0.35 + y);
        return smoothstep(w, 0.0, abs(x - c));
      }
      void main(){
        float x = vUv.x, y = vUv.y;
        float fade = smoothstep(0.0, 0.2, y) * smoothstep(1.0, 0.5, y);
        float core = max(wisp(x + 0.14, y, uPh, 0.055), wisp(x - 0.14, y - 0.12, uPh + 2.2, 0.055));
        float halo = max(wisp(x + 0.14, y, uPh, 0.16), wisp(x - 0.14, y - 0.12, uPh + 2.2, 0.16));
        float k = (0.62 + 0.38 * uBoost) * fade;
        vec3 col = mix(vec3(0.86, 0.72, 0.78), mix(vec3(1.0), vec3(0.96, 0.92, 1.0), uMix), core);
        gl_FragColor = vec4(col, max(core, halo * 0.32) * k);
      }`,
  }));
  quad.frustumCulled = false;
  quad.renderOrder = 4;
  scene.add(quad);
  return u;
}
const STREAM_N = 26;
const streamGeo = new THREE.BufferGeometry();
streamGeo.setAttribute("position", new THREE.Float32BufferAttribute(new Array(STREAM_N * 3).fill(0), 3));
const teaStream = new THREE.Points(streamGeo, new THREE.PointsMaterial({ color: 0xd9996b, size: 0.013, transparent: true, opacity: 0, depthWrite: false }));
teaStream.frustumCulled = false;
scene.add(teaStream);
function setupTea() {
  const pv = anim.Anim_Teapot;
  if (pv && tea.tipWorld) {
    tea.tipLocal = pv.worldToLocal(tea.tipWorld.clone());
    const s = new THREE.Vector3(tea.tipLocal.x, 0, tea.tipLocal.z).normalize();
    tea.axis = new THREE.Vector3(s.z, 0, -s.x);   // horizontal, across the spout: a positive turn dips the spout
  }
  tea.steam = tea.cups.map((c) => (c ? makeSteam(c) : null));
}
function todaysBlend() {   // same blend all day, a new one tomorrow
  const d = new Date(), day = Math.floor((d - new Date(d.getFullYear(), 0, 0)) / 864e5);
  return TEA.blends[(d.getFullYear() * 7 + day) % TEA.blends.length];
}
function pour() {
  if (tea.pourT >= 0) return;
  tea.pourT = 0;
  const b = $("#pourBtn"); if (b) b.disabled = true;
  setTimeout(() => {
    tea.boost = 1;
    const bl = todaysBlend(), card = $("#blend");
    if (card) {
      $("#blendName").textContent = bl.name; $("#blendNote").textContent = bl.note;
      card.classList.remove("poured"); void card.offsetWidth; card.classList.add("poured");
    }
    toast(`A cup of ${bl.name}, just for you 💗`);
  }, 2300);
  setTimeout(() => { const b2 = $("#pourBtn"); if (b2) { b2.disabled = false; b2.textContent = "🫖 another cup"; } }, 3100);
}
function updateTea(dt, t) {
  const pv = anim.Anim_Teapot;
  if (pv && tea.axis) {
    let tilt = 0;
    if (tea.pourT >= 0) {
      const k = (tea.pourT += dt);
      tilt = k < 0.7 ? ease(k / 0.7) : k < 2.3 ? 1 : k < 3.0 ? 1 - ease((k - 2.3) / 0.7) : 0;
      if (k >= 3.0) tea.pourT = -1;
    }
    pv.quaternion.setFromAxisAngle(tea.axis, tilt * 0.8);
    const flowing = tea.pourT > 0.55 && tea.pourT < 2.4;
    teaStream.material.opacity += ((flowing ? 0.9 : 0) - teaStream.material.opacity) * Math.min(1, dt * 12);
    if (teaStream.material.opacity > 0.01 && tea.cups[1]) {
      pv.updateMatrixWorld();
      const a = pv.localToWorld(tea.tipLocal.clone()), c = tea.cups[1];
      const m = a.clone().lerp(c, 0.5).add(new THREE.Vector3(0, 0.03, 0));
      const pos = streamGeo.attributes.position;
      for (let i = 0; i < STREAM_N; i++) {   // droplets running along a little arc from the spout into her cup
        const u = (i / STREAM_N + t * 2.4) % 1, w = 1 - u;
        pos.setXYZ(i, w * w * a.x + 2 * w * u * m.x + u * u * c.x, w * w * a.y + 2 * w * u * m.y + u * u * c.y, w * w * a.z + 2 * w * u * m.z + u * u * c.z);
      }
      pos.needsUpdate = true;
    }
  }
  tea.boost = Math.max(0, tea.boost - dt * 0.1);
  tea.steam.forEach((u, i) => { if (u) u.uBoost.value = i === 1 ? tea.boost : 0; });
}
function initTea() {
  $("#pourBtn").onclick = pour;
  const seen = new Set(JSON.parse(localStorage.getItem("st_talk") || "[]"));
  const count = () => ($("#talkCount").textContent = `${seen.size} of ${TEA.talk.length} cards drawn`);
  count();
  const draw = () => {
    let pool = TEA.talk.map((_, i) => i).filter((i) => !seen.has(i));
    if (!pool.length) { seen.clear(); pool = TEA.talk.map((_, i) => i); toast("Whole deck done. Shuffling it again ☕"); }
    const i = pool[Math.floor(Math.random() * pool.length)];
    seen.add(i);
    localStorage.setItem("st_talk", JSON.stringify([...seen]));
    const card = $("#talk"), show = () => { $("#talkQ").textContent = TEA.talk[i]; card.classList.add("flipped"); };
    if (card.classList.contains("flipped")) { card.classList.remove("flipped"); setTimeout(show, 380); } else show();
    $("#talkBtn").textContent = "another card";
    count();
  };
  $("#talkBtn").onclick = draw;
  $("#talk").onclick = draw;
}

// ================================================================ trips: luggage tags in the room + boarding passes and a journal
// one tag per trip on the suitcase handle (newest on Tag_0); tags without a trip are hidden
function setupTags() {
  for (let k = 0; k < 3; k++) {
    const m = tagMeshes["Tag_" + k], str = tagMeshes[`Tag_${k}_Str`], trip = TRIPS.list[k];
    if (!m) continue;
    if (!trip) { m.visible = false; if (str) str.visible = false; continue; }
    const aspect = planeAspect(m.geometry);
    document.fonts.ready.then(() => { m.material.uniforms.map.value = tagTexture(trip, TRIPS.list.length - k, aspect); });
  }
}
function tagTexture(t, num, aspect) {
  const H = 512, W = Math.round(H * aspect), c = document.createElement("canvas");
  c.width = W; c.height = H;
  const x = c.getContext("2d"), col = t.tag?.color || "#f6c9d6", ink = t.tag?.ink || "#b4577a";
  x.fillStyle = col; x.fillRect(0, 0, W, H);
  x.strokeStyle = "rgba(255,255,255,0.9)"; x.lineWidth = 5; x.setLineDash([16, 10]); x.strokeRect(16, 16, W - 32, H - 32); x.setLineDash([]);
  x.fillStyle = "#fff8f4"; x.beginPath(); x.arc(W / 2, 50, 24, 0, Math.PI * 2); x.fill();           // reinforced hole
  x.strokeStyle = ink; x.lineWidth = 5; x.stroke();
  x.fillStyle = "#7a5a68"; x.beginPath(); x.arc(W / 2, 50, 10, 0, Math.PI * 2); x.fill();
  x.fillStyle = ink; x.textAlign = "center"; x.textBaseline = "middle";
  x.font = "700 24px Quicksand, sans-serif";
  x.fillText(`TRIP N° ${String(num).padStart(2, "0")}`, W / 2, 112);
  x.save(); x.translate(W / 2, H * 0.56); x.rotate(-Math.PI / 2);                                       // place name, vertical
  let fs = 96;
  const setF = () => (x.font = `${fs}px "Great Vibes", cursive`);
  setF();
  while (x.measureText(t.place).width > H * 0.5 && fs > 36) { fs -= 4; setF(); }
  x.fillText(t.place, 0, 4); x.restore();
  if (t.tag?.heart) {                                                                                  // little heart
    const hx = W / 2, hy = H - 92, r = 11;
    x.beginPath(); x.moveTo(hx, hy + r * 1.4);
    x.bezierCurveTo(hx - r * 2.2, hy, hx - r, hy - r * 1.5, hx, hy - r * 0.4);
    x.bezierCurveTo(hx + r, hy - r * 1.5, hx + r * 2.2, hy, hx, hy + r * 1.4); x.fill();
  }
  x.font = "700 22px Quicksand, sans-serif";
  x.fillText((t.tag?.sub || "").toUpperCase(), W / 2, H - 46);
  return rawTex(new THREE.CanvasTexture(c));
}

const tripPhotos = (key) => (SETS.trips || []).filter((p) => p.trip === key);
const dfmt = (d, o) => new Date(d + "T12:00:00").toLocaleDateString("en-GB", o);
function fmtRange(a, b) {
  const A = new Date(a + "T12:00:00"), B = new Date(b + "T12:00:00");
  return A.getMonth() === B.getMonth() && A.getFullYear() === B.getFullYear()
    ? `${A.getDate()}–${B.getDate()} ${dfmt(b, { month: "short", year: "numeric" })}`
    : `${dfmt(a, { day: "numeric", month: "short" })} – ${dfmt(b, { day: "numeric", month: "short", year: "numeric" })}`;
}
const passHTML = (t, on) => `
  <button class="pass${on ? " on" : ""}${t.theme ? " t-" + t.theme : ""}" data-trip="${t.key}">
    <span class="p-top"><b>boarding pass</b><span>${t.icon || "🧳"} ${esc(t.region || "")}</span></span>
    <span class="p-route"><span><small>from</small><b>${esc(TRIPS.pass.from)}</b></span><i>${t.via || (t.by === "plane" ? "✈️" : t.by === "car" ? "🚗" : "🚃")}</i><span><small>to</small><b>${esc(t.place)}</b></span></span>
    <span class="p-meta"><span><small>passengers</small>${esc(TRIPS.pass.passengers)}</span><span><small>dates</small>${fmtRange(t.from, t.to)}</span><span><small>seat</small>${esc(TRIPS.pass.seat)}</span></span>
    <span class="p-stub"><span class="bars"></span><small>${t.days.length} days · ${t.passNote ? esc(t.passNote) : `by ${esc(t.by)} · class: ${esc(TRIPS.pass.class)}`}</small></span>
  </button>`;
function routeSVG(t) {
  const W = 320, H = 92, byStop = t.days.length <= 2;
  const items = byStop
    ? t.days.flatMap((d) => d.stops.map((st) => ({ attr: `data-stop="${st.key}"`, label: st.name, icon: st.icon })))
    : t.days.map((d, i) => ({ attr: `data-day="${i}"`, label: `Day ${i + 1}: ${d.title}`, icon: d.stops[0].icon }));
  const n = items.length;
  const pts = items.map((_, i) => [24 + (i * (W - 48)) / Math.max(1, n - 1), byStop ? (i % 2 ? 68 : 30) : 54 + Math.sin(i * 1.25 + 0.6) * 18]);
  let d = `M${pts[0][0]},${pts[0][1]}`;
  for (let i = 1; i < n; i++) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i], mx = (x0 + x1) / 2; d += ` C${mx},${y0} ${mx},${y1} ${x1},${y1}`; }
  return `<div class="route${byStop ? " by-stop" : ""}"><svg viewBox="0 0 ${W} ${H}" aria-hidden="true"><path d="${d}" /></svg>${items.map((it, i) => `
    <button class="rdot" ${it.attr} style="left:${((pts[i][0] / W) * 100).toFixed(2)}%;top:${((pts[i][1] / H) * 100).toFixed(2)}%" aria-label="${esc(it.label)}"><b>${i + 1}</b><i>${it.icon}</i></button>`).join("")}</div>`;
}
function journalHTML(t) {
  const ph = tripPhotos(t.key), idx = new Map(ph.map((p, i) => [p.id, i])), pc = t.postcard;
  const stops = t.days.reduce((n, d) => n + d.stops.length, 0);
  return `
    <div class="trip-head"><h3>${esc(t.title)}</h3><p>${esc(t.intro)}</p>
      <p class="trip-stats"><span>${t.days.length} days</span><span>${stops} stops</span><span>${ph.length} photos</span></p></div>
    ${routeSVG(t)}
    ${t.days.map((d, i) => `
    <section class="day" id="tday-${i}">
      <div class="stamp" style="--r:${(i % 2 ? 1 : -1) * (5 + ((i * 7) % 6))}deg"><span>day ${i + 1}</span><b>${dfmt(d.date, { day: "numeric", month: "short" })}</b><span>${dfmt(d.date, { weekday: "short" })}</span></div>
      <h4>${esc(d.title)}</h4>
      ${d.stops.map((s) => {
        // captioned photos are the stop's featured prints (at least 6 show); the rest wait behind "+ N more"
        const all = ph.filter((p) => p.stop === s.key), want = Math.min(6, all.length);
        const shown = new Set(all.filter((p) => p.caption).map((p) => p.id));
        for (const p of all) { if (shown.size >= want) break; shown.add(p.id); }
        const more = all.length - shown.size;
        return `
      <div class="stop" id="tstop-${s.key}">
        <p class="stop-name"><span>${s.icon}</span>${esc(s.name)}</p>
        <p class="stop-note">${esc(s.note)}</p>
        <div class="prints">${all.map((p) => `
          <button class="${shown.has(p.id) ? "" : "extra"}" data-lb="trip:${t.key}" data-i="${idx.get(p.id)}">${imgTag(p.id, "t")}${p.caption ? `<span class="cap">${esc(p.caption)}</span>` : ""}</button>`).join("")}</div>
        ${more ? `<button class="more-btn" data-more="${more}">+ ${more} more photo${more > 1 ? "s" : ""}</button>` : ""}
      </div>`;
      }).join("")}
    </section>`).join("")}
    ${pc ? `
    <div class="postcard" id="postcard" role="button" tabindex="0" aria-label="Turn the postcard over"><div class="pc-flip">
      <div class="pc-face pc-front">${imgTag(pc.photo, "m")}<span class="pc-hello">${esc(pc.front)}</span></div>
      <div class="pc-face pc-back"><p>${esc(pc.back)}</p><span class="pc-sign">${esc(pc.sign)}</span>
        <span class="pc-stamp">${t.icon || "💌"}</span><span class="pc-to">to: ${esc(SITE.name)}<br />the pink room</span></div>
    </div></div>
    <p class="small center">tap the postcard to turn it over</p>` : ""}`;
}
function initTrips() {
  if (!TRIPS.list.length) return;
  const show = (key) => {
    const t = TRIPS.list.find((x) => x.key === key) || TRIPS.list[0], J = $("#journal");
    pBody.querySelectorAll(".pass").forEach((b) => b.classList.toggle("on", b.dataset.trip === t.key));
    J.innerHTML = journalHTML(t);
    J.className = t.theme ? "t-" + t.theme : "";
    J.querySelectorAll("[data-lb]").forEach((b) => (b.onclick = () => openLightbox(b.dataset.lb, +b.dataset.i)));
    J.querySelectorAll(".more-btn").forEach((b) => (b.onclick = () => {
      const st = b.closest(".stop"), open = st.classList.toggle("open"), n = +b.dataset.more;
      b.textContent = open ? "show fewer" : `+ ${n} more photo${n > 1 ? "s" : ""}`;
      if (!open) st.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }));
    J.querySelectorAll(".rdot").forEach((b) => (b.onclick = () =>
      $(b.dataset.stop ? "#tstop-" + b.dataset.stop : "#tday-" + b.dataset.day)?.scrollIntoView({ behavior: "smooth", block: "start" })));
    const pc = $("#postcard");
    if (pc) { pc.onclick = () => pc.classList.toggle("flipped"); pc.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pc.click(); } }; }
    hydrate(J);
  };
  pBody.querySelectorAll(".pass").forEach((b) => (b.onclick = () => show(b.dataset.trip)));
  show(TRIPS.list[0].key);
}

// ================================================================ hotspots
const hsLayer = $("#hotspots");
function buildHotspots() {
  for (const key of ORDER) {
    const node = room.getObjectByName(SECTIONS[key].node); if (!node) continue;
    const box = new THREE.Box3().setFromObject(node), c = box.getCenter(new THREE.Vector3());
    anchors[key] = { pos: new THREE.Vector3(c.x, box.max.y + 0.06, c.z), center: c };
    const el = document.createElement("button");
    el.className = "hs";
    el.setAttribute("aria-label", SECTIONS[key].label);
    el.innerHTML = `<span class="tag"><i>${SECTIONS[key].icon}</i><b>${esc(SECTIONS[key].label)}</b></span><span class="dot"></span>`;
    el.onclick = () => open(key);
    el.onmouseenter = () => setHover(key);
    el.onmouseleave = () => setHover(null);
    hsLayer.appendChild(el);
    anchors[key].el = el;
  }
  anchors.letter && (anchors.letter.pos.y += 0.08);
}
const tmpV = new THREE.Vector3();
function updateHotspots() {
  for (const k in anchors) {
    const a = anchors[k];
    tmpV.copy(a.pos).project(camera);
    a.el.classList.toggle("hide", tmpV.z > 1 || panelKey !== null || !controls.enabled);
    a.el.classList.toggle("hot", hoverKey === k);
    a.el.style.left = ((tmpV.x + 1) / 2) * innerWidth + "px";
    a.el.style.top = ((1 - tmpV.y) / 2) * innerHeight + "px";
  }
}

// ================================================================ hover / click
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
let hoverKey = null, downAt = null, lastHit = null;
function setHover(k) { if (hoverKey !== k) { hoverKey = k; canvas.style.cursor = k ? "pointer" : ""; } }
function pick(e) {
  mouse.set((e.clientX / innerWidth) * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  ray.setFromCamera(mouse, camera);
  const hit = ray.intersectObjects(pickables, false)[0];
  lastHit = hit ? hit.object : null;
  return hit ? hit.object.userData.section || null : null;
}
canvas.addEventListener("pointermove", (e) => { if (!isTouch) setHover(pick(e)); });
canvas.addEventListener("pointerdown", (e) => { downAt = [e.clientX, e.clientY]; });
canvas.addEventListener("pointerup", (e) => {
  if (!downAt || Math.hypot(e.clientX - downAt[0], e.clientY - downAt[1]) > 6) return;
  const k = pick(e);
  if (k === "music") toggleMusic();
  else if (k === "tea" && panelKey === "tea" && lastHit?.parent === anim.Anim_Teapot) pour();
  else if (k && k !== panelKey) open(k);
  else if (!k && panelKey) close();
});

// ================================================================ camera tweens
let tween = null;
const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
function tweenTo(pos, target, ms = 1400, done, fov = 30) {
  tween = { p0: camera.position.clone(), t0: controls.target.clone(), p1: pos, t1: target, f0: camera.fov, f1: fov, start: performance.now(), ms, done };
  controls.enabled = false;
}
// ---------------- sitting in the armchair: first-person, look around in place
const UP = new THREE.Vector3(0, 1, 0), seat = {};
const DEF_CONTROLS = { minDistance: 0.6, maxDistance: 30, minPolarAngle: 0.3, maxPolarAngle: 1.45, minAzimuthAngle: -0.25,
  maxAzimuthAngle: Math.PI / 2 + 0.25, rotateSpeed: 1, enableZoom: true };
let seated = false;
function seatView() {
  const portrait = innerWidth / innerHeight < 0.8, fov = portrait ? 70 : 62;
  const dir = seat.look.clone().sub(seat.eye), d = dir.length();
  dir.normalize();
  const tanH = Math.tan(THREE.MathUtils.degToRad(fov / 2));
  const right = dir.clone().cross(UP).normalize();
  if (innerWidth > 760) {                                                                        // turn right + glance down: tea set sits left of the panel
    dir.applyAxisAngle(UP, -Math.atan(0.24 * tanH * camera.aspect));
    dir.applyAxisAngle(right, -0.09);
  } else dir.applyAxisAngle(right, -Math.atan(0.6 * tanH));                                     // look down: tea set sits above the sheet
  return [seat.eye.clone(), seat.eye.clone().addScaledVector(dir, d), fov];
}
function sit() {   // orbit a point 12 cm in front of the eyes = turning your head
  const fwd = controls.target.clone().sub(camera.position).normalize();
  controls.target.copy(camera.position).addScaledVector(fwd, 0.12);
  const th = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target)).theta;
  const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
  Object.assign(controls, { minDistance: 0.12, maxDistance: 0.12, minPolarAngle: 0.55, maxPolarAngle: 1.8,
    minAzimuthAngle: wrap(th - 1.3), maxAzimuthAngle: wrap(th + 0.5), rotateSpeed: -0.45, enableZoom: false });   // more turn toward the bed than toward the open front
  seated = true;
}
function stand() {
  if (!seated) return;
  const fwd = camera.getWorldDirection(new THREE.Vector3());
  controls.target.copy(camera.position).addScaledVector(fwd, 1.8);
  Object.assign(controls, DEF_CONTROLS);
  seated = false;
}
function viewFor(key) {
  const a = anchors[key], V = VIEWS[key];
  const target = a.center.clone().add(new THREE.Vector3(0, V.ty || 0, 0)), dir = new THREE.Vector3(...V.dir).normalize();
  const dist = V.dist * (innerWidth / innerHeight < 0.8 ? 1.9 : 1);
  const pos = target.clone().addScaledVector(dir, dist);
  const right = new THREE.Vector3().crossVectors(dir, new THREE.Vector3(0, 1, 0)).normalize().negate();
  // desktop: object sits left of the side panel; phone: object sits in the band above the bottom sheet
  const sx = V.sx ?? 0.21;
  if (innerWidth > 760) { target.addScaledVector(right, dist * sx); pos.addScaledVector(right, dist * sx); }
  else { target.y -= dist * 0.12; pos.y -= dist * 0.12; }
  return [pos, target];
}

// ================================================================ panel + sections
const panel = $("#panel"), nav = $("#nav"), pBody = $("#pBody");
let panelKey = null;
for (const k of ORDER) {
  const b = document.createElement("button");
  b.textContent = SECTIONS[k].label; b.dataset.k = k; b.onclick = () => open(k);
  nav.appendChild(b);
}
$(".brand").onclick = () => open("home");

const RENDER = {
  home: () => `
    <p class="lead">${esc(HOME.intro)}</p>
    <p class="motto">${esc(SITE.motto)}</p>
    <ul class="explore">${HOME.explore.map(([k, t]) => `<li><button data-go="${k}"><span class="ico">${SECTIONS[k].icon}</span>${esc(t)}</button></li>`).join("")}</ul>
    <p class="tip">${esc(HOME.tip)}</p>`,
  moments: () => `
    <p class="lead">${esc(COPY.moments)}</p>
    <div class="timeline">${SETS.moments.map((p, i) => `
      <button class="tl" data-lb="moments" data-i="${i}">
        <span class="pol">${imgTag(p.id, "t")}</span>
        <span><span class="when">${fmtDate(PHOTOS[p.id].date)}</span><br /><span class="what">${esc(p.title)}</span><br /><span class="note">${esc(p.note)}</span></span>
      </button>`).join("")}</div>`,
  mirror: () => `
    <p class="lead">${esc(COPY.mirror)}</p>
    <p class="says" id="says">${esc(COMPLIMENTS[Math.floor(Math.random() * COMPLIMENTS.length)])}</p>
    <div class="masonry">${SETS.mirror.map((p, i) => `<button data-lb="mirror" data-i="${i}">${imgTag(p.id, "t")}<span class="cap">${esc(p.caption)}</span></button>`).join("")}</div>`,
  booth: () => `
    <p class="lead">${esc(COPY.booth)}</p>
    <div class="booth">
      <div class="stage" id="stage"><p class="ph-empty">The ring light is warming up.<br />Tap <b>open camera</b> when you're ready ✨</p></div>
      <div class="chips" id="frames">${Object.entries(FRAMES).map(([k, f], i) => `<button data-f="${k}" class="${i ? "" : "on"}"><span class="sw" style="background:${f.bg}"></span>${f.name}</button>`).join("")}</div>
      <div class="chips" id="modes"><button data-m="4" class="on">photo strip · 4 shots</button><button data-m="1">polaroid · 1 shot</button></div>
      <div class="row"><button class="btn" id="camBtn">open camera</button><button class="btn" id="shootBtn" disabled>start 📸</button></div>
      <div class="result" id="result"></div>
      <p class="privacy">🔒 ${esc(COPY.boothPrivacy)}</p>
    </div>`,
  lookbook: () => `
    <p class="lead">${esc(COPY.lookbook)}</p>
    <p class="vol"><span>Sweet Tingling</span><span>Vol. 1</span></p>
    <div class="look">${SETS.lookbook.map((p, i) => `
      <button data-lb="lookbook" data-i="${i}"><span class="frame">${imgTag(p.id, "t")}</span><span class="t">${esc(p.title)}</span><span class="n">${esc(p.note)}</span></button>`).join("")}</div>`,
  garden: () => `
    <p class="lead">${esc(COPY.garden)}</p>
    <div id="poemBox"></div>
    <div class="dots" id="poemDots">${POEMS.map((_, i) => `<button data-p="${i}" aria-label="Poem ${i + 1}"></button>`).join("")}</div>
    <div class="poemnav"><button class="btn ghost" id="poemPrev">‹ previous</button><button class="btn" id="poemNext">next poem ›</button></div>`,
  trips: () => `
    <p class="lead">${esc(TRIPS.lead)}</p>
    <div class="passes">${TRIPS.list.map((t, i) => passHTML(t, i === 0)).join("")}</div>
    <div id="journal"></div>
    <p class="tip center">${esc(TRIPS.more)}</p>`,
  reasons: () => `
    <div class="jarbox">
      <p class="lead">${esc(COPY.reasons)}</p>
      <p class="reason" id="reason">Tap the jar for a star.</p>
      <button class="btn" id="drawStar">✨ pick a paper star</button>
      <p class="count" id="starCount"></p>
      <ul class="seen" id="seenList"></ul>
    </div>`,
  tea: () => `
    <div class="teabox">
      <p class="lead">${esc(TEA.lead)}</p>
      <div class="teacard" id="blend">
        <span class="tag">today's blend</span>
        <h3 id="blendName">still steeping…</h3>
        <p id="blendNote">Pour the tea and I'll tell you what's in your cup.</p>
      </div>
      <div class="row"><button class="btn" id="pourBtn">🫖 pour the tea</button></div>
      <p class="subhead">tea talk</p>
      <p class="small">${esc(TEA.talkIntro)}</p>
      <div class="talk" id="talk"><div class="flip">
        <div class="face front"><span>☕</span><b>draw a card</b></div><div class="face back" id="talkQ"></div>
      </div></div>
      <div class="row"><button class="btn ghost" id="talkBtn">draw a card</button></div>
      <p class="count" id="talkCount"></p>
      <p class="tip">${esc(TEA.seatTip)}</p>
    </div>`,
  letter: () => `
    <div class="envelope" id="env"><div class="body"></div><div class="flap"></div><div class="seal">💗</div></div>
    <div class="paper">
      <p class="hi">${esc(LETTER.greeting)}</p>
      ${LETTER.paragraphs.map((p) => `<p>${esc(p)}</p>`).join("")}
      <p>${esc(LETTER.closing)}</p>
      <p class="sig">${esc(LETTER.signature)}</p>
    </div>`,
};
const AFTER = {
  home: () => pBody.querySelectorAll("[data-go]").forEach((b) => (b.onclick = () => open(b.dataset.go))),
  garden: initGarden, reasons: initReasons, booth: initBooth, tea: initTea, trips: initTrips,
  letter: () => { setTimeout(() => $("#env")?.classList.add("open"), 350); letterLift = 1; },
};

function open(key) {
  if (!anchors[key]) return;
  if (panelKey === "booth" && key !== "booth") stopCamera();
  stand();
  const s = SECTIONS[key];
  panelKey = key;
  $("#pEyebrow").textContent = s.eyebrow;
  $("#pTitle").textContent = s.title;
  pBody.innerHTML = RENDER[key]();
  pBody.querySelectorAll("[data-lb]").forEach((b) => (b.onclick = () => openLightbox(b.dataset.lb, +b.dataset.i)));
  hydrate(pBody);
  AFTER[key]?.();
  panel.scrollTop = 0;
  panel.classList.add("open");
  panel.classList.toggle("short", key === "tea");
  panel.setAttribute("aria-hidden", "false");
  nav.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b.dataset.k === key));
  history.replaceState(null, "", "#" + key);
  if (key === "tea" && seat.eye) {
    const [p, t, fov] = seatView();
    tweenTo(p, t, 1700, () => { controls.enabled = true; sit(); }, fov);
  } else {
    const [p, t] = viewFor(key);
    tweenTo(p, t, 1300, () => (controls.enabled = true));
  }
  $("#hint").classList.add("gone");
  if (key !== "letter") letterLift = 0;
}
function close() {
  if (panelKey === "booth") stopCamera();
  stand();
  panelKey = null; letterLift = 0;
  panel.classList.remove("open");
  panel.setAttribute("aria-hidden", "true");
  nav.querySelectorAll("button").forEach((b) => b.classList.remove("on"));
  history.replaceState(null, "", location.pathname);
  tweenTo(homePos(), HOME_TARGET.clone(), 1300, () => (controls.enabled = true));
}
$("#close").onclick = close;
addEventListener("hashchange", () => { const h = location.hash.slice(1); if (SECTIONS[h] && h !== panelKey && controls.enabled) open(h); });
const step = (d) => open(ORDER[(ORDER.indexOf(panelKey) + d + ORDER.length) % ORDER.length]);
$("#prev").onclick = () => step(-1);
$("#next").onclick = () => step(1);
addEventListener("keydown", (e) => {
  if (lb.open) {
    if (e.key === "Escape") closeLightbox();
    if (e.key === "ArrowRight") lbStep(1);
    if (e.key === "ArrowLeft") lbStep(-1);
    return;
  }
  if (e.target.tagName === "INPUT") return;
  if (e.key === "Escape" && panelKey) close();
  if (panelKey && e.key === "ArrowRight") step(1);
  if (panelKey && e.key === "ArrowLeft") step(-1);
});

// ---------------- garden of words
let poemI = 0;
function initGarden() {
  const show = (i) => {
    poemI = (i + POEMS.length) % POEMS.length;
    const p = POEMS[poemI];
    $("#poemBox").innerHTML = `<div class="poem"><h3>${esc(p.title)}</h3>${p.lines.map((l) => (l ? `<p>${esc(l)}</p>` : `<p class="gap"></p>`)).join("")}</div>`;
    pBody.querySelectorAll("#poemDots button").forEach((b, k) => b.classList.toggle("on", k === poemI));
    petalBoost = 1;
  };
  show(poemI);
  $("#poemNext").onclick = () => show(poemI + 1);
  $("#poemPrev").onclick = () => show(poemI - 1);
  pBody.querySelectorAll("#poemDots button").forEach((b) => (b.onclick = () => show(+b.dataset.p)));
}

// ---------------- little reasons
function initReasons() {
  const seen = new Set(JSON.parse(localStorage.getItem("st_seen") || "[]"));
  const render = () => {
    $("#starCount").textContent = `${seen.size} of ${REASONS.length} stars unfolded`;
    $("#seenList").innerHTML = [...seen].reverse().slice(1, 7).map((i) => `<li>${esc(REASONS[i])}</li>`).join("");
  };
  render();
  $("#drawStar").onclick = () => {
    let pool = REASONS.map((_, i) => i).filter((i) => !seen.has(i));
    if (!pool.length) { seen.clear(); pool = REASONS.map((_, i) => i); toast("All stars unfolded. Folding them again, just for you 💗"); }
    const i = pool[Math.floor(Math.random() * pool.length)];
    seen.delete(i); seen.add(i);
    localStorage.setItem("st_seen", JSON.stringify([...seen]));
    const el = $("#reason");
    el.textContent = REASONS[i]; el.classList.remove("pop"); void el.offsetWidth; el.classList.add("pop");
    starBurst(); render();
  };
}

// ---------------- photobooth (camera stays local)
const FRAMES = {
  blush: { name: "Blush", bg: "#f9d3df", ink: "#b4577a", deco: "heart", decoCol: "#ffffff" },
  lavender: { name: "Lavender Dream", bg: "#e4d6f4", ink: "#6e4e9a", deco: "star", decoCol: "#ffffff" },
  garden: { name: "Garden", bg: "#dcead3", ink: "#4f7a4a", deco: "flower", decoCol: "#f6b9cb" },
  midnight: { name: "Midnight", bg: "#2b2238", ink: "#f4d7a1", deco: "star", decoCol: "#f4d7a1" },
};
let stream = null, frameKey = "blush", shots = 4;
function stopCamera() { stream?.getTracks().forEach((t) => t.stop()); stream = null; }
function initBooth() {
  const stage = $("#stage"), camBtn = $("#camBtn"), shootBtn = $("#shootBtn");
  pBody.querySelectorAll("#frames button").forEach((b) => (b.onclick = () => {
    frameKey = b.dataset.f; pBody.querySelectorAll("#frames button").forEach((x) => x.classList.toggle("on", x === b));
  }));
  pBody.querySelectorAll("#modes button").forEach((b) => (b.onclick = () => {
    shots = +b.dataset.m; pBody.querySelectorAll("#modes button").forEach((x) => x.classList.toggle("on", x === b));
  }));
  camBtn.onclick = async () => {
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 960 } }, audio: false });
      stage.innerHTML = `<video id="vid" playsinline muted></video><p class="count" id="cnt"></p><div class="flash" id="flash"></div>`;
      const v = $("#vid"); v.srcObject = stream; await v.play();
      shootBtn.disabled = false; camBtn.textContent = "camera on ✓"; camBtn.disabled = true;
    } catch (err) {
      stage.innerHTML = `<p class="ph-empty">I couldn't open the camera 🥺<br />Please allow camera access for this page and try again.</p>`;
    }
  };
  shootBtn.onclick = async () => {
    const v = $("#vid"); if (!v) return;
    shootBtn.disabled = true;
    const caps = [];
    for (let i = 0; i < shots; i++) {
      for (const n of ["3", "2", "1"]) { $("#cnt").textContent = n; await sleep(700); }
      $("#cnt").textContent = "";
      const f = $("#flash"); f.classList.remove("go"); void f.offsetWidth; f.classList.add("go");
      caps.push(grab(v));
      await sleep(550);
    }
    await document.fonts.load('64px "Great Vibes"'); await document.fonts.load('600 24px "Quicksand"');
    const strip = shots === 4 ? composeStrip(caps) : composePolaroid(caps[0]);
    showResult(strip);
    shootBtn.disabled = false; shootBtn.textContent = "again 📸";
  };
}
function grab(v) {
  const w = v.videoWidth, h = v.videoHeight, tw = 900, th = 675;
  const s = Math.max(tw / w, th / h), c = document.createElement("canvas"); c.width = tw; c.height = th;
  const x = c.getContext("2d");
  x.translate(tw, 0); x.scale(-1, 1);
  x.filter = "brightness(1.07) saturate(1.1) contrast(1.03)";
  x.drawImage(v, (tw - w * s) / 2, (th - h * s) / 2, w * s, h * s);
  x.setTransform(1, 0, 0, 1, 0, 0); x.filter = "none";
  const g = x.createRadialGradient(tw / 2, th / 2, th * 0.3, tw / 2, th / 2, th * 0.85);
  g.addColorStop(0, "rgba(255,200,220,0)"); g.addColorStop(1, "rgba(255,170,200,0.22)");
  x.fillStyle = g; x.fillRect(0, 0, tw, th);
  return c;
}
function deco(x, kind, cx, cy, r, col) {
  x.fillStyle = col; x.beginPath();
  if (kind === "heart") {
    x.moveTo(cx, cy + r * 0.9); x.bezierCurveTo(cx - r * 1.6, cy - r * 0.2, cx - r * 0.6, cy - r * 1.4, cx, cy - r * 0.45);
    x.bezierCurveTo(cx + r * 0.6, cy - r * 1.4, cx + r * 1.6, cy - r * 0.2, cx, cy + r * 0.9);
  } else if (kind === "star") {
    for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + (i * Math.PI) / 5, rr = i % 2 ? r * 0.45 : r; x.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr); }
  } else {
    for (let i = 0; i < 5; i++) { const a = (i / 5) * Math.PI * 2; x.moveTo(cx, cy); x.arc(cx + Math.cos(a) * r * 0.55, cy + Math.sin(a) * r * 0.55, r * 0.48, 0, 7); }
    x.fill(); x.fillStyle = "#ffe59e"; x.beginPath(); x.arc(cx, cy, r * 0.32, 0, 7);
  }
  x.fill();
}
function frameDeco(x, W, H, f) {
  let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  x.globalAlpha = 0.85;
  for (let i = 0; i < 46; i++) deco(x, f.deco, rnd() * W, rnd() * H, 6 + rnd() * 10, f.decoCol);
  x.globalAlpha = 1;
}
function caption(x, W, y, f) {
  x.textAlign = "center"; x.fillStyle = f.ink;
  x.font = '74px "Great Vibes"'; x.fillText(SITE.name, W / 2, y);
  x.font = '600 22px "Quicksand"'; x.globalAlpha = 0.8;
  x.fillText(new Date().toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" }).toLowerCase() + "  ·  around my heart", W / 2, y + 40);
  x.globalAlpha = 1;
}
function composeStrip(caps) {
  const f = FRAMES[frameKey], pw = 600, ph = 450, m = 44, gap = 26, W = pw + m * 2, H = m + caps.length * (ph + gap) + 170;
  const c = document.createElement("canvas"); c.width = W; c.height = H; const x = c.getContext("2d");
  x.fillStyle = f.bg; x.fillRect(0, 0, W, H); frameDeco(x, W, H, f);
  caps.forEach((cap, i) => {
    const y = m + i * (ph + gap);
    x.fillStyle = "#fff"; x.fillRect(m - 6, y - 6, pw + 12, ph + 12);
    x.drawImage(cap, m, y, pw, ph);
  });
  caption(x, W, H - 100, f);
  return c;
}
function composePolaroid(cap) {
  const f = FRAMES[frameKey], W = 760, H = 900, c = document.createElement("canvas"); c.width = W; c.height = H;
  const x = c.getContext("2d");
  x.fillStyle = f.bg; x.fillRect(0, 0, W, H); frameDeco(x, W, H, f);
  x.fillStyle = "#fff"; x.shadowColor = "rgba(0,0,0,0.15)"; x.shadowBlur = 24; x.fillRect(50, 50, W - 100, H - 100); x.shadowBlur = 0;
  x.drawImage(cap, 80, 80, W - 160, (W - 160) * 0.75);
  caption(x, W, H - 170, { ...f, ink: f.deco === "star" && f.bg === "#2b2238" ? "#2b2238" : f.ink });
  return c;
}
function showResult(c) {
  c.toBlob((blob) => {
    const url = URL.createObjectURL(blob);
    const name = `sweet-tingling-photobooth-${new Date().toISOString().slice(0, 16).replace(/[:T]/g, "-")}.png`;
    const file = new File([blob], name, { type: "image/png" });
    const canShare = navigator.canShare?.({ files: [file] });
    $("#result").innerHTML = `<img src="${url}" alt="Your photobooth strip" />
      <div class="row" style="justify-content:center;margin-top:10px">
        <a class="btn" href="${url}" download="${name}">save it 💾</a>${canShare ? `<button class="btn ghost" id="shareBtn">share…</button>` : ""}
      </div>${isTouch ? `<p class="privacy" style="text-align:center">On a phone you can also long-press the strip to save it.</p>` : ""}`;
    if (canShare) $("#shareBtn").onclick = () => navigator.share({ files: [file], title: "Sweet Tingling photobooth" }).catch(() => {});
    $("#result").scrollIntoView({ behavior: "smooth", block: "nearest" });
    toast("Gorgeous. As expected 💗");
  }, "image/png");
}

// ================================================================ lightbox
const lb = { open: false, list: [], i: 0, set: "" };
function openLightbox(set, i) {
  lb.set = set;
  const src = set.startsWith("trip:") ? (SETS.trips || []).filter((p) => p.trip === set.slice(5)) : SETS[set];
  lb.list = src.map((p) => ({ id: p.id, cap: p.caption || p.title, note: p.note }));
  lb.open = true; $("#lightbox").classList.add("open"); $("#lightbox").setAttribute("aria-hidden", "false");
  showLb(i);
}
async function showLb(i) {
  lb.i = (i + lb.list.length) % lb.list.length;
  const p = lb.list[lb.i], img = $("#lbImg");
  $("#lbCap").textContent = p.cap + (p.note ? " · " + p.note : "");
  $("#lbDate").textContent = fmtDate(PHOTOS[p.id].date);
  img.style.opacity = 0.3;
  img.onload = () => (img.style.opacity = 1);
  img.src = await photoURL(p.id, "full");
  if (lb.set === "mirror" && mirrors.Mirror_Vanity?.show) { mirrors.Mirror_Vanity.hold = true; mirrors.Mirror_Vanity.show(p.id); }
  if (lb.set === "lookbook" && mirrors.Mirror_Long?.show) { mirrors.Mirror_Long.hold = true; mirrors.Mirror_Long.show(p.id); }
}
const lbStep = (d) => showLb(lb.i + d);
function closeLightbox() {
  lb.open = false; $("#lightbox").classList.remove("open"); $("#lightbox").setAttribute("aria-hidden", "true");
  Object.values(mirrors).forEach((M) => (M.hold = false));
}
$(".lb-close").onclick = closeLightbox;
$(".lb-prev").onclick = () => lbStep(-1);
$(".lb-next").onclick = () => lbStep(1);
$("#lightbox").addEventListener("click", (e) => { if (e.target.id === "lightbox") closeLightbox(); });
let swipeX = null;
$("#lightbox").addEventListener("touchstart", (e) => (swipeX = e.touches[0].clientX), { passive: true });
$("#lightbox").addEventListener("touchend", (e) => {
  if (swipeX === null) return; const dx = e.changedTouches[0].clientX - swipeX; swipeX = null;
  if (Math.abs(dx) > 40) lbStep(dx < 0 ? 1 : -1);
});

// ================================================================ music box (an original little waltz, synthesized live)
let audio = null;
const B = 0.6;   // seconds per beat
const MELODY = [   // [beat, midi, beats]
  [0, 76, 1], [1, 79, 1], [2, 84, 1], [3, 83, 2], [5, 79, 1], [6, 81, 1], [7, 84, 1], [8, 89, 1], [9, 88, 3],
  [12, 86, 1], [13, 84, 1], [14, 83, 1], [15, 81, 1], [16, 79, 1], [17, 76, 1], [18, 77, 1], [19, 81, 1], [20, 86, 1], [21, 84, 3],
  [24, 76, 1], [25, 79, 1], [26, 84, 1], [27, 86, 2], [29, 88, 1], [30, 89, 1], [31, 88, 1], [32, 86, 1], [33, 84, 2], [35, 81, 1],
  [36, 79, 1], [37, 84, 1], [38, 88, 1], [39, 86, 1], [40, 83, 1], [41, 79, 1], [42, 81, 1], [43, 83, 1], [44, 86, 1], [45, 84, 3],
];
const BASS = [48, 55, 53, 48, 55, 57, 53, 48, 48, 55, 53, 57, 48, 55, 53, 48];
const LOOP = 48;
function toggleMusic() {
  if (!audio) {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const master = ctx.createGain(); master.gain.value = 0; master.connect(ctx.destination);
    const delay = ctx.createDelay(); delay.delayTime.value = B * 0.75;
    const fb = ctx.createGain(); fb.gain.value = 0.28; const wet = ctx.createGain(); wet.gain.value = 0.3;
    delay.connect(fb); fb.connect(delay); delay.connect(wet); wet.connect(master);
    audio = { ctx, master, delay, on: false, next: 0, timer: null };
  }
  audio.on = !audio.on;
  const { ctx, master } = audio;
  if (audio.on) {
    ctx.resume();
    master.gain.cancelScheduledValues(ctx.currentTime); master.gain.linearRampToValueAtTime(0.5, ctx.currentTime + 0.6);
    audio.next = ctx.currentTime + 0.1;
    const schedule = () => {
      while (audio.next < ctx.currentTime + 1.5) {
        const t0 = audio.next;
        MELODY.forEach(([b, n, d]) => note(n, t0 + b * B, d * B + 0.9, 0.16));
        BASS.forEach((n, bar) => { note(n, t0 + bar * 3 * B, 2.6, 0.09); note(n + 7, t0 + (bar * 3 + 1) * B, 1.2, 0.035); note(n + 12, t0 + (bar * 3 + 2) * B, 1.2, 0.035); });
        audio.next += LOOP * B;
      }
    };
    schedule(); audio.timer = setInterval(schedule, 500);
    toast("♪ playing our little song");
  } else {
    master.gain.cancelScheduledValues(ctx.currentTime); master.gain.linearRampToValueAtTime(0, ctx.currentTime + 0.5);
    clearInterval(audio.timer);
    setTimeout(() => { if (!audio.on) { audio.ctx.close(); audio = null; } }, 700);
  }
  $("#music").classList.toggle("on", audio?.on || false);
}
function note(midi, t, dur, vel) {
  const { ctx, master, delay } = audio, f = 440 * Math.pow(2, (midi - 69) / 12);
  [1, 2, 3.01, 4.17].forEach((h, i) => {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = "sine"; o.frequency.value = f * h;
    const a = vel / (1 + i * 2.2);
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(a, t + 0.006); g.gain.exponentialRampToValueAtTime(0.0001, t + dur / (1 + i * 0.7));
    o.connect(g); g.connect(master); g.connect(delay);
    o.start(t); o.stop(t + dur + 0.05);
  });
}
$("#music").onclick = toggleMusic;

// ================================================================ day / night
const dn = $("#dayNight");
let night = startNight;
let mixTarget = night ? 1 : 0;
shared.uMix.value = mixTarget;
function applyNight() {
  document.body.classList.toggle("night", night);
  document.body.classList.toggle("day", !night);
  dn.textContent = night ? "☀️" : "🌙";
  mixTarget = night ? 1 : 0;
}
applyNight();
dn.onclick = () => { night = !night; applyNight(); };

// ================================================================ start: the heart fills smoothly, then the camera flies in
{
  const fill = $("#fill"), pct = $("#pct"), t0 = performance.now();
  let shown = 0, last = t0, fullAt = 0;
  const tick = () => {
    const now = performance.now(), secs = (now - t0) / 1000, dt = Math.min(0.5, (now - last) / 1000);
    last = now;
    const target = loadedAll ? 1 : Math.max(loadFrac * 0.97, 0.9 * (1 - Math.exp(-secs / 2.5)));
    shown += (target - shown) * (1 - Math.exp(-dt * (loadedAll ? 12 : 5)));
    if (loadedAll && shown > 0.995) { shown = 1; fullAt ||= now; }
    fill.setAttribute("y", String(90 - shown * 90));
    pct.textContent = Math.round(shown * 100) + "%";
    if (!fullAt || now - fullAt < 450) return requestAnimationFrame(tick);   // hold the full heart a moment
    $("#loader").classList.add("done");
    loadOtherLightmap();
    const hash = location.hash.slice(1);
    tweenTo(homePos(), HOME_TARGET.clone(), 2800, () => {
      controls.enabled = true;
      if (SECTIONS[hash]) open(hash);
    });
  };
  requestAnimationFrame(tick);
}

// ================================================================ loop
const clock = new THREE.Clock();
window.__room = { camera, controls, anchors, open, renderer, scene };   // handy for tweaking views from the console
let letterLift = 0, letterK = 0, fpsT = 0, fpsN = 0;
function resize() {
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  updatePointScale();
}
addEventListener("resize", resize);
resize();
const dummy = new THREE.Object3D();

renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), 0.05), t = clock.elapsedTime;
  shared.uTime.value = t;
  shared.uMix.value += (mixTarget - shared.uMix.value) * Math.min(1, dt * 2.2);
  const m = shared.uMix.value;

  if (tween) {
    const k = Math.min(1, (performance.now() - tween.start) / tween.ms), e = ease(k);
    camera.position.lerpVectors(tween.p0, tween.p1, e);
    controls.target.lerpVectors(tween.t0, tween.t1, e);
    camera.lookAt(controls.target);
    if (tween.f0 !== tween.f1) { camera.fov = tween.f0 + (tween.f1 - tween.f0) * e; camera.updateProjectionMatrix(); updatePointScale(); }
    if (k >= 1) { const d = tween.done; tween = null; d && d(); }
  } else controls.update();

  for (const k in groupMats) {
    const u = groupMats[k].uniforms.uHover;
    u.value += ((hoverKey === k ? 1 : 0) - u.value) * Math.min(1, dt * 10);
  }
  for (const mesh of [...Object.values(picMeshes), ...Object.values(mirrors).map((x) => x.mesh)]) {
    const u = mesh.material.uniforms.uHover; if (u) u.value += ((hoverKey && hoverKey === mesh.userData.section ? 1 : 0) - u.value) * Math.min(1, dt * 10);
  }
  updateMirrors();
  for (const s of bigGlows) s.material.opacity = (s.userData.day + (s.userData.night - s.userData.day) * m) * (0.9 + 0.1 * Math.sin(t * 3.1));

  if (anim.Anim_Plant) { anim.Anim_Plant.rotation.z = Math.sin(t * 0.8) * 0.02; anim.Anim_Plant.rotation.x = Math.sin(t * 0.6) * 0.018; }
  if (anim.Anim_Hang) { anim.Anim_Hang.rotation.z = Math.sin(t * 0.9) * 0.035; anim.Anim_Hang.rotation.x = Math.sin(t * 0.7 + 1) * 0.03; }
  if (anim.Anim_MusicBox) anim.Anim_MusicBox.rotation.y += dt * (audio?.on ? 1.6 : 0);
  updateTea(dt, t);
  letterK += (letterLift - letterK) * Math.min(1, dt * 3);
  if (anim.Anim_Letter) { anim.Anim_Letter.position.y = anim.Anim_Letter.userData.y0 ??= anim.Anim_Letter.position.y; anim.Anim_Letter.position.y += letterK * (0.06 + Math.sin(t * 2) * 0.01); anim.Anim_Letter.rotation.x = -letterK * 0.25; }

  // petals
  petalBoost = Math.max(0, petalBoost - dt * 0.4);
  petalMat.color.setScalar(1 - m * 0.42);
  petalData.forEach((p, i) => {
    const sp = 1 + petalBoost * 1.5;
    p.pos.addScaledVector(p.vel, dt * sp);
    p.pos.x += Math.sin(t * 0.9 + p.ph) * 0.12 * dt;
    p.pos.z += Math.cos(t * 0.7 + p.ph) * 0.1 * dt;
    p.rot.x += p.spin.x * dt; p.rot.y += p.spin.y * dt; p.rot.z += p.spin.z * dt;
    if (p.pos.y < 0.03 || p.pos.x > 3.1 || Math.abs(p.pos.z) > 3.1) spawnPetal(p, false, i);
    dummy.position.copy(p.pos); dummy.rotation.copy(p.rot);
    const near = THREE.MathUtils.clamp((p.pos.distanceTo(camera.position) - 0.25) / 0.6, 0, 1);
    dummy.scale.setScalar(p.s * near); dummy.updateMatrix(); petals.setMatrixAt(i, dummy.matrix);
  });
  petals.instanceMatrix.needsUpdate = true;
  if (petals.instanceColor) petals.instanceColor.needsUpdate = true;

  // butterflies
  for (const b of butterflies) {
    const ph = t * b.sp + b.ph;
    const p = new THREE.Vector3(b.a.x + Math.sin(ph) * b.r[0], b.a.y + Math.sin(ph * 1.7) * b.r[1], b.a.z + Math.sin(ph * 0.8 + 1.0) * b.r[2]);
    const ahead = new THREE.Vector3(b.a.x + Math.sin(ph + 0.05) * b.r[0], b.a.y + Math.sin((ph + 0.05) * 1.7) * b.r[1], b.a.z + Math.sin((ph + 0.05) * 0.8 + 1.0) * b.r[2]);
    b.grp.position.copy(p); b.grp.lookAt(ahead);
    b.grp.scale.setScalar(THREE.MathUtils.clamp((p.distanceTo(camera.position) - 0.5) / 1.0, 0, 1));
    const flap = Math.sin(t * 16 + b.ph) * 0.9;
    b.L.rotation.z = flap; b.R.rotation.z = -flap;
    b.m.color.setHex(b.c).multiplyScalar(1 - m * 0.4);
  }

  // jar star burst
  if (burstT < 2) {
    burstT += dt;
    const pos = burstGeo.attributes.position;
    burstData.forEach((bd, i) => pos.setXYZ(i, jarPos.x + bd.v.x * burstT, jarPos.y + 0.12 + bd.v.y * burstT - 0.3 * burstT * burstT, jarPos.z + bd.v.z * burstT));
    pos.needsUpdate = true;
    burst.material.opacity = Math.max(0, 1 - burstT / 1.6);
  }

  // keep it smooth on weak devices
  fpsT += dt; fpsN++;
  if (fpsT > 2.5) {
    const fps = fpsN / fpsT; fpsT = 0; fpsN = 0;
    if (fps < 38 && pixelRatio > 1) { pixelRatio = Math.max(1, pixelRatio - 0.5); renderer.setPixelRatio(pixelRatio); resize(); }
  }

  updateHotspots();
  renderer.render(scene, camera);
});
