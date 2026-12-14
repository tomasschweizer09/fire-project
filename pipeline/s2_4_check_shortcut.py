"""Stage 2.4 check: do the weighted pixel tables give the same scores as scoring every pixel of the image?

For N validation passes: recompute labels and features on the whole image, score simple methods on every observed
pixel (exact), and on the table rows with their weights (shortcut). Compare precision, recall and alarm counts.
Methods: NOAA FDC (strict codes and all codes) and a threshold rule on d_anom, plus (if given) a saved model.

Target (set 2026-12-13, before running): precision and recall differ by <= 0.02 for every method, pooled.

Run:  uv run python -X utf8 pipeline/s2_4_check_shortcut.py [--n 8] [--model path.txt --features a,b,c --thr t]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import binary_dilation, maximum_filter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import features2, goes, labels2  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402
from fires.scoring2 import Scorer  # noqa: E402

S2 = DATA / "stage2"


def methods(f, model=None, feats=None):
    out = {"noaa_strict": np.isin(f["fdc_fire"], [4]).astype(float),
           "noaa_all": (f["fdc_fire"] > 0).astype(float),
           "rule_d_anom": f["d_anom"]}
    if model is not None:
        X = np.stack([f[k] for k in feats], -1)
        out["model"] = model.predict(X.reshape(-1, len(feats))).reshape(X.shape[:-1])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--model")
    ap.add_argument("--features")
    ap.add_argument("--thr", type=float)
    ap.add_argument("--rule_thr", type=float, default=10.0)
    ap.add_argument("--out", default=str(RESULTS / "dataset_v2" / "shortcut_check.json"))
    a = ap.parse_args()
    model = feats = None
    if a.model:
        import lightgbm as lgb
        model = lgb.Booster(model_file=a.model)
        feats = a.features.split(",")
    thr = {"noaa_strict": 0.5, "noaa_all": 0.5, "rule_d_anom": a.rule_thr, "model": a.thr}

    S = pd.read_csv(RESULTS / "dataset_v2" / "passes_selected.csv")
    S = S[(S.split == "val") & np.array([(S2 / "tables" / f"{p}.parquet").exists() for p in S.pass_id])].head(a.n)
    P = pd.read_parquet(S2 / "passes.parquet").set_index("pass_id")
    gz = np.load(S2 / "grid.npz")
    keep = np.load(S2 / "keep_mask.npz")["keep"]
    grid = goes.Grid.from_saved(*gz["proj"], gz["x"], gz["y"])
    win = (tuple(int(v) for v in gz["rows"]), tuple(int(v) for v in gz["cols"]))
    lat, lon = gz["lat"], gz["lon"]
    pts = pd.read_parquet(S2 / "viirs_points.parquet", filters=[("pass_id", "in", list(S.pass_id))])

    exact = {}
    tables = []
    for pid in S.pass_id:
        meta = json.loads((S2 / "cubes" / f"{pid}.json").read_text())
        z = dict(np.load(S2 / "cubes" / f"{pid}.npz"))
        lab = labels2.pass_labels(pts[pts.pass_id == pid], P.loc[pid], grid, win, lat, lon, keep, meta["scan_start"])
        t = pd.Timestamp(meta["scan_start"]) + pd.Timedelta(minutes=7)
        sza = goes.solar_zenith(np.nan_to_num(lat), np.nan_to_num(lon), t.to_pydatetime())
        f, valid = features2.compute(z, sza, keep)
        label = lab["label"]
        ign = binary_dilation(lab["ignore"], np.ones((3, 3), bool)) & (label == 0)
        use = lab["observed"] & valid & ~ign
        label = label * use
        near = maximum_filter(label, size=3) > 0
        fire = label > 0
        for m, s in methods(f, model, feats).items():
            al = (s > thr[m]) & use
            found = maximum_filter(al.astype(np.uint8), size=3)[fire] > 0
            e = exact.setdefault(m, {"alarms": 0, "tp": 0, "fire": 0, "found": 0})
            e["alarms"] += int(al.sum())
            e["tp"] += int((al & near).sum())
            e["fire"] += int(fire.sum())
            e["found"] += int(found.sum())
        tables.append(pd.read_parquet(S2 / "tables" / f"{pid}.parquet"))
    tb = pd.concat(tables, ignore_index=True)
    fd = {k: tb[k].values for k in features2.ALL}
    res = {}
    for m, s in methods({k: v.reshape(-1, 1) for k, v in fd.items()}, model, feats).items():
        sc = Scorer(tb, s.ravel()).score(thr[m])["all"]
        e = exact[m]
        pe = e["tp"] / e["alarms"] if e["alarms"] else float("nan")
        re = e["found"] / e["fire"] if e["fire"] else float("nan")
        res[m] = {"exact_precision": round(pe, 4), "table_precision": round(sc["precision"], 4),
                  "exact_recall": round(re, 4), "table_recall": round(sc["recall"], 4),
                  "exact_alarms": e["alarms"], "table_alarms_weighted": round(sc["alarms"], 1),
                  "pass": bool(abs(pe - sc["precision"]) <= 0.02 and abs(re - sc["recall"]) <= 0.02)}
    out = Path(a.out)
    out.write_text(json.dumps({"passes": list(S.pass_id), "results": res}, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
