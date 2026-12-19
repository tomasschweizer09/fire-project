"""Stage 3.4: build pixel tables for the new training images (results/stage3/train_images.csv), straight from NOAA.

Same tables as stage 2 (pipeline/s2_4_tables.py: same features, sampling and weights); only the labels differ.
  terra   fire = Terra MODIS points (type 0, confidence >= 30) of that overpass; "looked at" = inside Terra's swath,
          within 5 minutes of the GOES image. Low-confidence and static points: ignored, as for VIIRS.
  off     images at hours no satellite labels: every pixel is "no fire".
In both, a pixel is LEFT OUT when it isn't a labelled fire but any VIIRS or MODIS point (any type or confidence) fell
within 2 pixels (~5 km) of it in the 24 hours before or after: there we can't say "no fire". A hot-looking pixel with
no satellite fire point for 24 hours on both sides is kept as "no fire": these are the false alarms v3 must unlearn.

Run:  python -X utf8 pipeline/s3_4_tables.py [--batch k/n] [--first N] [--workers 4] [--report out.json]
Writes stage2/tables_s3/<pass_id>.parquet.
"""
import argparse
import json
import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import binary_dilation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
from fires import cube, goes, labels2, orbit  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402
import s2_4_tables as T  # noqa: E402

S2 = DATA / "stage2"
OUT = S2 / "tables_s3"
TERRA_OBS_KM = 1100.0     # a bit inside the 1,165 km half swath
H24 = pd.Timedelta(hours=24)
H12 = pd.Timedelta(hours=12)
NOAA_STRICT = 3.5     # fdc_fire level 4 = codes 10, 11, 30, 31
_c = {}


def _setup():
    if not _c:
        gz = np.load(S2 / "grid.npz")
        _c["cube"] = {"grid": goes.Grid.from_saved(*gz["proj"], gz["x"], gz["y"]),
                      "window": (tuple(int(v) for v in gz["rows"]), tuple(int(v) for v in gz["cols"])),
                      "keep": np.load(S2 / "keep_mask.npz")["keep"]}
        _c["lat"], _c["lon"] = gz["lat"], gz["lon"]


def labels(row, own, around, scan_start):
    g, win, keep = _c["cube"]["grid"], _c["cube"]["window"], _c["cube"]["keep"]
    if row["kind"] == "terra":   # "off" and "off2" (round 2) are both unlabelled hours
        p = pd.Series({k: row[k] for k in ("t_node_s", "ltan", "day")})
        lab = labels2.pass_labels(own, p, g, win, _c["lat"], _c["lon"], keep, scan_start, orbit.TERRA, TERRA_OBS_KM)
    else:
        z = np.zeros(keep.shape)
        lab = {"label": z.astype("uint8"), "ignore": z > 0, "observed": keep & np.isfinite(_c["lat"]),
               "n_viirs": z.astype("int16"), "frp_viirs": z.astype("float32"), "points_good": 0,
               "points_good_observed": 0}
    r, c = g.rowcol(around.lon.values, around.lat.values)
    r, c = r - win[0][0], c - win[1][0]
    ok = (r >= 0) & (r < keep.shape[0]) & (c >= 0) & (c < keep.shape[1])
    m = np.zeros(keep.shape, bool)
    m[r[ok], c[ok]] = True
    lab["observed"] = lab["observed"] & ~(binary_dilation(m, np.ones((5, 5), bool)) & (lab["label"] == 0))
    return lab


def off_fires(row, around):
    """Stage 3.8 (fix of v3's blind hours): in an unlabelled-hour image, a pixel is a FIRE when NOAA strict flags it
    and a VIIRS or MODIS point fell within 2 pixels of it in the 12 h before or after. Gives the model fires at hours
    where no satellite passes; without them it learned "no fire at these hours"."""
    g, win, keep = _c["cube"]["grid"], _c["cube"]["window"], _c["cube"]["keep"]
    t = pd.Timestamp(row["t_med"])
    a = around[(around.t >= t - H12) & (around.t <= t + H12)]
    r, c = g.rowcol(a.lon.values, a.lat.values)
    r, c = r - win[0][0], c - win[1][0]
    ok = (r >= 0) & (r < keep.shape[0]) & (c >= 0) & (c < keep.shape[1])
    m = np.zeros(keep.shape, bool)
    m[r[ok], c[ok]] = True
    near = binary_dilation(m, np.ones((5, 5), bool))

    def post(lab, f):
        pos = near & (np.nan_to_num(f["fdc_fire"]) > NOAA_STRICT) & keep
        lab["label"] = np.where(pos, 1, lab["label"]).astype("uint8")
        lab["observed"] = lab["observed"] | pos
        return lab
    return post


def work(row, own, around, off_pos=False, out=None):
    global OUT
    OUT = out or OUT
    t0, pid = time.time(), row["pass_id"]
    info = {"pass_id": pid, "kind": row["kind"]}
    try:
        _setup()
        T.OUT = OUT
        c = cube.build(pid, row["t_med"], row["lat_med"], row["lon_med"], S2 / "cubes", _c["cube"])
        info["status"] = c["status"]
        if c["status"] == "ok":
            day = bool(row["day"]) if row["kind"] == "terra" else 7 <= (pd.Timestamp(row["t_med"]).hour - 3) % 24 < 19
            post = off_fires(row, around) if off_pos and row["kind"].startswith("off") else None
            info.update(T.build_table(pid, None, lambda s: labels(row, own, around, s), day, post))
    except Exception as e:
        info.update(status=f"error: {e!r}", trace=traceback.format_exc(limit=4))
    finally:
        for ext in (".npz", ".json"):
            (S2 / "cubes" / f"{pid}{ext}").unlink(missing_ok=True)
    info["seconds"] = round(time.time() - t0, 1)
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch")
    ap.add_argument("--first", type=int)
    ap.add_argument("--images", default="train_images.csv", help="list in results/stage3")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--off_pos", action="store_true", help="stage 3.8: NOAA-strict fires confirmed by VIIRS/MODIS within 12 h count as fires in unlabelled-hour images")
    ap.add_argument("--out_dir", default="tables_s3", help="folder in stage2")
    ap.add_argument("--report", default=str(RESULTS / "stage3" / "tables_s3_report.json"))
    a = ap.parse_args()
    global OUT
    OUT = S2 / a.out_dir
    for d in (OUT, S2 / "cubes"):
        d.mkdir(parents=True, exist_ok=True)
    S = pd.read_csv(RESULTS / "stage3" / a.images, parse_dates=["t_med"])
    if a.batch:
        k, n = (int(v) for v in a.batch.split("/"))
        S = S.iloc[k::n]
    S = S.head(a.first) if a.first else S
    S = S[[not (OUT / f"{p}.parquet").exists() for p in S.pass_id]]
    M = pd.read_parquet(S2 / "modis_points.parquet", filters=[("t", "<", pd.Timestamp("2024-01-05"))])
    M["confidence"] = np.where(M.confidence >= 30, "n", "l")
    V = pd.read_parquet(S2 / "viirs_points.parquet", columns=["lat", "lon", "t"],
                        filters=[("t", "<", pd.Timestamp("2024-01-05"))])
    A = pd.concat([M[["lat", "lon", "t"]], V], ignore_index=True).sort_values("t", ignore_index=True)
    t = A.t.values
    own = {k: g for k, g in M[M.sat == "Terra"].groupby("pass_id")}
    print(f"{len(S)} tables to build, cpu {os.cpu_count()}", flush=True)
    t0, infos = time.time(), []
    with ProcessPoolExecutor(a.workers) as ex:
        futs = []
        for r in S.to_dict("records"):
            i, j = np.searchsorted(t, [np.datetime64(r["t_med"] - H24), np.datetime64(r["t_med"] + H24)])
            futs.append(ex.submit(work, r, own.get(r["pass_id"]), A.iloc[i:j], a.off_pos, OUT))
        for n, fu in enumerate(as_completed(futs), 1):
            x = fu.result()
            infos.append(x)
            print(f"[{n}/{len(futs)}] {x['pass_id']} {x['status']} rows={x.get('rows')} fire_px={x.get('fire_px')} "
                  f"use_px={x.get('use_px')} {x['seconds']} s", flush=True)
    ok = [x for x in infos if x["status"] == "ok"]
    rep = {"asked": len(infos), "ok": len(ok), "failed": [(x["pass_id"], x["status"]) for x in infos if x["status"] != "ok"],
           "fire_px": {k: sum(x["fire_px"] for x in ok if x["kind"] == k) for k in ("terra", "off", "off2")},
           "wall_s": round(time.time() - t0), "detail": infos}
    Path(a.report).write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k != "detail"}, indent=1))


if __name__ == "__main__":
    main()
