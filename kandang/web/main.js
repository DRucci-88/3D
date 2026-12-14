import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { Sky } from 'three/addons/objects/Sky.js';
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';
import { DATA } from './zones.js';

// Plan coords (x east, y north, z up; metres) -> three.js (x, z, -y)
const P = (x, y, z = 0) => new THREE.Vector3(x, z, -y);
const $ = (id) => document.getElementById(id);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const fmt = (n, d = 2) => n.toFixed(d).replace('.', ',');
const B = DATA.barn;

// ------------------------------------------------------------------ renderer / scene
const app = $('app');
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
let pixelRatio = Math.min(devicePixelRatio, 2);
renderer.setPixelRatio(pixelRatio);
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
app.appendChild(renderer.domElement);

const labelRenderer = new CSS2DRenderer();
labelRenderer.setSize(innerWidth, innerHeight);
labelRenderer.domElement.className = 'label2d';
app.appendChild(labelRenderer.domElement);

const scene = new THREE.Scene();
scene.fog = new THREE.Fog(0xaec8dc, 70, 520);
const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.1, 9000);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true; controls.dampingFactor = 0.07;
controls.minDistance = 0.8; controls.maxDistance = 140;
controls.maxPolarAngle = Math.PI * 0.495;
controls.zoomToCursor = true;

// intro start pose
camera.position.set(95, 70, 120);
controls.target.copy(P(14, 14, 0.5));

// ------------------------------------------------------------------ sky + lights
const sky = new Sky(); sky.scale.setScalar(4500); scene.add(sky);
const su = sky.material.uniforms;
su.turbidity.value = 5; su.rayleigh.value = 1.4; su.mieCoefficient.value = 0.004; su.mieDirectionalG.value = 0.8;
const sceneEnv = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
let envRT = null;

const hemi = new THREE.HemisphereLight(0xcfe4ff, 0x5a6a3c, 0.5); scene.add(hemi);
const sun = new THREE.DirectionalLight(0xfff1d6, 3); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
const sc = sun.shadow.camera; sc.left = -26; sc.right = 26; sc.top = 26; sc.bottom = -26; sc.near = 1; sc.far = 220;
sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.04;
scene.add(sun, sun.target);
sun.target.position.copy(P(14, 14, 0));
const moon = new THREE.DirectionalLight(0x8fa8e8, 0); scene.add(moon, moon.target);
moon.target.position.copy(sun.target.position);

// stars
const stars = (() => {
  const n = 1500, a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const u = Math.random(), v = Math.random() * 0.95 + 0.05, th = u * Math.PI * 2, ph = Math.acos(v);
    a.set([Math.cos(th) * Math.sin(ph) * 4000, Math.cos(ph) * 4000, Math.sin(th) * Math.sin(ph) * 4000], i * 3);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(a, 3));
  const m = new THREE.PointsMaterial({ color: 0xffffff, size: 7, sizeAttenuation: false, transparent: true, opacity: 0, fog: false, depthWrite: false });
  m.size = 1.6;
  const p = new THREE.Points(g, m); p.frustumCulled = false; scene.add(p); return p;
})();

// interior lights (turn on at night)
const lampLights = [];
for (const x of [4, 8, 12, 16, 20]) {
  const l = new THREE.PointLight(0xfff0d8, 0, 9, 2); l.position.copy(P(x, DATA.barn.aisleC, 3.0)); scene.add(l); lampLights.push(l);
}
const heatLights = [];
for (const x of [17.1, 18.9, 20.8, 22.4]) {
  const l = new THREE.PointLight(0xff7a30, 0, 4, 2); l.position.copy(P(x, 17.9, 1.5)); scene.add(l); heatLights.push(l);
}

// ------------------------------------------------------------------ ground
function grassTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 512;
  const g = c.getContext('2d'); g.fillStyle = '#86a05a'; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 9000; i++) {
    const v = 90 + Math.random() * 70 | 0; g.fillStyle = `rgba(${v * .6 | 0},${v},${v * .35 | 0},${Math.random() * .35})`;
    g.fillRect(Math.random() * 512, Math.random() * 512, 2 + Math.random() * 4, 2 + Math.random() * 4);
  }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8; t.repeat.set(220, 220); return t;
}
const field = new THREE.Mesh(new THREE.CircleGeometry(900, 48), new THREE.MeshStandardMaterial({ map: grassTexture(), roughness: 1, color: 0xf2f4e4 }));
field.rotation.x = -Math.PI / 2; field.position.y = -0.12; field.receiveShadow = true; scene.add(field);

// ------------------------------------------------------------------ materials (by GLB object name prefix)
function grain(mat, opt = {}) {
  mat.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWP=(modelMatrix*vec4(transformed,1.0)).xyz;');
    let f = 'varying vec3 vWP;\n' + sh.fragmentShader.replace('#include <common>', '#include <common>\nfloat h3(vec3 p){return fract(sin(dot(p,vec3(12.9898,78.233,37.719)))*43758.5453);}');
    let body = `float gr=h3(floor(vWP*${(opt.g || 40).toFixed(1)}));diffuseColor.rgb*=${(1 - (opt.a ?? 0.06)).toFixed(3)}+${((opt.a ?? 0.06) * 2).toFixed(3)}*gr;`;
    if (opt.rib) body += `float rb=pow(abs(sin((vWP.x+vWP.z*0.0)*${(2 * Math.PI / opt.rib).toFixed(3)})),3.0);diffuseColor.rgb*=0.82+0.18*rb;`;
    if (opt.brick) body += `float br=step(0.02,fract(vWP.y/0.1))*step(0.02,fract((vWP.x+vWP.z+floor(vWP.y/0.1)*0.1)/0.2));diffuseColor.rgb*=0.88+0.12*br;`;
    if (opt.wire) body += `float wy=step(${opt.wire[1].toFixed(2)},fract(vWP.y/${opt.wire[0]}));float wx=step(${opt.wire[1].toFixed(2)},fract((vWP.x+vWP.z)/${opt.wire[0]}));if(wy*wx>0.5)discard;`;
    f = f.replace('#include <color_fragment>', '#include <color_fragment>\n' + body);
    sh.fragmentShader = f;
  };
  mat.customProgramCacheKey = () => JSON.stringify(opt);
  return mat;
}
const S = (c, r = 0.7, m = 0, extra = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, ...extra });
const M = {
  grass: grain(S('#6a9644', 1), { a: 0.12, g: 12 }), concrete: grain(S('#b3afa6', 0.9), { g: 30 }), floor: grain(S('#c4c0b6', 0.85), { g: 30 }),
  aisle: grain(S('#cfcbc2', 0.85), { g: 30 }), plaster: grain(S('#ece7dc', 0.9), { g: 60, a: 0.04 }), plaster_cream: grain(S('#efdcb6', 0.9), { g: 60, a: 0.04 }),
  brick: grain(S('#e6dccb', 0.9), { g: 60, a: 0.04, brick: true }),
  steel_paint: S('#3b4652', 0.45, 0.4), fence_paint: S('#2f5a3c', 0.5, 0.3), galv: S('#c9cdd1', 0.35, 0.8), truss: S('#d4d8dc', 0.3, 0.8),
  stainless: S('#e0e2e4', 0.2, 0.9), roof: grain(S('#4a86b0', 0.4, 0.45, { side: THREE.DoubleSide }), { rib: 0.25, a: 0.03 }),
  roof_red: grain(S('#9a3324', 0.45, 0.4, { side: THREE.DoubleSide }), { rib: 0.2, a: 0.03 }),
  wire: grain(S('#b9bec2', 0.4, 0.8, { side: THREE.DoubleSide }), { wire: [0.05, 0.12] }),
  brc: grain(S('#2f6b45', 0.5, 0.4, { side: THREE.DoubleSide }), { wire: [0.15, 0.1] }),
  tarp: S('#1d5fae', 0.55, 0, { side: THREE.DoubleSide }), feed: grain(S('#b8863a', 0.85), { g: 70, a: 0.12 }),
  drain: S('#4a3a26', 0.2, 0.1), grate: S('#2b2d2f', 0.5, 0.5), pvc_blue: S('#1f5bbd', 0.3), pvc: S('#ecebe6', 0.3), gas: S('#f2c40f', 0.35),
  heat: S('#331808', 0.5, 0, { emissive: 0xff6a2a, emissiveIntensity: 0.4 }), led: S('#fff6e4', 0.5, 0, { emissive: 0xfff2d8, emissiveIntensity: 0.3 }),
  creep: S('#f5c518', 0.35), slat: S('#2f8a4e', 0.5), fan: S('#2a2c30', 0.4, 0.3), pig: S('#efa49b', 0.55), boar: S('#9b5a3c', 0.6),
  snout: S('#e8928c', 0.5), disinf: S('#5fb4d8', 0.05, 0, { transparent: true, opacity: 0.85 }), pond_ana: S('#4d4128', 0.1, 0.2),
  pond_aer: S('#3e6e5a', 0.05, 0.2), compost: grain(S('#4a3220', 0.95), { g: 25, a: 0.2 }), machine: S('#3e7d4a', 0.4, 0.4), dome: grain(S('#bdb9b0', 0.85), { g: 40 }),
  bark: S('#4a3524', 0.9), leaf: grain(S('#2f6b23', 0.8), { g: 6, a: 0.15 }), leaf2: grain(S('#4f8e2e', 0.8), { g: 6, a: 0.15 }),
  wood: S('#6b4a2e', 0.6), glass: S('#cfe6ee', 0.05, 0.1, { transparent: true, opacity: 0.35 }), rolldoor: grain(S('#a9adb2', 0.4, 0.6), { rib: 0.08 }),
  sack: S('#e8e1cc', 0.95), tank: S('#1c57b5', 0.3), sign: S('#f2c40f', 0.4), trough: grain(S('#a9a69e', 0.9), { g: 30 }),
};
const PIGMATS = ['#efa49b', '#f3b2a8', '#e89a92', '#f5c0b4', '#e7a59c'].map(c => S(c, 0.55));
const RULES = [
  ['Tanah', 'grass'], ['Rumput_Lahan', 'grass'], ['Lantai_Lorong_Pakan', 'aisle'], ['Lantai_Pen', 'floor'], ['Lantai_Slat_Sapih', 'slat'],
  ['Palung_Pakan_Beton', 'trough'], ['Pakan', 'feed'], ['Kawat_Ram', 'wire'], ['Pagar_BRC', 'brc'], ['Pagar_Tiang', 'fence_paint'],
  ['Tirai_Gulung', 'tarp'], ['Atap_Sandwich_Panel', 'roof'], ['Atap_Monitor', 'roof'], ['Karantina_Atap', 'roof'], ['Rumah_Kompos_Atap', 'roof'],
  ['Kuda_Kuda', 'truss'], ['Gording', 'truss'], ['Talang', 'galv'], ['Kolom_Baja', 'steel_paint'], ['Balok_Ring', 'steel_paint'],
  ['Karantina_Tiang', 'steel_paint'], ['Rumah_Kompos_Tiang', 'steel_paint'], ['Menara_Air', 'steel_paint'],
  ['Dinding_Rendah_Bata', 'brick'], ['Sekat_Pen_Bata', 'brick'], ['Dinding_Belakang_Pen', 'brick'], ['Karantina_Dinding', 'plaster'], ['Rumah_Kompos_Dinding', 'plaster'],
  ['Kantor_Ruang_Ganti_Dinding', 'plaster_cream'], ['Gudang_Pakan_Dinding', 'plaster_cream'], ['Rumah_Genset_Panel_Dinding', 'plaster_cream'],
  ['Kantor_Ruang_Ganti_Atap', 'roof_red'], ['Gudang_Pakan_Atap', 'roof_red'], ['Rumah_Genset_Panel_Atap', 'roof_red'],
  ['Kantor_Ruang_Ganti_Pintu', 'wood'], ['Rumah_Genset_Panel_Pintu', 'wood'], ['Kantor_Ruang_Ganti_Jendela', 'glass'], ['Gudang_Pakan_Jendela', 'glass'],
  ['Gudang_Pakan_Rolling_Door', 'rolldoor'], ['Selokan_Kotoran', 'drain'], ['Penutup_Selokan', 'grate'], ['Bak_Penampung_Penutup', 'grate'],
  ['Bak_Penampung_Isi', 'drain'], ['Bak_Outlet_Isi', 'drain'], ['Pipa_Air_Minum', 'pvc_blue'], ['Pipa_Air_Bersih', 'pvc_blue'], ['Pipa_Gas', 'gas'], ['Pipa', 'pvc'],
  ['Nipel_Minum', 'stainless'], ['Nozel_Kabut', 'stainless'], ['Lampu_Pemanas', 'heat'], ['Lampu_LED', 'led'], ['Kotak_Penghangat_Anak', 'creep'],
  ['Kipas_Sirkulasi', 'fan'], ['Fan_', 'galv'], ['Kolam_Celup_Roda_Disinfektan', 'disinf'], ['Bak_Celup_Kaki', 'disinf'],
  ['Kolam_Anaerob', 'pond_ana'], ['Kolam_Aerob', 'pond_aer'], ['Tumpukan_Kompos', 'compost'], ['Separator_Padatan', 'machine'],
  ['Digester_Biogas_Kubah', 'dome'], ['Digester_Manhole', 'steel_paint'], ['Pohon_Batang', 'bark'], ['Pohon_Daun_A', 'leaf'], ['Pohon_Daun_B', 'leaf2'],
  ['Karung_Pakan', 'sack'], ['Palet', 'wood'], ['Toren', 'tank'], ['Papan_Biosekuriti', 'sign'], ['Roda_Gerobak', 'fan'],
  ['Pintu', 'galv'], ['Gerbang', 'galv'], ['Sekat_Makan', 'galv'], ['Crate', 'galv'], ['Feeder', 'galv'], ['Gerobak', 'galv'], ['Pagar_Ramp', 'galv'], ['Karantina_Pintu', 'galv'],
];
const matFor = (n) => { for (const [p, k] of RULES) if (n === p || n.startsWith(p)) return M[k]; return M.concrete; };
// layer groups (name prefixes)
const ROOF = ['Atap_Sandwich_Panel', 'Atap_Monitor'];
const WALLS = ['Tirai_Gulung', 'Kawat_Ram', 'Dinding_Rendah_Bata', 'Pintu_Ujung_Lorong'];
const SITEP = ['Gudang_Pakan', 'Kantor_', 'Karantina', 'Rumah_', 'Pohon_', 'Digester', 'Bak_', 'Kolam', 'Menara', 'Toren', 'Pagar', 'Gerbang', 'Ramp_',
  'Separator', 'Tumpukan', 'Lubang_Bangkai', 'Papan_', 'Palet', 'Karung', 'Pipa_Gas', 'Pipa_Efluen', 'Pipa_Inlet', 'Pipa_Buang', 'Tangga_Pintu', 'Gerobak', 'Roda_Gerobak'];
const starts = (n, arr) => arr.some(p => n.startsWith(p));

// ------------------------------------------------------------------ model load
const model = new THREE.Group(); scene.add(model);
const layers = { roof: [], walls: [], site: [] };
const pigs = [], fans = [], lamps = { led: [], heat: [] };
const allMeshes = [];
const xrayMats = new Map();

const setLoad = (p, t) => { $('ldBar').style.width = (p * 100).toFixed(0) + '%'; if (t) $('ldText').textContent = t; };
setLoad(0.05, 'Memuat model 3D…');
const draco = new DRACOLoader(); draco.setDecoderPath('https://www.gstatic.com/draco/versioned/decoders/1.5.7/');
const loader = new GLTFLoader(); loader.setDRACOLoader(draco);
loader.load('models/kandang-babi_v01.glb', (gltf) => {
  setLoad(0.9, 'Menyusun adegan…');
  setTimeout(() => { try { setup(gltf); } catch (e) { console.error(e); setLoad(1, 'Galat: ' + e.message); } }, 30);
}, (e) => { if (e.total) setLoad(0.05 + 0.8 * e.loaded / e.total, 'Memuat model 3D… ' + (e.loaded / 1e6).toFixed(1) + ' MB'); else setLoad(0.5); },
(err) => { console.error(err); setLoad(0, 'Gagal memuat model: ' + (err.message || err)); });

function setup(gltf) {
  const root = gltf.scene; model.add(root);
  root.traverse((o) => {
    if (!o.isMesh) return;
    const n = o.name;
    let m;
    if (/^Pig_\d+_snout$/.test(n)) m = M.snout;
    else if (/^Pig_\d+$/.test(n)) m = PIGMATS[(parseInt(n.slice(4)) * 7) % PIGMATS.length];
    else if (/^Boar_/.test(n)) m = n.endsWith('_snout') ? M.snout : M.boar;
    else m = matFor(n);
    o.material = m;
    o.castShadow = !(/^(Tanah|Rumput|Lantai|Perkerasan|Pelat)/.test(n)); o.receiveShadow = true;
    if (/^(Kawat_Ram|Pagar_BRC|Tirai)/.test(n)) o.castShadow = false;
    if (starts(n, ROOF)) layers.roof.push(o);
    if (starts(n, WALLS)) layers.walls.push(o);
    if (starts(n, SITEP)) layers.site.push(o);
    if (n === 'Lampu_LED_Lorong') lamps.led.push(o);
    if (n === 'Lampu_Pemanas') lamps.heat.push(o);
    allMeshes.push(o);
  });
  // moving things are whole objects: Pig_xxx / Boar_xx / Fan_xx_blades
  root.traverse((o) => {
    if (/^(Pig_\d+|Boar_\d+)$/.test(o.name)) {
      const z = zoneAt(o.position.x, -o.position.z);
      const kind = z ? z.kind : 'finish';
      const amp = { farrow: 0.03, gest: 0.12, boar: 0.18, finish: 0.2, nursery: 0.16 }[kind] ?? 0.15;
      pigs.push({ o, x: o.position.x, z: o.position.z, ry: o.rotation.y, amp, ph: Math.random() * 100, sp: 0.25 + Math.random() * 0.35,
        rest: Math.random() < (kind === 'farrow' ? 0.7 : 0.25), kind });
    }
    if (/^Fan_\d+_blades$/.test(o.name)) fans.push(o);
  });
  console.log('pigs', pigs.length, 'fans', fans.length, 'meshes', allMeshes.length);
  buildZones(); buildDims(); buildFlows(); buildAir();
  prepXray();
  applyTime(+$('tod').value, true);
  setLoad(1, 'Siap');
  $('loader').classList.add('done');
  startIntro();
}

// ------------------------------------------------------------------ zones (click / hover)
const zones = DATA.zones;
const KC = { boar: '#c0884c', gest: '#6fb3ff', farrow: '#ff7aa8', finish: '#7be08a', nursery: '#ffd24d', gedung: '#b9a0ff', utilitas: '#5fd0e0', akses: '#ffa05f', limbah: '#c9a36a' };
const KN = { boar: 'Pejantan', gest: 'Induk bunting', farrow: 'Beranak', finish: 'Penggemukan', nursery: 'Sapih', gedung: 'Bangunan', utilitas: 'Utilitas', akses: 'Akses & biosekuriti', limbah: 'Limbah & biogas' };
function zoneAt(x, y) { return zones.find(z => z.type === 'pen' && x >= z.x0 && x <= z.x1 && y >= z.y0 && y <= z.y1); }
const zoneGroup = new THREE.Group(); scene.add(zoneGroup);
const zoneMeshes = [];
function buildZones() {
  for (const z of zones) {
    const col = new THREE.Color(KC[z.kind]);
    const geo = z.round ? new THREE.CylinderGeometry(z.w / 2, z.w / 2, z.z1 - z.z0, 40)
      : new THREE.BoxGeometry(z.x1 - z.x0 - 0.04, z.z1 - z.z0, z.y1 - z.y0 - 0.04);
    const mat = new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0, depthWrite: false, depthTest: false });
    const m = new THREE.Mesh(geo, mat);
    m.position.copy(P((z.x0 + z.x1) / 2, (z.y0 + z.y1) / 2, (z.z0 + z.z1) / 2));
    m.renderOrder = 5;
    const e = new THREE.LineSegments(new THREE.EdgesGeometry(geo), new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: 0, depthTest: false }));
    e.renderOrder = 6; m.add(e);
    m.userData = { zone: z, mat, edge: e.material, h: 0, sel: false };
    z.mesh = m; zoneGroup.add(m); zoneMeshes.push(m);
    if (z.type === 'pen') {
      const d = document.createElement('div'); d.className = 'code'; d.textContent = z.id;
      const lab = new CSS2DObject(d); lab.position.set(0, (z.z1 - z.z0) / 2 + 0.1, 0); lab.visible = false; m.add(lab); z.code = lab;
    }
  }
}
const ray = new THREE.Raycaster(); const mouse = new THREE.Vector2(); let hover = null, selected = null, downAt = null;
function pick(ev) {
  mouse.set((ev.clientX / innerWidth) * 2 - 1, -(ev.clientY / innerHeight) * 2 + 1);
  ray.setFromCamera(mouse, camera);
  const list = zoneMeshes.filter(m => m.userData.zone.type === 'pen' || $('tSite').checked);
  const hit = ray.intersectObjects(list, false);
  // nearest zone along the ray
  return hit.length ? hit[0].object : null;
}
renderer.domElement.addEventListener('pointermove', (ev) => {
  if (measureOn) { renderer.domElement.style.cursor = 'crosshair'; return; }
  if (ev.buttons) { setHover(null); return; }
  const m = pick(ev); setHover(m);
  const tip = $('tip');
  if (m) { tip.textContent = m.userData.zone.title; tip.style.left = ev.clientX + 14 + 'px'; tip.style.top = ev.clientY + 12 + 'px'; tip.classList.remove('hidden'); }
  else tip.classList.add('hidden');
});
function setHover(m) {
  if (m === hover) return; hover = m; renderer.domElement.style.cursor = m ? 'pointer' : '';
  if (!m) $('tip').classList.add('hidden');
}
renderer.domElement.addEventListener('pointerdown', (ev) => { downAt = [ev.clientX, ev.clientY, performance.now()]; if (walk) stopWalk(); if (tween) { tween = null; controls.enabled = true; } });
renderer.domElement.addEventListener('pointerup', (ev) => {
  if (!downAt || Math.hypot(ev.clientX - downAt[0], ev.clientY - downAt[1]) > 5 || performance.now() - downAt[2] > 500) return;
  if (measureOn) return measureClick(ev);
  const m = pick(ev); select(m ? m.userData.zone : null);
});
function select(z) {
  if (selected) selected.mesh.userData.sel = false;
  selected = z;
  if (!z) { $('info').classList.add('hidden'); return; }
  z.mesh.userData.sel = true;
  const rows = [];
  rows.push(['Ukuran', z.round ? `Ø ${fmt(z.w, 1)} m` : `${fmt(z.w)} × ${fmt(z.d)} m`]);
  if (z.type === 'pen') {
    rows.push(['Luas pen', `${fmt(z.area, 1)} m²`], ['Kapasitas', `${z.head} ekor / pen`], ['Ruang per ekor', `${fmt(z.per)} m²`], ['Baris', z.row === 'utara' ? 'utara (sisi atas)' : 'selatan']);
  } else if (!z.round) rows.push(['Luas', `${fmt(z.w * z.d, 1)} m²`]);
  else rows.push(['Luas dasar', `${fmt(Math.PI * (z.w / 2) ** 2, 1)} m²`]);
  rows.push(['Posisi', `x ${fmt(z.x0, 1)}–${fmt(z.x1, 1)} · y ${fmt(z.y0, 1)}–${fmt(z.y1, 1)} m`]);
  $('infoBody').innerHTML = `<span class="badge" style="background:${KC[z.kind]}">${KN[z.kind]}</span><h2>${z.title}</h2>
    <table>${rows.map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td></tr>`).join('')}</table><p>${z.purpose}</p>
    <button id="btnFocus">Fokus kamera &rarr;</button>`;
  $('btnFocus').onclick = () => focusZone(z);
  $('info').classList.remove('hidden');
}
$('infoClose').onclick = () => select(null);
function focusZone(z) {
  const c = P((z.x0 + z.x1) / 2, (z.y0 + z.y1) / 2, (z.z0 + z.z1) / 2); const r = Math.max(z.w, z.d);
  const away = z.type === 'pen' ? (z.row === 'utara' ? P(0, -1, 0) : P(0, 1, 0)).multiplyScalar(r * 0.9 + 2.2) : new THREE.Vector3(-0.3, 0, 1).normalize().multiplyScalar(r * 1.5 + 5);
  if (z.type === 'pen') { setLayer('roof', false); }
  flyTo(c.clone().add(away).add(new THREE.Vector3(0, z.type === 'pen' ? 3.2 : r * 0.9 + 2, 0)), c, 1.6);
}
function updateZones(dt) {
  for (const m of zoneMeshes) {
    const u = m.userData; const tgt = u.sel ? 0.38 : (m === hover ? 0.28 : 0);
    u.h += (tgt - u.h) * Math.min(1, dt * 12);
    u.mat.opacity = u.h; u.edge.opacity = Math.min(1, u.h * 4);
    m.visible = u.h > 0.01 || u.sel;
  }
}

// ------------------------------------------------------------------ layer toggles
function setLayer(k, on) {
  const id = { roof: 'tRoof', walls: 'tWalls', site: 'tSite' }[k]; $(id).checked = on;
  for (const o of layers[k]) o.visible = on;
  if (k === 'site') { for (const m of zoneMeshes) if (m.userData.zone.type === 'site' && !on) { m.visible = false; } }
}
for (const k of ['roof', 'walls', 'site']) $({ roof: 'tRoof', walls: 'tWalls', site: 'tSite' }[k]).onchange = (e) => setLayer(k, e.target.checked);
function prepXray() {
  const shell = [...layers.roof, ...layers.walls];
  for (const o of shell) if (!xrayMats.has(o.material)) {
    const c = o.material.clone(); c.onBeforeCompile = o.material.onBeforeCompile; c.customProgramCacheKey = o.material.customProgramCacheKey;
    c.transparent = true; c.opacity = 0.16; c.depthWrite = false; xrayMats.set(o.material, c);
  }
  $('tXray').onchange = (e) => {
    const on = e.target.checked;
    for (const o of shell) { if (!o.userData.m0) o.userData.m0 = o.material; o.material = on ? xrayMats.get(o.userData.m0) : o.userData.m0; o.castShadow = !on && o.userData.m0 !== M.wire && o.userData.m0 !== M.tarp; }
    toast(on ? 'X-ray: atap & dinding transparan' : 'X-ray mati');
  };
}

// ------------------------------------------------------------------ dimensions & measure
const dimGroup = new THREE.Group(); dimGroup.visible = false; scene.add(dimGroup);
function dim(a, b, text, off = new THREE.Vector3()) {
  const A = a.clone().add(off), Bp = b.clone().add(off);
  const pts = [A, Bp, a, A, b, Bp];
  const tick = (p, d) => { const t = new THREE.Vector3().subVectors(Bp, A).normalize().cross(new THREE.Vector3(0, 1, 0)); if (t.lengthSq() < 0.01) t.set(1, 0, 0); t.normalize().multiplyScalar(0.18); pts.push(p.clone().add(t), p.clone().sub(t)); };
  tick(A); tick(Bp);
  const g = new THREE.BufferGeometry().setFromPoints(pts);
  const l = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0xffd479, depthTest: false, transparent: true })); l.renderOrder = 8; dimGroup.add(l);
  const d = document.createElement('div'); d.className = 'dim'; d.textContent = text;
  const o = new CSS2DObject(d); o.position.copy(A.clone().lerp(Bp, 0.5)); dimGroup.add(o);
}
function buildDims() {
  const z = 0.12;
  dim(P(B.x0, B.y0, z), P(B.x1, B.y0, z), '22,00 m', P(0, -1.4, 0));
  dim(P(B.x0, B.y0, z), P(B.x0, B.y1, z), '12,00 m', P(-1.4, 0, 0));
  dim(P(B.x1, B.y1, 0), P(B.x1, B.y1, B.eave), `tepi atap +${fmt(B.eave)} m`, P(0.9, 0.6, 0));
  const rz = B.eave + 6 * Math.tan(B.pitch * Math.PI / 180);
  dim(P(14, 14, 0), P(14, 14, rz + 0.4), `puncak ±${fmt(rz + 0.4, 1)} m`, P(0, 0, 0));
  const ys = [B.y0, B.sRear, B.sFront, B.nFront, B.nRear, B.y1], tx = ['', 'lorong 0,90', 'pen 4,20', 'lorong pakan 1,50', 'pen 4,20', 'lorong 0,90'];
  for (let i = 0; i < 5; i++) {
    const a = i === 0 ? ys[0] : ys[i], b2 = ys[i + 1];
    const labels = ['lorong 0,90', 'pen 4,20', 'pakan 1,50', 'pen 4,20', 'lorong 0,90'];
    dim(P(B.x1, a, 0.45), P(B.x1, b2, 0.45), labels[i], P(0.5 + (i % 2) * 0.7, 0, 0));
  }
  dim(P(0, 0, z), P(30, 0, z), 'lahan 30 m', P(0, -1.2, 0));
  dim(P(0, 0, z), P(0, 30, z), 'lahan 30 m', P(-1.2, 0, 0));
  const s = DATA.site.feed; dim(P(s[0], s[1], 3.1), P(s[2], s[1], 3.1), 'gudang 4,8 m', P(0, -0.6, 0));
  dim(P(27.75 - 1.75, 11, 2.9), P(27.75 + 1.75, 11, 2.9), 'digester Ø3,5 m', P(0, 0, 0.4));
}
$('tDims').onchange = (e) => { dimGroup.visible = e.target.checked; };
$('tCodes').onchange = (e) => { for (const z of zones) if (z.code) z.code.visible = e.target.checked; };

let measureOn = false; const mpts = []; const mgroup = new THREE.Group(); scene.add(mgroup);
$('tMeasure').onchange = (e) => {
  measureOn = e.target.checked; select(null); if (!measureOn) renderer.domElement.style.cursor = '';
  toast(measureOn ? 'Ukur: klik dua titik pada model' : 'Ukur mati');
};
$('btnClearMeasure').onclick = () => { clearMeasure(); };
function clearMeasure() { while (mgroup.children.length) { const c = mgroup.children.pop(); c.geometry?.dispose(); } mpts.length = 0; }
function measureClick(ev) {
  mouse.set((ev.clientX / innerWidth) * 2 - 1, -(ev.clientY / innerHeight) * 2 + 1); ray.setFromCamera(mouse, camera);
  const hit = ray.intersectObjects([...allMeshes.filter(o => o.visible && o.material.opacity !== 0.16), field], false)[0];
  if (!hit) return;
  if (mpts.length >= 2) clearMeasure();
  mpts.push(hit.point.clone());
  const s = new THREE.Mesh(new THREE.SphereGeometry(0.09, 12, 8), new THREE.MeshBasicMaterial({ color: 0xff7a30, depthTest: false })); s.position.copy(hit.point); s.renderOrder = 9; mgroup.add(s);
  if (mpts.length === 2) {
    const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints(mpts), new THREE.LineBasicMaterial({ color: 0xff7a30, depthTest: false })); l.renderOrder = 9; mgroup.add(l);
    const d = mpts[0].distanceTo(mpts[1]); const dh = Math.hypot(mpts[0].x - mpts[1].x, mpts[0].z - mpts[1].z);
    const el = document.createElement('div'); el.className = 'meas'; el.textContent = `${fmt(d)} m  (datar ${fmt(dh)} · tinggi ${fmt(Math.abs(mpts[0].y - mpts[1].y))})`;
    const o = new CSS2DObject(el); o.position.copy(mpts[0].clone().lerp(mpts[1], 0.5)); mgroup.add(o);
  }
}

// ------------------------------------------------------------------ airflow + waste-flow particles
function dotTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
  const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.4, 'rgba(255,255,255,.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const DOT = dotTexture();
let air = null, flows = [];
const AIRN = 1400;
function buildAir() {
  const pos = new Float32Array(AIRN * 3), col = new Float32Array(AIRN * 3);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  air = new THREE.Points(g, new THREE.PointsMaterial({ size: 0.11, map: DOT, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.9 }));
  air.frustumCulled = false; air.visible = false; scene.add(air);
  air.userData.p = Array.from({ length: AIRN }, (_, i) => ({ s: Math.random(), side: i % 2 ? 1 : -1, x: lerp(B.x0 + 0.5, B.x1 - 0.5, Math.random()), v: 0.12 + Math.random() * 0.1, ph: Math.random() * 6.28, dz: Math.random() - 0.5 }));
}
const cCool = new THREE.Color('#5ec8ff'), cWarm = new THREE.Color('#ff9a4a'), tmpC = new THREE.Color();
function updateAir(dt, t) {
  const pos = air.geometry.attributes.position, col = air.geometry.attributes.color, yc = (B.y0 + B.y1) / 2;
  const ridgeZ = B.eave + 6 * Math.tan(B.pitch * Math.PI / 180);
  air.userData.p.forEach((p, i) => {
    p.s += dt * p.v; if (p.s > 1.35) { p.s = 0; p.x = lerp(B.x0 + 0.5, B.x1 - 0.5, Math.random()); }
    const s = p.s, u = Math.min(s, 1), e = u * u * (3 - 2 * u);
    const yy = lerp(B.y0 + 0.1, yc, e) , zz = 1.3 + p.dz * 0.6 + (ridgeZ - 1.0) * Math.pow(u, 1.8) + (s > 1 ? (s - 1) * 4 : 0);
    const yy2 = p.side < 0 ? yy : (B.y1 - (yy - B.y0));
    const x = p.x + Math.sin(t * 0.7 + p.ph) * 0.35 + (s > 0.5 ? (s - 0.5) * 2.5 * Math.sin(p.ph) : 0);
    const q = P(x, yy2 + Math.sin(t * 1.3 + p.ph) * 0.08, zz); pos.setXYZ(i, q.x, q.y, q.z);
    tmpC.copy(cCool).lerp(cWarm, clamp((s - 0.25) * 1.4, 0, 1)); const fade = s > 1.2 ? (1.35 - s) / 0.15 : 1; col.setXYZ(i, tmpC.r * fade, tmpC.g * fade, tmpC.b * fade);
  });
  pos.needsUpdate = true; col.needsUpdate = true;
}
function buildFlows() {
  const g = DATA.site, i0 = B.x0 + 0.7, gy1 = B.y0 + 0.5, gy2 = B.y1 - 0.5;
  const V = (x, y, z) => P(x, y, z);
  const paths = [
    { pts: [V(i0, gy1, 0.5), V(20, gy1, 0.5), V(23.9, gy1, 0.5), V(24.4, 11, 0.8), V(25.8, 13, 1.1), V(25.8, 14, 1.0)], col: '#7a5230', n: 60, size: 0.3 },
    { pts: [V(i0, gy2, 0.5), V(20, gy2, 0.5), V(23.9, gy2, 0.5), V(24.4, 17, 0.8), V(25.8, 15, 1.1), V(25.8, 14, 1.0)], col: '#7a5230', n: 60, size: 0.3 },
    { pts: [V(25.8, 14, 1.0), V(26.7, 13, 1.4), V(27.75, 12.6, 1.2), V(27.75, 11, 0.9), V(27.8, 8.6, 0.8), V(27.8, 7.6, 0.7)], col: '#a8794a', n: 50, size: 0.3 },
    { pts: [V(27.8, 7.6, 0.7), V(29.2, 7.9, 0.5), V(29.9, 12, 0.5), V(29.9, 22, 0.5), V(28.5, 23.8, 0.5), V(27, 25.5, 0.4)], col: '#5f9a5a', n: 70, size: 0.3 },
    { pts: [V(27.75, 11, 2.7), V(27.7, 8.5, 3.0), V(27.6, 5.5, 2.4), V(27.6, 4.6, 1.8)], col: '#ffe14a', n: 36, size: 0.26 },
  ];
  for (const p of paths) {
    const curve = new THREE.CatmullRomCurve3(p.pts, false, 'centripetal');
    const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 90, 0.06, 6), new THREE.MeshBasicMaterial({ color: p.col, transparent: true, opacity: 0.45 }));
    const pos = new Float32Array(p.n * 3); const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const pts = new THREE.Points(geo, new THREE.PointsMaterial({ size: p.size, color: p.col, map: DOT, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    pts.frustumCulled = false;
    const gr = new THREE.Group(); gr.add(tube, pts); gr.visible = false; scene.add(gr);
    flows.push({ curve, pts, n: p.n, gr });
  }
}
const tmpV = new THREE.Vector3();
function updateFlows(t) {
  for (const f of flows) {
    const pos = f.pts.geometry.attributes.position;
    for (let i = 0; i < f.n; i++) { const u = ((i / f.n) + t * 0.05) % 1; f.curve.getPointAt(u, tmpV); pos.setXYZ(i, tmpV.x, tmpV.y + Math.sin(t * 3 + i) * 0.04, tmpV.z); }
    pos.needsUpdate = true;
  }
}
$('tAir').onchange = (e) => { air.visible = e.target.checked; if (e.target.checked) toast('Biru: udara segar masuk lewat tirai · oranye: udara hangat keluar lewat monitor atap'); };
$('tWaste').onchange = (e) => {
  for (const f of flows) f.gr.visible = e.target.checked;
  if (e.target.checked) { toast('Selokan → bak penampung → digester → bak outlet → kolam (kuning: biogas → genset)'); if (!$('tSite').checked) setLayer('site', true); }
};

// ------------------------------------------------------------------ camera: tween / presets / walk-through
let tween = null, walk = null;
const ease = (t) => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
function flyTo(pos, target, dur = 2.2) {
  stopWalk(true); controls.enabled = false;
  tween = { p0: camera.position.clone(), t0: controls.target.clone(), p1: pos, t1: target, t: 0, dur };
}
const OV_POS = P(-10, -22, 16), OV_TGT = P(14.5, 13, 0.5);
function startIntro() {
  tween = { p0: camera.position.clone(), t0: controls.target.clone(), p1: OV_POS, t1: OV_TGT, t: 0, dur: 5.5 }; controls.enabled = false;
}
const WALKPTS = [P(2.3, 14, 1.55), P(8, 14.05, 1.55), P(14, 13.95, 1.58), P(19, 14, 1.55), P(22.7, 14, 1.55)];
const PRESETS = {
  overview: () => { setLayer('roof', true); flyTo(OV_POS, OV_TGT); },
  walk: () => { setLayer('roof', true); setLayer('walls', true); startWalk(); },
  farrow: () => { setLayer('roof', false); flyTo(P(19.5, 6.8, 5.6), P(19.5, 17.0, 0.7), 2.4); },
  biogas: () => { setLayer('site', true); flyTo(P(38, 0, 11), P(27, 12, 0.8), 2.6); },
  cutaway: () => { setLayer('roof', false); flyTo(P(-4, 4, 17), P(13, 14, 0.5), 2.4); },
};
let walkCurve = null;
function startWalk() {
  stopWalk(true); walkCurve = new THREE.CatmullRomCurve3(WALKPTS);
  flyTo(WALKPTS[0], WALKPTS[0].clone().add(new THREE.Vector3(3, -0.1, 0)), 1.6);
  tween.then = () => { walk = { t: 0, dur: 28 }; controls.enabled = false; toast('Jalan lorong pakan — klik / Esc untuk berhenti'); };
}
function stopWalk(silent) { if (walk) { walk = null; controls.enabled = true; controls.target.copy(camera.position).add(camera.getWorldDirection(tmpV.clone()).multiplyScalar(3)); if (!silent) controls.update(); } }
$('presets').onclick = (e) => { const b = e.target.closest('button'); if (!b) return; PRESETS[b.dataset.p](); $('panel').classList.remove('open'); };
addEventListener('keydown', (e) => {
  if (e.key === 'Escape') { stopWalk(); select(null); }
  const k = { 1: 'overview', 2: 'walk', 3: 'farrow', 4: 'biogas', 5: 'cutaway' }[e.key]; if (k && !e.ctrlKey) PRESETS[k]();
});
function updateCamera(dt, t) {
  if (tween) {
    tween.t += dt / tween.dur; const k = ease(Math.min(1, tween.t));
    camera.position.lerpVectors(tween.p0, tween.p1, k); controls.target.lerpVectors(tween.t0, tween.t1, k);
    if (tween.t >= 1) { const th = tween.then; tween = null; controls.enabled = true; if (th) th(); }
  } else if (walk) {
    walk.t += dt / walk.dur; const u = Math.min(1, walk.t);
    walkCurve.getPointAt(u, tmpV); camera.position.copy(tmpV);
    camera.position.y += Math.abs(Math.sin(t * 5)) * 0.012;
    const look = walkCurve.getPointAt(Math.min(1, u + 0.06)); look.y = 1.1 + Math.sin(t * 0.6) * 0.06; look.z += Math.sin(t * 0.4) * 0.8;
    controls.target.copy(look); camera.lookAt(look);
    if (walk.t >= 1) { stopWalk(); toast('Selesai — pilih kamera lain'); }
    return;
  }
  controls.update();
}

// ------------------------------------------------------------------ day / night
const skyEnv = () => {
  scene.remove(sky); sceneEnv.add(sky); if (envRT) envRT.dispose(); envRT = pmrem.fromScene(sceneEnv, 0, 1, 2000); sceneEnv.remove(sky); scene.add(sky); scene.environment = envRT.texture;
};
let envTimer = 0, night = 0, playing = false, tod = 16;
const cDay = new THREE.Color('#b9d3e8'), cDusk = new THREE.Color('#f3a672'), cNight = new THREE.Color('#0a1020'), tmpF = new THREE.Color();
function applyTime(h, immediate) {
  tod = h;
  const th = (h - 6) / 12 * Math.PI, e = Math.asin(Math.sin((h - 6) / 24 * Math.PI * 2) * 0.93);
  const dir = new THREE.Vector3(Math.cos(th) * Math.cos(e), Math.sin(e), Math.sin(th) * Math.cos(e) * 0.8 - 0.2 * Math.cos(e));
  dir.normalize();
  const s = Math.sin(e), day = clamp(s * 3 + 0.15, 0, 1); night = clamp(1 - (s + 0.12) * 6, 0, 1);
  su.sunPosition.value.copy(dir); su.rayleigh.value = lerp(3.2, 1.2, clamp(s * 2, 0, 1)); su.turbidity.value = lerp(9, 2.5, clamp(s * 2, 0, 1));
  sun.position.copy(sun.target.position).addScaledVector(dir, 120); sun.intensity = 4.2 * clamp(s * 2.2, 0, 1);
  sun.color.setHSL(0.1, lerp(0.9, 0.35, clamp(s * 2.4, 0, 1)), lerp(0.62, 0.93, clamp(s * 2.4, 0, 1)));
  sun.castShadow = s > 0.01;
  moon.position.copy(moon.target.position).addScaledVector(dir.clone().negate(), 100); moon.intensity = 0.55 * night * (1 - clamp(s * 3, 0, 1));
  hemi.intensity = lerp(0.12, 0.55, day); hemi.color.setHSL(0.6, 0.5, lerp(0.35, 0.85, day));
  scene.environmentIntensity = lerp(0.12, 0.7, day);
  renderer.toneMappingExposure = lerp(0.9, 0.62, day);
  tmpF.copy(cNight).lerp(cDusk, clamp(1 - Math.abs(s - 0.02) * 6, 0, 1) * clamp((s + 0.2) * 5, 0, 1)).lerp(cDay, clamp(s * 3, 0, 1)); scene.fog.color.copy(tmpF);
  stars.material.opacity = clamp(night * 1.2 - 0.1, 0, 1);
  const nl = night; lampLights.forEach(l => l.intensity = nl * 22); heatLights.forEach(l => l.intensity = nl * 9 + 1.5);
  M.led.emissiveIntensity = 0.15 + nl * 4; M.heat.emissiveIntensity = 0.35 + nl * 3;
  $('clock').textContent = `${String(Math.floor(h)).padStart(2, '0')}:${String(Math.floor((h % 1) * 60)).padStart(2, '0')}`;
  $('tod').value = h;
  clearTimeout(envTimer); envTimer = setTimeout(skyEnv, immediate ? 0 : 180);
  if (immediate) skyEnv();
}
$('tod').oninput = (e) => { playing = false; $('btnPlay').innerHTML = '&#9654;'; applyTime(+e.target.value); };
$('btnPlay').onclick = () => { playing = !playing; $('btnPlay').innerHTML = playing ? '&#10074;&#10074;' : '&#9654;'; };

// ------------------------------------------------------------------ misc UI
let toastT = 0;
function toast(t) { const el = $('toast'); el.textContent = t; el.classList.remove('hidden'); clearTimeout(toastT); toastT = setTimeout(() => el.classList.add('hidden'), 3800); }
$('panelToggle').onclick = () => $('panel').classList.toggle('open');
addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); labelRenderer.setSize(innerWidth, innerHeight);
});

// ------------------------------------------------------------------ loop
const clock = new THREE.Clock(); let fpsAcc = 0, fpsN = 0, lowT = 0, T = 0;
function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.1); T += dt;
  if (playing) { tod = (tod + dt * 0.6) % 24; applyTime(tod); }
  updateCamera(dt, T);
  if ($('tPigs').checked) for (const p of pigs) {
    const t = T * p.sp + p.ph;
    const mv = p.rest ? 0.12 : 1;
    const dx = Math.sin(t * 0.9) * p.amp * mv, dz = Math.cos(t * 0.63 + 1.3) * p.amp * mv;
    p.o.position.set(p.x + dx, 0 + Math.abs(Math.sin(t * 6)) * 0.012 * mv, p.z + dz);
    p.o.rotation.y = p.ry + Math.sin(t * 0.5) * 0.35 * mv + Math.atan2(dx * 0.9, dz * 0.63) * 0 ;
    const br = 1 + Math.sin(T * 1.8 + p.ph) * 0.012; p.o.scale.set(1, br, 1);
  }
  if ($('tFans').checked) for (const f of fans) f.rotation.x += dt * 14;
  if (air?.visible) updateAir(dt, T);
  if (flows[0]?.gr.visible) updateFlows(T);
  updateZones(dt);
  renderer.render(scene, camera); labelRenderer.render(scene, camera);
  fpsAcc += dt; fpsN++;
  if (fpsAcc > 1) {
    const fps = fpsN / fpsAcc; $('fps').textContent = fps.toFixed(0) + ' fps'; fpsAcc = 0; fpsN = 0;
    if (fps < 28 && pixelRatio > 1) { lowT++; if (lowT > 2) { pixelRatio = Math.max(1, pixelRatio - 0.25); renderer.setPixelRatio(pixelRatio); lowT = 0; } } else lowT = 0;
  }
}
animate();
window.__kb = { renderer, shot: () => { renderer.render(scene, camera); return renderer.domElement.toDataURL('image/png'); }, camera, controls, scene, PRESETS, select, zones, applyTime, setLayer };
