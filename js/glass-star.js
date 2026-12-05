// ============================================
// Sunflower star on the glass
// ============================================
//
// The Research page is an aquarium, so every so often a Pycnopodia (the lab's
// rigged sunflower star) crawls onto the screen glass from a corner, the way
// they do on a tank front: oral side to the viewer, tube feet working. It
// creeps in a little way, sits, lifts its arms if the cursor comes close,
// then crawls back out of frame.
//
// It is its own small canvas that travels with the animal (moved by transform,
// never re-laid out), so the cost is one 400px render, not a second full-screen
// pass. It never takes pointer events and it stays out of the middle of the
// screen, where the reading is.

import { prefersReducedMotion, isTouchDevice } from './utils.js';

const MODEL = 'assets/models/elasmo/bg/pycnopodia.glb';
const PATH = 'ocean';

let THREE = null;
let renderer = null;
let scene = null;
let camera = null;
let star = null;          // { root, mixer, actions }
let canvas = null;
let loading = null;
let frame = null;
let last = 0;
let size = 320;           // canvas edge, CSS px

// Where the animal is and what it is doing. Positions are the canvas centre,
// in viewport px.
const st = {
  phase: 'away',          // away | in | sit | out
  wait: 6,                // seconds until the next visit
  from: { x: 0, y: 0 },
  to: { x: 0, y: 0 },
  t: 0,
  dur: 1,
  x: -1000,
  y: -1000,
  spin: 0,
  spinRate: 0,
  sitFor: 0,
  alarm: 0,               // 0..1, how raised the arms are
};

const pointer = { x: -1e4, y: -1e4 };

function onPointer(e) { pointer.x = e.clientX; pointer.y = e.clientY; }

function active() {
  return document.body.getAttribute('data-active-path') === PATH && !document.hidden;
}

async function load() {
  if (loading) return loading;
  loading = (async () => {
    THREE = await import('three');
    const { GLTFLoader } = await import('three/addons/GLTFLoader.min.js');
    const { MeshoptDecoder } = await import('three/addons/meshopt_decoder.module.js');

    canvas = document.createElement('canvas');
    canvas.className = 'glass-star';
    canvas.setAttribute('aria-hidden', 'true');
    document.body.appendChild(canvas);

    try {
      renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, premultipliedAlpha: true });
    } catch {
      canvas.remove();
      return false;
    }
    renderer.setClearColor(0x000000, 0);
    renderer.outputColorSpace = THREE.SRGBColorSpace;

    scene = new THREE.Scene();
    camera = new THREE.PerspectiveCamera(30, 1, 0.1, 50);
    camera.position.set(0, 0, 4.2);
    camera.lookAt(0, 0, 0);

    // Daylight through the water behind it, and a soft key from the room side
    scene.add(new THREE.HemisphereLight(0xcfeaff, 0x2a1a10, 1.6));
    const key = new THREE.DirectionalLight(0xfff1e0, 2.2);
    key.position.set(-1.2, 1.6, 3);
    scene.add(key);

    const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(MODEL);
    const model = gltf.scene;
    model.traverse((o) => { if (o.isMesh) { o.frustumCulled = false; o.material.side = THREE.DoubleSide; } });

    const box = new THREE.Box3().setFromObject(model);
    const span = Math.max(box.max.x - box.min.x, box.max.z - box.min.z);
    const c = box.getCenter(new THREE.Vector3());
    model.position.sub(c);

    // Lying in XZ, back up +Y. Tip it up so the back faces into the tank and
    // the oral side, the tube feet, press against the glass toward us.
    const tilt = new THREE.Group();
    tilt.rotation.x = -Math.PI / 2;
    tilt.add(model);
    const root = new THREE.Group();
    root.scale.setScalar(2.05 / span);
    root.add(tilt);
    scene.add(root);

    const mixer = new THREE.AnimationMixer(model);
    const actions = {};
    for (const name of ['crawl', 'rest', 'arm_raise']) {
      const clip = THREE.AnimationClip.findByName(gltf.animations, name);
      if (clip) actions[name] = mixer.clipAction(clip);
    }
    Object.values(actions).forEach((a) => { a.play(); a.setEffectiveWeight(0); });
    // The crawl clip's last frame is about 4 degrees off its first at every
    // arm tip, so a plain loop snapped the arms back once per cycle. Playing it
    // back and forth has no seam.
    if (actions.crawl) actions.crawl.setLoop(THREE.LoopPingPong, Infinity);
    if (actions.crawl) actions.crawl.setEffectiveWeight(1);

    // Each arm is a chain of five bones off the disc. Give every arm its own
    // slow, out-of-step search: tips lifting off the glass and sweeping side to
    // side, the way a Pycnopodia's arms never sit still even when it is parked.
    const arms = [];
    const disc = model.getObjectByName('disc');
    (disc ? disc.children : []).forEach((first) => {
      if (!first.isBone) return;
      const chain = [];
      for (let b = first; b && b.isBone; b = b.children.find((c) => c.isBone)) chain.push(b);
      const d = first.position.clone().setY(0).normalize();
      arms.push({
        chain,
        bind: chain.map((b) => b.quaternion.clone()),
        lift: new THREE.Vector3().crossVectors(d, new THREE.Vector3(0, 1, 0)).normalize(),
        sweep: new THREE.Vector3(0, 1, 0),
        f1: 0.18 + Math.random() * 0.22,
        f2: 0.35 + Math.random() * 0.35,
        p1: Math.random() * Math.PI * 2,
        p2: Math.random() * Math.PI * 2,
        probe: Math.random(),     // how much of a searcher this one is
      });
    });

    star = { root, mixer, actions, arms, q: new THREE.Quaternion(), t: 0 };
    resize();
    return true;
  })().catch(() => false);
  return loading;
}

function resize() {
  if (!renderer) return;
  const vmin = Math.min(window.innerWidth, window.innerHeight);
  size = Math.round(Math.max(190, Math.min(400, vmin * (isTouchDevice() ? 0.52 : 0.38))));
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  renderer.setPixelRatio(dpr);
  renderer.setSize(size, size, false);
  canvas.style.width = canvas.style.height = `${size}px`;
}

// A visit: in from one of the three corners away from the top bar, to a spot
// that leaves most of the animal still off the edge, so it frames the page
// rather than covering it.
function planVisit() {
  const W = window.innerWidth;
  const H = window.innerHeight;
  const r = size * 0.5;
  // Never the bottom right, where the Pause and info buttons live, and on a
  // phone never the bottom at all: that is where the scroll cue sits
  const phone = isTouchDevice() || W < 640;
  const corners = phone
    ? [
        { x: 0, y: H * 0.5, dx: 1, dy: 0 },       // left edge
        { x: W, y: H * 0.42, dx: -1, dy: 0 },     // right edge
      ]
    : [
        { x: 0, y: H, dx: 1, dy: -1 },            // bottom left
        { x: W, y: H * 0.45, dx: -1, dy: 0 },     // right edge
        { x: 0, y: H * 0.42, dx: 1, dy: 0 },      // left edge
      ];
  const c = corners[Math.floor(Math.random() * corners.length)];
  const len = Math.hypot(c.dx, c.dy) || 1;
  const ux = c.dx / len;
  const uy = c.dy / len;
  st.from = { x: c.x - ux * r * 1.2, y: c.y - uy * r * 1.2 };
  // On a phone the same star is half the screen, so keep most of it off the
  // edge there: arms reaching in, not a body over the text
  const reach = phone
    ? r * (0.45 + Math.random() * 0.2)
    : r * (0.85 + Math.random() * 0.35);
  st.to = { x: c.x + ux * reach, y: c.y + uy * reach };
  st.t = 0;
  // Sea stars are slow, but not so slow nobody waits for it: ~25 px/s
  st.dur = Math.hypot(st.to.x - st.from.x, st.to.y - st.from.y) / 26;
  st.spinRate = (Math.random() * 2 - 1) * 0.05;
  st.phase = 'in';
}

function blend(name, target, dt) {
  const a = star.actions[name];
  if (!a) return;
  const w = a.getEffectiveWeight();
  a.setEffectiveWeight(w + (target - w) * Math.min(1, dt * 2));
}

// Layered on top of whatever the clip set this frame. The bend grows toward
// the tip, so the base stays planted on the glass and the ends do the
// searching.
//
// The arms are only 18 degrees apart, so the sideways part has to be shared:
// one smooth field that rolls round the disc, where neighbours differ by a
// few degrees and can never swing into each other. Each arm's own character
// goes into the lift instead, which bends it off the glass toward the tank and
// can't cross anything. A startle curls every tip back.
const SWEEP_FIELD = 0.3;    // total tip deflection from the shared field, rad
const SWEEP_OWN = 0.025;    // and from each arm's own wander, rad
// A bend that travels down each arm: mid-arm one way, tip the other. It reads
// as the arm flexing while the tip stays close to its own lane.
const UNDULATE = 0.17;      // per-segment bend at the tip end, rad
function feel(dt, crawl) {
  star.t += dt;
  const t = star.t;
  const n = star.arms.length;
  for (let i = 0; i < n; i++) {
    const a = star.arms[i];
    const th = (i / n) * Math.PI * 2;
    // Low spatial frequency (one or two lobes round the disc) keeps the
    // difference between neighbours small
    const field = Math.sin(th - t * 0.35) * 0.65 + Math.sin(2 * th + t * 0.22 + 1.3) * 0.35;
    const own = Math.sin(t * a.f2 * Math.PI * 2 + a.p2);
    const sweep = SWEEP_FIELD * field * (crawl ? 1 : 0.7) + SWEEP_OWN * own;

    const wander = Math.sin(t * a.f1 * Math.PI * 2 + a.p1) * 0.6 + Math.sin(t * a.f2 * Math.PI * 2 + a.p2) * 0.4;
    const lift = (0.45 + 0.4 * a.probe) * Math.max(0, 0.3 + 0.7 * wander) + st.alarm * 0.9;

    // Spread each total over the chain, weighted toward the tip
    const m = a.chain.length;
    let wsum = 0;
    for (let k = 0; k < m; k++) wsum += (k + 1) * (k + 1);
    for (let k = 0; k < m; k++) {
      const w = ((k + 1) * (k + 1)) / wsum;
      star.q.setFromAxisAngle(a.lift, lift * w);
      a.chain[k].quaternion.multiply(star.q);
      const s01 = (k + 1) / m;
      const und = UNDULATE * s01 * Math.sin(s01 * Math.PI * 2.4 - t * (0.9 + a.f1) + th * 0.5 + a.p1 * 0.3);
      star.q.setFromAxisAngle(a.sweep, sweep * w + und * (crawl ? 1 : 0.75));
      a.chain[k].quaternion.multiply(star.q);
    }
  }
}

// ---- Shoving the project bubbles ----
//
// Where the star's arms overlap a project bubble, the bubble is pushed out to
// the edge of the arms and eased back once the star moves on. It uses the
// individual `translate` property, which composes with the rise and sway
// animations that own `transform`, so the bubble keeps drifting while it is
// nudged.
const pushes = new Map();   // cell -> { x, y }
function shove(dt, on) {
  const cells = document.querySelectorAll('#bubble-field .bubble-cell');
  const R = size * 0.5;
  const k = Math.min(1, dt * 3);
  cells.forEach((cell) => {
    let p = pushes.get(cell);
    if (!p) { p = { x: 0, y: 0 }; pushes.set(cell, p); }
    let tx = 0;
    let ty = 0;
    if (on) {
      const disc = cell.querySelector('.research-bubble') || cell;
      const r = disc.getBoundingClientRect();
      if (r.width) {
        const br = r.width / 2;
        const cx = r.left + br - p.x;
        const cy = r.top + br - p.y;
        const dx = cx - st.x;
        const dy = cy - st.y;
        const d = Math.hypot(dx, dy) || 1;
        const overlap = R + br - d;
        if (overlap > 0) { tx = (dx / d) * overlap; ty = (dy / d) * overlap; }
      }
    }
    p.x += (tx - p.x) * k;
    p.y += (ty - p.y) * k;
    if (Math.abs(p.x) < 0.3 && Math.abs(p.y) < 0.3 && !tx && !ty) {
      if (cell.style.translate) cell.style.translate = '';
      p.x = 0; p.y = 0;
      return;
    }
    cell.style.translate = `${p.x.toFixed(1)}px ${p.y.toFixed(1)}px`;
  });
}

function ease(t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }

function step(dt) {
  if (st.phase === 'away') {
    st.wait -= dt;
    if (st.wait <= 0) planVisit();
    canvas.style.opacity = '0';
    shove(dt, false);
    return false;
  }

  // Cursor close: lift the arms and hold still (a startle, in tube-foot time)
  const near = Math.hypot(pointer.x - st.x, pointer.y - st.y) < size * 0.75;
  st.alarm += ((near ? 1 : 0) - st.alarm) * Math.min(1, dt * 1.5);

  let crawl = 0;
  if (st.phase === 'in' || st.phase === 'out') {
    st.t += (dt / st.dur) * (1 - st.alarm * 0.85);
    const k = ease(Math.min(1, st.t));
    st.x = st.from.x + (st.to.x - st.from.x) * k;
    st.y = st.from.y + (st.to.y - st.from.y) * k;
    crawl = 1;
    if (st.t >= 1) {
      if (st.phase === 'in') {
        st.phase = 'sit';
        st.sitFor = 7 + Math.random() * 6;
      } else {
        st.phase = 'away';
        st.wait = 25 + Math.random() * 25;
      }
    }
  } else if (st.phase === 'sit') {
    st.sitFor -= dt * (1 - st.alarm);
    if (st.sitFor <= 0) {
      const back = st.from;
      st.from = { x: st.x, y: st.y };
      st.to = back;
      st.t = 0;
      st.phase = 'out';
    }
  }

  const free = 1 - st.alarm;

  st.spin += st.spinRate * dt * (crawl ? 1 : 0.3);
  blend('crawl', crawl * free, dt);
  blend('rest', (1 - crawl) * free, dt);
  blend('arm_raise', st.alarm, dt);
  // Back to the bind pose first: a bone no clip drives would otherwise keep
  // every frame's extra bend and wind itself up
  for (const a of star.arms) a.chain.forEach((b, k) => b.quaternion.copy(a.bind[k]));
  star.mixer.update(dt);
  feel(dt, crawl);
  star.root.rotation.z = st.spin;

  shove(dt, true);
  canvas.style.opacity = '1';
  canvas.style.transform = `translate3d(${(st.x - size / 2).toFixed(1)}px, ${(st.y - size / 2).toFixed(1)}px, 0)`;
  return true;
}

function tick(now) {
  frame = null;
  if (!active() || !star) return;
  const dt = Math.min(0.05, (now - last) / 1000 || 0);
  last = now;
  if (step(dt)) renderer.render(scene, camera);
  frame = requestAnimationFrame(tick);
}

function hideNow() {
  if (canvas) canvas.style.opacity = '0';
  shove(1, false);
  // Leaving the page mid-visit: start the next one fresh from a corner
  if (st.phase !== 'away') { st.phase = 'away'; st.wait = 8 + Math.random() * 8; }
}

async function sync() {
  if (!active()) {
    if (frame) { cancelAnimationFrame(frame); frame = null; }
    hideNow();
    return;
  }
  if (prefersReducedMotion()) return;
  const ok = await load();
  if (!ok || !active() || frame) return;
  last = performance.now();
  frame = requestAnimationFrame(tick);
}

new MutationObserver(sync).observe(document.body, { attributes: true, attributeFilter: ['data-active-path'] });
document.addEventListener('visibilitychange', sync);
window.addEventListener('resize', resize);
window.addEventListener('pointermove', onPointer, { passive: true });
window.addEventListener('pointerdown', onPointer, { passive: true });
sync();
