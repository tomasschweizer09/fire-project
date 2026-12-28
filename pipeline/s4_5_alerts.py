"""Stage 4 error analysis, the alerts: one row per new alert of the detector in Argentina (30 development days) with what
could explain a mistake. Nothing is trained. Out: C:\\fires-data\\stage4_errors\\alerts.parquet

  scores       R01 and R02, first look and 10 / 20 minutes later
  surroundings the patch summaries (cloud, sunlight, heat), hot-spot mask, land cover (ESA WorldCover 2021, 10 m, read
               every ~550 m, 5 x 5 values around the alert; https://esa-worldcover.org, public bucket)
  fire points  any VIIRS / MODIS point within 5 km outside the 12 h the label uses, or left out by it (low confidence)
  the look     hours to the first clear VIIRS look, and minutes between the spot's last alarm and that look

Run:  python -X utf8 pipeline/s4_5_alerts.py
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import s3_3_scorecard as S  # noqa: E402
from fires import patch_features  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

OUT = DATA / "stage4_errors"
RUNS = DATA / "kaggle" / "runs"
SCORES = {"R01": RUNS / "fires-baseline/out/baseline/R01_dev.parquet", "R02": RUNS / "fires-reviewer-r02/out/deep/R02_dev.parquet"}
COVER = {10: "tree", 20: "shrub", 30: "grass", 40: "crop", 50: "built", 60: "bare", 70: "snow", 80: "water", 90: "wetland"}
NORTH, WEST, N = -18.0, -75.0, 600       # tiles of 3 degrees, N values a side


def tile(t):
    import rasterio
    la, lo = t
    name = f"S{abs(la):02d}W{abs(lo):03d}"
    url = f"https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{name}_Map.tif"
    try:
        with rasterio.open(url) as r:
            return la, lo, r.read(1, out_shape=(N, N))
    except rasterio.errors.RasterioIOError as e:
        if "404" in str(e):          # only sea: the tile doesn't exist
            return la, lo, None
        raise


def land_cover():
    f = OUT / "worldcover.npz"
    if not f.exists():
        os.environ.update(AWS_NO_SIGN_REQUEST="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR")
        big = np.zeros((13 * N, 8 * N), "uint8")
        with ThreadPoolExecutor(8) as ex:
            for la, lo, a in ex.map(tile, [(la, lo) for la in range(-57, -20, 3) for lo in range(-75, -52, 3)]):
                if a is not None:
                    i, j = (-21 - la) // 3, (lo + 75) // 3
                    big[i * N:(i + 1) * N, j * N:(j + 1) * N] = a
        np.savez_compressed(f, lc=big)
    return np.load(f)["lc"]


def one_day(d):
    E = pd.read_parquet(S.S2 / "examples" / f"{d}.parquet")
    E = E[E["arg"]].reset_index(drop=True)
    i = E.patch.values
    with np.load(S.S2 / "examples" / f"{d}_x.npz") as z:
        X = patch_features.summary(z["bands"][i], z["fdc"][i], z["ok"][i])
    E = pd.concat([E, pd.DataFrame(X).add_prefix("p_")], axis=1)
    # the first clear VIIRS look, with the scorecard's own functions
    P = pd.read_parquet(S.S2 / "passes.parquet")
    P = P.assign(ts=S.secs(P.t_med))
    P = P[(P.ts > E.start.min() - 9999) & (P.ts < E.start.max() + S.H12 + 9999)]
    sc, cl = [], []
    for day in (d, str((pd.Timestamp(d) + pd.Timedelta(days=1)).date())):
        for f in sorted((S.S2 / "allday").glob(f"{day}_*.npz")):
            z = np.load(f)
            sc.append(z["scan"].astype("datetime64[s]").astype("int64"))
            cl.append(z["cloud"])
    w = SimpleNamespace(P=P, scans={0: np.concatenate(sc)}, cloud={0: np.concatenate(cl)}, shape=(1622, 1548))
    first, n = [], []
    for e in E.itertuples():
        t = [t for t in sorted(S.World.looks(w, e.lat, e.lon, e.start)) if S.World.is_cloud(w, 0, t, e.row0, e.col0) is False]
        first.append(t[0] if t else np.nan)
        n.append(len(t))
    return E.assign(n_clear=n, wait_h=(np.array(first) - E.start) / 3600, end_gap_min=(np.array(first) - E.later_end) / 60)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    D = pd.read_csv(RESULTS / "stage3" / "days.csv")
    D = D[(D.set == "dev") & D.scored]
    with ProcessPoolExecutor(3) as ex:
        A = pd.concat(ex.map(one_day, D.date), ignore_index=True)
    for m, f in SCORES.items():
        s = pd.read_parquet(f)[["date", "event", "score", "score_10", "score_20"]]
        s.columns = ["date", "event", m, m + "_10", m + "_20"]
        A = A.merge(s, on=["date", "event"], how="left", validate="one_to_one")
    lim = [("t", ">=", pd.Timestamp("2024-02-15")), ("t", "<=", pd.Timestamp("2025-04-15"))]
    V = pd.read_parquet(S.S2 / "viirs_points.parquet", columns=["lat", "lon", "t", "confidence", "type"], filters=lim)
    M = pd.read_parquet(S.S2 / "modis_points.parquet", filters=lim)
    low = V.confidence.astype(str) == "l"

    def near(p):
        return S.Near(p.lat.values, p.lon.values, S.secs(p.t)).times(A.lat.values, A.lon.values)
    good, st = near(V[(V.type == 0) & ~low]), A.start.values
    has = lambda T, a, b: [S.any_in(t, s + a * 3600, s + b * 3600) for t, s in zip(T, st)]  # noqa: E731
    A["point_12h_before"], A["point_48h_before"] = has(good, -12, 0), has(good, -48, 0)
    A["point_12_24h_after"], A["point_12_48h_after"] = has(good, 12, 24), has(good, 12, 48)
    A["low_confidence_12h"] = has(near(V[(V.type == 0) & low]), 0, 12)
    A["modis_low_12h"] = has(near(M[(M.type == 0) & (M.confidence >= 0) & (M.confidence < 30)]), 0, 12)
    A["static_points"] = [len(t) for t in near(V[V.type == 2])]
    lc = land_cover()
    r, c = ((NORTH - A.lat.values) * N / 3).astype(int), ((A.lon.values - WEST) * N / 3).astype(int)
    w = np.stack([lc[r + i, c + j] for i in range(-2, 3) for j in range(-2, 3)], 1)
    A["cover"] = pd.DataFrame({n: (w == k).mean(1) for k, n in COVER.items()}).idxmax(axis=1).values
    A["hot_mask"] = np.load(S.S2 / "masks_s3.npz")["hot"][A.row0, A.col0]
    A.to_parquet(OUT / "alerts.parquet")
    print(len(A), A.label.value_counts().to_dict(), A.cover.value_counts().to_dict())


if __name__ == "__main__":
    main()
