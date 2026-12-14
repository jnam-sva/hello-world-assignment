// Talking Plant — the screen in 3D (three.js r187): a peace lily (Spathiphyllum) in a pot on a saucer.
// Python (talking_plant.py) keeps the moisture and the state and speaks. This file only draws them.
//   GET /state → { state, moisture, day, pouring, id, line, source }
//   POST /next (the "next day" button), POST /pour/start and /pour/stop (the water button)
// 3D draft: pot, soil, saucer, leaf stalks, leaves, two white flowers, light and shadow.
// Bottom dock: next day, moisture gauge, press-and-hold water button (POST /pour/start, /pour/stop).
// Plant shape: matched to two photos Juyeon chose (one marked "made by 디어그린", one source not given).

import * as THREE from "three";

const PINK = 0xecd0d5;
const SOIL_DRY = new THREE.Color(0xc9ab98);
const SOIL_WET = new THREE.Color(0x3a2722);

// ---------- scene ----------
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.NeutralToneMapping;
document.body.prepend(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(PINK);
scene.fog = new THREE.Fog(PINK, 16, 30);   // starts behind the plant (camera ≈ 13.5 away), hides the floor's edge

const camera = new THREE.PerspectiveCamera(32, innerWidth / innerHeight, 0.1, 50);
// view: the person can drag to turn the plant (yaw) and to look from higher or lower (pitch)
const view = { yaw: 0, pitch: 0, toYaw: 0, toPitch: 0 };
function placeCamera() {
  camera.aspect = innerWidth / innerHeight;
  // keep the whole plant in view on narrow screens too
  const back = camera.aspect < 1 ? 13.5 / camera.aspect ** 0.5 : 13.5;   // the peace lily is taller than the begonia was
  // wide screen: the plant sits right of the words; tall screen: centred, under the words
  const side = camera.aspect < 1 ? 0 : -0.9;
  const target = new THREE.Vector3(side, camera.aspect < 1 ? 1.9 : 1.75, 0);   // low enough to leave room for the dock
  const orbit = new THREE.Spherical().setFromVector3(new THREE.Vector3(0.5, 3.6 - target.y, back));
  orbit.phi = THREE.MathUtils.clamp(orbit.phi - view.pitch, 0.75, 1.62);   // never under the floor, never straight down
  camera.position.copy(target).add(new THREE.Vector3().setFromSpherical(orbit));
  camera.lookAt(target);
  camera.updateProjectionMatrix();
}
placeCamera();

scene.add(new THREE.HemisphereLight(0xfff0f3, 0x9a6f7c, 1.2));

// A soft room, only for reflections: pink walls, a bright window up left (where the sun is), a dimmer one right.
// Glossy leaves need something to reflect; without it they look like paper. Built in code, nothing downloaded.
function makeRoom() {
  const room = new THREE.Scene();
  const walls = new THREE.Mesh(new THREE.BoxGeometry(20, 12, 20), new THREE.MeshBasicMaterial({ color: 0xc9a9b0, side: THREE.BackSide }));
  room.add(walls);
  const windowAt = (w, h, x, y, z, bright) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(bright, bright, bright * 0.96) }));
    m.position.set(x, y, z);
    m.lookAt(0, 0, 0);
    room.add(m);
  };
  windowAt(7, 5, -6, 4, 5, 3.2);
  windowAt(5, 3, 7, 2, 2, 1.4);
  windowAt(10, 10, 0, 5.9, 0, 1.1);   // ceiling glow
  const pmrem = new THREE.PMREMGenerator(renderer);
  const env = pmrem.fromScene(room, 0.04).texture;
  pmrem.dispose();
  return env;
}
scene.environment = makeRoom();
scene.environmentIntensity = 0.55;
const sun = new THREE.DirectionalLight(0xfff6ee, 2.4);
sun.position.set(-4, 7, 4);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -4; sun.shadow.camera.right = 4;
sun.shadow.camera.top = 5; sun.shadow.camera.bottom = -3;
sun.shadow.radius = 6;
sun.shadow.bias = -0.0005;
scene.add(sun);

const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshStandardMaterial({ color: PINK, roughness: 1 }));
floor.rotation.x = -Math.PI / 2;
floor.receiveShadow = true;
scene.add(floor);

// ---------- pot, saucer, soil ----------
const ceramic = new THREE.MeshStandardMaterial({ color: 0xa98a98, roughness: 0.88 });

function lathe(points, material, segments = 96) {
  const mesh = new THREE.Mesh(new THREE.LatheGeometry(points.map(([r, y]) => new THREE.Vector2(r, y)), segments), material);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

const saucer = lathe([[0, 0], [1.08, 0], [1.2, 0.04], [1.26, 0.16], [1.22, 0.17], [1.12, 0.06], [0, 0.06]], ceramic);
scene.add(saucer);

const saucerWater = new THREE.Mesh(
  new THREE.CircleGeometry(1.15, 64),
  new THREE.MeshStandardMaterial({ color: 0x7aa2bd, roughness: 0.15, metalness: 0.1, transparent: true, opacity: 0 })
);
saucerWater.rotation.x = -Math.PI / 2;
saucerWater.position.y = 0.09;
scene.add(saucerWater);

const POT_TOP = 1.72;
const pot = lathe([
  [0, 0.06], [0.74, 0.06], [0.8, 0.12],            // bottom
  [0.92, POT_TOP - 0.05], [0.97, POT_TOP], [0.97, POT_TOP + 0.04],   // the lip
  [0.88, POT_TOP + 0.04], [0.85, POT_TOP - 0.1], [0.8, 0.5],          // inside wall
], ceramic);
scene.add(pot);

const soilMat = new THREE.MeshStandardMaterial({ color: SOIL_DRY.clone(), roughness: 1 });
const soil = new THREE.Mesh(new THREE.CircleGeometry(0.86, 64), soilMat);
soil.rotation.x = -Math.PI / 2;
soil.position.y = POT_TOP - 0.14;
soil.receiveShadow = true;
scene.add(soil);

// ---------- leaves ----------
// A leaf is a bent surface: u runs from the stalk (0) to the tip (1), s runs across from -1 to +1.
// Peace lily leaf (from the photos): long and narrow, widest a little below the middle,
// a long pointed tip, folded slightly upward along the midrib.
const half = (u) => Math.sin(Math.PI * u ** 0.85) ** 0.8 * (1 - 0.3 * u);

// shape: sweep = tip curves to one side, twist = the blade turns along its length,
// arch = how much the blade curves down towards the tip, curl = young leaf, edges rolled in
function leafGeometry(len, wid, shape) {
  const { sweep, twist, arch, curl } = shape;
  const U = 44, V = 18, pos = [], uv = [], index = [];
  for (let i = 0; i <= U; i++) {
    const u = i / U;
    const ry = u * len;
    const rz = arch * len * u * u - 0.05 * len * Math.sin(Math.PI * u);
    const rx = sweep * len * u * u;
    const turn = twist * u;
    for (let j = 0; j <= V; j++) {
      const sv = (j / V) * 2 - 1;
      const across = sv * half(u) * wid * (1 - 0.45 * curl) * (1 + 0.025 * Math.sin(u * 17 + sv));
      // folded up along the midrib (a shallow V), the edges a little wavy; a young leaf curls in
      const fold = -(0.16 + 0.5 * curl) * wid * Math.abs(sv) * half(u);
      const wave = 0.035 * wid * Math.sin(u * 19 + (sv > 0 ? 0 : 2)) * sv * sv;
      const fall = fold + wave;
      pos.push(rx + across * Math.cos(turn) - fall * Math.sin(turn), ry, rz + across * Math.sin(turn) + fall * Math.cos(turn));
      uv.push(j / V, u);
    }
  }
  for (let i = 0; i < U; i++) {
    for (let j = 0; j < V; j++) {
      const a = i * (V + 1) + j, b = a + V + 1;
      index.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(index);
  g.computeVertexNormals();
  return g;
}

// the leaf's colour: fresh glossy green, a pale midrib and many fine side veins that run
// towards the tip, as in the photos (drawn once on a canvas)
function leafTexture(base, back) {
  const c = document.createElement("canvas");
  c.width = 512; c.height = 1024;
  const g = c.getContext("2d");
  g.fillStyle = back ? "#4f7f3c" : base;
  g.fillRect(0, 0, 512, 1024);
  // a little lighter near the midrib
  const shine = g.createLinearGradient(0, 0, 512, 0);
  shine.addColorStop(0, "rgba(0,0,0,0.12)");
  shine.addColorStop(0.5, "rgba(255,255,220,0.10)");
  shine.addColorStop(1, "rgba(0,0,0,0.12)");
  g.fillStyle = shine;
  g.fillRect(0, 0, 512, 1024);
  // canvas y: 1024 = stalk, 0 = tip
  g.lineCap = "round";
  g.strokeStyle = back ? "rgba(220,240,200,0.35)" : "rgba(190,230,150,0.3)";
  g.lineWidth = 2;
  for (let k = 1; k <= 22; k++) {
    const y = 1024 - k * 44;
    for (const side of [-1, 1]) {
      g.beginPath();
      g.moveTo(256, y + 20);
      g.quadraticCurveTo(256 + side * 140, y - 40, 256 + side * 250, y - 190);
      g.stroke();
    }
  }
  g.strokeStyle = back ? "#c4dca6" : "#a9cf80";
  g.lineWidth = 7;
  g.beginPath(); g.moveTo(256, 1024); g.lineTo(256, 0); g.stroke();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

// mature leaves: three greens; young leaves: lighter
// leaves glow a little in their own colour, so the pink light does not turn them grey-brown
// the leaf's relief (bump map): grey = flat; the blade between the side veins puckers up a little,
// so the veins sit in shallow grooves, as on a real peace lily leaf
function leafBump() {
  const c = document.createElement("canvas");
  c.width = 512; c.height = 1024;
  const g = c.getContext("2d");
  g.fillStyle = "#808080";
  g.fillRect(0, 0, 512, 1024);
  g.lineCap = "round";
  g.filter = "blur(6px)";
  g.strokeStyle = "rgba(255,255,255,0.35)";    // raised strips between the veins
  g.lineWidth = 18;
  for (let k = 1; k <= 22; k++) {
    const y = 1024 - k * 44 - 22;
    for (const side of [-1, 1]) {
      g.beginPath(); g.moveTo(256, y + 20); g.quadraticCurveTo(256 + side * 140, y - 40, 256 + side * 250, y - 190); g.stroke();
    }
  }
  g.filter = "blur(1px)";
  g.strokeStyle = "rgba(0,0,0,0.5)";          // the veins: grooves
  g.lineWidth = 3;
  for (let k = 1; k <= 22; k++) {
    const y = 1024 - k * 44;
    for (const side of [-1, 1]) {
      g.beginPath(); g.moveTo(256, y + 20); g.quadraticCurveTo(256 + side * 140, y - 40, 256 + side * 250, y - 190); g.stroke();
    }
  }
  g.strokeStyle = "rgba(0,0,0,0.6)";          // the midrib: a channel on top
  g.lineWidth = 10;
  g.beginPath(); g.moveTo(256, 1024); g.lineTo(256, 0); g.stroke();
  const t = new THREE.CanvasTexture(c);
  t.anisotropy = 8;
  return t;
}
const bump = leafBump();

// top: waxy and glossy (a clear coat over the green), with the relief above.
// back: matte, and it glows a little yellow-green, as when light comes through a leaf (a stand-in for real translucency)
function leafMat(texture, side, back) {
  return new THREE.MeshPhysicalMaterial({
    map: texture, side, bumpMap: bump, bumpScale: back ? -1.5 : 3,
    roughness: back ? 0.7 : 0.5, clearcoat: back ? 0 : 0.8, clearcoatRoughness: 0.28,
    emissive: back ? 0x9ccc4a : 0xffffff, emissiveMap: back ? null : texture, emissiveIntensity: back ? 0.12 : 0.12,
  });
}
const topMats = ["#2f6a22", "#2a5f1f", "#367629"].map((base) => leafMat(leafTexture(base, false), THREE.FrontSide, false));
const youngMat = leafMat(leafTexture("#4f8f32", false), THREE.FrontSide, false);
const backMat = leafMat(leafTexture(null, true), THREE.BackSide, true);
const stalkMat = new THREE.MeshStandardMaterial({ color: 0x6f9a45, roughness: 0.5 });

// The clump: many leaves on long, almost upright stalks from a dense centre (as in the photos).
// Inner leaves: taller, more upright. Outer leaves: shorter stalks, leaning out.
// A fixed seed, so the plant looks the same every time the page opens.
let seed = 7;
const rand = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const LEAF_COUNT = 17;
const plan = [];
for (let n = 0; n < LEAF_COUNT; n++) {
  const ring = n / (LEAF_COUNT - 1);                  // 0 = inner, 1 = outer
  const young = n < 2;
  plan.push({
    yaw: n * 2.4 + rand() * 0.5,                      // the golden angle, so leaves don't line up
    out: 0.12 + ring * 0.45 + rand() * 0.12,
    high: young ? 2.0 + rand() * 0.3 : 2.3 - ring * 1.55 + (rand() - 0.5) * 0.5,
    len: young ? 1.0 : 1.15 + rand() * 0.45,
    wid: 0.3 + rand() * 0.06,                          // width / length: narrow, as in the first photo
    lift: young ? 1.25 : 1.05 - ring * 0.85 + (rand() - 0.5) * 0.25,   // angle above the horizon
    arch: 0.2 + ring * 0.3 + rand() * 0.1,
    young,
  });
}

const plant = new THREE.Group();
scene.add(plant);
const leaves = plan.map((p, n) => {
  const geo = leafGeometry(p.len, p.len * p.wid, {
    sweep: (rand() - 0.5) * 0.25, twist: (rand() - 0.5) * 0.5, arch: p.arch, curl: p.young ? 0.6 : 0,
  });
  const pivot = new THREE.Object3D();     // at the end of the stalk, turned to face outward
  const tilt = new THREE.Object3D();      // tips the leaf up or down
  const front = new THREE.Mesh(geo, p.young ? youngMat : topMats[n % 3]);
  const back = new THREE.Mesh(geo, backMat);
  for (const m of [front, back]) { m.castShadow = true; m.receiveShadow = true; tilt.add(m); }
  pivot.add(tilt);
  plant.add(pivot);
  const stalk = new THREE.Mesh(new THREE.BufferGeometry(), stalkMat);
  stalk.castShadow = true;
  plant.add(stalk);
  const r = 0.04 + rand() * 0.12;         // where the stalk leaves the soil: all close to the centre
  return {
    ...p, pivot, tilt, stalk, phase: n * 1.7, lastDroop: null, thick: p.young ? 0.018 : 0.022,
    start: new THREE.Vector3(Math.sin(p.yaw) * r, soil.position.y, Math.cos(p.yaw) * r),
  };
});

// ---------- flowers: a white hood (spathe) around a cream spike (spadix) ----------
// From the second photo: an oval hood with a pointed tip, cupped around the spike, held above the leaves.
function spatheGeometry(len, wid) {
  const U = 32, V = 18, pos = [], index = [];
  for (let i = 0; i <= U; i++) {
    const u = i / U;
    for (let j = 0; j <= V; j++) {
      const sv = (j / V) * 2 - 1;
      const w = Math.sin(Math.PI * u ** 0.75) ** 0.7 * (1 - 0.25 * u) * wid;
      // cupped: the edges come forward (most at the middle); the tip bends back a little
      const cup = 0.55 * w * sv * sv;
      pos.push(sv * w, u * len, cup - 0.08 * len * u * u * u);
    }
  }
  for (let i = 0; i < U; i++) {
    for (let j = 0; j < V; j++) {
      const a = i * (V + 1) + j, b = a + V + 1;
      index.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(index);
  g.computeVertexNormals();
  return g;
}

// white that stays white: a little glow of its own, and no pink fog
const spatheMat = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xd8d6d0, emissiveIntensity: 0.35, roughness: 0.55, side: THREE.DoubleSide, fog: false });
const youngSpatheMat = new THREE.MeshStandardMaterial({ color: 0xe9f2d8, emissive: 0xc8d4b4, emissiveIntensity: 0.3, roughness: 0.55, side: THREE.DoubleSide, fog: false });
const spadixMat = new THREE.MeshStandardMaterial({ color: 0xf1e7c4, roughness: 0.9 });
const flowers = [
  { yaw: 0.25, out: 0.18, high: 3.0, lean: 0.08, size: 1 },
  { yaw: -0.7, out: 0.35, high: 2.55, lean: 0.3, size: 0.9 },
  { yaw: 1.3, out: 0.28, high: 1.75, lean: 0.25, size: 0.65, young: true },   // a young one, lower and greener
].map((p, n) => {
  const head = new THREE.Object3D();
  const spathe = new THREE.Mesh(spatheGeometry(0.85 * p.size, 0.3 * p.size), p.young ? youngSpatheMat : spatheMat);
  const spadix = new THREE.Mesh(new THREE.CapsuleGeometry(0.055 * p.size, 0.22 * p.size, 6, 12), spadixMat);
  spadix.position.set(0, 0.2 * p.size, 0.09 * p.size);
  spadix.rotation.x = 0.2;
  for (const m of [spathe, spadix]) { m.castShadow = true; head.add(m); }
  plant.add(head);
  const stalk = new THREE.Mesh(new THREE.BufferGeometry(), stalkMat);
  stalk.castShadow = true;
  plant.add(stalk);
  return {
    ...p, head, stalk, phase: n * 2.3 + 0.8, lastDroop: null,
    start: new THREE.Vector3(Math.sin(p.yaw) * 0.05, soil.position.y, Math.cos(p.yaw) * 0.05),
  };
});

// a stalk from the soil to its tip: nearly straight and upright (as in the photos);
// when drooping it arches up and over
function stalkCurve(start, tip, d) {
  const mid = start.clone().lerp(tip, 0.4 - 0.25 * d);
  mid.y = THREE.MathUtils.lerp(start.y, tip.y, 0.55 + 0.4 * d) + 0.5 * d;
  return new THREE.CatmullRomCurve3([start, mid, tip]);
}

function poseLeaves(droop, time) {
  const d = Math.max(0, droop);
  const still = 1 - Math.min(d, 1);
  for (const leaf of leaves) {
    // dry: the stalks collapse outward and down over the pot rim; taller stalks fall further
    const out = leaf.out + d * (0.3 + 0.35 * leaf.high);
    const high = leaf.high * (1 - 0.55 * d);
    const tip = new THREE.Vector3(Math.sin(leaf.yaw) * out, soil.position.y + high, Math.cos(leaf.yaw) * out);
    leaf.pivot.position.copy(tip);
    leaf.pivot.rotation.set(0, leaf.yaw, 0);
    const sway = Math.sin(time * 0.7 + leaf.phase) * 0.04 * still;
    const elevation = THREE.MathUtils.lerp(leaf.lift, -1.4, Math.min(droop, 1)) + sway;
    leaf.tilt.rotation.x = Math.PI / 2 - elevation;

    // rebuild the stalk only when the droop has changed
    if (leaf.lastDroop === null || Math.abs(leaf.lastDroop - droop) > 0.003) {
      leaf.lastDroop = droop;
      leaf.stalk.geometry.dispose();
      leaf.stalk.geometry = new THREE.TubeGeometry(stalkCurve(leaf.start, tip, d), 20, leaf.thick, 7);
    }
  }
  for (const f of flowers) {
    const out = f.out + d * (0.4 + 0.3 * f.high);
    const high = f.high * (1 - 0.45 * d);
    const tip = new THREE.Vector3(Math.sin(f.yaw) * out, soil.position.y + high, Math.cos(f.yaw) * out);
    f.head.position.copy(tip);
    // the hood faces outward; when drooping, it nods down
    f.head.rotation.set(f.lean + 1.5 * Math.min(d, 1) + Math.sin(time * 0.6 + f.phase) * 0.03 * still, f.yaw, 0, "YXZ");
    if (f.lastDroop === null || Math.abs(f.lastDroop - droop) > 0.003) {
      f.lastDroop = droop;
      f.stalk.geometry.dispose();
      f.stalk.geometry = new THREE.TubeGeometry(stalkCurve(f.start, tip, d), 24, 0.02, 7);
    }
  }
}

// ---------- the water stream while the water button is held ----------
const STREAM_TOP = 3.2;
const stream = new THREE.Mesh(
  new THREE.CylinderGeometry(0.03, 0.05, STREAM_TOP, 12, 1, true),
  new THREE.MeshStandardMaterial({ color: 0xa9cbe0, roughness: 0.1, transparent: true, opacity: 0, depthWrite: false })
);
stream.position.set(0.42, soil.position.y + STREAM_TOP / 2, 0.38);
scene.add(stream);

// ---------- state from Python ----------
let state = null, connected = false, lastDay = null, sunRun = 1, holding = false;
let shownMoisture = 40, soggyAmount = 0, perk = 0, lastState = "", lastLineId = 0, hideLine = 0;
const lineEl = document.getElementById("line");

function apply(data) {
  state = data; connected = true;
  if (data.day !== lastDay) {
    if (lastDay !== null) sunRun = 0;          // a new day: the sun sets and rises again
    lastDay = data.day;
    document.getElementById("day").textContent = `Day ${data.day}`;
  }
  if (data.id !== lastLineId) {
    lastLineId = data.id;
    if (data.line) {
      lineEl.textContent = `“${data.line}”`;
      lineEl.classList.add("show");
      clearTimeout(hideLine);
      hideLine = setTimeout(() => lineEl.classList.remove("show"), 3500 + data.line.length * 70);
    }
  }
}

function askState() {
  fetch("/state").then((r) => r.json()).then(apply).catch(() => { connected = false; });
}
setInterval(askState, 250);
askState();
document.getElementById("next").addEventListener("click", () => {
  fetch("/next", { method: "POST" }).then((r) => r.json()).then(apply).catch(() => { connected = false; });
});

// ---------- water: press and hold ----------
const waterBtn = document.getElementById("water");
function post(path) {
  return fetch(path, { method: "POST" }).then((r) => r.json()).then(apply).catch(() => { connected = false; });
}
function startPour() {
  if (holding || !connected) return;
  holding = true;
  waterBtn.classList.add("on");
  document.getElementById("waterText").textContent = "pouring";
  post("/pour/start");
}
function stopPour() {
  if (!holding) return;
  holding = false;
  waterBtn.classList.remove("on");
  document.getElementById("waterText").textContent = "hold";
  post("/pour/stop");
}
waterBtn.addEventListener("pointerdown", (e) => { waterBtn.setPointerCapture(e.pointerId); startPour(); });
for (const ev of ["pointerup", "pointercancel", "lostpointercapture"]) waterBtn.addEventListener(ev, stopPour);
waterBtn.addEventListener("keydown", (e) => {
  if ((e.key === " " || e.key === "Enter") && !e.repeat) { e.preventDefault(); startPour(); }
});
waterBtn.addEventListener("keyup", (e) => { if (e.key === " " || e.key === "Enter") stopPour(); });
addEventListener("blur", stopPour);
addEventListener("pagehide", () => { if (holding) navigator.sendBeacon("/pour/stop"); });

// ---------- dock drawing ----------
const C = 2 * Math.PI * 23;     // the gauge ring's length
// zones from talking_plant.py: Dry below 49 %, Soggy at 83 % or more
for (const [id, a, b] of [["zoneDry", 0, 49], ["zoneGood", 49, 83], ["zoneWet", 83, 100]]) {
  const el = document.getElementById(id);
  el.setAttribute("stroke-dasharray", `${((b - a) / 100) * C - 1.5} ${C}`);
  el.setAttribute("stroke-dashoffset", `${(-a / 100) * C}`);
  el.setAttribute("transform", "rotate(-90 29 29)");
}
const needle = document.getElementById("needle"), moistText = document.getElementById("moistText");
const sunDot = document.getElementById("sun");
function drawDock(dt) {
  const m = THREE.MathUtils.clamp(shownMoisture, 0, 100);
  const ang = (m / 100) * Math.PI * 2;
  needle.setAttribute("cx", 29 + 23 * Math.sin(ang));
  needle.setAttribute("cy", 29 - 23 * Math.cos(ang));
  moistText.firstChild.textContent = connected && state ? Math.round(m) : "–";
  // the sun: rests at noon; on a new day it sets (right), then rises again (left) back to noon
  sunRun = Math.min(1, sunRun + dt / 1.6);
  const t = (0.5 + sunRun) % 1, q = 1 - t;
  sunDot.setAttribute("cx", q * q * 6 + 2 * q * t * 60 + t * t * 114);
  sunDot.setAttribute("cy", q * q * 40 + 2 * q * t * -8 + t * t * 40);
  waterBtn.disabled = !connected;
}

// ---------- drag to change the angle ----------
const canvas = renderer.domElement;
let drag = null;
canvas.style.cursor = "grab";
canvas.addEventListener("pointerdown", (e) => {
  drag = { x: e.clientX, y: e.clientY };
  canvas.setPointerCapture(e.pointerId);
  canvas.style.cursor = "grabbing";
});
canvas.addEventListener("pointermove", (e) => {
  if (!drag) return;
  view.toYaw += (e.clientX - drag.x) * 0.008;
  view.toPitch = THREE.MathUtils.clamp(view.toPitch + (e.clientY - drag.y) * 0.004, -0.35, 0.55);
  drag = { x: e.clientX, y: e.clientY };
});
for (const ev of ["pointerup", "pointercancel"]) canvas.addEventListener(ev, () => { drag = null; canvas.style.cursor = "grab"; });
// keyboard: arrow keys do the same (when the water button does not have focus)
addEventListener("keydown", (e) => {
  if (document.activeElement === waterBtn) return;
  if (e.key === "ArrowLeft") view.toYaw -= 0.25;
  if (e.key === "ArrowRight") view.toYaw += 0.25;
  if (e.key === "ArrowUp") view.toPitch = Math.min(0.55, view.toPitch + 0.1);
  if (e.key === "ArrowDown") view.toPitch = Math.max(-0.35, view.toPitch - 0.1);
});

// ---------- animation ----------
const timer = new THREE.Timer();
function frame() {
  timer.update();
  const time = timer.getElapsed();
  document.getElementById("asleep").style.display = connected ? "none" : "block";

  if (state) {
    shownMoisture += (state.moisture - shownMoisture) * 0.05;
    soggyAmount += ((state.state === "Soggy" ? 1 : 0) - soggyAmount) * 0.02;
    if (state.state === "Just watered" && lastState !== "Just watered") perk = 1;
    lastState = state.state;
  }
  perk *= 0.97;

  const dry = THREE.MathUtils.clamp((56 - shownMoisture) / 34, 0, 1);
  const droop = THREE.MathUtils.clamp(Math.max(dry, soggyAmount * 0.55) - perk * 0.35, -0.3, 1);
  poseLeaves(droop, time);

  soilMat.color.copy(SOIL_DRY).lerp(SOIL_WET, THREE.MathUtils.clamp((shownMoisture - 20) / 75, 0, 1));
  saucerWater.material.opacity = 0.7 * soggyAmount;
  saucerWater.scale.setScalar(0.3 + 0.7 * soggyAmount);

  // the dragged angle eases in, on top of a slow turn (so the leaves read as 3D)
  view.yaw += (view.toYaw - view.yaw) * 0.12;
  view.pitch += (view.toPitch - view.pitch) * 0.12;
  placeCamera();
  plant.rotation.y = view.yaw + Math.sin(time * 0.15) * 0.12;
  const pouring = holding || (state && state.pouring);
  stream.material.opacity += ((pouring ? 0.55 : 0) - stream.material.opacity) * 0.2;
  stream.scale.x = stream.scale.z = 1 + Math.sin(time * 30) * 0.08;
  stream.visible = stream.material.opacity > 0.01;
  drawDock(timer.getDelta());

  renderer.render(scene, camera);
  requestAnimationFrame(frame);
}
frame();

addEventListener("resize", () => {
  renderer.setSize(innerWidth, innerHeight);
  placeCamera();
});
