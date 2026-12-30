"""Stage 4.1: the harvest. Every 10-minute image of the chosen days -> the sensitive detector's new alerts, each with
the image patches around it, for the deep learning reviewer (research/14_stage4_plan.md, steps 4.1-4.2).

Per Argentine day (03:00 to 03:00 UTC, plus 1 hour before as warm-up), one worker goes through the images in order:
  1. reads and scores them exactly like the all-day factory (pipeline/s3_2_allday.py: same reader, candidates and
     E13), then adds the v3 inputs and scores the candidates with W02 (same as pipeline/s3_5_train.py score_days);
  2. applies the detector setting of tree_final.json: W02 raw > 0.5, rule "fast" (src/fires/alerts.py);
  3. a kept pixel is "new" if no kept pixel fell within 5 km in the 24 h before, on the same day (the scorecard also
     looks at the day before, so this keeps a few more alerts than it: never fewer);
  4. for each group of touching new pixels, saves a patch of PATCH x PATCH pixels around its strongest pixel, from
     the 7 images up to the alert (60 minutes): bands 6, 7, 14, 15 (stored units, src/fires/goes2.py) and NOAA's mask.
Out in stage2/harvest/:
  <date>.parquet       candidate pixels with W02 > -2 or a NOAA fire code: scan, row, col, lat, lon, every input,
                       E13 and W02 (the exact new events and labels are made from these in step 4.2)
  <date>_cloud.npz     NOAA's cloud mask per image (packed bits), as in the factory
  <date>_patch.npz     bands (N, 7, 4, P, P) uint16, fdc (N, 7, P, P) int16, ok (N, 7) image present, and per alert
                       ts, row, col, lat, lon, score, n_px
  <date>_after.npz     the same places 10 and 20 minutes AFTER the alert (added 2026-12-24, so that a reviewer may look
                       again): bands (N, 2, 4, P, P), fdc (N, 2, P, P), ok (N, 2), same order as _patch.npz
  <date>.json          log; written last = finished
Development days also check that W02 here equals W02 in the Stage 3 scores (dev_v3c), if those are attached.

Run:  python -X utf8 pipeline/s4_1_harvest.py --run train00 | --dates 2024-02-21 --e13 path --w02 path
          [--workers 6] [--max_images N] [--report out.json]
"""
import argparse
import glob
import hashlib
import json
import os
import sys
import time
import traceback
from collections import deque
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import binary_dilation, find_objects, label as nd_label

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import s3_2_allday as F  # noqa: E402
from fires import alerts, features2, features3  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

S2 = DATA / "stage2"
OUT = S2 / "harvest"
TREE = json.loads((RESULTS / "stage3" / "tree_final.json").read_text(encoding="utf-8"))
THR = TREE["detector_setting_for_stage4"]["threshold_raw"]
RULE = TREE["detector_setting_for_stage4"]["rule"]
PATCH, FRAMES, WARM = 48, 7, 3600
AFTER = 2                          # images kept after the alert
BANDS = ("c06", "c07", "c14", "c15")
THREADS = 1                        # per worker, for the trees; the scores don't change with it
_w = {}


def _setup(e13, w02):
    F._setup([("E13", e13)])
    if not _w:
        import lightgbm as lgb
        m = lgb.Booster(model_file=w02)
        feats = m.feature_name()
        _w.update(model=m, feats=feats, groups=[g for g, f in features3.GROUPS.items() if set(f) & set(feats)],
                  arg=np.load(S2 / "masks_s3.npz")["arg"])


def patch(buf, ts, r, c, frames=FRAMES):
    """That many images, 10 minutes apart, the last one at ts; missing images are zeros with ok False."""
    h = PATCH // 2
    H, W = F._c["keep"].shape
    rs, cs = slice(max(r - h, 0), min(r + h, H)), slice(max(c - h, 0), min(c + h, W))
    dst = (slice(rs.start - (r - h), rs.stop - (r - h)), slice(cs.start - (c - h), cs.stop - (c - h)))
    b = np.zeros((frames, len(BANDS), PATCH, PATCH), "uint16")
    f = np.zeros((frames, PATCH, PATCH), "int16")
    ok = np.zeros(frames, bool)
    for t, z in buf:
        k = frames - 1 - int(round((ts - t) / 600))
        if 0 <= k < frames and abs((ts - t) - 600 * (frames - 1 - k)) <= 120:
            for j, n in enumerate(BANDS):
                b[k, j][dst] = z[n][rs, cs]
            f[k][dst] = z["fdc"][rs, cs]
            ok[k] = True
    return b, f, ok


class After:
    """Collects the images after each alert, one image at a time."""

    def __init__(self):
        self.wait, self.got = [], []        # waiting: (position, ts, row, col); got: [bands, fdc, ok] per alert

    def add(self, ts, r, c):
        self.wait.append((len(self.got), ts, r, c))
        self.got.append([np.zeros((AFTER, len(BANDS), PATCH, PATCH), "uint16"),
                         np.zeros((AFTER, PATCH, PATCH), "int16"), np.zeros(AFTER, bool)])

    def image(self, t, z):
        self.wait = [w for w in self.wait if t - w[1] <= 600 * AFTER + 120]
        for i, ts, r, c in self.wait:
            k = int(round((t - ts) / 600)) - 1
            if 0 <= k < AFTER and abs((t - ts) - 600 * (k + 1)) <= 120:
                b, f, ok = patch([(t, z)], t, r, c, 1)
                self.got[i][0][k], self.got[i][1][k], self.got[i][2][k] = b[0], f[0], ok[0]

    def arrays(self):
        return {k: np.array([g[j] for g in self.got]) for j, k in enumerate(("bands", "fdc", "ok"))}


def day(date, e13, w02, max_images=None):
    t0 = time.time()
    info = {"date": date, "skipped": []}
    try:
        _setup(e13, w02)
        shape = F._c["keep"].shape
        start = (pd.Timestamp(date) + pd.Timedelta(hours=3)).to_pydatetime()
        end = start + timedelta(days=1)
        scans = F.scans_between(start - timedelta(seconds=WARM), end + timedelta(minutes=10 * AFTER + 5))
        n_day = min(sum(s < end for s in scans), max_images or 10**9)
        scans, tail = scans[:n_day], scans[n_day:n_day + AFTER]     # tail: only seen as "after" images, never scored
        after = After()
        info["available"] = sum(s >= start for s in scans)
        hist, buf, frames, clouds, done = {}, deque(maxlen=FRAMES), [], [], []
        prev = []                                         # (ts, widened alarm map) of the 2 images before
        last = np.full(shape, -10**12, "int64")           # last kept-pixel time per pixel, this day
        P = alerts.LINK_PX
        pats = {k: [] for k in ("bands", "fdc", "ok", "ts", "row", "col", "lat", "lon", "score", "n_px")}
        with ThreadPoolExecutor(5) as th:
            def old(s, m):
                want = s - timedelta(minutes=m)
                near = [x for x in hist if abs((x - want).total_seconds()) <= 90]
                if near:
                    return hist[min(near, key=lambda x: abs(x - want))]
                r = [th.submit(F._read, "ABI-L1b-RadF", want, b) for b in ("C07", "C14")]
                return tuple(f.result() for f in r)
            for s in scans:
                try:
                    jobs = {b: th.submit(F._read, "ABI-L1b-RadF", s, b) for b in ("C06", "C07", "C14", "C15")}
                    jobs["fdc"] = th.submit(F._read, "ABI-L2-FDCF", s, None)
                    got = {b: f.result() for b, f in jobs.items()}
                    if got["C07"] is not None and got["C14"] is not None:
                        hist[s] = (got["C07"], got["C14"])
                    h10, h20 = old(s, 10), old(s, 20)
                    miss = [b for b, v in got.items() if v is None]
                    miss += [f"m{m}" for m, v in ((10, h10), (20, h20)) if v[0] is None or v[1] is None]
                    if miss:
                        info["skipped"].append([str(s), "missing " + ",".join(miss)])
                        continue
                    z = {"c06": got["C06"], "c07": got["C07"], "c14": got["C14"], "c15": got["C15"],
                         "c07_m10": h10[0], "c14_m10": h10[1], "c07_m20": h20[0], "c14_m20": h20[1],
                         "fdc": got["fdc"][0], "fdc_power": got["fdc"][1]}
                    g = F.score_image(s, z, threads=THREADS)
                    g = features3.add(g, pd.Timestamp(s) + pd.Timedelta(minutes=7), _w["groups"])
                    g["W02"] = _w["model"].predict(g[_w["feats"]].values.astype("float32"),
                                                   raw_score=True, num_threads=THREADS).astype("float32")
                    g = g[(g[["E13", "W02"]] > -2).any(axis=1) | (g.fdc_fire > 0)]
                    frames.append(g)
                    clouds.append(np.packbits(z["fdc"] >= features2.FDC_CLOUD_MIN))
                    done.append(s)
                    buf.append((pd.Timestamp(s).timestamp(), {k: z[k] for k in (*BANDS, "fdc")}))
                    after.image(*buf[-1])
                    # detector: alarms, the rule, new alerts
                    ts = int(pd.Timestamp(s).timestamp())
                    a = g[g.W02 > THR]
                    r, c, sc = a.row.values.astype(int), a["col"].values.astype(int), a.W02.values
                    prev = [(t, m) for t, m in prev if ts - t <= 1290]
                    kept = np.zeros(len(a), bool)
                    for _, m in prev:
                        kept |= m[r, c]
                    if RULE == "fast":
                        kept |= sc > THR + alerts.FAST_EXTRA
                    am = np.zeros(shape, bool)
                    am[r, c] = True
                    prev.append((ts, binary_dilation(am, np.ones((3, 3), bool))))
                    kr, kc, ks = r[kept], c[kept], sc[kept]
                    lat, lon = F._c["lat"], F._c["lon"]
                    new = np.zeros(len(kr), bool)
                    for i, (y, x) in enumerate(zip(kr, kc)):
                        w = (slice(max(y - P, 0), y + P + 1), slice(max(x - P, 0), x + P + 1))
                        rec = last[w] > ts - alerts.NEW_S
                        new[i] = not (rec.any() and (alerts.km(lat[y, x], lon[y, x], lat[w][rec], lon[w][rec])
                                                     <= alerts.NEW_KM).any())
                    last[kr, kc] = ts
                    if s >= start and new.any():
                        nm = np.zeros(shape, "float32")
                        nm[kr[new], kc[new]] = ks[new]
                        lab, _ = nd_label(nm > 0, np.ones((3, 3), bool))
                        for j, box in enumerate(find_objects(lab), 1):
                            yy, xx = np.nonzero(lab[box] == j)
                            yy, xx = yy + box[0].start, xx + box[1].start
                            k = int(np.argmax(nm[yy, xx]))
                            y, x = int(yy[k]), int(xx[k])
                            b, f, ok = patch(buf, ts, y, x)
                            for key, v in (("bands", b), ("fdc", f), ("ok", ok), ("ts", ts), ("row", y), ("col", x),
                                           ("lat", lat[y, x]), ("lon", lon[y, x]), ("score", nm[y, x]),
                                           ("n_px", len(yy))):
                                pats[key].append(v)
                            after.add(ts, y, x)
                except Exception as e:
                    info["skipped"].append([str(s), f"error {e!r}"])
                for x in [x for x in hist if x < s - timedelta(minutes=25)]:
                    del hist[x]
            for s in tail:
                try:
                    jobs = {k: th.submit(F._read, "ABI-L1b-RadF", s, k.upper()) for k in BANDS}
                    jobs["fdc"] = th.submit(F._read, "ABI-L2-FDCF", s, None)
                    got = {k: f.result() for k, f in jobs.items()}
                    if all(v is not None for v in got.values()):
                        after.image(pd.Timestamp(s).timestamp(), {**got, "fdc": got["fdc"][0]})
                except Exception as e:
                    info["tail_error"] = f"{s} {e!r}"
        df = pd.concat(frames, ignore_index=True)
        df.to_parquet(OUT / f"{date}.parquet", index=False)
        np.savez_compressed(OUT / f"{date}_cloud.npz", cloud=np.stack(clouds),
                            scan=np.array([np.datetime64(s) for s in done]), shape=np.array(shape))
        np.savez_compressed(OUT / f"{date}_patch.npz", **{k: np.array(v) for k, v in pats.items()})
        x = after.arrays()
        np.savez_compressed(OUT / f"{date}_after.npz", **x)
        info["after_present"] = round(float(x["ok"].mean()), 4) if len(x["ok"]) else None
        info.update(done=sum(s >= start for s in done), images_with_errors=sum("error" in m for _, m in info["skipped"]), rows=len(df), alerts=len(pats["ts"]), status="ok",
                    in_arg=int(_w["arg"][np.array(pats["row"], int), np.array(pats["col"], int)].sum())
                    if pats["ts"] else 0)
    except Exception as e:
        info.update(status=f"error: {e!r}", trace=traceback.format_exc(limit=5))
    info["seconds"] = round(time.time() - t0, 1)
    if info["status"] == "ok":
        (OUT / f"{date}.json").write_text(json.dumps(info), encoding="utf-8")
    return info


def check_dev(dates):
    """W02 here vs W02 in the Stage 3 development scores (dev_v3c), on the same pixels and images."""
    out = {}
    for d in dates:
        ref = sorted(glob.glob(f"/kaggle/input/**/dev_v3c/{d}_*.parquet", recursive=True))
        if not ref or not (OUT / f"{d}.parquet").exists():
            continue
        R = pd.concat([pd.read_parquet(p, columns=["scan", "row", "col", "W02"]) for p in ref])
        H = pd.read_parquet(OUT / f"{d}.parquet", columns=["scan", "row", "col", "W02"])
        # the Stage 3 files also keep pixels only W01 or W03 scored above -2: the harvest drops those on purpose
        R = R[R.scan.isin(H.scan.unique()) & (R.W02 > -2)]
        m = R.merge(H, on=["scan", "row", "col"], how="left", suffixes=("_ref", ""))
        diff = (m.W02 - m.W02_ref).abs()
        out[d] = {"ref_rows": len(R), "missing_here": int(m.W02.isna().sum()), "max_abs_diff": float(diff.max()),
                  "share_equal_1e-4": float((diff <= 1e-4).mean())}
    return out


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="")
    ap.add_argument("--dates", default="")
    ap.add_argument("--e13", required=True)
    ap.add_argument("--w02", required=True, help="path or glob")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--max_images", type=int)
    ap.add_argument("--report", default=str(RESULTS / "stage4" / "harvest_report.json"))
    a = ap.parse_args()
    w02 = sorted(glob.glob(a.w02, recursive=True))[0]
    if sha(w02) != TREE["sha256"]:
        sys.exit(f"W02 fingerprint differs: {w02}")
    D = pd.read_csv(RESULTS / "stage4" / "harvest_days.csv")
    dates = [d for d in a.dates.split(",") if d] or list(D[D.run == a.run].date)
    if not dates:
        sys.exit("no days: give --run or --dates")
    if any(pd.Timestamp(d) >= pd.Timestamp("2025-07-01") for d in dates):
        sys.exit("locked days: not in this step (opening 3 gets its own job)")
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [d for d in dates if not (OUT / f"{d}.json").exists()]
    print(f"{len(todo)} days, detector W02 > {THR} rule {RULE}, cpu {os.cpu_count()}", flush=True)
    t0, infos = time.time(), []
    with ProcessPoolExecutor(min(a.workers, len(todo))) as ex:
        futs = [ex.submit(day, d, a.e13, w02, a.max_images) for d in todo]
        for fu in as_completed(futs):
            x = fu.result()
            infos.append(x)
            print(f"{x['date']} {x['status']} images {x.get('done')}/{x.get('available')} rows {x.get('rows')} "
                  f"alerts {x.get('alerts')} skipped {len(x['skipped'])} {x['seconds']} s", flush=True)
    wall = time.time() - t0
    done, avail = (sum(x.get(k) or 0 for x in infos) for k in ("done", "available"))
    rep = {"dates": dates, "w02_sha256": TREE["sha256"], "detector": {"thr": THR, "rule": RULE},
           "failed": [x for x in infos if x["status"] != "ok"], "images_available": avail, "images_done": done,
           "share_done": round(done / avail, 4) if avail else None,
           "days_below_95": [x["date"] for x in infos if x.get("available") and x.get("done", 0) / x["available"] < 0.95],
           "images_with_errors": sum(x.get("images_with_errors") or 0 for x in infos),     # must be 0
           "after_present": {x["date"]: x.get("after_present") for x in infos},
           "alerts": sum(x.get("alerts") or 0 for x in infos), "wall_s": round(wall, 1),
           "images_per_hour": round(done / wall * 3600, 1) if wall else None,
           "mb": round(sum(p.stat().st_size for p in OUT.glob("*")) / 1e6, 1),
           "check_dev": check_dev(dates), "detail": infos}
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k != "detail"}, indent=1, default=str))
    if rep["failed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
