// Technology on a phone: instead of a shrunken Mac desktop, a phone home
// screen. Each icon hands off to what the desktop version already does
// (the dock buttons own the app, mail and folder behaviour), so there is one
// implementation of every action and this file is only the phone's face.
const PHONE = window.matchMedia('(max-width: 640px)');

const APPS = [
  { id: 'terramesh', label: 'TerraMesh',      icon: 'assets/icon-terramesh.png' },
  { id: 'relay',     label: 'RelayStation',   icon: 'assets/icon-relaystation.png' },
  { id: 'scar',      label: 'Scar Annotator', icon: 'assets/icon-sharkscar.png' },
  { id: 'elasmo',    label: 'Elasmo Viewer',  icon: 'assets/icon-elasmo.png' },
  { id: 'projects',  label: 'Projects',       term: true },
  { id: 'jorgensen', label: 'Jorgensen Lab',  icon: 'assets/jorgensen-lab-logo.avif', tile: true, folder: true },
  { id: 'jue',       label: 'Jue Lab',        icon: 'assets/jue-lab-logo.avif', tile: true, folder: true },
  { id: 'noaa',      label: 'NOAA Sat Hack',  icon: 'assets/JPSS-1_logo-removebg-preview.png', tile: true, folder: true },
  { id: 'cv',        label: 'CV',             icon: 'assets/icon-cv-doc.svg', tile: true },
];
const DOCK = [
  { id: 'projects', label: 'Projects', term: true },
  { id: 'github',   label: 'GitHub',   icon: 'assets/git hub logo no background.png', tile: true },
  { id: 'mail',     label: 'Mail',     icon: 'assets/icon-mail.svg' },
  { id: 'cv',       label: 'CV',       icon: 'assets/icon-cv-doc.svg', tile: true },
];

const iconHTML = (a, withLabel) => `
  <button type="button" class="ph-app" data-id="${a.id}" aria-label="${a.label}">
    <span class="ph-icon${a.tile ? ' is-tile' : ''}${a.term ? ' is-term' : ''}">${
      a.term ? '<span>&gt;_</span>' : `<img src="${a.icon}" alt="" decoding="async">`
    }</span>
    ${withLabel ? `<span class="ph-label">${a.label}</span>` : ''}
  </button>`;

function clock() {
  const d = new Date();
  return {
    time: d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }).replace(/\s?[AP]M/, ''),
    date: d.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' }),
  };
}

function build(surface) {
  const phone = document.createElement('div');
  phone.className = 'tech-phone';
  const c = clock();
  phone.innerHTML = `
    <div class="ph-status" aria-hidden="true">
      <span class="ph-time">${c.time}</span>
      <span class="ph-glyphs">
        <svg viewBox="0 0 18 12" width="18" height="12"><rect x="0" y="8" width="3" height="4" rx="1"/><rect x="5" y="5.5" width="3" height="6.5" rx="1"/><rect x="10" y="3" width="3" height="9" rx="1"/><rect x="15" y="0" width="3" height="12" rx="1"/></svg>
        <svg viewBox="0 0 16 12" width="16" height="12"><path d="M8 11.5l2.2-2.6a3.2 3.2 0 00-4.4 0z"/><path d="M8 3.2c2.3 0 4.4.9 6 2.4l1.3-1.5A10.6 10.6 0 008 1.2 10.6 10.6 0 00.7 4.1L2 5.6a8.6 8.6 0 016-2.4z" opacity=".9"/><path d="M8 6.4c1.4 0 2.7.5 3.7 1.4l1.3-1.5A7.6 7.6 0 008 4.4a7.6 7.6 0 00-5 1.9l1.3 1.5A5.6 5.6 0 018 6.4z"/></svg>
        <span class="ph-batt"><span></span></span>
      </span>
    </div>
    <div class="ph-widget" aria-hidden="true">
      <div class="ph-w-date">${c.date}</div>
      <div class="ph-w-time">${c.time}</div>
    </div>
    <div class="ph-grid">${APPS.map((a) => iconHTML(a, true)).join('')}</div>
    <div class="ph-dots" aria-hidden="true"><span class="on"></span><span></span></div>
    <div class="ph-dock">${DOCK.map((a) => iconHTML(a, false)).join('')}</div>
    <div class="ph-term-bar">
      <button type="button" class="ph-back" aria-label="Back to home screen">&lsaquo; Home</button>
      <span>Projects</span>
      <span></span>
    </div>
    <div class="ph-home-indicator" aria-hidden="true"></div>`;
  surface.appendChild(phone);

  const section = document.getElementById('path-tech');
  const openTerm = () => section.classList.add('ph-term-open');
  const closeTerm = () => section.classList.remove('ph-term-open');

  phone.addEventListener('click', (e) => {
    if (e.target.closest('.ph-back')) { closeTerm(); return; }
    const btn = e.target.closest('.ph-app');
    if (!btn) return;
    const id = btn.dataset.id;
    btn.classList.add('tapped');
    setTimeout(() => btn.classList.remove('tapped'), 220);
    if (id === 'projects') { openTerm(); return; }
    const app = APPS.concat(DOCK).find((a) => a.id === id);
    if (app?.folder) openTerm();
    // Hand off to the desktop's own dock button for the real behaviour.
    const proxy = document.querySelector(`.os-dock-app[data-id="${id}"]`);
    if (proxy) proxy.click();
    else if (id === 'cv') document.getElementById('cv-toggle')?.click();
  });

  setInterval(() => {
    const n = clock();
    phone.querySelector('.ph-time').textContent = n.time;
    phone.querySelector('.ph-w-time').textContent = n.time;
  }, 30000);
}

function init() {
  const surface = document.querySelector('#path-tech .desktop-surface');
  if (!surface || surface.querySelector('.tech-phone')) return;
  build(surface);
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
else init();
PHONE.addEventListener?.('change', () => document.getElementById('path-tech')?.classList.remove('ph-term-open'));
