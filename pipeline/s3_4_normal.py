"""Stage 3.4: "normal for this hour" maps. For every month of the year and every hour of the day: how warm is each
pixel usually?

For each (month, UTC hour) 12 days are drawn at random from the training years (2019-04 .. 2023-12). From the image at
the full hour of each day we take band 7 (3.9 um) and the difference d = band 7 - band 14, and keep the per-pixel median
over the cloud-free ones (band 14 > 265 K, the same cloud rule as the features). 12 days over 5 years make it unlikely
that a fire shapes the median. Pixels with fewer than 3 clear images are marked missing (0).
Nothing after 2023 is used, so the maps can't leak anything from the development or test days.

Writes stage2/normal/<month>_<hour>.npz with t7, d (uint16, 0.01 K steps; d is stored + 150) and n (clear images).
Run:  python -X utf8 pipeline/s3_4_normal.py [--batch k/n] [--first N] [--workers 4] [--report out.json]
"""
import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import goes, goes2  # noqa: E402
from fires.config import DATA, REGION_BOX, RESULTS  # noqa: E402

S2 = DATA / "stage2"
OUT = S2 / "normal"
N_DAYS = 12
_c = {}


def read(t, band):
    for attempt in range(3):
        try:
            hit = goes2.nearest_scan("ABI-L1b-RadF", t, band, max_gap_s=90)
            if hit is None:
                return None
            return goes2.read_window(hit[1], REGION_BOX, "Rad", _c["grid"])[0].astype("float32")
        except Exception:
            if attempt == 2:
                return None
            time.sleep(5)


def work(month, hour):
    t0 = time.time()
    if not _c:
        gz = np.load(S2 / "grid.npz")
        _c["grid"] = goes.Grid.from_saved(*gz["proj"], gz["x"], gz["y"])
        _c["keep"] = np.load(S2 / "keep_mask.npz")["keep"]
    days = pd.date_range("2019-04-03", "2023-12-31")
    days = np.random.default_rng([5, month, hour]).choice(days[days.month == month].values, N_DAYS, replace=False)
    T7, D = [], []
    with ThreadPoolExecutor(6) as th:
        jobs = [(th.submit(read, t, "C07"), th.submit(read, t, "C14"))
                for t in ((pd.Timestamp(d) + pd.Timedelta(hours=hour, seconds=20)).to_pydatetime() for d in days)]
        for a, b in jobs:
            t7, t14 = a.result(), b.result()
            if t7 is None or t14 is None:
                continue
            clear = _c["keep"] & (t14 > 265)
            T7.append(np.where(clear, t7, np.nan))
            D.append(np.where(clear, t7 - t14, np.nan))
    n = np.isfinite(np.stack(T7)).sum(0)
    ok = n >= 3
    out = {"n": n.astype("uint8")}
    for k, v, add in (("t7", T7, 0.0), ("d", D, 150.0)):
        m = np.full(ok.shape, np.nan, "float32")
        m[ok] = np.nanmedian(np.stack([x[ok] for x in v]), axis=0)
        out[k] = goes2.bt_to_u16(m + add)
    np.savez_compressed(OUT / f"{month:02d}_{hour:02d}.npz", **out)
    return {"month": month, "hour": hour, "images": len(T7), "missing_share": round(float((~ok & _c["keep"]).sum() / _c["keep"].sum()), 4),
            "seconds": round(time.time() - t0, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch")
    ap.add_argument("--first", type=int)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--report", default=str(RESULTS / "stage3" / "normal_report.json"))
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [(m, h) for m in range(1, 13) for h in range(24)]
    if a.batch:
        k, n = (int(v) for v in a.batch.split("/"))
        todo = todo[k::n]
    todo = [x for x in todo[:a.first] if not (OUT / f"{x[0]:02d}_{x[1]:02d}.npz").exists()]
    infos = []
    with ProcessPoolExecutor(a.workers) as ex:
        for f in as_completed([ex.submit(work, *x) for x in todo]):
            infos.append(f.result())
            print(len(infos), "/", len(todo), infos[-1], flush=True)
    rep = {"maps": len(infos), "min_images": min((x["images"] for x in infos), default=None), "detail": infos}
    Path(a.report).write_text(json.dumps(rep, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
