"""Build demos/sharkscar.html + demos/sharkscar/ from the current annotator.

    python3 tools/annotator/import_app.py --app ../SharkScarAnnotator --rec /tmp/rec --esbuild /tmp/es/node_modules/.bin/esbuild

Copies the app's own front end (comments stripped), points its addresses at this
folder, and adds shim.js, which replays the recorded answers in --rec.
"""
import argparse, html, json, re, shutil, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[1]
OUT = SITE / 'demos' / 'sharkscar'
BASE = '/demos/sharkscar'
# Admin tools, and features this demo leaves switched off
DROP = {'problem_report', 'phone_home', 'scar_pin_paint', 'gold_author', 'mlops_recs', 'signals',
        'signals_review', 'pose3d', 'agent_hooks', 'offline', 'offline_core', 'task_queue'}
STYLE = """
<style>
.demo-bar{display:flex;align-items:center;gap:6px 14px;flex-wrap:wrap;padding:4px 14px;background:#0d3b5c;color:#eaf6ff;font:600 13px/1.3 Inter,system-ui,sans-serif;position:relative;z-index:5}
.demo-bar a,.demo-bar button{color:inherit;background:none;border:0;font:inherit;text-decoration:none;cursor:pointer;min-height:34px;padding:0 10px;display:inline-flex;align-items:center;border-radius:6px}
.demo-bar a:hover,.demo-bar button:hover{background:#ffffff1f}.demo-tabs{display:inline-flex;gap:2px}
.demo-tabs a[aria-current]{background:#eaf6ff;color:#0d3b5c}.demo-say{margin:0 auto;font-weight:500}
.demo-bar :focus-visible{outline:2px solid #ffd27a}
#demo-credits{border:0;border-radius:10px;max-width:640px;width:calc(100vw - 32px);max-height:80vh;background:#10212f;color:#eaf6ff;font:15px/1.5 Inter,system-ui,sans-serif;padding:20px 24px}
#demo-credits::backdrop{background:#000a}#demo-credits h2{margin:0 0 8px;font-size:20px}#demo-credits ul{padding:0;margin:12px 0;list-style:none}#demo-credits li{padding:5px 0}
#demo-credits a{color:#8fd3ff}#demo-credits button{min-height:40px;padding:0 18px;border:0;border-radius:6px;background:#eaf6ff;color:#10212f;font:600 15px Inter,system-ui,sans-serif;cursor:pointer}
body:has(.demo-bar){display:flex;flex-direction:column}
@media(max-width:700px){.demo-say{order:9;width:100%;margin:0;padding:0 10px 4px;font-size:12px}}
</style>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--app', type=Path, required=True)
    ap.add_argument('--rec', type=Path, required=True)
    ap.add_argument('--esbuild', type=Path, required=True)
    a = ap.parse_args()
    st = a.app / 'static'
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / 'data').mkdir(parents=True)

    def paths(s):
        s = s.replace('/static/', f'{BASE}/static/')
        s = re.sub(r'(["\'`(])/tasks(?=[?"\'`])', rf'\1{BASE}/tasks.html', s)
        s = s.replace('"/?full=1"', f'"{BASE}.html?full=1"')
        return re.sub(r'(location\.(?:href\s*=|replace\()\s*)"/"', rf'\1"{BASE}.html?full=1"', s)

    # ---- recorded answers
    rec = json.loads((a.rec / 'replay.json').read_text())
    urls = {k: f"{BASE}/data/media/{v['media']}" for k, v in rec.items() if 'media' in v}

    def fix(o):
        if isinstance(o, dict):
            return {k: fix(v) for k, v in o.items()}
        if isinstance(o, list):
            return [fix(v) for v in o]
        if isinstance(o, str):
            o = o.replace('demo-001@example.invalid', 'demo@example.org').replace('demo-001', 'Demo')
            if o.startswith('/api/'):
                if o in urls:
                    return urls[o]
                bare = [u for k, u in urls.items() if k.split('?')[0] == o.split('?')[0]]
                return bare[0] if bare else o
            return paths(json.dumps(o))[1:-1] if '/static/' in o else o
        return o

    out = {}
    for k, v in rec.items():
        if v['status'] >= 400:
            continue
        k = k.split('?')[0] if k.startswith('/api/videos?') else k
        out[k] = {'status': 200, 'media': urls[k]} if 'media' in v else {'status': 200, 'json': fix(v['json'])}
    me = out['/auth/me']['json']
    me['has_seen_tutorial'] = True
    me['tutorial_states'] = {t: True for t in me['tutorial_states']}
    (OUT / 'data' / 'replay.json').write_text(json.dumps(out, separators=(',', ':')))
    shutil.copytree(a.rec / 'media', OUT / 'data' / 'media')

    # ---- pages
    credits = json.loads((HERE / 'photos.json').read_text())
    lis = ''.join(f'<li>{html.escape(c["what"])}: {html.escape(c["by"])}, <a href="{html.escape(c["url"])}" target="_blank" rel="noopener">'
                  f'iNaturalist</a>, {html.escape(c["licence"])}</li>' for c in credits.values())
    dialog = ('<dialog id="demo-credits"><h2>Photo credits</h2><p>Photos are cropped, and the boxes, dots and outlines on them were '
              'placed for this demo. The tag trace is simulated and the drone clip is a 3D model '
              '(<a href="https://sketchfab.com/DigitalLife3D" target="_blank" rel="noopener">DigitalLife3D</a> Model 92A, CC BY-NC 4.0).</p>'
              f'<ul>{lis}</ul><form method="dialog"><button>Close</button></form></dialog>')
    used = set()

    def page(src, dest):
        s = (a.app / 'templates' / src).read_text()
        s = re.sub(r'\{%\s*if.*?%\}.*?\{%\s*endif\s*%\}', '', s, flags=re.S)
        assert '{%' not in s and '{{' not in s
        s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
        for d in DROP:
            s = re.sub(rf'\s*<script[^>]*/static/js/{d}\.js[^>]*></script>', '', s)
        s = re.sub(r'<a href="/(?:admin/dashboard|copepod-detection)"', '<a href="#"', s)
        s = re.sub(r'<a class="dropdown-item" id="btn-export-(coco|forms)"', r'<a style="display:none" class="dropdown-item" id="btn-export-\1"', s)
        s = s.replace('id="btn-logout"', 'id="btn-logout" style="display:none"')
        used.update(re.findall(r'/static/((?:js|css|vendor)/[\w./-]+)', s))
        s = paths(s)
        s = s.replace('<head>', f'<head>\n<script src="{BASE}/shim.js"></script>', 1)
        s = s.replace('</head>', STYLE + '\n</head>', 1).replace('</body>', dialog + '\n</body>', 1)
        dest.write_text(re.sub(r'\n\s*\n+', '\n', s))
    page('index.html', SITE / 'demos' / 'sharkscar.html')
    page('microtasks.html', OUT / 'tasks.html')

    # ---- code: the app's own, without its comments
    for rel in sorted(used):
        dest = OUT / 'static' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if rel.startswith('vendor/'):
            shutil.copy(st / rel, dest); continue
        dest.write_text(paths(subprocess.run([str(a.esbuild), str(st / rel), '--minify-whitespace', '--legal-comments=none', '--charset=utf8'],
                                             check=True, capture_output=True, text=True).stdout).replace('"Real item"', '"Demo"'))
    types = {t['key'] for t in out['/api/microtasks/types']['json']['types']}
    (OUT / 'static/img/microtasks').mkdir(parents=True)
    for f in (st / 'img/microtasks').glob('*.svg'):
        if f.stem in types or f.stem in json.dumps(out['/api/microtasks/types']) or f.stem == 'scar_box_check':
            shutil.copy(f, OUT / 'static/img/microtasks')
    for d in ('img/actions', 'img/scar_types'):
        shutil.copytree(st / d, OUT / 'static' / d)
    for f in ('img/pin_side.png', 'img/icons.svg', 'pose/schemas.json', 'pose/guide3d_points.json', 'pose/hammerhead_side.jpg',
              'pose/bat_ray_top.jpg', 'pose/leopard_top.jpg', 'scar_pin/skin_2048.jpg', 'scar_pin/template_v1.json', 'scar_pin/LICENSE.md',
              'scar_school/shark.bin'):
        if (st / f).exists():
            dest = OUT / 'static' / f
            dest.parent.mkdir(parents=True, exist_ok=True)
            if f.endswith('schemas.json') or f.endswith('guide3d_points.json'):
                dest.write_text(re.sub(r'\bDan\b', 'the lab', paths((st / f).read_text())))
            elif f.endswith('template_v1.json'):
                t = json.loads((st / f).read_text())
                t.pop('painted_by', None)      # an email address
                dest.write_text(paths(json.dumps(t, separators=(',', ':'))))
            else:
                shutil.copy(st / f, dest)
    shutil.copytree(st / 'vendor/three', OUT / 'static/vendor/three', dirs_exist_ok=True)
    shutil.copy(HERE / 'shim.js', OUT / 'shim.js')


main()
