"""Stage 2.5 diagnostic: why do all methods score lower on GOES-19 validation passes? Season or satellite?

Compares the same months of the year (Apr-Jun) on both satellites inside the validation split:
GOES-16 in Apr-Jun 2024 vs GOES-19 in Apr-Jun 2025. Validation only; the test is not read.
1. Scores of E12 (round 2, threshold from validation) and NOAA strict per satellite and period.
2. Fires: how many, how strong (VIIRS fire power, FRP).
3. Inputs: background (non-fire pixels) and fire pixels per satellite, day / night. If the same kind of fire looks
   weaker or the background noisier on GOES-19, the instrument differs; if the fires are just fewer and smaller,
   it's the season / year.
Run:  uv run python -X utf8 pipeline/s2_5_diag_goes19.py --preds <dir with E12.npy and index.parquet>
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import modeling2 as M  # noqa: E402
from fires.config import RESULTS  # noqa: E402
from fires.scoring2 import Scorer  # noqa: E402

F = ["t7", "t14", "d", "d_anom", "t7_anom", "t7_sd", "t15", "split", "r6", "fdc_fire", "frp_viirs"]


def wq(x, w, q):
    o = np.argsort(x)
    w = w.astype("float64")
    c = np.cumsum(w[o]) / w.sum()
    return [float(x[o][min(np.searchsorted(c, qq), len(x) - 1)]) for qq in q]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preds", required=True)
    ap.add_argument("--exp", default="E12")
    a = ap.parse_args()
    va = M.load("val", [f for f in F if f != "frp_viirs"])
    idx = pd.read_parquet(Path(a.preds) / "index.parquet")
    assert (idx.row.values == va.row.values).all()
    s = np.load(Path(a.preds) / f"{a.exp}.npy").astype("float64")
    ex = pd.read_csv(RESULTS / "model_v2" / "experiments.csv")
    t = float(ex[(ex.id == a.exp) & (ex.run == "r2")].threshold_all_val.iloc[0])
    tm = pd.to_datetime(va.t_med)
    va["period"] = np.select([(va.goes == "G16") & (tm.dt.month.between(4, 6)) & (tm.dt.year == 2024),
                              (va.goes == "G19") & (tm.dt.month.between(4, 6)) & (tm.dt.year == 2025),
                              va.goes == "G16"], ["G16 Apr-Jun 2024", "G19 Apr-Jun 2025", "G16 other months"], "other")
    out = {"threshold": t, "periods": {}}
    for per, g in va.groupby("period"):
        if per == "other":
            continue
        ii = g.index.values
        sub = va.loc[ii].copy()
        sub["pass_id"] = sub.pass_id.cat.remove_unused_categories()
        r = {"passes": int(sub.pass_id.nunique()), "night_passes": int(sub[~sub.day].pass_id.nunique())}
        for name, sc, th in ((a.exp, s[ii], t), ("NOAA strict", (sub.fdc_fire.values >= 4).astype(float), .5)):
            m = Scorer(sub, sc).score(th)
            r[name] = {p: {k: round(float(m[p][k]), 3) for k in ("f1", "precision", "recall", "fire_recall")}
                       for p in ("all", "day", "night")}
        fire = sub.label.values == 1
        r["fire_px"] = int(fire.sum())
        r["fires_per_pass"] = round(float(sub[fire].groupby(["pass_id", "cluster"], observed=True).ngroups
                                          / r["passes"]), 1)
        r["frp_fire_px_median_p90"] = [round(v, 1) for v in np.nanpercentile(sub.frp_viirs.values[fire], [50, 90])]
        for dn, m_dn in (("day", sub.day.values), ("night", ~sub.day.values)):
            bg = (sub.label_near.values == 0) & m_dn
            fp = fire & m_dn
            r[f"{dn}_background"] = {k: [round(v, 2) for v in wq(sub[k].values[bg], sub.w.values[bg], [.5, .99, .999])]
                                     for k in ("d_anom", "t7_anom", "t7_sd", "t14", "split")}
            r[f"{dn}_fire_px"] = {"n": int(fp.sum()),
                                  "d_anom_median": round(float(np.median(sub.d_anom.values[fp])), 2) if fp.any() else None,
                                  "frp_median": round(float(np.nanmedian(sub.frp_viirs.values[fp])), 1) if fp.any() else None}
            # same-strength fires: d_anom of fire pixels with VIIRS FRP 10-50 MW
            mid = fp & (sub.frp_viirs.values >= 10) & (sub.frp_viirs.values < 50)
            r[f"{dn}_fire_px_10_50MW_d_anom_median"] = (round(float(np.median(sub.d_anom.values[mid])), 2)
                                                         if mid.sum() > 20 else None)
            r[f"{dn}_fire_px_10_50MW_n"] = int(mid.sum())
        out["periods"][per] = r
    path = RESULTS / "model_v2" / "diag_goes19.json"
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
