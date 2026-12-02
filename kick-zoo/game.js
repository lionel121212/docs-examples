// Kick Zoo — kick the ball as far as you can; whatever animal catches it joins your zoo.
// Every model and animation is built in Blender (see blender/build_assets.py).
import * as THREE from 'three';
import { GLTFLoader } from './vendor/GLTFLoader.js';
import { clone as skClone } from './vendor/SkeletonUtils.js';

// ------------------------------------------------------------------ data ---
const ZONES = [
  { id: 'meadow', name: 'אחו',     from: 0,   to: 80,  ground: 0x5fcf4a, ground2: 0x52bd3f, sky: 0x8fd3ff, props: ['Tree', 'Bush'] },
  { id: 'desert', name: 'מדבר',    from: 80,  to: 200, ground: 0xf0cf72, ground2: 0xe4c063, sky: 0xffd9a0, props: ['Cactus', 'Skull'] },
  { id: 'snow',   name: 'שלג',     from: 200, to: 360, ground: 0xeef6ff, ground2: 0xdbe9f7, sky: 0xbfe3ff, props: ['Pine', 'SnowRock'] },
  { id: 'lava',   name: 'לבה',     from: 360, to: 560, ground: 0x4a1d1d, ground2: 0x5c2222, sky: 0xff8a5c, props: ['LavaRock'] },
  { id: 'cosmic', name: 'קוסמוס',  from: 560, to: 820, ground: 0x6a3fc8, ground2: 0x5a32b0, sky: 0x2b1a5c, props: ['Crystal'] },
];

// odds = "1 in N" inside its zone. income = $/s per copy.
const ANIMALS = [
  { id: 'chick',      name: 'אפרוח',     zone: 'meadow', odds: 2,   income: 1,     color: '#ffd93b' },
  { id: 'bunny',      name: 'ארנב',      zone: 'meadow', odds: 3,   income: 2,     color: '#f4f1ec' },
  { id: 'piglet',     name: 'חזרזיר',    zone: 'meadow', odds: 8,   income: 6,     color: '#ffa3b5' },
  { id: 'turtle',     name: 'צב',        zone: 'desert', odds: 3,   income: 15,    color: '#62c35a' },
  { id: 'fox',        name: 'שועל',      zone: 'desert', odds: 12,  income: 45,    color: '#ff7a1a' },
  { id: 'penguin',    name: 'פינגווין',  zone: 'snow',   odds: 4,   income: 120,   color: '#1f2430' },
  { id: 'polar_bear', name: 'דוב קוטב',  zone: 'snow',   odds: 25,  income: 500,   color: '#f2f6fa' },
  { id: 'lion',       name: 'אריה',      zone: 'lava',   odds: 6,   income: 1500,  color: '#f2b544' },
  { id: 'dragon',     name: 'דרקון',     zone: 'lava',   odds: 60,  income: 12000, color: '#d8262e' },
  { id: 'unicorn',    name: 'חד-קרן',    zone: 'cosmic', odds: 150, income: 80000, color: '#ff7ad9' },
];

const UPGRADES = [
  { id: 'leg',  name: 'כוח בעיטה', desc: l => `טווח מקסימלי: ${Math.round(maxDistance(l))} מ׳`, cost: l => Math.round(12 * Math.pow(1.55, l)), max: 40 },
  { id: 'luck', name: 'מזל',       desc: l => `סיכוי לחיות נדירות ×${luckMult(l).toFixed(2)}`,  cost: l => Math.round(60 * Math.pow(2.1, l)), max: 20 },
  { id: 'meter', name: 'שליטה',    desc: l => `מד הכוח איטי יותר (${Math.round(100 - meterSpeed(l) / meterSpeed(0) * 100)}%)`, cost: l => Math.round(40 * Math.pow(2.4, l)), max: 6 },
];
const maxDistance = l => Math.min(800, 38 * Math.pow(1.17, l));
const luckMult = l => 1 + 0.3 * l;
const meterSpeed = l => 1.25 * Math.pow(0.88, l);

// ----------------------------------------------------------------- state ---
const SAVE_KEY = 'kickzoo.v1';
let S = { money: 0, up: { leg: 0, luck: 0, meter: 0 }, zoo: {}, best: 0 };
try { const raw = localStorage.getItem(SAVE_KEY); if (raw) S = Object.assign(S, JSON.parse(raw)); } catch (e) { /* storage unavailable */ }
S.up = Object.assign({ leg: 0, luck: 0, meter: 0 }, S.up);
const save = () => { try { localStorage.setItem(SAVE_KEY, JSON.stringify(S)); } catch (e) { /* ignore */ } };
const incomePerSec = () => ANIMALS.reduce((s, a) => s + (S.zoo[a.id] || 0) * a.income, 0);

// ---------------------------------------------------------------- render ---
const canvas = document.getElementById('game');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;

const scene = new THREE.Scene();
scene.background = new THREE.Color(ZONES[0].sky);
scene.fog = new THREE.Fog(ZONES[0].sky, 60, 190);
const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 1200);

scene.add(new THREE.HemisphereLight(0xffffff, 0x557744, 1.6));
const sun = new THREE.DirectionalLight(0xffffff, 2.2);
sun.position.set(-6, 12, 8);
scene.add(sun);

function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.fov = w < h ? 68 : 52;
  camera.updateProjectionMatrix();
}
addEventListener('resize', resize);
resize();

// ---------------------------------------------------------------- world ---
const FIELD_W = 30;
function buildField() {
  for (const z of ZONES) {
    const len = z.to - z.from;
    // checker stripes like a football pitch
    const stripes = Math.ceil(len / 8);
    for (let i = 0; i < stripes; i++) {
      const l = Math.min(8, len - i * 8);
      const g = new THREE.Mesh(new THREE.BoxGeometry(FIELD_W, 1, l),
        new THREE.MeshLambertMaterial({ color: i % 2 ? z.ground : z.ground2 }));
      g.position.set(0, -0.5, -(z.from + i * 8 + l / 2));
      scene.add(g);
    }
    // dirt sides
    for (const s of [-1, 1]) {
      const side = new THREE.Mesh(new THREE.BoxGeometry(60, 1, len), new THREE.MeshLambertMaterial({ color: new THREE.Color(z.ground).multiplyScalar(0.8) }));
      side.position.set(s * (FIELD_W / 2 + 30), -0.55, -(z.from + len / 2));
      scene.add(side);
    }
    if (z.from > 0) scene.add(makeBanner(z.name, -z.from));
  }
  // distance markers every 25 m
  for (let d = 25; d < 820; d += 25) {
    const s = makeLabel(`${d}`, 64, '#ffffff');
    s.position.set(-FIELD_W / 2 + 1.2, 1.2, -d);
    s.scale.set(2.4, 1.2, 1);
    scene.add(s);
    const line = new THREE.Mesh(new THREE.BoxGeometry(FIELD_W, 0.02, 0.25), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.5 }));
    line.position.set(0, 0.01, -d);
    scene.add(line);
  }
}

function makeLabel(text, size, color) {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 128;
  const g = c.getContext('2d');
  g.font = `900 ${size}px Rubik, sans-serif`;
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.lineWidth = 12; g.strokeStyle = '#1b2a4a'; g.strokeText(text, 128, 64);
  g.fillStyle = color; g.fillText(text, 128, 64);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return new THREE.Sprite(new THREE.SpriteMaterial({ map: t, depthWrite: false }));
}

function makeBanner(text, z) {
  const g = new THREE.Group();
  const postMat = new THREE.MeshLambertMaterial({ color: 0xffffff });
  for (const s of [-1, 1]) {
    const p = new THREE.Mesh(new THREE.BoxGeometry(0.5, 7, 0.5), postMat);
    p.position.set(s * 9, 3.5, 0); g.add(p);
  }
  const c = document.createElement('canvas'); c.width = 512; c.height = 96;
  const x = c.getContext('2d');
  x.fillStyle = '#ff6b1a'; x.fillRect(0, 0, 512, 96);
  x.fillStyle = '#fff'; x.font = '900 60px Rubik, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle';
  x.direction = 'rtl'; x.fillText(text, 256, 52);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const b = new THREE.Mesh(new THREE.BoxGeometry(18.5, 2.2, 0.3), new THREE.MeshBasicMaterial({ map: t }));
  b.position.set(0, 6.6, 0); g.add(b);
  g.position.z = z;
  return g;
}

// --------------------------------------------------------------- assets ---
const loader = new GLTFLoader();
const assets = {};
const loadBar = document.getElementById('loadBar');
async function loadAll() {
  const list = [['player', 'assets/player.glb'], ['ball', 'assets/ball.glb'], ['props', 'assets/props.glb'],
    ...ANIMALS.map(a => [a.id, `assets/animals/${a.id}.glb`])];
  let done = 0;
  // Hosts that can't serve .glb get one JSON bundle of base64 GLBs (tools/pack_assets.py).
  let packed = null;
  if (window.KZ_PACKED) packed = await (await fetch('assets/packed.json')).json();
  const load = url => {
    if (!packed) return loader.loadAsync(url);
    const bin = Uint8Array.from(atob(packed[url]), c => c.charCodeAt(0));
    return loader.parseAsync(bin.buffer, '');
  };
  await Promise.all(list.map(([k, url]) => load(url).then(g => {
    assets[k] = g; done++; loadBar.style.width = `${(done / list.length) * 100}%`;
  })));
}

const mixers = [];
function instance(key, nodeName) {
  const g = assets[key];
  const src = nodeName ? g.scene.getObjectByName(nodeName) : g.scene;
  const obj = skClone(src);
  const mixer = new THREE.AnimationMixer(obj);
  const actions = {};
  for (const clip of g.animations) actions[clip.name] = mixer.clipAction(clip);
  mixers.push(mixer);
  return { obj, mixer, actions };
}

function play(ent, name, { once = false, fade = 0.15, timeScale = 1 } = {}) {
  const next = ent.actions[name];
  if (!next) return;
  next.reset();
  next.timeScale = timeScale;
  next.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat, Infinity);
  next.clampWhenFinished = once;
  if (ent.current && ent.current !== next) ent.current.crossFadeTo(next, fade, false);
  next.play();
  ent.current = next;
}

function scatterProps() {
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (const z of ZONES) {
    for (let d = z.from + 4; d < z.to; d += 5 + rnd() * 6) {
      for (const s of [-1, 1]) {
        if (rnd() < 0.35) continue;
        const name = z.props[Math.floor(rnd() * z.props.length)];
        const p = skClone(assets.props.scene.getObjectByName(name));
        p.position.set(s * (FIELD_W / 2 + 1 + rnd() * 14), 0, -d);
        p.rotation.y = rnd() * Math.PI * 2;
        const k = 0.9 + rnd() * 0.9; p.scale.setScalar(k);
        scene.add(p);
      }
    }
  }
}

// ----------------------------------------------------------------- game ---
let player, ball, ballShadow, star;
const BALL_HOME = new THREE.Vector3(0.22, 0.32, -0.85);
const fieldAnimals = [];
let state = 'aim';         // aim | kicking | flying | landed | returning
let meterT = 0, meterVal = 0, power = 0;
let flight = null;         // { t, dur, dist, x, h, perfect }
let timers = [];
const camPos = new THREE.Vector3(), camLook = new THREE.Vector3();
const CAM_HOME_POS = new THREE.Vector3(1.0, 3.1, 5.6), CAM_HOME_LOOK = new THREE.Vector3(0.2, 1.2, -6);

function setup() {
  buildField();
  scatterProps();

  player = instance('player');
  player.obj.rotation.y = Math.PI; // Blender front (-Y) -> face down the field (-Z)
  scene.add(player.obj);
  play(player, 'Idle');

  ball = instance('ball');
  ball.obj.position.copy(BALL_HOME);
  scene.add(ball.obj);

  const spot = skClone(assets.props.scene.getObjectByName('Spot'));
  spot.position.set(BALL_HOME.x, 0.005, BALL_HOME.z);
  scene.add(spot);

  ballShadow = new THREE.Mesh(new THREE.CircleGeometry(0.34, 20), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.25, depthWrite: false }));
  ballShadow.rotation.x = -Math.PI / 2;
  scene.add(ballShadow);

  star = instance('props', 'Star');
  star.obj.visible = false;
  scene.add(star.obj);
  play(star, 'StarSpin');

  // one copy of each animal you already own stands near the start as your zoo
  layoutZoo();

  camPos.copy(CAM_HOME_POS); camLook.copy(CAM_HOME_LOOK);
}

const zooGroup = new THREE.Group();
scene.add(zooGroup);
const zooEnts = {};
function layoutZoo() {
  const owned = ANIMALS.filter(a => S.zoo[a.id]);
  owned.forEach((a, i) => {
    if (!zooEnts[a.id]) {
      const e = instance(a.id);
      e.obj.rotation.y = -0.5;
      zooGroup.add(e.obj);
      play(e, 'Idle');
      e.mixer.setTime(Math.random() * 2);
      zooEnts[a.id] = e;
    }
    const row = Math.floor(i / 5), col = i % 5;
    zooEnts[a.id].obj.position.set(1.9 + col * 1.2 + row * 0.6, 0, -4.5 - row * 2.2 - col * 1.5);
  });
}

function zoneAt(d) { return ZONES.find(z => d >= z.from && d < z.to) || ZONES[ZONES.length - 1]; }

function rollAnimal(zone) {
  const pool = ANIMALS.filter(a => a.zone === zone.id).sort((a, b) => b.odds - a.odds);
  const luck = luckMult(S.up.luck);
  for (const a of pool) if (Math.random() < luck / a.odds) return a;
  return pool[pool.length - 1];
}

function kick() {
  if (state !== 'aim') return;
  state = 'kicking';
  power = meterVal;
  const perfect = power >= 0.88;
  document.getElementById('hint').style.display = 'none';
  kickBtn.disabled = true;
  if (perfect) flash('perfect');
  play(player, 'Kick', { once: true, fade: 0.08 });
  // ball contact happens on frame 12 of the Blender "Kick" clip (0.4 s)
  later(400, () => {
    const max = maxDistance(S.up.leg);
    let dist = max * (0.15 + 0.85 * Math.pow(power, 1.3)) * (perfect ? 1.15 : 1);
    dist = Math.max(6, Math.min(815, dist));
    const dur = 1.1 + Math.sqrt(dist) * 0.16;
    flight = { t: 0, dur, dist, x: (Math.random() - 0.5) * 6, h: 2 + dist * 0.22, perfect };
    play(ball, 'Spin', { timeScale: 1.5 + power * 2 });
    state = 'flying';
  });
  later(950, () => play(player, 'Idle', { fade: 0.3 }));
}

function land() {
  state = 'landed';
  ball.current && ball.current.stop(); ball.current = null;
  const z = zoneAt(flight.dist);
  const a = rollAnimal(z);
  const isNew = !S.zoo[a.id];
  S.zoo[a.id] = (S.zoo[a.id] || 0) + 1;
  S.best = Math.max(S.best, flight.dist);
  save();

  // the animal pops out of the ground next to the ball and catches it
  const e = instance(a.id);
  e.obj.position.set(flight.x, 0, -flight.dist - 1.4);
  e.obj.scale.setScalar(0.01);
  scene.add(e.obj);
  fieldAnimals.push(e);
  if (fieldAnimals.length > 14) { const old = fieldAnimals.shift(); scene.remove(old.obj); dropMixer(old.mixer); }
  e.grow = 0;
  play(e, 'Happy', { once: true, fade: 0 });
  later(1000, () => play(e, 'Eat', { once: true, fade: 0.1 }));
  later(2000, () => play(e, 'Idle', { fade: 0.2 }));
  later(700, () => { ball.obj.visible = false; ballShadow.visible = false; });

  if (isNew) {
    star.obj.visible = true;
    star.obj.position.set(e.obj.position.x, 0, e.obj.position.z);
    star.baseY = 3.4;
    play(player, 'Cheer', { once: true });
    later(1100, () => play(player, 'Idle', { fade: 0.3 }));
  }
  showPopup(a, isNew);
  later(2700, () => { state = 'returning'; star.obj.visible = false; hidePopup(); });
  later(3900, resetKick);
  renderZooBadge(isNew);
}

function resetKick() {
  ball.obj.position.copy(BALL_HOME);
  ball.obj.rotation.set(0, 0, 0);
  ball.obj.visible = true; ballShadow.visible = true;
  flight = null;
  state = 'aim';
  meterT = 0;
  kickBtn.disabled = false;
  layoutZoo();
}

function dropMixer(m) { const i = mixers.indexOf(m); if (i >= 0) mixers.splice(i, 1); }
function later(ms, fn) { timers.push({ at: performance.now() + ms, fn }); }

// ------------------------------------------------------------------- ui ---
const $ = id => document.getElementById(id);
const kickBtn = $('kick');
const fmt = n => {
  if (n < 1000) return Math.floor(n).toString();
  const u = ['K', 'M', 'B', 'T', 'Qa'];
  let i = -1; while (n >= 1000 && i < u.length - 1) { n /= 1000; i++; }
  return (n < 10 ? n.toFixed(2) : n < 100 ? n.toFixed(1) : Math.floor(n)) + u[i];
};

function flash(id) { const el = $(id); el.classList.add('show'); setTimeout(() => el.classList.remove('show'), 700); }
function showPopup(a, isNew) {
  $('pOdds').innerHTML = `סיכוי <bdi dir="ltr">1:${Math.max(1, Math.round(a.odds / luckMult(S.up.luck)))}</bdi>`;
  $('pName').textContent = a.name;
  $('pNew').textContent = isNew ? '★ חיה חדשה! ★' : `יש לך ${S.zoo[a.id]}`;
  $('pEarn').innerHTML = `<bdi dir="ltr">+$${fmt(a.income)}</bdi> לשנייה`;
  $('popup').classList.add('show');
}
function hidePopup() { $('popup').classList.remove('show'); }
function renderZooBadge(on) { if (on) $('zooDot').style.display = 'block'; }

function renderUpgrades() {
  $('upList').innerHTML = '';
  for (const u of UPGRADES) {
    const l = S.up[u.id], c = u.cost(l), maxed = l >= u.max;
    const row = document.createElement('div');
    row.className = 'up';
    row.innerHTML = `<div class="info"><div class="t">${u.name} · רמה ${l}</div><div class="d">${u.desc(l)}</div></div>`;
    const b = document.createElement('button');
    b.className = 'buy';
    b.textContent = maxed ? 'מקסימום' : `$${fmt(c)}`;
    b.disabled = maxed || S.money < c;
    b.onclick = () => { if (S.money >= c && !maxed) { S.money -= c; S.up[u.id]++; save(); renderUpgrades(); } };
    row.appendChild(b);
    $('upList').appendChild(row);
  }
}

function renderZoo() {
  const g = $('zooGrid'); g.innerHTML = '';
  let owned = 0;
  for (const z of ZONES) {
    const h = document.createElement('div'); h.className = 'zonehead';
    h.innerHTML = `${z.name} · <bdi dir="ltr">${z.from}–${z.to}</bdi> מ׳`; g.appendChild(h);
    for (const a of ANIMALS.filter(x => x.zone === z.id)) {
      const n = S.zoo[a.id] || 0; if (n) owned++;
      const d = document.createElement('div');
      d.className = 'animal' + (n ? '' : ' locked');
      d.innerHTML = n
        ? `<div class="sw" style="background:${a.color}"></div><div class="n">${a.name} ×${n}</div><div class="m">סיכוי <bdi dir="ltr">1:${a.odds}</bdi> · <bdi dir="ltr">$${fmt(a.income)}/s</bdi></div>`
        : `<div class="sw" style="background:#0003"></div><div class="n">???</div><div class="m">סיכוי <bdi dir="ltr">1:${a.odds}</bdi></div>`;
      g.appendChild(d);
    }
  }
  $('zooCount').textContent = `${owned}/${ANIMALS.length}`;
}

function openSheet(id) { $(id).classList.add('open'); }
document.querySelectorAll('.sheet').forEach(s => s.addEventListener('click', e => {
  if (e.target === s || e.target.hasAttribute('data-close')) s.classList.remove('open');
}));
$('upBtn').onclick = () => { renderUpgrades(); openSheet('upSheet'); };
$('zooBtn').onclick = () => { $('zooDot').style.display = 'none'; renderZoo(); openSheet('zooSheet'); };
kickBtn.onclick = kick;
addEventListener('keydown', e => { if (e.code === 'Space') { e.preventDefault(); kick(); } });
canvas.addEventListener('pointerdown', kick);

// ----------------------------------------------------------------- loop ---
const clock = new THREE.Clock();
const tmpV = new THREE.Vector3();
const skyA = new THREE.Color(), skyB = new THREE.Color();
let upRefresh = 0;

function tick() {
  const dt = Math.min(clock.getDelta(), 0.05);
  const now = performance.now();
  for (let i = timers.length - 1; i >= 0; i--) if (now >= timers[i].at) { const t = timers[i]; timers.splice(i, 1); t.fn(); }

  // economy
  S.money += incomePerSec() * dt;
  $('money').textContent = `$${fmt(S.money)}`;
  $('rate').innerHTML = `<bdi dir="ltr">$${fmt(incomePerSec())}</bdi> לשנייה`;
  if ((upRefresh += dt) > 0.5) { upRefresh = 0; if ($('upSheet').classList.contains('open')) renderUpgrades(); save(); }

  // power meter: smooth ping-pong 0..1
  if (state === 'aim') {
    meterT += dt * meterSpeed(S.up.meter);
    meterVal = 0.5 - 0.5 * Math.cos(meterT * Math.PI);
  }
  $('marker').style.bottom = `calc(${meterVal * 100}% - 4px)`;

  // ball flight
  let dist = 0;
  if (flight && state === 'flying') {
    flight.t = Math.min(1, flight.t + dt / flight.dur);
    const t = flight.t;
    const zt = 1 - Math.pow(1 - t, 1.6); // fast off the boot, slows down
    ball.obj.position.set(BALL_HOME.x + (flight.x - BALL_HOME.x) * zt, 0.32 + flight.h * 4 * t * (1 - t), BALL_HOME.z - flight.dist * zt);
    dist = flight.dist * zt;
    if (t >= 1) land();
  } else if (flight) dist = flight.dist;
  ballShadow.position.set(ball.obj.position.x, 0.02, ball.obj.position.z);
  ballShadow.scale.setScalar(Math.max(0.35, 1 - ball.obj.position.y / 30));
  $('distance').textContent = `${Math.round(dist)} מ׳`;
  $('zoneName').textContent = zoneAt(dist).name;

  // camera
  const bp = ball.obj.position;
  if (state === 'flying' || state === 'landed') {
    tmpV.set(bp.x - 3, Math.max(3.5, bp.y * 0.6 + 3.5), bp.z + 9);
    camPos.lerp(tmpV, 1 - Math.pow(0.0015, dt));
    camLook.lerp(tmpV.set(bp.x, Math.max(0.8, bp.y * 0.8), bp.z - 4), 1 - Math.pow(0.0005, dt));
  } else {
    const k = state === 'returning' ? 1 - Math.pow(0.02, dt) : 1 - Math.pow(0.001, dt);
    camPos.lerp(CAM_HOME_POS, k); camLook.lerp(CAM_HOME_LOOK, k);
  }
  camera.position.copy(camPos);
  camera.lookAt(camLook);

  // sky follows the zone the camera is over
  const cz = zoneAt(Math.max(0, -camPos.z));
  skyA.set(cz.sky); skyB.copy(scene.background).lerp(skyA, 1 - Math.pow(0.2, dt));
  scene.background.copy(skyB); scene.fog.color.copy(skyB);

  // pop-in for freshly landed animals
  for (const e of fieldAnimals) if (e.grow < 1) { e.grow = Math.min(1, e.grow + dt * 4); const s = 1.35 * (1 - Math.pow(1 - e.grow, 3)); e.obj.scale.setScalar(s); }
  if (star.obj.visible) star.obj.position.y = star.baseY;

  for (const m of mixers) m.update(dt);
  renderer.render(scene, camera);
  requestAnimationFrame(tick);
}

loadAll().then(() => {
  setup();
  $('loading').style.display = 'none';
  requestAnimationFrame(tick);
}).catch(err => {
  $('loading').innerHTML = `<div class="stroke" style="font-size:18px;padding:16px;text-align:center">שגיאה בטעינה: ${err.message}</div>`;
});

// test hook (used by the automated screenshot test)
window.__kz = { get state() { return state; }, set meter(v) { meterVal = v; meterT = Math.acos(1 - 2 * v) / Math.PI; }, S, kick };
