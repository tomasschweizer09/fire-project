"""Stage 4.8, step 2a: what the deep reviewer R05 looks at, for every question of pipeline/s4_6_looks.py (plan, section 13).

For each row of looks/<date>.parquet, in the same order, only things up to the question:
  seq    the place's last 4 hours, image by image (24 images, the last one is the question's): strongest candidate pixel within 3
         pixels (W02, E13, d_anom, band 7), how many alarm, NOAA's alarm, is there a candidate, did the image exist
  pick   which patch: the one saved when the place first alarmed (the same choice as the looks' p_ numbers; -1 = none)
Patches (32 x 32, bands 6, 7, 14, 15 and cloud), 9 images each: the hour up to the first alarm, then 10 and 20 minutes later. When
each was taken is kept (when), so the training program hides those later than the question.

Out in stage2/seqs/: <date>.npz and <date>.json (written last).
Run:  python -X utf8 pipeline/s4_8_sequences.py --runs train00,... | --dates 2022-01-06 [--workers 4] [--trial]
"""
import argparse
import json
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import s4_2_examples as X  # noqa: E402
from s4_6_looks import WIN  # noqa: E402
from fires import alerts  # noqa: E402
from fires.config import RESULTS  # noqa: E402
from fires.features2 import FDC_CLOUD_MIN  # noqa: E402

S2, OUT, BACK, SIZE = X.S2, X.S2 / "seqs", 24, 32
SERIES = ["W02", "E13", "d_anom", "t7", "alarms", "noaa", "candidate", "image"]


def day(date, trial=False):
    t0, info = time.time(), {"date": date}
    try:
        X.F._setup([])
        folder, shape = S2 / "harvest", X.F._c["keep"].shape
        L = pd.read_parquet(S2 / "looks" / f"{date}.parquet", columns=["ts", "row", "col"]).astype("int64")
        df = pd.read_parquet(folder / f"{date}.parquet", columns=["scan", "row", "col", "lat", "lon", "W02", "E13", "d_anom", "t7", "fdc_fire"])
        df["ts"] = df.scan.values.astype("datetime64[s]").astype("int64")
        df = df.astype({"row": "int64", "col": "int64"})
        with np.load(folder / f"{date}_cloud.npz") as z:
            scans = np.sort(z["scan"].astype("datetime64[s]").astype("int64"))
        a = alerts.alert_pixels(df[df.W02 > X.THR], "W02", X.THR, shape, X.RULE).astype({"row": "int64", "col": "int64"})
        df = df.merge(a[["ts", "row", "col"]].drop_duplicates().assign(alert=True), on=["ts", "row", "col"], how="left", validate="one_to_one")
        V = {k: df[k].values for k in ("ts", "W02", "E13", "d_anom", "t7", "fdc_fire")}
        V["alert"] = df.alert.notna().values
        tree = cKDTree(np.c_[df.row.values, df["col"].values].astype(float))
        seq, first = np.zeros((len(L), BACK, len(SERIES)), "float32"), np.zeros(len(L), "int64")
        where = tree.query_ball_point(np.c_[L.row.values, L["col"].values].astype(float), WIN + .1, p=np.inf)
        for n, (t, i) in enumerate(zip(L.ts.values, where)):
            i = np.asarray(i, int)
            i = i[V["ts"][i] <= t]
            first[n] = V["ts"][i][V["alert"][i]].min()
            e = np.searchsorted(scans, t, "right")
            s = scans[max(e - BACK, 0):e]
            s = s[s > t - BACK * 600]                       # a gap in the images must not reach further back
            assert s[-1] == t
            slot = BACK - 1 - np.round((t - s) / 600).astype(int)       # by the clock, so missing images stay empty
            seq[n, slot, 7] = 1
            j = i[V["ts"][i] >= s[0]]
            k = slot[np.searchsorted(s, V["ts"][j])]
            for c, name in enumerate(("W02", "E13", "d_anom", "t7")):
                m = np.full(BACK, -np.inf)
                np.maximum.at(m, k, np.nan_to_num(V[name][j], nan=-np.inf))
                seq[n, :, c] = np.where(np.isfinite(m), m, 0)
            np.add.at(seq[n, :, 4], k, V["alert"][j].astype("float32"))
            np.maximum.at(seq[n, :, 5], k, (V["fdc_fire"][j] > 0).astype("float32"))
            seq[n, k, 6] = 1
        with np.load(folder / f"{date}_patch.npz") as z:
            Z = {k: z[k].astype("int64") for k in ("ts", "row", "col")}
            zt = {t: np.nonzero(Z["ts"] == t)[0] for t in np.unique(Z["ts"])}
            pick = np.full(len(L), -1)
            for n, (t, r, c) in enumerate(zip(first, L.row.values, L["col"].values)):
                j = zt.get(t)
                if j is not None:
                    d = np.maximum(np.abs(Z["row"][j] - r), np.abs(Z["col"][j] - c))
                    if d.min() <= WIN:
                        pick[n] = j[np.argmin(d)]
            use, back = np.unique(pick[pick >= 0], return_inverse=True)
            pick[pick >= 0] = back
            m = (z["bands"].shape[-1] - SIZE) // 2
            q = slice(m, m + SIZE)
            bands, fdc, ok = z["bands"][use][..., q, q], z["fdc"][use][..., q, q], z["ok"][use]
        f = folder / f"{date}_after.npz"
        if f.exists():
            with np.load(f) as z:
                assert len(z["ok"]) == len(Z["ts"])
                bands = np.concatenate([bands, z["bands"][use][..., q, q]], 1)
                fdc, ok = np.concatenate([fdc, z["fdc"][use][..., q, q]], 1), np.concatenate([ok, z["ok"][use]], 1)
        elif not trial:
            raise FileNotFoundError(f)
        else:
            bands, fdc, ok = (np.concatenate([v, np.zeros_like(v[:, :2])], 1) for v in (bands, fdc, ok))
        when = Z["ts"][use][:, None] + 600 * np.arange(-6, 3)
        OUT.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(OUT / f"{date}.npz", ts=L.ts.values, row=L.row.values, col=L["col"].values, seq=seq.astype("float16"), pick=pick,
                            bands=bands, cloud=np.packbits(fdc >= FDC_CLOUD_MIN, -1), ok=ok, when=when)
        info.update(looks=len(L), patches=len(use), with_patch=round(float((pick >= 0).mean()), 3), images_per_look=round(float(seq[..., 7].sum(1).mean()), 1),
                    mb=round((OUT / f"{date}.npz").stat().st_size / 1e6, 1), status="ok")
    except Exception as e:
        info.update(status=f"error: {e!r}", trace=traceback.format_exc(limit=5))
    info["seconds"] = round(time.time() - t0, 1)
    if info["status"] == "ok":
        (OUT / f"{date}.json").write_text(json.dumps(info), encoding="utf-8")
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dates", default="")
    ap.add_argument("--runs", default="")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--trial", action="store_true")
    ap.add_argument("--report", default=str(OUT / "seqs_report.json"))
    a = ap.parse_args()
    D = pd.read_csv(RESULTS / "stage4" / "harvest_days.csv")
    D = D[D.date.isin(a.dates.split(",")) | D.run.isin(a.runs.split(","))]
    if not len(D) or (pd.to_datetime(D.date) >= pd.Timestamp("2025-07-01")).any():
        sys.exit("no days, or locked days")
    infos = []
    with ProcessPoolExecutor(min(a.workers, len(D))) as ex:
        for x in ex.map(day, D.date, [a.trial] * len(D)):
            infos.append(x)
            print(x, flush=True)
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text(json.dumps(infos, indent=1), encoding="utf-8")
    if any(x["status"] != "ok" for x in infos):
        sys.exit(1)


if __name__ == "__main__":
    main()
