"""Stage 3.2 check: at VIIRS overpass times the all-day factory must give the same E13 scores as the validated
whole-image outputs of step 2.6 / 2.7.

For every validation pass inside the processed days, take the whole-image output (rows with E13 >= -3), find the
all-day image of the same scan and compare scores pixel by pixel (every such pixel must be there, difference <= 1e-4).

Run:  python -X utf8 pipeline/s3_2_check.py --ref <folder with val pass parquets, searched recursively> [--report f]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import goes  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402
from fires.cube import row_offset_s  # noqa: E402

S2 = DATA / "stage2"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--report", default=str(RESULTS / "stage3" / "allday_check.json"))
    a = ap.parse_args()
    S = pd.read_csv(RESULTS / "dataset_v2" / "passes_selected.csv", parse_dates=["t_med"])
    gz = np.load(S2 / "grid.npz")
    grid = goes.Grid.from_saved(*gz["proj"], gz["x"], gz["y"])
    files = {p.stem: p for p in (S2 / "allday").glob("*.parquet")}
    scans = {k: pd.read_parquet(p, columns=["scan"]).scan.unique() for k, p in files.items()}
    res = {}
    for p in S[S.split == "val"].itertuples():
        ref = next(Path(a.ref).rglob(f"{p.pass_id}.parquet"), None)
        if ref is None:
            continue
        r, _ = grid.rowcol([p.lon_med], [p.lat_med])
        target = p.t_med - pd.Timedelta(seconds=float(row_offset_s(r[0])))   # same scan choice as cube.build
        best = min(((abs(pd.Timestamp(s) - target), k, s) for k, v in scans.items() for s in v), default=None)
        if best is None or best[0] > pd.Timedelta(seconds=301):
            continue
        R = pd.read_parquet(ref, columns=["row", "col", "E13"])
        R = R[R.E13 >= -3]
        d = pd.read_parquet(files[best[1]], columns=["scan", "row", "col", "E13"])
        m = R.merge(d[d.scan == best[2]], on=["row", "col"], how="left", suffixes=("", "_new"))
        diff = (m.E13 - m.E13_new).abs()
        res[p.pass_id] = {"scan": str(best[2]), "pixels": len(m), "missing": int(diff.isna().sum()),
                          "max_diff": float(diff.max()) if len(m) else 0.0,
                          "same": bool(diff.isna().sum() == 0 and (diff.fillna(1) <= 1e-4).all())}
        print(p.pass_id, res[p.pass_id], flush=True)
    rep = {"passes": len(res), "same": sum(v["same"] for v in res.values()), "detail": res}
    Path(a.report).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(rep["passes"], "passes compared,", rep["same"], "identical")
    if not res or rep["same"] < len(res):
        sys.exit(1)


if __name__ == "__main__":
    main()
