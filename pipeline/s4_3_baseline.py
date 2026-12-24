"""Stage 4.3: the simple reviewer, the score deep learning has to beat (research/14_stage4_plan.md, step 4.3).

A LightGBM model on about 80 numbers per alert: the detector's own inputs and scores at the alert's strongest pixel,
plus the patch summaries of src/fires/patch_features.py. It learns real (1) against false (0) on the training days;
doubtful alerts are left out. Settings are fixed here, nothing is searched: this is ONE of the 10 versions.

1. Cross-validation in 5 parts over the training days. Days 2 or fewer days apart always go to the same part, so a
   fire seen on neighbouring days can't be on both sides. It gives the number of trees and an honest score per alert.
2. Final model on all the training days. It scores every development alert, doubtful ones included (they count in the
   scorecard). Choosing the threshold and the verdict belong to the scorecard, not to this script.

Reported: for the reviewer and for W02's score alone, the share of false alerts removed while keeping 98, 95 and 90%
of the real ones. That is a reading per alert, NOT the scorecard (false or doubtful a day, fires found by size).

Never used as inputs: place, date, the label, and every "later_" column (known only after the alert).

Run:  python -X utf8 pipeline/s4_3_baseline.py [--examples folder] [--out folder] [--trial]
      --trial: any number of training days, few trees; only to check that the program runs
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import patch_features  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

PARAMS = {"objective": "binary", "learning_rate": 0.05, "num_leaves": 31, "min_child_samples": 100,
          "feature_fraction": 0.8, "bagging_fraction": 0.8, "bagging_freq": 1, "lambda_l2": 1.0, "seed": 0,
          "deterministic": True, "force_row_wise": True, "verbose": -1}
MAX_TREES, PATIENCE, PARTS = 2000, 50, 5
NOT_INPUTS = {"date", "set", "event", "start", "lat", "lon", "row", "col", "row0", "col0", "label", "arg", "patch"}


def load(folder, dates):
    """Alert table with the patch summaries (NaN for alerts without patch)."""
    out = []
    for d in dates:
        E = pd.read_parquet(folder / f"{d}.parquet")
        with np.load(folder / f"{d}_x.npz") as z:
            S = pd.DataFrame(patch_features.summary(z["bands"], z["fdc"], z["ok"])).add_prefix("p_")
        out.append(E.merge(S, left_on="patch", right_index=True, how="left", validate="many_to_one"))
    return pd.concat(out, ignore_index=True)


def inputs(df):
    return [c for c in df if c not in NOT_INPUTS and not c.startswith("later_")]


def day_parts(dates, n):
    """date -> part; days 2 or fewer days apart stay together."""
    d = pd.DatetimeIndex(sorted(set(dates)))
    block = np.r_[0, np.cumsum(np.diff(d.values) > np.timedelta64(2, "D"))].astype(int)
    k = min(n, block.max() + 1)
    order = np.random.default_rng(0).permutation(block.max() + 1)
    part = np.empty(len(order), int)
    part[order] = np.arange(len(order)) % k
    return {str(x.date()): int(part[b]) for x, b in zip(d, block)}, k


def reading(y, s):
    """AUC, and the share of false alerts removed while keeping a share of the real ones."""
    if y.min() == y.max():
        return None
    r = {"real": int(y.sum()), "false": int((1 - y).sum()), "auc": round(float(roc_auc_score(y, s)), 4)}
    for keep in (0.98, 0.95, 0.90):
        t = np.quantile(s[y == 1], 1 - keep, method="lower")
        r[f"false_removed_keeping_{int(keep * 100)}"] = round(float((s[y == 0] < t).mean()), 4)
    return r


def compare(df, col):
    y = (df.label == "real").values.astype(int)
    out = {}
    for name, m in (("region", np.ones(len(df), bool)), ("argentina", df.arg.values)):
        out[name] = {"reviewer": reading(y[m], df[col].values[m]), "w02_alone": reading(y[m], df.W02.values[m])}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--examples", default=str(DATA / "stage2" / "examples"))
    ap.add_argument("--out", default=str(RESULTS / "stage4" / "baseline"))
    ap.add_argument("--trial", action="store_true")
    a = ap.parse_args()
    folder, out = Path(a.examples), Path(a.out)
    D = pd.read_csv(RESULTS / "stage4" / "harvest_days.csv")
    here = D.date.map(lambda d: (folder / f"{d}.json").exists())
    if not a.trial and not here.all():
        sys.exit(f"days without examples: {list(D.date[~here])}")
    D = D[here]
    T = load(folder, D[D.set == "train"].date)
    assert (pd.to_datetime(T.date) < pd.Timestamp("2024-01-01")).all()
    T = T[T.label != "doubtful"].reset_index(drop=True)
    feats, y = inputs(T), (T.label == "real").values.astype(int)
    part, k = day_parts(T.date, PARTS)
    p = T.date.map(part).values
    if k < 2:
        sys.exit("cross-validation needs at least 2 separate groups of days")
    print(f"{T.date.nunique()} training days, {len(T)} alerts ({y.sum()} real), {len(feats)} inputs, {k} parts", flush=True)
    full = lgb.Dataset(T[feats].astype("float32"), y, free_raw_data=False)
    folds = [(np.nonzero(p != i)[0], np.nonzero(p == i)[0]) for i in range(k)]
    cv = lgb.cv(PARAMS, full, 50 if a.trial else MAX_TREES, folds=folds, metrics="binary_logloss",
                callbacks=[lgb.early_stopping(PATIENCE, verbose=False)], return_cvbooster=True)
    trees = len(cv["valid binary_logloss-mean"])
    T["score"] = np.nan
    for (_, te), m in zip(folds, cv["cvbooster"].boosters):
        T.loc[te, "score"] = m.predict(T.loc[te, feats].astype("float32"), num_iteration=trees)
    model = lgb.train(PARAMS, full, trees)
    out.mkdir(parents=True, exist_ok=True)
    mf = out / "R01.lgb.txt"
    model.save_model(mf)
    ident = ["date", "event", "start", "row", "col", "label", "arg", "W02", "score"]
    T[ident].to_parquet(out / "R01_train_oof.parquet", index=False)
    gain = pd.Series(model.feature_importance("gain"), feats).sort_values(ascending=False)
    rep = {"version": "R01", "trial": a.trial, "train_days": int(T.date.nunique()), "alerts": len(T),
           "real": int(y.sum()), "trees": trees, "params": PARAMS, "inputs": feats,
           "sha256": hashlib.sha256(mf.read_bytes()).hexdigest(), "cross_validation": compare(T, "score"),
           "top_inputs": {n: round(float(v), 3) for n, v in (gain / gain.sum()).head(20).items()}}
    dev = D[D.set == "dev"].date
    if len(dev):
        V = load(folder, dev)
        V["score"] = model.predict(V[feats].astype("float32"))
        V[ident].to_parquet(out / "R01_dev.parquet", index=False)
        rep["development"] = compare(V[V.label != "doubtful"], "score")
    (out / "R01_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k not in ("inputs", "params")}, indent=1))


if __name__ == "__main__":
    main()
