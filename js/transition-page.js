// Page transition for the homepage and the section switcher.
// Out: the homepage UI settles away (name sinks, links and panels fade) while
// the photo eases back and darkens. In: the section fades up underneath.
// Only opacity is animated on the section itself, because several sections
// hold position:fixed layers that a transform or filter would re-anchor.
import { prefersReducedMotion } from './utils.js';

const EASE = 'cubic-bezier(0.65, 0, 0.35, 1)';
const OUT_MS = 520;
const IN_MS = 650;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Per-section timing: Technology is quick and crisp, About is slow.
const OUT = { ocean: 560, forest: 600, tech: 480, mind: 720 };
const IN = { ocean: 700, forest: 750, tech: 420, mind: 900 };

export async function pageOut({ homescreen, fromHome, activeSection, path }) {
  if (prefersReducedMotion()) return;
  if (fromHome) {
    homescreen.classList.add(`to-${path}`);
    homescreen.getBoundingClientRect();
    homescreen.classList.add('leaving');
    await sleep(OUT[path] || OUT_MS);
  } else if (activeSection) {
    await activeSection.animate(
      [{ opacity: 1 }, { opacity: 0 }],
      { duration: 320, easing: EASE, fill: 'forwards' }
    ).finished;
  }
}

// Technology: the monitor switches back on. A bright line flashes across the
// middle of a black screen, then the screen opens out from it.
function crtOn() {
  const tv = document.createElement('div');
  tv.className = 'crt-on';
  tv.innerHTML = '<div class="crt-half crt-top"></div><div class="crt-half crt-bottom"></div><div class="crt-line"></div>';
  document.body.appendChild(tv);
  setTimeout(() => tv.remove(), 900);
}

export function pageIn(section, path) {
  if (prefersReducedMotion() || !section) return;
  if (path === 'tech') { crtOn(); return; }
  const a = section.animate(
    [{ opacity: 0 }, { opacity: 1 }],
    { duration: IN[path] || IN_MS, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' }
  );
  a.finished.then(() => a.cancel()).catch(() => {});
}
