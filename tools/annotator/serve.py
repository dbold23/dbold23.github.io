#!/usr/bin/env python3
"""Boot the real Shark Scar Annotator on open photos, so record.js can save its answers.

    <annotator venv>/bin/python tools/annotator/serve.py --app ../SharkScarAnnotator \
        --photos <folder of the photos in photos.json> --port 8952

The public demo (demos/sharkscar/) is this app's own front end answering from what this
server said. Nothing here reads the lab's catalog: the database is empty and every
picture is an openly licensed photo listed in photos.json.
"""
import argparse, json, math, os, signal, sqlite3, subprocess, sys, tempfile, threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--app", required=True); ap.add_argument("--photos", required=True)
ap.add_argument("--port", type=int, default=8952)
ap.add_argument("--info", default="/tmp/ssa_demo.json")
A = ap.parse_args()
APP, PHOTOS = Path(A.app).resolve(), Path(A.photos).resolve()
sys.path.insert(0, str(APP))
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"; sys.dont_write_bytecode = True
import cv2, numpy as np                                              # noqa: E402
from scripts.loadtest.harness import Cohort, stack                   # noqa: E402
from annotation import microtask_types as mt, microtask_feed as mf   # noqa: E402
from annotation import label_jobs as lj                              # noqa: E402

TYPES = ["scar_check", "scar_type", "box_check", "copepod_check", "same_shark", "side_check",
         "pose_dot_check", "kp_point", "kp_pick", "fin_match", "ocean_missing", "ocean_check",
         "tail_tap", "tag_behaviour_leopard"]
CFG = {
    "scars": {"pin": {"enabled": True, "match_frame": {"enabled": True, "admins_only": False}},
              "pin_only": {"enabled": True}},
    "reports": {"enabled": False}, "tracks": {"enabled": False},
    "pose": {"guide3d": {"enabled": True}, "frame_hints": {"blind_fraction": 0.0}},
    "ui_trial": {"enabled": True, "admins_only": False},
    "microtasks": {"enabled": True, "gold_rate": 0.0, "training": {"enabled": False},
                   "jobs": {"enabled": True}, "types": {k: {"enabled": True} for k in TYPES}},
}


def photo(tag):
    im = cv2.imread(str(PHOTOS / f"{tag}.jpg"))
    assert im is not None, tag
    return im


def main():
    work = Path(tempfile.mkdtemp(prefix="ssa-demo-src-"))
    db0, media = work / "catalog.db", work / "media"
    media.mkdir()
    subprocess.run([sys.executable, str(APP / "scripts/init_db.py")], cwd=str(APP), check=True, capture_output=True,
                   env=dict(os.environ, CATALOG_DB_PATH=str(db0), PYTHONPATH=str(APP), DISABLE_SYNC_QUEUE="true"))
    cfg = json.loads(json.dumps(CFG)); cfg["microtasks"]["media_roots"] = [str(media)]
    cohort = Cohort(n=2, prefix="demo", domain="example.invalid")
    me = cohort.emails[1]
    rows = {}                                            # task type -> builder rows

    def put(rel, im, q=84):
        p = media / rel; p.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(p), im, [cv2.IMWRITE_JPEG_QUALITY, q]); return rel

    def crop_row(kind, tag, box):
        im = photo(tag); pic, ex = mf.cut_scar_box(im, dict(zip("xywh", box)))
        cb, cs = ex["crop_box"], ex["crop_size"]
        rows[kind] = [{"suggestion_id": f"{kind}_{tag}", "crop": put(f"{kind}/{tag}.jpg", pic),
                       **dict(zip("xywh", box)), "image_w": im.shape[1], "image_h": im.shape[0],
                       **{f"crop_{k}": cb[k] for k in "xywh"}, **{f"crop_img_{k}": cs[k] for k in "wh"}}]

    crop_row("scar_check", "white_shark_right", (885, 545, 500, 190))
    crop_row("scar_type", "hammerhead_scar", (815, 660, 170, 70))
    crop_row("box_check", "hammerhead_scar", (930, 640, 170, 110))
    crop_row("copepod_check", "white_shark_left", (1560, 510, 105, 170))
    crop_row("ocean_check", "hammerheads", (225, 640, 460, 290))
    items = {k: mt.ITEM_BUILDERS[k](v) for k, v in rows.items()}

    items["same_shark"] = mt.pair_items([{"pair_id": "whale", "a": put("pair/a.jpg", photo("whale_shark_a")),
                                          "b": put("pair/b.jpg", photo("whale_shark_b"))}])
    side = photo("white_shark_left"); pic, ex = mf.cut_side(side, None)
    items["side_check"] = [{"item_key": "side", "media": {"image": put("side.jpg", pic)}, "payload": ex}]
    ham = photo("hammerhead_side")
    pic, ex = mf.cut_pose_dot(ham, {"x": 407, "y": 292}, [125, 285, 740, 305])
    items["pose_dot_check"] = [{"item_key": "dot", "media": {"image": put("dot.jpg", pic)},
                                "payload": {**ex, "question": f"Is the dot on {mf.POINT_WORDS['dorsal_fin_tip']}?"}}]

    def kp(tag, name, marks):
        im = photo(tag); put(f"kp/{tag}_0.jpg", im)
        return [{"video_name": tag, "frame": 0, "keypoint": name, "image_w": im.shape[1], "image_h": im.shape[0],
                 "model": m, "x": x, "y": y, "conf": .5} for m, (x, y) in zip("ab", marks)]
    src = "kp/{video}_{frame}.jpg"
    items["kp_point"] = mt.keypoint_items(kp("white_shark_left", "dorsal_fin_tip", [(1610, 365), (1500, 420)]),
                                          image_src=src, kind="point")
    items["kp_pick"] = mt.keypoint_items(kp("leopard_side", "second_dorsal_tip", [(740, 705), (497, 868)]),
                                         image_src=src, kind="pick")

    im = photo("hammerheads"); s = 2048 / 960
    keys = [[int(v * s) for v in b] + ["Hammerhead"] for b in ((432, 100, 294, 110), (252, 286, 202, 200))]
    items["ocean_missing"] = mt.ocean_missing_items(
        [{"id": "ham", "image": put("ocean.jpg", im), "image_w": im.shape[1], "image_h": im.shape[0],
          "key_boxes": json.dumps(keys)}], groups=["Hammerhead", "Bony fish"])

    fins = {"q": ("fin_query", None), "c1": ("fin_a", None), "c2": ("fin_same", None),
            "c3": ("white_shark_left", (1290, 330, 400, 360)), "c4": ("white_shark_right", (460, 350, 330, 320)),
            "c5": ("white_shark_flank", (560, 10, 191, 150))}
    for k, (tag, b) in fins.items():
        im = photo(tag)
        if b: im = im[b[1]:b[1] + b[3], b[0]:b[0] + b[2]]
        f = 640 / im.shape[1]; put(f"fins/{k}.jpg", cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC))
    items["fin_match"] = mt.fin_match_items([{"encounter": "q", "rank": i, "candidate": f"c{i}"} for i in range(1, 6)],
                                            query_src="fins/{query}.jpg", candidate_src="fins/{candidate}.jpg")

    if (PHOTOS / "tail.mp4").exists():
        (media / "tail").mkdir(); (media / "tail/demo__t__0.mp4").write_bytes((PHOTOS / "tail.mp4").read_bytes())
        items["tail_tap"] = mt.tail_tap_items([{"clip": "demo", "track": "t", "seg": "0", "dur_s": 12, "f0": 0}],
                                              clip_src="tail/{clip}__{track}__{seg}.mp4")
    trace = PHOTOS / "trace.jpg"
    items["tag_behaviour_leopard"] = mt.tag_behaviour_items(
        [{"item_key": "trace", "media": {"image": put("trace.jpg", cv2.imread(str(trace)), 92)},
          "payload": {"species": "leopard", "window_s": 8, "context_s": 32}}], species="leopard")

    jobs = {
        "marks": ({"title": "Box every mark", "question": "Drag a box round every mark on the skin.",
                   "marks": ["Scratch", "Bite", "Scrape", "Notch in a fin", "Other"], "custom_marks": True, "notes": True},
                  "white_shark_right"),
        "gills": ({"title": "Trace the gill slits", "lines": True,
                   "marks": [{"label": f"Gill slit {i}", "key": f"gill_{i}", "want": 1,
                              **({"hint": "Closest to the head. Top to bottom, 4 or 5 points"} if i == 1 else {})}
                             for i in range(1, 6)]}, "white_shark_left"),
        "fin": ({"title": "Click the fin base", "question": "Click where the dorsal fin meets the back, front and back.",
                 "clicks": True, "marks": ["Front", "Back"]}, "white_shark_left"),
        "outline": ({"title": "Check the outline", "outline": True}, "hammerhead_side"),
    }
    for k, (spec, tag) in jobs.items():
        d = media / "jobs" / k; (d / "images").mkdir(parents=True)
        im = photo(tag); cv2.imwrite(str(d / "images" / f"{tag}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 86])
        (d / "job.json").write_text(json.dumps({**spec, "people": "everyone"}))
        if k == "outline":
            m = np.zeros(im.shape[:2], np.uint8); g = np.zeros((1, 65)), np.zeros((1, 65))
            cv2.grabCut(im, m, (115, 280, 760, 320), *g, 6, cv2.GC_INIT_WITH_RECT)
            m = ((m == 1) | (m == 3)).astype(np.uint8)
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            n, lab, st, _ = cv2.connectedComponentsWithStats(m)
            m = (lab == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8) * 255
            (d / "outlines").mkdir(); cv2.imwrite(str(d / "outlines" / f"{tag}.png"), np.dstack([m] * 4))
            (d / "items.csv").write_text(f"id,image,outline\n{tag},{tag}.jpg,{tag}.png\n")
        items[f"job_{k}"] = lj.build_items(d, outline=bool(spec.get("outline")))

    stop = threading.Event()
    for s_ in (signal.SIGTERM, signal.SIGINT): signal.signal(s_, lambda *_: stop.set())
    with stack(cohort=cohort, config=cfg, workers=1, threads=8, source_db=db0, seed_db=False, port=A.port) as st:
        con = sqlite3.connect(str(st.db_path))
        for t, its in items.items():
            for it in its:
                con.execute("INSERT INTO microtask_items (task_type,item_key,media_json,payload_json,is_practice,batch,"
                            "created_at,updated_at) VALUES (?,?,?,?,0,'demo',datetime('now'),datetime('now'))",
                            (t, it["item_key"], json.dumps(it["media"]), json.dumps(it["payload"])))
        for n, v in enumerate(json.loads((HERE / "items.json").read_text())):
            im = photo(v["photo"]); cv2.imwrite(str(st.video_dir / v["name"]), im, [cv2.IMWRITE_JPEG_QUALITY, 86])
            notes = {"frame_id": v["id"], "relabel_tag": "open", **({"pose_schema": v["schema"]} if v.get("schema") else {}),
                     **({"task": "scars"} if v.get("task") == "scars" else {})}
            con.execute("INSERT INTO videos (id,encounter_code,video_name,video_path,site,notes,added_by,status,media_type) "
                        "VALUES (?,?,?,?,?,?,?,?,?)", (v["id"], v["code"], v["name"], f"tmp_videos/{v['name']}", "",
                                                       json.dumps(notes), "demo", "assigned", "image"))
            con.execute("INSERT INTO assignments (video_id,annotator_email,assigned_by,status,priority) VALUES (?,?,?,?,?)",
                        (v["id"], me, cohort.admin_email, "assigned", 1))
        con.commit(); con.close()
        Path(A.info).write_text(json.dumps({"base": st.base_url, "me": me, "token": cohort.token(me),
                                            "items": {k: len(v) for k, v in items.items()}}))
        print("@@READY@@", st.base_url, flush=True)
        while not stop.wait(1):
            if not st.alive(): print(st.tail_log(80)); return 1


sys.exit(main())
