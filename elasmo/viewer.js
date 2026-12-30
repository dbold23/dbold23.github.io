// ============================================
// Elasmo Viewer: the Jorgensen Lab's rigged animals
// ============================================
//
// One viewer for every rigged animal out of the lab's elasmo pipeline. Pick a
// species, pick a behaviour, orbit it. Its own page, opened as an app on the
// Technology desktop and phone; ?animal=<key> opens one straight away.

const prefersReducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

const DIR = '../assets/models/elasmo/';

// Behaviours that keep moving hard from start to end and need no surface, seabed
// or prey to make sense: no glides, surface swims, dives or jumps.
// `names` words clips whose own names say little; `more` links a full page.
const SPECIES = [
  { key: 'whale-shark', name: 'Whale shark', sci: 'Rhincodon typus', scale: 0.8,
    featured: ['Cruise', 'Feeding', 'Turn'], names: { Cruise: 'Swim', Feeding: 'Filter feed' },
    more: { href: '../whale-shark/', text: 'See inside' } },
  { key: 'white-shark', name: 'White shark', sci: 'Carcharodon carcharias',
    featured: ['swim_thunniform', 'burst', 'side_roll'] },
  { key: 'scalloped-hammerhead', name: 'Scalloped hammerhead', sci: 'Sphyrna lewini',
    featured: ['swim_subcarangiform', 'head_shake', 'corkscrew_left'] },
  { key: 'bat-ray', name: 'Bat ray', sci: 'Myliobatis californica',
    featured: ['swim_myliobatid', 'turn_left', 'swim+tail_strike'], names: { 'swim+tail_strike': 'Tail strike' } },
  { key: 'leopard-shark', name: 'Leopard shark', sci: 'Triakis semifasciata',
    featured: ['swim_subcarangiform', 'turn_left', 'sharp_turn_left'] },
  { key: 'blacktip-shark', name: 'Blacktip shark', sci: 'Carcharhinus limbatus',
    featured: ['swim_carangiform', 'burst', 'sharp_turn_left'] },
];

// Layer clips are additive pieces (eyes, a jaw) meant to sit on top of
// another clip; on their own they show a still animal
const HIDE = /^layer_|^eyes$/;

const label = (n) => {
  const t = n.replace(/^swim_.*/, 'swim').replace(/_/g, ' ').replace(/ (left|right)$/, '');
  return t[0].toUpperCase() + t.slice(1);
};

let THREE = null;
let GLTFLoader = null;
let MeshoptDecoder = null;
let OrbitControls = null;

const root = document.getElementById('elasmo-viewer');

if (root) {
  const canvas = root.querySelector('.ev-canvas');
  const loadingEl = root.querySelector('.ev-loading');
  const nameEl = root.querySelector('.ev-name');
  const sciEl = root.querySelector('.ev-sci');
  const speciesEl = root.querySelector('.ev-species');
  const clipsEl = root.querySelector('.ev-clips');
  const nextBtn = root.querySelector('.ev-next');

  let renderer = null;
  let scene = null;
  let camera = null;
  let controls = null;
  let loader = null;
  let current = null;       // { key, model, mixer, clips, action, rootBone }
  let index = 0;
  let visible = false;
  let frame = null;
  let last = 0;
  let token = 0;
  const cache = new Map();  // key -> gltf
  const follow = { v: null, w: null };

  // Species chips are plain HTML, so they exist before anything 3D loads
  SPECIES.forEach((sp, i) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'ev-chip';
    b.setAttribute('role', 'tab');
    b.textContent = sp.name;
    b.addEventListener('click', () => select(i));
    speciesEl.appendChild(b);
  });
  nextBtn.addEventListener('click', () => select((index + 1) % SPECIES.length));

  async function boot() {
    if (renderer) return true;
    THREE = await import('three');
    ({ GLTFLoader } = await import('three/addons/GLTFLoader.min.js'));
    ({ MeshoptDecoder } = await import('three/addons/meshopt_decoder.module.js'));
    ({ OrbitControls } = await import('three/addons/OrbitControls.js'));

    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;

    scene = new THREE.Scene();
    camera = new THREE.PerspectiveCamera(32, 1, 0.01, 100);
    camera.position.set(1.15, 0.45, 1.55);

    scene.add(new THREE.HemisphereLight(0xd8f0ff, 0x0b2238, 1.4));
    const key = new THREE.DirectionalLight(0xffffff, 2.4);
    key.position.set(2, 4, 3);
    scene.add(key);
    const rim = new THREE.DirectionalLight(0x6fc3ff, 1.4);
    rim.position.set(-3, 1, -2);
    scene.add(rim);

    controls = new OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.enablePan = false;
    controls.minDistance = 0.5;
    controls.maxDistance = 5;
    controls.autoRotate = !prefersReducedMotion();
    controls.autoRotateSpeed = 0.6;
    // Stop the turntable once someone takes hold of it
    controls.addEventListener('start', () => { controls.autoRotate = false; });

    loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    resize();
    new ResizeObserver(resize).observe(canvas);
    follow.v = new THREE.Vector3();
    follow.w = new THREE.Vector3();
    return true;
  }

  function resize() {
    if (!renderer) return;
    const w = canvas.clientWidth || 600;
    // A tall phone screen: step back so the whole animal still fits across
    camera.fov = w < (canvas.clientHeight || 380) ? 50 : 32;
    const h = canvas.clientHeight || 380;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }

  async function select(i) {
    index = i;
    const sp = SPECIES[i];
    nameEl.textContent = sp.name;
    sciEl.textContent = sp.sci;
    [...speciesEl.children].forEach((c, j) => {
      c.classList.toggle('active', j === i);
      c.setAttribute('aria-selected', String(j === i));
    });
    clipsEl.innerHTML = '';
    if (!(await boot())) return;

    const my = ++token;
    loadingEl.textContent = 'Loading model…';
    loadingEl.classList.add('show');
    let gltf = cache.get(sp.key);
    if (!gltf) {
      try {
        gltf = await loader.loadAsync(DIR + sp.key + '.glb');
      } catch {
        if (my === token) loadingEl.textContent = 'Could not load this model.';
        return;
      }
      cache.set(sp.key, gltf);
    }
    if (my !== token) return;
    loadingEl.classList.remove('show');
    mount(sp, gltf);
  }

  function mount(sp, gltf) {
    if (current) {
      current.mixer.stopAllAction();
      scene.remove(current.holder);
    }
    const model = gltf.scene;
    model.position.set(0, 0, 0);
    model.rotation.set(0, 0, 0);
    let rootBone = null;
    model.traverse((o) => {
      if (o.isSkinnedMesh) {
        o.frustumCulled = false;
        if (!rootBone) rootBone = o.skeleton.bones[0];
      }
    });

    // Every rig is about one unit long. Centre the bind pose on the origin.
    const box = new THREE.Box3().setFromObject(model);
    const c = box.getCenter(new THREE.Vector3());
    const holder = new THREE.Group();
    model.position.sub(c);
    holder.add(model);
    holder.scale.setScalar(sp.scale || 1);
    scene.add(holder);

    const clips = gltf.animations.filter((a) => !HIDE.test(a.name) && sp.featured.includes(a.name));
    const mixer = new THREE.AnimationMixer(model);
    current = { key: sp.key, holder, model, mixer, clips, action: null, rootBone, rest: new THREE.Vector3() };
    // A turn ends facing a new way. Carry that heading into the next loop, so the
    // animal keeps circling instead of snapping back to where it began.
    current.yaw = new Map(clips.filter((c) => /turn/i.test(c.name)).map((c) => [c.name, netYaw(model, rootBone, c)]));
    mixer.addEventListener('loop', (e) => {
      if (e.action === current.action) current.looped = current.yaw.get(e.action.getClip().name) || 0;
    });
    holder.updateMatrixWorld(true);
    if (rootBone) bodyCentre(current.rest);

    controls.target.set(0, 0, 0);
    camera.position.set(1.15, 0.45, 1.55);
    controls.autoRotate = !prefersReducedMotion();
    renderClips(sp);
    play(sp.featured.find((n) => clips.some((a) => a.name === n)) || clips[0]?.name);
  }

  function renderClips(sp) {
    clipsEl.innerHTML = '';
    const names = current.clips.map((a) => a.name);
    const list = sp.featured.filter((n) => names.includes(n));
    list.forEach((n) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'ev-clip';
      b.dataset.clip = n;
      b.textContent = sp.names?.[n] || label(n);
      b.addEventListener('click', () => play(n));
      clipsEl.appendChild(b);
    });
    if (sp.more) {
      const a = document.createElement('a');
      a.className = 'ev-clip ev-inside';
      a.href = sp.more.href;
      a.textContent = sp.more.text;
      clipsEl.appendChild(a);
    }
    markClip();
  }

  function markClip() {
    const name = current?.action?.getClip().name;
    clipsEl.querySelectorAll('.ev-clip[data-clip]').forEach((b) => {
      b.classList.toggle('active', b.dataset.clip === name);
    });
  }

  function play(name) {
    if (!current || !name) return;
    const clip = current.clips.find((a) => a.name === name);
    if (!clip) return;
    const next = current.mixer.clipAction(clip);
    next.reset().play();
    if (current.action && current.action !== next) current.action.crossFadeTo(next, 0.35, false);
    current.action = next;
    markClip();
  }

  // How far a clip turns the body about the vertical, from the root bone's first
  // and last pose
  function netYaw(model, rootBone, clip) {
    const m = new THREE.AnimationMixer(model);
    const pose = (t) => {
      m.setTime(t);
      model.updateMatrixWorld(true);
      return rootBone.getWorldQuaternion(new THREE.Quaternion());
    };
    m.clipAction(clip).play();
    const a = pose(0);
    const q = pose(clip.duration * 0.9999).multiply(a.invert());
    m.stopAllAction();
    m.uncacheRoot(model);
    return 2 * Math.atan2(q.y, q.w);
  }

  // The middle of the skeleton, not its root bone: the root sits at the snout,
  // so following it alone leaves the body out of frame on a vertical breach
  const _b = { v: null };
  function bodyCentre(out) {
    const bones = skeletonOf(current);
    out.set(0, 0, 0);
    if (!_b.v) _b.v = new THREE.Vector3();
    for (const b of bones) out.add(b.getWorldPosition(_b.v));
    return out.multiplyScalar(1 / bones.length);
  }
  function skeletonOf(c) {
    if (!c.bones) c.model.traverse((o) => { if (o.isSkinnedMesh && !c.bones) c.bones = o.skeleton.bones; });
    return c.bones;
  }

  function tick(now) {
    frame = null;
    if (!visible) return;
    // Still booting: keep the loop alive until there is something to draw
    if (!renderer) { frame = requestAnimationFrame(tick); return; }
    const dt = Math.min(0.05, (now - last) / 1000 || 0);
    last = now;
    if (current) {
      if (current.rootBone) bodyCentre(follow.w);
      current.mixer.update(dt);
      if (current.looped) {
        const { holder } = current;
        holder.rotateY(current.looped);
        holder.updateMatrixWorld(true);
        holder.position.add(follow.w.sub(bodyCentre(follow.v)));
        holder.updateMatrixWorld(true);
        current.looped = 0;
      }
      // Breaches and dives carry the animal away from the origin: let the
      // camera drift after it instead of watching it leave
      if (current.rootBone) {
        bodyCentre(follow.v).sub(current.rest);
        const d = follow.v.sub(controls.target).multiplyScalar(Math.min(1, dt * 8));
        controls.target.add(d);
        camera.position.add(d);
      }
    }
    controls.update(dt);
    renderer.render(scene, camera);
    frame = requestAnimationFrame(tick);
  }

  // Load on first sight, render only while on screen
  new IntersectionObserver((entries) => {
    visible = entries.some((e) => e.isIntersecting);
    if (!visible) return;
    if (!current && token === 0) select(Math.max(0, SPECIES.findIndex((s) => s.key === new URLSearchParams(location.search).get('animal'))));
    if (!frame) { last = performance.now(); frame = requestAnimationFrame(tick); }
  }, { threshold: 0.05 }).observe(canvas);
}

