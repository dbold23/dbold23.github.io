// ============================================
// App Orchestrator: State, Routing, Path Switching
// ============================================

import { prefersReducedMotion } from './utils.js';
import { pageOut, pageIn } from './transition-page.js';
import './tech-phone.js';
import './scroll-cue.js';
import './glass-star.js';
import './elasmo-gallery.js';
import { initLazyVideos, initFadeInObserver, observeNewFadeIns } from './effects.js';
import { initHomescreen, destroyHomescreen } from './homescreen.js';
import { initScrollManager, destroyScrollManager } from './scroll-manager.js';
import { initResearchBubbles, closeResearchStage } from './research-bubbles.js';

// Own the scroll position: prevents the browser from restoring a deep
// scroll offset on reload/back-navigation into a path hash.
if ('scrollRestoration' in history) {
  history.scrollRestoration = 'manual';
}

function scrollTopInstant() {
  // Bypasses `html { scroll-behavior: smooth }` so resets don't animate
  window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
}

// Entering a path resets the scroll, but the section carries on growing for a
// second afterwards as its media and maps arrive, and that growth can drag the
// viewport down with it. So hold the top briefly rather than setting it once
// and hoping — and stand down the instant the reader scrolls for themselves,
// because after that the position is theirs, not ours.
function holdTop(ms = 1400) {
  let released = false;
  const release = () => { released = true; };
  const events = ['wheel', 'touchstart', 'keydown'];
  events.forEach((t) => window.addEventListener(t, release, { once: true, passive: true }));

  const started = performance.now();
  (function tick() {
    if (released) return;
    if (window.scrollY !== 0) scrollTopInstant();
    if (performance.now() - started < ms) {
      requestAnimationFrame(tick);
    } else {
      events.forEach((t) => window.removeEventListener(t, release));
    }
  })();
}

function warmPathMedia(path) {
  // Kick the entered path's lazy media so it loads behind the transition
  // overlay instead of popping in after the reveal
  const section = document.getElementById(`path-${path}`);
  if (!section) return;
  section.querySelectorAll('img[loading="lazy"], iframe[loading="lazy"]').forEach(el => {
    el.loading = 'eager';
  });
}

// The image each section opens on. Fetched in the background once the
// homepage has settled, warmed again the moment a link is hovered or touched,
// and decoded before the reveal.
const FIRST_SCREEN = {
  tech: ['#path-tech .desktop-wallpaper'],
  mind: ['#path-mind .log-cover-img'],
  forest: ['#path-forest img'],
  ocean: ['#path-ocean .bubble-photo'],
};

function firstScreenImgs(path) {
  return (FIRST_SCREEN[path] || []).flatMap((sel) => [...document.querySelectorAll(sel)].slice(0, 6));
}

function warmFirstScreen(path) {
  firstScreenImgs(path).forEach((img) => { img.loading = 'eager'; img.fetchPriority = 'high'; });
}

function firstPaintReady(path) {
  const imgs = firstScreenImgs(path);
  if (!imgs.length) return Promise.resolve();
  const decoded = Promise.all(imgs.map((img) => (img.decode ? img.decode().catch(() => {}) : Promise.resolve())));
  return Promise.race([decoded, new Promise((r) => setTimeout(r, 700))]);
}

function prefetchSections() {
  const idle = window.requestIdleCallback || ((fn) => setTimeout(fn, 1200));
  idle(() => ['tech', 'mind', 'ocean', 'forest'].forEach((p, i) => setTimeout(() => warmFirstScreen(p), i * 400)));
}
if (document.readyState === 'complete') prefetchSections();
else window.addEventListener('load', prefetchSections, { once: true });

// ---- State ----
const state = {
  activePath: null, // 'forest' | 'ocean' | 'tech' | 'mind' | null
  transitioning: false,
  fadeObserver: null,
};

// ---- DOM References ----
const homescreen = document.getElementById('homescreen');
const nav = document.getElementById('path-nav');
const resumePanel = document.getElementById('resume-panel');
const resumeBackdrop = document.getElementById('resume-backdrop');
const resumeClose = document.getElementById('resume-close');
const cvToggle = document.getElementById('cv-toggle');
const footer = document.getElementById('shared-footer');
const footerYear = document.getElementById('footer-year');
if (footerYear) footerYear.textContent = String(new Date().getFullYear());

// ---- Transition modules (lazy-loaded) ----
const transitionModules = {};

// The cache token this file was itself loaded with, taken from its own URL
// rather than written out again. index.html is the single place the token
// lives; a copy here is a copy that goes stale, and this one had — it sat four
// bumps behind the stylesheets, so every transition module was served from
// cache no matter what had changed in it.
const ASSET_V = new URL(import.meta.url).search;

async function loadTransition(path) {
  if (transitionModules[path]) return transitionModules[path];
  // Version-stamped like the stylesheets in index.html, so a returning
  // visitor cannot pair new CSS with a cached transition module.
  const mod = await import(`./transition-${path}.js${ASSET_V}`);
  transitionModules[path] = mod;
  return mod;
}

// ---- Path switching ----
// `fromHistory` means the URL already says where we are, because the browser put
// it there. Writing another entry in that case is what made Back a no-op.
async function enterPath(path, fromHistory = false) {
  if (state.transitioning || state.activePath === path) return;
  state.transitioning = true;
  scrollTopInstant();
  warmPathMedia(path);

  const fromHome = !state.activePath;

  // Start fetching the section's code now, while the homepage animates out,
  // instead of making the click wait on the network before anything moves.
  const modPromise = loadTransition(path);
  if (fromHome) destroyHomescreen(); // stop the ambient canvas so the exit animation has the frame budget

  // Smooth handoff: the homepage (or the current section) settles away,
  // then the new section fades up in its place.
  await pageOut({
    homescreen,
    fromHome,
    path,
    activeSection: fromHome ? null : document.getElementById(`path-${state.activePath}`),
  });

  const mod = await modPromise;

  // Make sure the first thing on screen in the section is decoded before we
  // reveal it, so the background never paints in after the fade (capped so a
  // slow connection never holds the page).
  await firstPaintReady(path);

  // Swap what is underneath
  if (state.activePath) {
    const old = document.getElementById(`path-${state.activePath}`);
    await exitCurrentPath();
    old?.getAnimations().forEach((an) => an.cancel());
  }
  document.body.setAttribute('data-active-path', path);
  if (fromHome) {
    homescreen.style.display = 'none';
    homescreen.classList.remove('leaving', 'to-ocean', 'to-forest', 'to-tech', 'to-mind');
  }

  if (mod.start) mod.start();

  // Show path section.
  //
  // Every OTHER section is cleared here as well, not just the one exitCurrentPath
  // knew about. `state.activePath` is only recorded at the very bottom of this
  // function, so anything that throws between here and there — initScrollManager
  // building the forest map, say, which is the one step that can fail on a phone
  // that has run out of WebGL contexts — leaves a section marked active that no
  // later exitCurrentPath will ever look at, because state.activePath is still
  // null. The next path then stacks on top of it and you get two paths at once.
  const section = document.getElementById(`path-${path}`);
  document.querySelectorAll('.path-section.active').forEach((el) => {
    if (el !== section) el.classList.remove('active');
  });
  if (section) {
    section.classList.add('active');
    scrollTopInstant();
  }

  // Show nav and footer
  nav.classList.add('visible');
  if (footer) footer.classList.add('visible');

  // Update nav buttons
  document.querySelectorAll('.nav-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.path === path);
  });

  pageIn(section, path);

  // Observe fade-in elements in the new path
  if (state.fadeObserver) observeNewFadeIns(state.fadeObserver);

  // Record where we are BEFORE the last risky call, so a throw inside it cannot
  // strand the app with a visible section it does not know about, and cannot
  // leave `transitioning` true and wedge navigation for the rest of the visit.
  state.activePath = path;
  state.transitioning = false;

  holdTop();

  // Init scroll manager for this path. It is the heaviest step (the forest
  // builds its map here), so it waits until the section has finished fading
  // in rather than stalling the fade halfway.
  const initNow = () => {
    if (state.activePath !== path) return;
    try {
      initScrollManager(path, mod);
    } catch (err) {
      console.warn(`Scroll manager failed for ${path}; the page still works.`, err);
    }
  };
  if (prefersReducedMotion()) initNow();
  else setTimeout(initNow, 720);

  if (!fromHistory && window.location.hash !== `#${path}`) {
    history.pushState(null, '', `#${path}`);
  }

  syncToHash();
}

async function exitCurrentPath() {
  const path = state.activePath;
  if (!path) return;

  // An expanded research bubble must not survive a path change
  closeResearchStage();

  const mod = transitionModules[path];

  // Stop path-specific effects
  if (mod && mod.stop) mod.stop();

  // Destroy scroll manager
  destroyScrollManager();

  // Hide path section
  const section = document.getElementById(`path-${path}`);
  if (section) section.classList.remove('active');

  // And the footer with it. Once the section is gone the footer is the only
  // thing left in the document, so it stops being a footer and becomes the
  // whole page — sitting at scroll 0, full height, straight behind an entrance
  // overlay that is deliberately transparent through the middle. That is the
  // "Let's Connect" showing through the branches on the way between two paths.
  // It belongs to a path view, and mid-transition there is no path view;
  // enterPath puts it back as soon as the new section is on screen.
  if (footer) footer.classList.remove('visible');

  state.activePath = null;
}

async function goHome(fromHistory = false) {
  if (state.transitioning) return;
  state.transitioning = true;

  await exitCurrentPath();

  // Hide nav and footer
  nav.classList.remove('visible');
  if (footer) footer.classList.remove('visible');

  // Remove theme
  document.body.removeAttribute('data-active-path');

  // Show homescreen
  homescreen.style.display = '';
  homescreen.classList.remove('leaving', 'to-ocean', 'to-forest', 'to-tech', 'to-mind', 'zooming', 'zoom-forest', 'zoom-ocean', 'zoom-tech', 'zoom-mind');

  // Re-init homescreen
  initHomescreen();

  // Scroll to top
  scrollTopInstant();

  state.transitioning = false;

  if (!fromHistory && window.location.hash) {
    history.pushState(null, '', window.location.pathname);
  }

  syncToHash();
}

// ---- Resume panel ----
function openResume() {
  resumePanel.classList.add('open');
  resumeBackdrop.classList.add('visible');
  document.body.style.overflow = 'hidden';
}

function closeResume() {
  resumePanel.classList.remove('open');
  resumeBackdrop.classList.remove('visible');
  document.body.style.overflow = '';
}

// ---- Cross-path deep link: Research bubble -> Technology file tree ----
function openTechFolder(folderId) {
  const target = document.getElementById(folderId);
  if (!target) return;

  document.getElementById('tech-file-tree')?.classList.remove('minimized');

  // Open the target and every folder that contains it, or a nested target
  // stays collapsed inside a closed parent
  for (let node = target; node; node = node.parentElement) {
    if (!node.classList?.contains('tree-folder')) continue;
    node.classList.add('open');
    const toggle =
      node.querySelector(':scope > .folder-toggle') || node.querySelector('.folder-toggle');
    toggle?.setAttribute('aria-expanded', 'true');
  }

  target.scrollIntoView({ behavior: 'smooth', block: 'center' });
  target.classList.add('highlight');
  setTimeout(() => target.classList.remove('highlight'), 1200);
}

// ---- Latest items: what to open once the section is up ----
function waitFor(test, ms = 4000) {
  return new Promise((resolve) => {
    const t0 = performance.now();
    (function poll() {
      const el = test();
      if (el || performance.now() - t0 > ms) resolve(el);
      else requestAnimationFrame(poll);
    })();
  });
}

async function openLatest(what) {
  if (what === 'fathomnet') {
    const b = await waitFor(() => document.querySelector('.research-bubble[data-panel="fathomnet"]'));
    b?.click();
  } else if (what === 'elasmo') {
    // The Jorgensen Lab folder: an app in the dock on the desktop, an icon on
    // the phone home screen. Whichever is showing.
    const app = await waitFor(() => [...document.querySelectorAll('#path-tech [data-id="jorgensen"]')]
      .find((el) => el.offsetParent !== null));
    app?.click();
    const file = await waitFor(() => {
      const f = document.getElementById('file-elasmo');
      return f && f.offsetParent !== null ? f : null;
    });
    if (file) {
      if (!file.classList.contains('open')) file.querySelector(':scope > .file-toggle')?.click();
      setTimeout(() => file.scrollIntoView({ behavior: 'smooth', block: 'start' }), 250);
    }
  }
}

// ---- Event listeners ----
function setupEvents() {
  // Corner hotspot clicks
  document.querySelectorAll('.corner-hotspot, .home-link, .nav-btn').forEach((btn) => {
    const warm = () => { warmPathMedia(btn.dataset.path); warmFirstScreen(btn.dataset.path); };
    btn.addEventListener('pointerenter', warm, { once: true });
    btn.addEventListener('touchstart', warm, { once: true, passive: true });
  });
  document.querySelectorAll('.corner-hotspot, .home-link').forEach((btn) => {
    btn.addEventListener('click', () => enterPath(btn.dataset.path));
  });

  // Latest: each item goes to the section it belongs to and then opens the
  // thing itself, rather than leaving the visitor to find it
  document.querySelectorAll('.h2-latest a[data-go]').forEach((a) => {
    a.addEventListener('pointerenter', () => warmFirstScreen(a.dataset.go), { once: true });
    a.addEventListener('click', async (e) => {
      e.preventDefault();
      await enterPath(a.dataset.go);
      openLatest(a.dataset.then);
    });
  });

  // Nav pill: home button
  // Wrap it: passing goHome directly hands the MouseEvent to `fromHistory`
  document.querySelector('.nav-home')?.addEventListener('click', () => goHome());

  // Phone menu: one button opens the section list as a full-screen sheet
  const menuBtn = document.querySelector('.nav-menu-btn');
  const sheet = document.getElementById('nav-sheet');
  const setMenu = (open) => {
    if (!menuBtn || !sheet) return;
    menuBtn.setAttribute('aria-expanded', String(open));
    sheet.hidden = !open;
    nav.classList.toggle('menu-open', open);
  };
  menuBtn?.addEventListener('click', () => setMenu(menuBtn.getAttribute('aria-expanded') !== 'true'));
  sheet?.addEventListener('click', (e) => { if (e.target.closest('button, a')) setMenu(false); });
  document.querySelector('.nav-home')?.addEventListener('click', () => setMenu(false));

  // Nav pill: path buttons
  document.querySelectorAll('.nav-btn').forEach((btn) => {
    btn.addEventListener('click', () => enterPath(btn.dataset.path));
  });

  // Resume
  cvToggle?.addEventListener('click', openResume);
  resumeClose?.addEventListener('click', closeResume);
  resumeBackdrop?.addEventListener('click', closeResume);

  // Keyboard: Escape closes resume
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (resumePanel.classList.contains('open')) {
        closeResume();
      }
    }
  });

  // Research bubbles asking to hand off to the Technology path
  document.addEventListener('goto-tech-folder', async (e) => {
    const folder = e.detail?.folder;
    await enterPath('tech');
    if (folder) requestAnimationFrame(() => openTechFolder(folder));
  });

  // Hash routing. popstate covers Back and Forward, which hashchange alone misses
  // when the entry was written by pushState rather than by a link.
  window.addEventListener('hashchange', handleHash);
  window.addEventListener('popstate', handleHash);
}

const VALID_PATHS = ['forest', 'ocean', 'tech', 'mind'];

// Back and Forward arrive whenever the user presses them, including mid-transition
// when enterPath and goHome refuse to act. Rather than drop the navigation, note
// that the URL and the page disagree and settle it once the transition finishes.
function syncToHash() {
  if (state.transitioning) return;
  const hash = window.location.hash.replace('#', '');
  if (VALID_PATHS.includes(hash)) {
    if (state.activePath !== hash) enterPath(hash, true);
  } else if (!hash && state.activePath) {
    goHome(true);
  }
}

// Both hashchange and popstate mean the URL moved first and the page follows,
// so neither should write a new history entry
function handleHash() {
  syncToHash();
}

// ---- Init ----
document.addEventListener('DOMContentLoaded', () => {
  // Show body
  document.body.classList.add('loaded');

  // Init effects
  initLazyVideos();
  state.fadeObserver = initFadeInObserver();

  // Init homescreen
  initHomescreen();

  // Init research bubbles (ocean path)
  initResearchBubbles();

  // Setup all events
  setupEvents();

  // Check initial hash. The URL is already correct on load, so do not add to it.
  const hash = window.location.hash.replace('#', '');
  if (VALID_PATHS.includes(hash)) {
    enterPath(hash, true);
  }
});
