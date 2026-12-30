// Walks the real annotator (tools/annotator/serve.py) as an ordinary labeler and
// writes down every answer the server gives, so the public demo can replay them.
//   NODE_PATH=$(npm root -g) node tools/annotator/record.js /tmp/ssa_demo.json <out dir>
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [, , infoFile, out] = process.argv;
const info = JSON.parse(fs.readFileSync(infoFile));
const media = path.join(out, 'media');
fs.rmSync(out, { recursive: true, force: true });
fs.mkdirSync(media, { recursive: true });
const EXT = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/svg+xml': 'svg', 'video/mp4': 'mp4', 'image/webp': 'webp' };
const replay = {}, posts = {}, pending = [];

function key(url) { const u = new URL(url); return u.pathname + u.search; }

async function keep(res) {
  const url = res.url(), req = res.request();
  if (!url.startsWith(info.base)) return;
  const k = key(url);
  if (!/^\/(api|auth)\//.test(k)) return;
  if (req.method() !== 'GET') {
    let body = null; try { body = await res.json(); } catch (_) {}
    (posts[`${req.method()} ${k}`] ||= []).push({ status: res.status(), sent: (req.postData() || '').slice(0, 300), body });
    return;
  }
  if (replay[k] && replay[k].status < 400) return;
  const type = (res.headers()['content-type'] || '').split(';')[0];
  if (type === 'application/json') {
    // asked again from here: a body dies with its page when the walk moves on
    const body = await (await fetch(url, { headers: { cookie: `session_token=${info.token}` } })).json();
    replay[k] = { status: res.status(), json: body };
  } else if (EXT[type] && res.status() < 300) {
    const r = await fetch(url, { headers: { cookie: `session_token=${info.token}` } });
    const buf = Buffer.from(await r.arrayBuffer());
    const name = k.split('?')[0].replace(/^\/api\//, '').replace(/[^A-Za-z0-9]+/g, '-') + '.' + EXT[type];
    fs.writeFileSync(path.join(media, name), buf);
    replay[k] = { status: 200, media: name };
  }
}

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, serviceWorkers: 'block' });
  await ctx.addCookies([{ name: 'session_token', value: info.token, url: info.base }]);
  const p = await ctx.newPage();
  p.on('response', (r) => pending.push(keep(r).catch((e) => console.log('miss', r.url(), e.message))));
  p.on('pageerror', (e) => console.log('PAGE ERROR', e.message));
  await p.goto(info.base + '/');
  await p.waitForTimeout(3000);
  for (const step of ['overview', 'scar_form', 'pose', 'follow_scar']) {
    await p.evaluate((name) => fetch('/api/tutorial/complete', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Requested-With': 'XMLHttpRequest' }, body: JSON.stringify({ name }) }), step);
  }
  await p.goto(info.base + '/?full=1');
  await p.waitForTimeout(2500);
  await p.screenshot({ path: '/tmp/look/m_00.png' });
  const vids = await p.evaluate(() => fetch('/api/videos').then((r) => r.json()));
  const list = Array.isArray(vids) ? vids : vids.videos;
  for (const v of list) {
    await p.evaluate((id) => {
      const el = document.querySelector(`[data-id="${CSS.escape(id)}"],[data-video-id="${CSS.escape(id)}"],[data-vid="${CSS.escape(id)}"]`);
      if (!el) throw new Error('no row for ' + id + ' ' + document.querySelector('#video-list, .video-list')?.innerHTML.slice(0, 500));
      el.click();
    }, v.id);
    await p.waitForTimeout(4500);
    await p.screenshot({ path: `/tmp/look/m_${v.id}.png` });
  }
  await p.goto(info.base + '/tasks');
  await p.waitForTimeout(2500);
  for (const k of Object.keys(info.items)) {
    await p.goto(info.base + '/tasks?type=' + k);
    await p.waitForTimeout(700);
    if (await p.locator('#mt-intro-go').isVisible()) await p.click('#mt-intro-go');
    await p.waitForTimeout(1500);
  }
  await Promise.race([Promise.all(pending), new Promise((r) => setTimeout(r, 8000))]);
  fs.writeFileSync(path.join(out, 'replay.json'), JSON.stringify(replay, null, 1));
  fs.writeFileSync('/tmp/ssa_posts.json', JSON.stringify(posts, null, 1));
  for (const [k, v] of Object.entries(replay)) console.log(v.status, k, v.media || JSON.stringify(v.json).length);
  for (const [k, v] of Object.entries(posts)) console.log(k, v[0].status, v.length, JSON.stringify(v[0].body)?.slice(0, 160));
  await b.close();
})();
