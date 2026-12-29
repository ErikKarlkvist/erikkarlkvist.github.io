import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

// Modellen exporteras från Blender (garage/blender/build_garage.py --export).
// Blender (x, y, z) blir three (x, z, -y): porten ligger vid z = 0 och bakväggen vid z = -9.6.
const ROOM = { width: 3.85, depth: 9.6, concreteDepth: 4.56, platform: 0.06 };
const EYE_HEIGHT = 1.65;
const PLAYER_RADIUS = 0.22;
const CELL = 0.05;

const canvas = document.getElementById('scene') as HTMLCanvasElement;
const hud = document.getElementById('hud') as HTMLDivElement;
const toggle = document.getElementById('toggle') as HTMLButtonElement;
const options = document.getElementById('options') as HTMLDivElement;

type Mode = 'now' | 'vision';
let mode: Mode = 'now';

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.shadowMap.autoUpdate = false;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x8fb4e8);

const camera = new THREE.PerspectiveCamera(70, 1, 0.05, 60);
camera.rotation.order = 'YXZ';
camera.position.set(1.9, EYE_HEIGHT, -2.4);

// ---------------------------------------------------------------- ljus
// Mjukt omgivningsljus som står in för ljuset som studsar mellan väggar, tak och golv, och ger svaga speglingar.
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
const AMBIENT: Record<Mode, number> = { now: 0.22, vision: 0.5 };
const hemi = new THREE.HemisphereLight(0xfff4e6, 0x8a7458, 0.25);
scene.add(hemi);

// Efterbehandling: skuggning i hörn och under möbler (ambient occlusion), sedan tonmappning.
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(1, 1, { samples: 4, type: THREE.HalfFloatType }));
composer.addPass(new RenderPass(scene, camera));
const aoPass = new GTAOPass(scene, camera, 1, 1);
aoPass.blendIntensity = 1.0;
aoPass.updateGtaoMaterial({ radius: 0.45, distanceExponent: 1.5, thickness: 1.2, scale: 1.1, samples: 16 });
composer.addPass(aoPass);
composer.addPass(new OutputPass());

interface LampSpec { x: number; y: number; shadow: boolean }
function makeLights(specs: LampSpec[], color: number, intensity: number): THREE.Group {
  const group = new THREE.Group();
  for (const spec of specs) {
    const light = new THREE.PointLight(color, intensity, 0, 2);
    light.position.set(spec.x, 2.1, -spec.y);
    light.castShadow = spec.shadow;
    light.shadow.mapSize.set(2048, 2048);
    light.shadow.bias = -0.002;
    light.shadow.normalBias = 0.02;
    light.shadow.radius = 6;
    light.shadow.camera.near = 0.05;
    light.shadow.camera.far = 12;
    group.add(light);
  }
  scene.add(group);
  return group;
}
// Lägen i Blender-koordinater (x, y från porten), samma som armaturerna i modellen.
const lights: Record<Mode, THREE.Group> = {
  now: makeLights([{ x: 1.9, y: 6.45, shadow: true }, { x: 2.0, y: 8.75, shadow: true }, { x: 1.85, y: 2.0, shadow: true }], 0xffc27a, 7),
  vision: makeLights([
    { x: 1.0, y: 5.5, shadow: true }, { x: 2.8, y: 6.9, shadow: true }, { x: 1.9, y: 8.7, shadow: true }, { x: 1.9, y: 2.1, shadow: true },
    { x: 2.8, y: 5.5, shadow: false }, { x: 1.0, y: 6.9, shadow: false },
  ], 0xfff0dc, 3.6),
};

// ---------------------------------------------------------------- procedurella texturer (gråskala som multipliceras med basfärgen)
function hash(x: number, y: number): number {
  const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
  return s - Math.floor(s);
}

function valueNoise(x: number, y: number, period: number): number {
  const xi = Math.floor(x), yi = Math.floor(y);
  const fx = x - xi, fy = y - yi;
  const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
  const h = (i: number, j: number) => hash(((i % period) + period) % period, ((j % period) + period) % period);
  const a = h(xi, yi), b = h(xi + 1, yi), c = h(xi, yi + 1), d = h(xi + 1, yi + 1);
  return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy;
}

function fbm(u: number, v: number, base: number, octaves: number): number {
  let sum = 0, amp = 0.5, freq = base, norm = 0;
  for (let o = 0; o < octaves; o++) {
    sum += amp * valueNoise(u * freq, v * freq, freq);
    norm += amp; amp *= 0.5; freq *= 2;
  }
  return sum / norm;
}

/** Skapar en kaklad textur; shade(u, v) ger ljushet 0..1 för u, v i 0..1. metres = texturens sida i meter. */
function makeTexture(size: number, metres: number, shade: (u: number, v: number) => number): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const ctx = c.getContext('2d')!;
  const img = ctx.createImageData(size, size);
  for (let j = 0; j < size; j++) {
    for (let i = 0; i < size; i++) {
      const g = Math.max(0, Math.min(255, Math.round(shade(i / size, j / size) * 255)));
      const k = (j * size + i) * 4;
      img.data[k] = img.data[k + 1] = img.data[k + 2] = g;
      img.data[k + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(1 / metres, 1 / metres);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = renderer.capabilities.getMaxAnisotropy();
  return tex;
}

const textures = {
  // parkett: stavar 7 cm breda längs djupet, 3 m x 3 m per kakel
  parquet: makeTexture(1024, 2.94, (u, v) => {
    const cols = 42, col = Math.floor(u * cols);
    const rows = 4, row = Math.floor(v * rows + hash(col, 3));
    const edge = Math.min((u * cols) % 1, 1 - ((u * cols) % 1)) < 0.03 || ((v * rows + hash(col, 3)) % 1) < 0.012;
    const tone = 0.72 + 0.28 * hash(col, row % rows);
    const grain = 0.9 + 0.1 * valueNoise(u * 256, v * 24, 256);
    return edge ? 0.35 : tone * grain;
  }),
  plaster: makeTexture(512, 2.0, (u, v) => 0.55 + 0.75 * Math.pow(fbm(u, v, 6, 5), 1.5)),
  concrete: makeTexture(512, 2.5, (u, v) => 0.6 + 0.5 * fbm(u, v, 4, 6)),
  ceiling: makeTexture(512, 2.4, (u, v) => {
    const seam = Math.min(u, 1 - u) < 0.003 || Math.min((v * 2) % 1, 1 - ((v * 2) % 1)) < 0.006;
    return seam ? 0.3 : 0.92 + 0.08 * fbm(u, v, 8, 3);
  }),
  // trä: långa ådror med lite vågighet och enstaka mörkare stråk
  wood: makeTexture(512, 0.8, (u, v) => {
    const wave = 0.03 * valueNoise(v * 6, u * 3, 6);
    const fine = valueNoise((u + wave) * 128, v * 4, 128);
    const band = valueNoise((u + wave) * 16, v * 2, 16);
    return 0.74 + 0.14 * fine + 0.14 * band;
  }),
  // träribbor: stående ribbor 4 cm breda med mörk springa emellan, 10 ribbor per kakel
  slats: makeTexture(512, 0.55, (u, v) => {
    const f = (u * 10) % 1, rib = Math.floor(u * 10);
    if (f > 0.74) return 0.12;
    const round = 0.82 + 0.18 * Math.sin((f / 0.74) * Math.PI);
    return round * (0.8 + 0.12 * hash(rib, 7) + 0.08 * valueNoise(u * 256, v * 6, 256));
  }),
  // plywoodskivor: 1,22 m breda med tunn skarv och svag ådring
  plywood: makeTexture(1024, 2.44, (u, v) => {
    const f = (u * 2) % 1;
    if (Math.min(f, 1 - f) < 0.0012 || Math.min(v, 1 - v) < 0.0008) return 0.45;
    const sheet = 0.9 + 0.1 * hash(Math.floor(u * 2), 5);
    return sheet * (0.8 + 0.12 * valueNoise(u * 12, v * 60, 12) + 0.08 * fbm(u, v, 8, 4));
  }),
};

// ---------------------------------------------------------------- valbara ytor i visionen
interface Finish { label: string; color: number; rough: number; map?: THREE.Texture; bump?: THREE.Texture; bumpScale?: number }
const FINISH: Record<string, Finish> = {
  ljus: { label: 'Ljus puts', color: 0xe6e3da, rough: 0.8, bump: textures.plaster, bumpScale: 0.3 },
  vit: { label: 'Vit', color: 0xf6f5f1, rough: 0.8, bump: textures.plaster, bumpScale: 0.2 },
  salvia: { label: 'Salvia', color: 0xa9b8a2, rough: 0.85, bump: textures.plaster, bumpScale: 0.3 },
  morkgron: { label: 'Mörkgrön', color: 0x24493d, rough: 0.7, bump: textures.plaster, bumpScale: 0.2 },
  antracit: { label: 'Antracit', color: 0x3a3d40, rough: 0.7, bump: textures.plaster, bumpScale: 0.2 },
  plywood: { label: 'Plywood', color: 0xf0d9ae, rough: 0.6, map: textures.plywood },
  ribbor: { label: 'Ekribbor', color: 0xd9a868, rough: 0.55, map: textures.slats, bump: textures.slats, bumpScale: 4 },
  ek: { label: 'Ek', color: 0xc99a5e, rough: 0.55, map: textures.wood },
};
interface Choice { title: string; material: string; finishes: string[]; current: string }
const CHOICES: Choice[] = [
  { title: 'Väggar', material: 'VisionVagg', finishes: ['ljus', 'vit', 'salvia', 'plywood'], current: 'ljus' },
  { title: 'Fondvägg', material: 'VisionFondvagg', finishes: ['plywood', 'ljus', 'vit', 'salvia', 'morkgron', 'ribbor'], current: 'plywood' },
  { title: 'Mellanvägg', material: 'Mellanvagg', finishes: ['morkgron', 'salvia', 'antracit', 'vit', 'ek', 'plywood'], current: 'morkgron' },
];
const swappable = new Map<string, THREE.MeshStandardMaterial>();
const models: Partial<Record<Mode, THREE.Object3D>> = {};

function applyFinish(choice: Choice): void {
  const mat = swappable.get(choice.material);
  if (!mat) return;
  const f = FINISH[choice.current];
  mat.color.setHex(f.color);
  mat.roughness = f.rough;
  mat.map = f.map ?? null;
  mat.bumpMap = f.bump ?? null;
  mat.bumpScale = f.bumpScale ?? 1;
  mat.needsUpdate = true;
}

for (const choice of CHOICES) {
  const row = document.createElement('div');
  row.className = 'row';
  const title = document.createElement('span');
  title.textContent = choice.title;
  row.append(title);
  for (const key of choice.finishes) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = FINISH[key].label;
    b.classList.toggle('active', key === choice.current);
    b.addEventListener('click', () => {
      choice.current = key;
      applyFinish(choice);
      for (const other of row.querySelectorAll('button')) other.classList.toggle('active', other === b);
      b.blur();
    });
    row.append(b);
  }
  options.append(row);
}

// Mellanväggens utformning: varje variant är ett eget objekt i vision.glb (Mellanvagg_1 ... Mellanvagg_5),
// med en dörr som hör till (Dorr_1 ... Dorr_5). Dörrarna är exporterade stängda och vrids här runt gångjärnen.
const DOOR = { hingeX: 3.45, z: -7.8, width: 0.8, openAngle: -THREE.MathUtils.degToRad(82) };
const doorPivot = new THREE.Group();
doorPivot.position.set(DOOR.hingeX, 0, DOOR.z);
let doorOpen = true;
const PARTITIONS = ['Glas och bröstning', 'Industriglas', 'Fönsterband', 'Hyllvägg', 'Stort fönster', 'Industriglas i mitten'];
let partition = 1;
function applyPartition(): void {
  const model = models.vision;
  if (!model) return;
  PARTITIONS.forEach((_, i) => {
    const variant = model.getObjectByName(`Mellanvagg_${i + 1}`);
    if (variant) variant.visible = i + 1 === partition;
    const door = model.getObjectByName(`Dorr_${i + 1}`);
    if (door) door.visible = i + 1 === partition;
  });
  doorPivot.rotation.y = doorOpen ? DOOR.openAngle : 0;
  renderer.shadowMap.needsUpdate = true;
}
{
  const row = document.createElement('div');
  row.className = 'row';
  const title = document.createElement('span');
  title.textContent = 'Utformning';
  row.append(title);
  PARTITIONS.forEach((label, i) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    b.classList.toggle('active', i === 0);
    b.addEventListener('click', () => {
      partition = i + 1;
      applyPartition();
      for (const other of row.querySelectorAll('button')) other.classList.toggle('active', other === b);
      b.blur();
    });
    row.append(b);
  });
  options.append(row);

  const doorRow = document.createElement('div');
  doorRow.className = 'row';
  const doorTitle = document.createElement('span');
  doorTitle.textContent = 'Dörr';
  doorRow.append(doorTitle);
  for (const open of [true, false]) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = open ? 'Öppen' : 'Stängd';
    b.classList.toggle('active', open === doorOpen);
    b.addEventListener('click', () => {
      doorOpen = open;
      applyPartition();
      for (const other of doorRow.querySelectorAll('button')) other.classList.toggle('active', other === b);
      b.blur();
    });
    doorRow.append(b);
  }
  options.append(doorRow);
}

const glass = new THREE.MeshStandardMaterial({ color: 0xdfeeff, transparent: true, opacity: 0.12, roughness: 0.05, depthWrite: false });
glass.name = 'Glas';
const dressed = new WeakSet<THREE.Material>();   // samma material delas av flera objekt och får bara kläs en gång

function dressMaterial(mat: THREE.MeshStandardMaterial): THREE.Material {
  const name = mat.name;
  if (name === 'Glas') return glass;
  if (dressed.has(mat)) return mat;
  dressed.add(mat);
  if (name.startsWith('Lysror')) {
    mat.emissive.set(0xffd9a0);
    mat.emissiveIntensity = 2.5;
  } else if (name === 'Parkett') {
    mat.map = textures.parquet; mat.color.multiplyScalar(1.25); mat.roughness = 0.45;
  } else if (name === 'BlaPuts') {
    mat.map = textures.plaster; mat.bumpMap = textures.plaster; mat.bumpScale = 1.5;
  } else if (name === 'Betong' || name === 'NischBetong') {
    mat.map = textures.concrete; mat.bumpMap = textures.concrete; mat.bumpScale = 0.6;
  } else if (CHOICES.some((c) => c.material === name)) {
    swappable.set(name, mat);
    applyFinish(CHOICES.find((c) => c.material === name)!);
  } else if (name === 'Takskivor') {
    mat.map = textures.ceiling;
  } else if (name.startsWith('Furu') || name === 'Pall') {
    mat.map = textures.wood; mat.bumpMap = textures.wood; mat.bumpScale = 0.15; mat.color.multiplyScalar(1.15); mat.roughness = 0.6;
  }
  mat.needsUpdate = true;
  return mat;
}

// ---------------------------------------------------------------- kollision: rutnät över golvet med allt som står i vägen
const gridW = Math.ceil((ROOM.width + 2) / CELL);
const gridD = Math.ceil((ROOM.depth + 2) / CELL);
const grids: Record<Mode, Uint8Array> = { now: new Uint8Array(gridW * gridD), vision: new Uint8Array(gridW * gridD) };
const cellX = (x: number) => Math.floor((x + 1) / CELL);
const cellZ = (z: number) => Math.floor((-z + 1) / CELL);

function buildCollision(mesh: THREE.Mesh, blocked: Uint8Array): void {
  const pos = mesh.geometry.getAttribute('position');
  const index = mesh.geometry.getIndex();
  if (!index) return;
  const v = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
  for (let i = 0; i < index.count; i += 3) {
    for (let k = 0; k < 3; k++) v[k].fromBufferAttribute(pos, index.getX(i + k)).applyMatrix4(mesh.matrixWorld);
    const minY = Math.min(v[0].y, v[1].y, v[2].y), maxY = Math.max(v[0].y, v[1].y, v[2].y);
    if (maxY < 0.25 || minY > 1.7) continue;   // golv, tak, sladdar och sådant man kliver över
    const x0 = cellX(Math.min(v[0].x, v[1].x, v[2].x)), x1 = cellX(Math.max(v[0].x, v[1].x, v[2].x));
    const z0 = cellZ(Math.max(v[0].z, v[1].z, v[2].z)), z1 = cellZ(Math.min(v[0].z, v[1].z, v[2].z));
    for (let cz = Math.max(0, z0); cz <= Math.min(gridD - 1, z1); cz++) {
      for (let cx = Math.max(0, x0); cx <= Math.min(gridW - 1, x1); cx++) blocked[cz * gridW + cx] = 1;
    }
  }
}

function isFree(x: number, z: number): boolean {
  if (x < PLAYER_RADIUS || x > ROOM.width - PLAYER_RADIUS || z > -PLAYER_RADIUS || z < -ROOM.depth + PLAYER_RADIUS) return false;
  // stängd kontorsdörr spärrar dörröppningen
  if (mode === 'vision' && !doorOpen && x > DOOR.hingeX - DOOR.width - PLAYER_RADIUS && x < DOOR.hingeX + PLAYER_RADIUS && Math.abs(z - DOOR.z) < PLAYER_RADIUS + 0.03) return false;
  const blocked = grids[mode];
  const r = Math.ceil(PLAYER_RADIUS / CELL);
  const cx = cellX(x), cz = cellZ(z);
  for (let dz = -r; dz <= r; dz++) {
    for (let dx = -r; dx <= r; dx++) {
      if (dx * dx + dz * dz > r * r) continue;
      const ix = cx + dx, iz = cz + dz;
      if (ix < 0 || iz < 0 || ix >= gridW || iz >= gridD) continue;
      if (blocked[iz * gridW + ix]) return false;
    }
  }
  return true;
}

// ---------------------------------------------------------------- ladda modellen
const HELP = '<b>Klicka</b> eller <b>dra</b> med musen för att se dig omkring · <b>WASD</b> eller piltangenter för att gå · <b>Shift</b> springer · <b>V</b> växlar vision';

function applyMode(): void {
  for (const m of ['now', 'vision'] as Mode[]) {
    const model = models[m];
    if (model) model.visible = m === mode;
    lights[m].visible = m === mode;
  }
  options.hidden = mode !== 'vision';
  scene.environmentIntensity = AMBIENT[mode];
  hemi.intensity = mode === 'vision' ? 0.35 : 0.2;
  toggle.textContent = mode === 'vision' ? 'Visa nuläge' : 'Visa vision';
  toggle.classList.toggle('active', mode === 'vision');
  renderer.shadowMap.needsUpdate = true;
}

function loadModel(m: Mode, file: string): void {
  new GLTFLoader().load(
    `${import.meta.env.BASE_URL}garage/${file}`,
    (gltf) => {
      gltf.scene.updateMatrixWorld(true);
      gltf.scene.traverse((obj) => {
        const mesh = obj as THREE.Mesh;
        if (!mesh.isMesh) return;
        const mat = mesh.material as THREE.MeshStandardMaterial;
        const solid = mat.name !== 'Glas' && !mat.name.startsWith('Lysror') && mat.name !== 'Skarm';
        mesh.material = dressMaterial(mat);
        mesh.castShadow = solid;
        mesh.receiveShadow = solid;
        // Mellanväggens varianter står på samma ställe, så bara den första behöver räknas in i kollisionen.
        let alt = false;
        for (let o: THREE.Object3D | null = mesh; o; o = o.parent) if (/^Mellanvagg_[2-9]|^Dorr_/.test(o.name)) alt = true;
        if (mat.name !== 'Glas' && !alt) buildCollision(mesh, grids[m]);
      });
      models[m] = gltf.scene;
      scene.add(gltf.scene);
      if (m === 'vision') {
        gltf.scene.add(doorPivot);
        PARTITIONS.forEach((_, i) => {
          const door = gltf.scene.getObjectByName(`Dorr_${i + 1}`);
          if (door) doorPivot.attach(door);
        });
        applyPartition();
      }
      applyMode();
      if (m === 'now') hud.innerHTML = HELP;
    },
    undefined,
    () => { if (m === 'now') hud.textContent = 'Kunde inte ladda garagemodellen.'; },
  );
}
loadModel('now', 'garage.glb');
loadModel('vision', 'vision.glb');

function toggleMode(): void {
  mode = mode === 'now' ? 'vision' : 'now';
  applyMode();
}
toggle.addEventListener('click', () => { toggleMode(); toggle.blur(); });

// ---------------------------------------------------------------- styrning
let yaw = 0, pitch = -0.08, dragging = false;
const keys = new Set<string>();

canvas.addEventListener('click', () => {
  if (document.pointerLockElement === canvas) return;
  // Muslåsning nekas i vissa inbäddade vyer; då fungerar det fortfarande att dra med musen.
  Promise.resolve(canvas.requestPointerLock()).catch(() => undefined);
});
canvas.addEventListener('mousedown', () => { dragging = true; });
window.addEventListener('mouseup', () => { dragging = false; });
window.addEventListener('mousemove', (e) => {
  const locked = document.pointerLockElement === canvas;
  if (!locked && !dragging) return;
  yaw -= e.movementX * 0.0022;
  pitch = Math.max(-1.45, Math.min(1.45, pitch - e.movementY * 0.0022));
});
document.addEventListener('pointerlockchange', () => { hud.classList.toggle('hidden', document.pointerLockElement === canvas); });
window.addEventListener('keydown', (e) => {
  keys.add(e.code);
  if (e.code.startsWith('Arrow')) e.preventDefault();
  if (e.code === 'KeyV' && !e.repeat) toggleMode();
});
window.addEventListener('keyup', (e) => { keys.delete(e.code); });
window.addEventListener('blur', () => keys.clear());

function resize(): void {
  const w = window.innerWidth, h = window.innerHeight;
  renderer.setSize(w, h, false);
  composer.setPixelRatio(renderer.getPixelRatio());
  composer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);
resize();

const velocity = new THREE.Vector2();
const clock = new THREE.Clock();

function step(dt: number): void {
  const forward = (keys.has('KeyW') || keys.has('ArrowUp') ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0);
  const strafe = (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0) - (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0);
  const speed = keys.has('ShiftLeft') || keys.has('ShiftRight') ? 3.2 : 1.6;
  const sin = Math.sin(yaw), cos = Math.cos(yaw);
  const wish = new THREE.Vector2(-sin * forward + cos * strafe, -cos * forward - sin * strafe);
  if (wish.lengthSq() > 0) wish.normalize().multiplyScalar(speed);
  velocity.lerp(wish, 1 - Math.exp(-12 * dt));

  const p = camera.position;
  const stuck = !isFree(p.x, p.z);              // ska inte hända, men lås aldrig fast spelaren
  const nx = p.x + velocity.x * dt;
  if (stuck || isFree(nx, p.z)) p.x = nx; else velocity.x = 0;
  const nz = p.z + velocity.y * dt;
  if (stuck || isFree(p.x, nz)) p.z = nz; else velocity.y = 0;

  const floor = mode === 'now' && -p.z > ROOM.concreteDepth ? ROOM.platform : 0;   // i visionen är golvet i en nivå
  p.y += (EYE_HEIGHT + floor - p.y) * (1 - Math.exp(-14 * dt));
  camera.rotation.set(pitch, yaw, 0);
}

renderer.setAnimationLoop(() => {
  step(Math.min(clock.getDelta(), 0.05));
  composer.render();
});
