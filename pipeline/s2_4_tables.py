"""Stage 2.3/2.4: turn each GOES cube into a table of pixel rows with labels, features and weights.

Per pass (only pixels VIIRS observed within ±5 min, see src/fires/labels2.py), each observed pixel is kept with a
probability p and gets weight w = 1/p ("importance sampling"):
  - p = 1 for every pixel within 2 pixels of a VIIRS fire and every NOAA FDC fire pixel;
  - otherwise p depends on a = max(t7_anom, d_anom, dd_10_anom), how fire-like the pixel looks:
    p = 1 if a >= 10 K, 0.2 if a >= 6 K, 0.04 if a >= 4 K, else 0.004.
With these weights the table stands for the whole observed image, so false alarms are counted for the whole image
(src/fires/scoring2.py) without bias; only the noise of the estimate grows. Step 2.4 checks it on full images.
(First version kept every pixel with an anomaly > 2 K: 15-18% of all pixels, ~220 million rows. Too big for 8 GB.)

Pixels next to an "ignore" pixel (low-confidence or static-source VIIRS points) are left out, so an alarm on an
industrial hot spot is neither rewarded nor punished; static sources are handled in Stage 3.

Run:  uv run python -X utf8 pipeline/s2_4_tables.py --passes <csv with pass_id> [--workers 2] [--follow]
--follow: keep going while the downloader (s2_2_cubes.py) is still making cubes; stops when every pass in the
csv has a table or a failed cube, or after 30 minutes without a new cube.
Resumable; writes C:\\fires-data\\stage2\\tables\\<pass_id>.parquet and tables_log.jsonl.
"""
import argparse
import json
import sys
import time
import traceback
import zlib
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import binary_dilation, label as nd_label, maximum_filter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import features2, goes, labels2  # noqa: E402
from fires.config import DATA  # noqa: E402

S2 = DATA / "stage2"
OUT = S2 / "tables"
TIERS = ((10.0, 1.0), (6.0, 0.2), (4.0, 0.04))   # (anomaly K at least, keep probability)
P_REST = 0.004
_c = {}


def _setup():
    if _c:
        return
    gz = np.load(S2 / "grid.npz")
    _c["grid"] = goes.Grid.from_saved(*gz["proj"], gz["x"], gz["y"])
    _c["win"] = (tuple(int(v) for v in gz["rows"]), tuple(int(v) for v in gz["cols"]))
    _c["lat"], _c["lon"], _c["vza"] = gz["lat"], gz["lon"], gz["vza"]
    _c["keep"] = np.load(S2 / "keep_mask.npz")["keep"]
    _c["P"] = pd.read_parquet(S2 / "passes.parquet").set_index("pass_id")


def build_table(pid, pts, labeller=None, day=None, post=None):
    """labeller(scan_start) -> labels dict like labels2.pass_labels (stage 3: other satellites); default: VIIRS.
    post(lab, features) -> lab: optional change of the labels once the features are known (stage 3.8)."""
    _setup()
    lat, lon, keep = _c["lat"], _c["lon"], _c["keep"]
    p = None if labeller else _c["P"].loc[pid]
    meta = json.loads((S2 / "cubes" / f"{pid}.json").read_text())
    z = dict(np.load(S2 / "cubes" / f"{pid}.npz"))
    lab = labeller(meta["scan_start"]) if labeller else \
        labels2.pass_labels(pts, p, _c["grid"], _c["win"], lat, lon, keep, meta["scan_start"])
    obs_t = pd.Timestamp(meta["scan_start"]) + pd.Timedelta(minutes=7)
    sza = goes.solar_zenith(np.nan_to_num(lat), np.nan_to_num(lon), obs_t.to_pydatetime())
    f, valid = features2.compute(z, sza, keep)
    if post:
        lab = post(lab, f)

    label = lab["label"]
    ign = binary_dilation(lab["ignore"], np.ones((3, 3), bool)) & (label == 0)
    use = lab["observed"] & valid & ~ign
    label = label * use
    near = maximum_filter(label, size=3)
    near2 = maximum_filter(label, size=5) > 0
    cl, _ = nd_label(binary_dilation(label > 0, np.ones((3, 3), bool)), structure=np.ones((3, 3)))
    cl = np.where(label > 0, cl, 0)
    frp = lab["frp_viirs"]
    cl_frp = np.bincount(cl.ravel(), weights=frp.ravel())
    a = np.maximum(np.maximum(f["t7_anom"], f["d_anom"]), f["dd_10_anom"])
    prob = np.full(use.shape, P_REST, "float32")
    for k, pk in reversed(TIERS):
        prob[a >= k] = pk
    cand = use & (near2 | (f["fdc_fire"] > 0))
    prob[cand] = 1.0
    rng = np.random.default_rng(zlib.crc32(pid.encode()))  # reproducible (hash() changes per process)
    keep_rows = use & (rng.random(use.shape) < prob)
    rr, cc = np.nonzero(keep_rows)
    d = {"pass_id": pid, "row": rr.astype("int16"), "col": cc.astype("int16"),
         "lat": lat[rr, cc], "lon": lon[rr, cc], "vza": _c["vza"][rr, cc],
         "label": label[rr, cc].astype("uint8"), "label_near": near[rr, cc].astype("uint8"),
         "n_viirs": lab["n_viirs"][rr, cc], "frp_viirs": frp[rr, cc],
         "cluster": np.where(cl[rr, cc] > 0, cl[rr, cc], -1).astype("int32"),
         "cluster_frp": cl_frp[cl[rr, cc]].astype("float32"),
         "cand": cand[rr, cc], "w": (1.0 / prob[rr, cc]).astype("float32"),
         "day": bool(p.day) if day is None else day}
    for k in features2.ALL:
        d[k] = f[k][rr, cc]
    df = pd.DataFrame(d)
    df.to_parquet(OUT / f"{pid}.parquet", index=False)
    return {"status": "ok", "use_px": int(use.sum()), "fire_px": int(label.sum()),
            "fires": int(len(np.unique(cl)) - 1), "cand_px": int(cand.sum()), "rows": len(df),
            "cand_share": round(float(keep_rows.sum() / max(use.sum(), 1)), 4),
            "points_good": lab["points_good"], "points_good_observed": lab["points_good_observed"],
            "fdc_alarms_use": int((use & (f["fdc_fire"] > 0)).sum())}


def work(pid, pts):
    t0 = time.time()
    try:
        info = build_table(pid, pts)
    except Exception as e:
        info = {"status": f"error: {e!r}", "trace": traceback.format_exc(limit=4)}
    info.update(pass_id=pid, seconds=round(time.time() - t0, 1))
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", required=True)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--follow", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if not a.follow:
        run_once(a)
        return
    idle = 0
    while idle < 6:
        n = run_once(a)
        idle = 0 if n else idle + 1
        if n == 0:
            time.sleep(300)


def run_once(a):
    ids = pd.read_csv(a.passes).pass_id
    ids = [p for p in ids if (S2 / "cubes" / f"{p}.json").exists() and not (OUT / f"{p}.parquet").exists()]
    print(f"{len(ids)} tables to build", flush=True)
    if not ids:
        return 0
    pts = pd.read_parquet(S2 / "viirs_points.parquet", filters=[("pass_id", "in", ids)])
    groups = {k: g for k, g in pts.groupby("pass_id", observed=True)}
    empty = pts.iloc[:0]
    with ProcessPoolExecutor(a.workers) as ex:
        futs = [ex.submit(work, pid, groups.get(pid, empty)) for pid in ids]
        for n, fu in enumerate(as_completed(futs), 1):
            info = fu.result()
            with open(S2 / "tables_log.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(info) + "\n")
            print(f"[{n}/{len(ids)}] {info['pass_id']}: {info['status']} rows={info.get('rows')} "
                  f"fire_px={info.get('fire_px')} cand={info.get('cand_share')} {info['seconds']} s", flush=True)
    return len(ids)


if __name__ == "__main__":
    main()
