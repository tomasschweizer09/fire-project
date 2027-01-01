"""Stage 6.1: the Córdoba test (rules written before any result: research/20_cordoba_test.md).

Every fire in the province's official record (IDECOR) from January 2024 to June 2025, against what goes out from v1, v2 and NOAA's
strict code on every image of those 18 months. Nothing is trained.

  harvest   one or more days, on GitHub (.github/workflows/cordoba.yml): the programs of Stage 4 (s4_1_harvest.py, s4_6_looks.py)
            reading only the four blocks of each NOAA file that hold Córdoba. Inside, every number is the one the whole image gives.
  check     a day already known from whole images (2024-12-28): same pixels, scores and questions inside Córdoba
  judge     the three systems and NASA's points against the record

Run:  python -X utf8 pipeline/s6_1_cordoba.py harvest --dates 2024-09-21,2024-09-22 --out folder [--workers 4]
      python -X utf8 pipeline/s6_1_cordoba.py check --new folder --known folder
      python -X utf8 pipeline/s6_1_cordoba.py judge --days folder --r03 file --r04 file --idecor folder --out folder
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
# NOAA stores each image in blocks of 226 x 226 pixels. These four (rows 18-19, columns 13-14) hold the province with at least 40
# pixels to spare on every side: more than the patches (24), the surroundings of a question (28) and the detector's windows (7) need.
BLOCK, ROWS, COLS = 226, (18 * 226, 20 * 226), (13 * 226, 15 * 226)
FIRST, LAST = "2024-01-01", "2025-06-30"
BEFORE = "2023-12-31"                                   # only as history
CHECK = "2024-12-28"
SPARE = 28                                              # pixels from the edge of the crop where a question is no longer exact


def crop(win):
    """The same four blocks, as slices of the region window every program uses."""
    return slice(ROWS[0] - win[0][0], ROWS[1] - win[0][0]), slice(COLS[0] - win[1][0], COLS[1] - win[1][0])


class Blocks:
    """Stands in for the grid when a file is opened: always the same rows and columns."""

    def window(self, _):
        return slice(*ROWS), slice(*COLS)


def only_cordoba(F, features2, goes2):
    """Makes the unchanged programs read and compute only the crop. Everything outside stays empty."""
    c = F._c
    R, K = crop(c["win"])
    keep = np.zeros_like(c["keep"])
    keep[R, K] = c["keep"][R, K]
    c["keep"] = keep
    shape, inside = keep.shape, keep[R, K]

    def paste(a, dtype):
        out = np.zeros(shape, dtype)
        out[R, K] = np.where(inside, a, 0).astype(dtype)
        return out

    def read(prod, start, band):                        # s3_2_allday._read, for the crop
        for attempt in range(4):
            try:
                hit = goes2.nearest_scan(prod, start, band, max_gap_s=90)
                if hit is None:
                    return None
                a, _, info = goes2.read_window(hit[1], None, "Rad" if band else "Mask", Blocks())
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(5 * (attempt + 1))
        if band == "C06":
            return paste(goes2.refl_to_u16(a), "uint16")
        if band:
            return paste(goes2.bt_to_u16(a), "uint16")
        return paste(np.where(np.isfinite(a), a, -1), "int16"), paste(np.nan_to_num(info["power"], nan=0.0), "float16")

    whole = features2.compute

    def compute(z, sza, keep):
        f, v = whole({k: x[R, K] for k, x in z.items()}, sza[R, K], keep[R, K])
        out = {}
        for k, x in f.items():
            out[k] = np.zeros(shape, "float32")
            out[k][R, K] = x
        valid = np.zeros(shape, bool)
        valid[R, K] = v
        return out, valid
    F._read, features2.compute = read, compute


def one_day(job):
    date, p, out = job
    import s4_1_harvest as H
    import s4_6_looks as L
    from fires import features2, goes2
    if not getattr(H, "_cordoba", False):
        H._setup(p["E13.lgb.txt"], p["W02.lgb.txt"])
        only_cordoba(H.F, features2, goes2)
        H._cordoba = True
    H.OUT.mkdir(parents=True, exist_ok=True)
    x = H.day(date, p["E13.lgb.txt"], p["W02.lgb.txt"])
    if x["status"] != "ok" or x["images_with_errors"]:
        return x
    y = L.day(date, "new", H.OUT)
    if y["status"] != "ok":
        return {**x, **y}
    import s5_4_new_days as N
    R, K = crop(H.F._c["win"])
    pd.read_parquet(H.OUT / f"{date}.parquet", columns=N.KEEP).to_parquet(out / f"{date}_pixels.parquet", index=False)
    (L.OUT / f"{date}.parquet").replace(out / f"{date}_looks.parquet")
    with np.load(H.OUT / f"{date}_cloud.npz") as z:
        m = np.unpackbits(z["cloud"], axis=1)[:, :H.F._c["keep"].size].reshape(-1, *H.F._c["keep"].shape)[:, R, K]
        np.savez_compressed(out / f"{date}_cloud.npz", cloud=np.packbits(m.reshape(len(m), -1), axis=1), scan=z["scan"], shape=np.array(m.shape[1:]))
    (out / f"{date}.json").write_text(json.dumps({"harvest": x, "looks": y}, indent=1, default=str), encoding="utf-8")
    for f in H.OUT.glob(f"{date}*"):
        f.unlink()
    return {**x, "looks": y.get("looks")}


def harvest(a):
    import s5_1_live as live
    dates = [d for d in a.dates.split(",") if d]
    if not dates or any(not BEFORE <= d <= LAST for d in dates):
        sys.exit("not days of this test")
    months = {pd.Timestamp(d).month for d in dates} | {(pd.Timestamp(d) + pd.Timedelta(days=1)).month for d in dates}
    p = live.inputs(["grid.npz", "keep_mask.npz", "masks_s3.npz", "E13.lgb.txt", "W02.lgb.txt",
                     *(f"normal_{m:02d}_{h:02d}.npz" for m in sorted(months) for h in range(24))])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    bad = []
    with ProcessPoolExecutor(min(a.workers, len(dates))) as ex:
        for x in ex.map(one_day, [(d, p, out) for d in dates]):
            print(json.dumps(x, default=str), flush=True)
            if x["status"] != "ok" or x["images_with_errors"]:
                bad.append(x["date"])
    if bad:
        sys.exit(f"failed: {bad}")


def gap(keep, px):
    """Places within px pixels of a gap in the land mask (the middle of Mar Chiquita, a few spots in Chile). The programs fill gaps with the
    median of the image they read: here that is the crop, not the region, so right there the numbers are not those of the whole image."""
    from scipy.ndimage import binary_dilation
    return binary_dilation(~keep, np.ones((2 * px + 1, 2 * px + 1), bool))


def check(a):
    """The known day, inside the crop (without its border and the places next to a gap): every pixel and every question."""
    import s5_4_new_days as N
    gz = np.load(N.S.S2 / "grid.npz")
    R, K = crop((gz["rows"], gz["cols"]))
    keep = np.load(N.S.S2 / "keep_mask.npz")["keep"]
    new, old = (Path(f) for f in (a.new, a.known))
    rep = {}
    for kind, key in (("pixels", ["scan", "row", "col"]), ("looks", ["ts", "row", "col"])):
        b = SPARE if kind == "looks" else 8
        near = gap(keep[R, K], SPARE if kind == "looks" else 7)
        x, y = (pd.read_parquet(f / f"{CHECK}_{kind}.parquet") for f in (new, old))
        x, y = (d[d.row.between(R.start + b, R.stop - 1 - b) & d["col"].between(K.start + b, K.stop - 1 - b)] for d in (x, y))
        all_ = len(y)
        x, y = (d[~near[d.row.values - R.start, d["col"].values - K.start]] for d in (x, y))
        num = [c for c in y if c not in key and pd.api.types.is_numeric_dtype(y[c]) and c not in ("event", "start", "row0", "col0")]
        m = x.merge(y, on=key, how="outer", suffixes=("", "_y"), indicator=True)
        both = m[m._merge == "both"]
        d = {c: float((both[c].astype(float) - both[c + "_y"].astype(float)).abs().max()) for c in num}
        nan = {c: int((both[c].isna() != both[c + "_y"].isna()).sum()) for c in num}
        rep[kind] = {"here": len(x), "known": len(y), "left_out_next_to_a_gap": all_ - len(y), "not_matched": int((m._merge != "both").sum()),
                     "largest_difference": {c: v for c, v in d.items() if v > 1e-6}, "nan_differs": {c: v for c, v in nan.items() if v}}
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["harvest", "check", "judge"])
    for k in ("dates", "out", "new", "known", "days", "r03", "r04", "idecor"):
        ap.add_argument(f"--{k}", default="")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    a = ap.parse_args()
    {"harvest": harvest, "check": check}[a.what](a) if a.what != "judge" else __import__("s6_1_judge").judge(a)
