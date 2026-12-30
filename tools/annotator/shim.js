/* The public demo has no server. This file answers the app's requests from
   data/replay.json, which tools/annotator/record.js wrote down from the real
   app running on openly licensed photos. Work is kept in this tab only. */
(() => {
  const ROOT = '/demos/sharkscar/', KEY = 'ssa-demo';
  const page = /tasks\.html$/.test(location.pathname) ? 'tasks' : 'annotator';
  const framed = self !== top;
  if (page === 'annotator' && matchMedia('(max-width: 700px)').matches && !/[?&]full=1/.test(location.search)) {
    location.replace(ROOT + 'tasks.html');
    return;
  }
  const load = () => { try { return JSON.parse(sessionStorage.getItem(KEY)) || {}; } catch (_) { return {}; } };
  const state = Object.assign({ done: {}, saves: {}, answers: {} }, load());
  const keep = () => { try { sessionStorage.setItem(KEY, JSON.stringify(state)); } catch (_) { /* private mode */ } };
  const real = window.fetch.bind(window);
  const replay = real(ROOT + 'data/replay.json').then((r) => r.json());
  const reply = (body, status = 200, headers = {}) => new Response(JSON.stringify(body),
    { status, headers: { 'Content-Type': 'application/json', ...headers } });

  const all = () => Object.values(state.saves).flatMap((v) => Object.values(v));
  const counts = () => ({
    scar_count: all().reduce((n, a) => n + (a.scars || []).length, 0),
    pose_count: all().filter((a) => (a.keypoints || []).some((k) => k && k.x != null)).length,
  });

  function find(rec, path) {
    if (rec[path]) return rec[path];
    const bare = path.split('?')[0];
    const hit = Object.keys(rec).find((k) => k.split('?')[0] === bare);
    return hit ? rec[hit] : null;
  }

  async function answer(method, path, body) {
    const rec = await replay, bare = path.split('?')[0];
    let m;
    if (method !== 'GET') {
      if ((m = bare.match(/^\/api\/videos\/([^/]+)\/(prepare|status|complete)$/))) {
        const id = decodeURIComponent(m[1]);
        if (m[2] === 'prepare') return reply({ status: 'ready', fps: 25 });
        if (m[2] === 'status') return reply({ ok: true, status: body.status });
        state.done[id] = true; keep();
        const next = find(rec, '/api/videos').json.videos.find((v) => !state.done[v.id]);
        return reply({ status: 'completed', encounter_code: '', auto_assigned: 0, next_video: next || null });
      }
      if (bare === '/api/annotations') {
        const n = body.frame_number || 0;
        const { currentFrameB64, frame_image_b64, image_b64, ...data } = body;
        (state.saves[body.video_id] ||= {})[n] = data; keep();
        return reply({ id: `${body.video_id}_${n}`, status: 'saved', annotator: 'demo@example.org', frame_number: n,
          timestamp: new Date().toISOString(), verified: true, sync_queued: false, encounter_code: body.encounter_code, ...counts() });
      }
      if ((m = bare.match(/^\/api\/microtasks\/([^/]+)\/answer$/))) {
        state.answers[m[1]] = body.answer || true; keep();
        return reply({ ok: true, created: true, progress: { answered: 1 } });
      }
      return reply({ ok: true });
    }
    if (bare === '/auth/me') return reply({ ...find(rec, bare).json, ...counts() });
    if (bare === '/api/videos') {
      const vids = find(rec, bare).json.videos.map((v) => (state.done[v.id]
        ? { ...v, status: 'completed', assign_status: 'completed', completed_at: new Date().toISOString() } : v));
      return reply({ videos: vids });
    }
    if ((m = bare.match(/^\/api\/annotations\/video\/(.+)$/))) {
      const mine = state.saves[decodeURIComponent(m[1])] || {};
      return reply({ annotations: Object.entries(mine).map(([n, data]) => ({ frame_number: +n, annotator: 'demo@example.org', data })) });
    }
    if (bare === '/api/microtasks/types') {
      const t = structuredClone(find(rec, bare).json);
      t.types.forEach((x) => { if (state.answers[x.key]) { x.left = 0; x.progress = { ...x.progress, answered: 1 }; } });
      return reply(t);
    }
    if ((m = bare.match(/^\/api\/microtasks\/([^/]+)\/next$/)) && state.answers[m[1]]) {
      return reply({ item: null, progress: { answered: 1 }, training: { gated: false, required: 0, state: 'passed' } });
    }
    if (bare === '/api/export/json') {
      return reply({ demo: true, annotations: all() }, 200, { 'Content-Disposition': 'attachment; filename="annotator-demo.json"' });
    }
    const hit = find(rec, path);
    if (hit && hit.media) return real(hit.media);
    if (hit) return reply(hit.json, hit.status);
    return reply({ error: 'Not part of the demo' }, 404);
  }

  window.fetch = async (input, init = {}) => {
    const url = new URL(typeof input === 'string' ? input : input.url || String(input), location.href);
    if (url.origin !== location.origin || !/^\/(api|auth)\//.test(url.pathname)) return real(input, init);
    let body = {};
    try { body = JSON.parse(init.body || '{}'); } catch (_) { /* not JSON */ }
    return answer((init.method || 'GET').toUpperCase(), url.pathname + url.search, body);
  };
  navigator.sendBeacon = () => true;

  // A clip's picture is set as an image address, which never goes through fetch.
  const file = (u) => {
    const m = String(u).match(/^(?:https?:\/\/[^/]+)?\/api\/videos\/([^/]+)\/stream/);
    return m ? `${ROOT}data/media/videos-${m[1].replace(/[^A-Za-z0-9]+/g, '-')}-stream.jpg` : u;
  };
  const d = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src');
  Object.defineProperty(HTMLImageElement.prototype, 'src', { ...d, set(v) { d.set.call(this, file(v)); } });

  document.addEventListener('DOMContentLoaded', () => {
    const bar = document.createElement('div');
    bar.className = 'demo-bar';
    bar.innerHTML = `${framed ? '' : '<a href="/#tech">← Back to site</a>'}
      <span class="demo-tabs"><a href="${ROOT.slice(0, -1)}.html?full=1"${page === 'annotator' ? ' aria-current="page"' : ''}>Scars and points</a><a href="${ROOT}tasks.html"${page === 'tasks' ? ' aria-current="page"' : ''}>Quick tasks</a></span>
      <span class="demo-say">Demo: nothing you do here is sent anywhere</span>
      <button type="button" data-credits>Photo credits</button><button type="button" data-reset>Start over</button>`;
    document.body.prepend(bar);
    bar.querySelector('[data-reset]').onclick = () => {
      sessionStorage.removeItem(KEY);
      Object.keys(localStorage).filter((k) => /^mt\.(draft|custom)/.test(k)).forEach((k) => localStorage.removeItem(k));
      window.onbeforeunload = null; if (window.appState) window.appState._dirty = false; if (window.AppState) window.AppState._dirty = false;
      location.reload();
    };
    const box = document.getElementById('demo-credits');
    bar.querySelector('[data-credits]').onclick = () => box.showModal();
    box.addEventListener('click', (e) => { if (e.target === box) box.close(); });
    if (page === 'annotator') {
      // open on a photo, not on an empty canvas
      const t0 = Date.now();
      const go = setInterval(() => {
        const first = document.querySelector('.video-item[data-id]');
        if (first) { clearInterval(go); if (!document.querySelector('.video-item.selected')) first.click(); }
        else if (Date.now() - t0 > 15000) clearInterval(go);
      }, 150);
    }
  });
})();
