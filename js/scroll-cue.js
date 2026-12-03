// A bouncing "Scroll" cue pinned to the bottom of the screen whenever the
// open section has more of itself below the fold and you have not started
// scrolling yet. Sections that are one full screen (Technology, the About
// cover) have their own next step and never show it.
const SKIP = new Set(['tech', 'mind']);

const cue = document.createElement('button');
cue.type = 'button';
cue.className = 'scroll-cue';
cue.setAttribute('aria-label', 'Scroll down');
cue.innerHTML = '<span>Scroll</span><svg viewBox="0 0 20 12" width="18" height="11" fill="none" aria-hidden="true"><path d="M1 1l9 9 9-9" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
document.body.appendChild(cue);

cue.addEventListener('click', () => window.scrollBy({ top: window.innerHeight * 0.85, behavior: 'smooth' }));

function update() {
  const path = document.body.getAttribute('data-active-path');
  const section = path && document.getElementById(`path-${path}`);
  let show = false;
  if (section && section.classList.contains('active') && !SKIP.has(path)) {
    const below = section.getBoundingClientRect().bottom - window.innerHeight;
    show = window.scrollY < 60 && below > 160;
  }
  cue.classList.toggle('show', show);
}

window.addEventListener('scroll', update, { passive: true });
window.addEventListener('resize', update);
// Sections switch without a scroll event, so also re-check on a slow tick.
setInterval(update, 600);
