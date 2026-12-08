// ============================================
// Homepage videos: rows in the Latest list open one shared player dialog.
//
// The player is built only when the dialog opens, so the page loads no video
// and no third-party frame until someone asks for it. Set data-youtube-id on
// #reel-dialog to play the YouTube upload (privacy-enhanced domain); leave it
// empty and the self-hosted MP4 plays instead.
// ============================================

const dialog = document.getElementById('reel-dialog');
const frame = document.getElementById('reel-frame');
const closeBtn = document.getElementById('reel-close');
const titleEl = document.getElementById('reel-title');
const kindEl = document.getElementById('reel-kind');
const dateEl = document.getElementById('reel-date');

// The heading over the player reads straight off the Latest row that opened it
function setHead(el) {
  const text = (sel) => el?.querySelector(sel)?.textContent.trim() || '';
  if (titleEl) titleEl.textContent = text('.h2-item') || 'Watch my reel';
  if (kindEl) kindEl.textContent = text('.h2-tag') || 'Video';
  if (dateEl) dateEl.textContent = text('time');
}

const credit = dialog ? dialog.querySelector('.reel-credit') : null;
const reelCredit = credit ? credit.innerHTML : '';

// An opener may name its own video (data-src-mp4, data-poster); the dialog's
// own data is the reel. Another video hides the reel's footage credit.
function buildPlayer(src) {
  const id = src ? '' : (dialog.dataset.youtubeId || '').trim();
  if (id) {
    const iframe = document.createElement('iframe');
    iframe.src = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(id)}?autoplay=1&rel=0&modestbranding=1&playsinline=1`;
    iframe.title = 'Daniel Sambold, reel';
    iframe.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
    iframe.allowFullscreen = true;
    iframe.referrerPolicy = 'strict-origin-when-cross-origin';
    return iframe;
  }
  const video = document.createElement('video');
  video.controls = true;
  video.playsInline = true;
  video.preload = 'auto';
  video.poster = (src && src.poster) || dialog.dataset.poster || '';
  const source = document.createElement('source');
  source.src = (src && src.mp4) || dialog.dataset.srcMp4;
  source.type = 'video/mp4';
  video.append(source);
  const track = src ? '' : dialog.dataset.srcVtt;
  if (track) {
    const t = document.createElement('track');
    t.kind = 'captions'; t.srclang = 'en'; t.label = 'English'; t.src = track;
    video.append(t);
  }
  return video;
}

function open(src) {
  frame.replaceChildren(buildPlayer(src));
  if (credit) {
    credit.hidden = Boolean(src && !src.credit && !src.link);
    if (src && src.link) {
      // A talk can carry a link to its paper under the player
      const a = document.createElement('a');
      a.className = 'reel-link';
      a.href = src.link;
      a.target = '_blank';
      a.rel = 'noopener';
      a.textContent = src.linkLabel || 'Open';
      credit.replaceChildren(a);
    } else if (src && src.credit) credit.textContent = src.credit;
    else if (!src) credit.innerHTML = reelCredit;
  }
  dialog.setAttribute('aria-label', (src && src.label) || 'Daniel Sambold, reel');
  if (typeof dialog.showModal === 'function') dialog.showModal();
  else dialog.setAttribute('open', '');
  const video = frame.querySelector('video');
  if (video) video.play().catch(() => {});
}

function close() {
  // Removing the player is what stops playback, for both the file and the iframe.
  frame.replaceChildren();
  if (dialog.open) dialog.close();
}

if (dialog && frame) {
  // Every opener lives in the Latest list; one without its own video plays the reel.
  document.querySelectorAll('[data-reel-open]').forEach((el) => {
    el.addEventListener('click', (event) => {
      event.preventDefault();
      event.stopPropagation();
      const d = el.dataset;
      setHead(el);
      open(d.srcMp4 ? { mp4: d.srcMp4, poster: d.poster, credit: d.credit, label: d.label, link: d.link, linkLabel: d.linkLabel } : undefined);
    });
  });
  closeBtn?.addEventListener('click', close);
  dialog.addEventListener('close', () => frame.replaceChildren());
  // A click on the backdrop (the dialog element itself, outside the inner box) closes it.
  dialog.addEventListener('click', (event) => {
    if (event.target === dialog) close();
  });
}
