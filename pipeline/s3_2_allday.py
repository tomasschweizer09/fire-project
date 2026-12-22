"""Stage 3.2: the all-day factory. Every 10-minute GOES image of the chosen days -> scored candidate pixels.

Works like the pass factory (pipeline/s2_7_factory.py; same reader, same storage rounding, same features), with two
differences: it goes through ALL images of a day, not only those at VIIRS overpasses, and each image is downloaded
once and reused as the "10 and 20 minutes earlier" image of the next two (5 files per image instead of 9).

Days are Argentine days (03:00 to 03:00 UTC) from results/stage3/days.csv. Each day is cut into 3-hour chunks, worked
on in parallel. Per chunk it writes to stage2/allday/:
  <date>_<k>.parquet   one row per candidate pixel: scan (image start, UTC), row, col, lat, lon, every feature, and one
                       raw score per model. Candidates: any model score >= FLOOR, any NOAA fire code, or an
                       anomaly a = max(t7_anom, d_anom, dd_10_anom) >= MIN_A.
  <date>_<k>.npz       per image: NOAA's cloud mask (needed to say "clear and no fire" or "can't tell"), packed bits.
  <date>_<k>.json      log: images expected, done, skipped and why. Written last = finished.

Test days are locked: they need --opening "<text in results/model_v2/test_openings.md>".

Run:  python -X utf8 pipeline/s3_2_allday.py --blocks dev00,dev01 | --dates 2024-01-17
          --models E13=lgb:path [--workers 4] [--hours 3] [--max_chunks N] [--report out.json]
"""
import argparse
import json
import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from fires import features2, goes, goes2  # noqa: E402
from fires.config import DATA, REGION_BOX, RESULTS  # noqa: E402

S2 = DATA / "stage2"
OUT = S2 / "allday"
FLOOR = -4.0
MIN_A = 6.0
_c = {}


def _setup(models):
    if _c:
        return
    import lightgbm as lgb
    gz = np.load(S2 / "grid.npz")
    c = {"grid": goes.Grid.from_saved(*gz["proj"], gz["x"], gz["y"]),
         "win": (tuple(int(v) for v in gz["rows"]), tuple(int(v) for v in gz["cols"])),
         "lat": gz["lat"], "lon": gz["lon"], "keep": np.load(S2 / "keep_mask.npz")["keep"], "models": []}
    for name, path in models:
        m = lgb.Booster(model_file=path)
        c["models"].append((name, m, m.feature_name()))
    _c.update(c)


def _read(prod, start, band):
    """One channel of one image, rounded and masked exactly like a stored cube (src/fires/cube.py). Retries twice."""
    for attempt in range(3):
        try:
            hit = goes2.nearest_scan(prod, start, band, max_gap_s=90)
            if hit is None:
                return None
            arr, _, info = goes2.read_window(hit[1], REGION_BOX, "Rad" if band else "Mask", _c["grid"])
            break
        except Exception:
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))
    if (info["rows"], info["cols"]) != _c["win"]:
        raise ValueError("window differs")
    keep = _c["keep"]
    mask = lambda a: np.where(keep, a, 0).astype(a.dtype)  # noqa: E731
    if band == "C06":
        return mask(goes2.refl_to_u16(arr))
    if band:
        return mask(goes2.bt_to_u16(arr))
    return (mask(np.where(np.isfinite(arr), arr, -1).astype("int16")),
            mask(np.nan_to_num(info["power"], nan=0.0).astype("float16")))


def scans_between(a, b):
    """Start times of all Full Disk band 7 images in [a, b)."""
    out = []
    h = a.replace(minute=0, second=0, microsecond=0)
    while h < b:
        out += [s for s, _ in goes2.list_scans("ABI-L1b-RadF", h, "C07") if a <= s < b]
        h += timedelta(hours=1)
    return sorted(set(out))


def chunk(date, k, hours, models):
    t0 = time.time()
    tag = f"{date}_{k}"
    info = {"chunk": tag, "expected": hours * 6, "skipped": []}
    try:
        _setup(models)
        a = (pd.Timestamp(date) + pd.Timedelta(hours=3 + k * hours)).to_pydatetime()
        scans = scans_between(a, a + timedelta(hours=hours))
        info["available"] = len(scans)
        hist, frames, clouds, done = {}, [], [], []
        with ThreadPoolExecutor(5) as th:
            def old(s, m):   # bands 7 and 14, m minutes before image s (from memory if already read)
                want = s - timedelta(minutes=m)
                near = [x for x in hist if abs((x - want).total_seconds()) <= 90]
                if near:
                    return hist[min(near, key=lambda x: abs(x - want))]
                r = [th.submit(_read, "ABI-L1b-RadF", want, b) for b in ("C07", "C14")]
                return tuple(f.result() for f in r)
            for s in scans:
                try:
                    jobs = {b: th.submit(_read, "ABI-L1b-RadF", s, b) for b in ("C06", "C07", "C14", "C15")}
                    jobs["fdc"] = th.submit(_read, "ABI-L2-FDCF", s, None)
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
                    frames.append(score_image(s, z))
                    clouds.append(np.packbits(z["fdc"] >= features2.FDC_CLOUD_MIN))
                    done.append(s)
                except Exception as e:
                    info["skipped"].append([str(s), f"error {e!r}"])
                for x in [x for x in hist if x < s - timedelta(minutes=25)]:
                    del hist[x]
        if frames:
            df = pd.concat(frames, ignore_index=True)
            df.to_parquet(OUT / f"{tag}.parquet", index=False)
            np.savez_compressed(OUT / f"{tag}.npz", cloud=np.stack(clouds),
                                scan=np.array([np.datetime64(s) for s in done]), shape=np.array(_c["keep"].shape))
            info["rows"] = len(df)
        info["done"] = len(done)
        info["status"] = "ok"
    except Exception as e:
        info.update(status=f"error: {e!r}", trace=traceback.format_exc(limit=4))
    info["seconds"] = round(time.time() - t0, 1)
    if info["status"] == "ok":
        (OUT / f"{tag}.json").write_text(json.dumps(info), encoding="utf-8")
    return info


def score_image(s, z, threads=1):
    lat, lon = _c["lat"], _c["lon"]
    sza = goes.solar_zenith(np.nan_to_num(lat), np.nan_to_num(lon), s + timedelta(minutes=7))
    f, valid = features2.compute(z, sza, _c["keep"])
    rr, cc = np.nonzero(valid)
    a = np.maximum(np.maximum(f["t7_anom"], f["d_anom"]), f["dd_10_anom"])[rr, cc]
    cand = (a >= MIN_A) | (f["fdc_fire"][rr, cc] > 0)
    scores = {}
    for name, m, feats in _c["models"]:
        X = np.stack([f[k][rr, cc] for k in feats], -1)
        scores[name] = m.predict(X, raw_score=True, num_threads=threads).astype("float32")
        cand |= scores[name] >= FLOOR
    r, c = rr[cand], cc[cand]
    d = {"scan": np.full(len(r), np.datetime64(s, "us")), "row": r.astype("int16"), "col": c.astype("int16"),
         "lat": lat[r, c], "lon": lon[r, c]}
    for k in features2.ALL:
        d[k] = f[k][r, c]
    for name, v in scores.items():
        d[name] = v[cand]
    return pd.DataFrame(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks", default="")
    ap.add_argument("--dates", default="")
    ap.add_argument("--models", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--hours", type=int, default=3)
    ap.add_argument("--max_chunks", type=int)
    ap.add_argument("--opening", default="")
    ap.add_argument("--report", default=str(RESULTS / "stage3" / "allday_report.json"))
    a = ap.parse_args()
    D = pd.read_csv(RESULTS / "stage3" / "days.csv")
    dates = [d for d in a.dates.split(",") if d] or list(D[D.block.isin(a.blocks.split(","))].date)
    if not dates:
        sys.exit("no days: give --blocks or --dates")
    if any(pd.Timestamp(d) >= pd.Timestamp("2025-07-01") for d in dates):
        log = RESULTS / "model_v2" / "test_openings.md"
        if not a.opening or a.opening not in log.read_text(encoding="utf-8"):
            sys.exit("locked days: log this opening in test_openings.md and pass --opening")
    models = [(m.split("=", 1)[0], m.split("=", 1)[1].split(":", 1)[1]) for m in a.models.split(",")]
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [(d, k) for d in dates for k in range(24 // a.hours) if not (OUT / f"{d}_{k}.json").exists()][:a.max_chunks]
    print(f"{len(dates)} days, {len(todo)} chunks, cpu {os.cpu_count()}", flush=True)
    t0, infos = time.time(), []
    with ProcessPoolExecutor(a.workers) as ex:
        futs = [ex.submit(chunk, d, k, a.hours, models) for d, k in todo]
        for i, fu in enumerate(as_completed(futs), 1):
            x = fu.result()
            infos.append(x)
            print(f"[{i}/{len(todo)}] {x['chunk']} {x['status']} images {x.get('done')}/{x.get('available')} "
                  f"rows {x.get('rows')} skipped {len(x['skipped'])} {x['seconds']} s", flush=True)
    wall = time.time() - t0
    done, avail = (sum(x.get(k) or 0 for x in infos) for k in ("done", "available"))
    rep = {"dates": dates, "chunks": len(todo), "chunks_failed": [x for x in infos if x["status"] != "ok"],
           "images_expected": sum(x["expected"] for x in infos), "images_available": avail, "images_done": done,
           "share_done": round(done / avail, 4) if avail else None, "wall_s": round(wall, 1),
           "images_per_hour": round(done / wall * 3600, 1) if wall else None,
           "mb": round(sum(p.stat().st_size for p in OUT.glob("*")) / 1e6, 1), "detail": infos}
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k != "detail"}, indent=1, default=str))
    if rep["chunks_failed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
