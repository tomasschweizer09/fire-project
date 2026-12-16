"""Stage 3.1: MODIS fire points for the region, and the check that Terra lines up with GOES.

1. Download the FIRMS MODIS files 2019-2025 (7 countries) and the Terra / Aqua rows of INPE 2026; save them as
   stage2/modis_points.parquet with a pass_id (same satellite, gaps <= 20 min = one overpass).
2. Line-up check (target set in advance, as in step 1.1: fire pixels >= 1 K warmer than their neighbours): for random
   Terra passes of the training years, read GOES bands 7 and 14 at the matching scan and compare, for every GOES pixel
   holding a Terra point (type 0, confidence >= 30), T7 with the median of its 7x7 neighbourhood. The same numbers are
   computed with the labels moved 10 pixels east, where no gain is expected.

Run:  uv run python -X utf8 pipeline/s3_1_modis.py [--passes 12]     -> results/stage3/modis_check.json
"""
import argparse
import json
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import median_filter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import goes, goes2, modis  # noqa: E402
from fires.config import DATA, REGION_BOX, RESULTS  # noqa: E402
from fires.cube import row_offset_s  # noqa: E402

S2 = DATA / "stage2"


def points():
    out = S2 / "modis_points.parquet"
    if out.exists():
        return pd.read_parquet(out)
    fr = []
    for y in range(2019, 2026):
        fr.append(modis.year_points(y))
        print(y, len(fr[-1]), flush=True)
    fr.append(modis.inpe_points([f"2026{m:02d}" for m in range(1, 12)]))
    print("INPE 2026", len(fr[-1]), flush=True)
    df = pd.concat(fr, ignore_index=True)
    df = df[df.t >= "2019-04-02"].sort_values(["sat", "t"], ignore_index=True)
    new = (df.sat != df.sat.shift()) | (df.t.diff() > pd.Timedelta(minutes=20))
    first = df.groupby(new.cumsum()).t.transform("min")
    df["pass_id"] = df.sat.str.upper() + "_" + first.dt.strftime("%Y%m%dT%H%M")
    df.to_parquet(out, index=False)
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", type=int, default=12)
    a = ap.parse_args()
    df = points()
    df["h"] = (df.t - pd.Timedelta(hours=3)).dt.hour
    hours = df[df.type == 0].groupby([df.sat, df.t.dt.year, "h"]).size()
    gz = np.load(S2 / "grid.npz")
    grid = goes.Grid.from_saved(*gz["proj"], gz["x"], gz["y"])
    r0, c0 = int(gz["rows"][0]), int(gz["cols"][0])
    T = df[(df.sat == "Terra") & (df.t < "2024-01-01") & (df.type == 0) & (df.confidence >= 30)]
    n = T.groupby("pass_id").size()
    ids = np.random.default_rng(1).choice(n[n >= 50].index, a.passes, replace=False)
    res = []
    for pid in ids:
        g = T[T.pass_id == pid]
        tm = g.t.median()
        r, _ = grid.rowcol([g.lon.median()], [g.lat.median()])
        s0 = goes2.nearest_scan("ABI-L1b-RadF", (tm - timedelta(seconds=float(row_offset_s(r[0])))).to_pydatetime(),
                                "C07", 301)
        if s0 is None:
            continue
        t7 = goes2.read_window(s0[1], REGION_BOX, "Rad", grid)[0]
        k14 = goes2.nearest_scan("ABI-L1b-RadF", s0[0], "C14", 90)
        t14 = goes2.read_window(k14[1], REGION_BOX, "Rad", grid)[0]
        t7, d = np.nan_to_num(t7, nan=280.0), np.nan_to_num(t7 - t14)
        A, D = t7 - median_filter(t7, 7), d - median_filter(d, 7)
        rr, cc = grid.rowcol(g.lon.values, g.lat.values)
        px = np.unique(np.stack([rr - r0, cc - c0], 1), axis=0)
        px = px[(px[:, 0] >= 0) & (px[:, 0] < A.shape[0]) & (px[:, 1] >= 0) & (px[:, 1] < A.shape[1] - 10)]
        i, j = px.T
        res.append({"pass_id": pid, "local_hour": round(((tm.hour + tm.minute / 60) - 3) % 24, 1), "px": len(px),
                    "t7_anom": float(A[i, j].mean()), "d_anom": float(D[i, j].mean()),
                    "t7_anom_moved": float(A[i, j + 10].mean()), "d_anom_moved": float(D[i, j + 10].mean())})
        print(res[-1], flush=True)
    R = pd.DataFrame(res)
    w = R.px / R.px.sum()
    mean = {k: round(float((R[k] * w).sum()), 2) for k in ("t7_anom", "d_anom", "t7_anom_moved", "d_anom_moved")}
    rep = {"points": {s: int(v) for s, v in df.sat.value_counts().items()},
           "points_2026_inpe": {s: int(v) for s, v in df[df.source == "INPE"].sat.value_counts().items()},
           "points_by_sat_year_local_hour": {f"{s} {y} {h:02d}h": int(v) for (s, y, h), v in hours.items()},
           "lineup": {"target": "t7_anom >= 1 K", "mean": mean, "pass": mean["t7_anom"] >= 1, "passes": res}}
    (RESULTS / "stage3").mkdir(exist_ok=True)
    (RESULTS / "stage3" / "modis_check.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(rep["points"], rep["points_2026_inpe"], rep["lineup"]["mean"], "PASS" if rep["lineup"]["pass"] else "FAIL")


if __name__ == "__main__":
    main()
