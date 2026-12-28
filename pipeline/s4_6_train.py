"""Stage 4, version 3 (R03), step 2: train the reviewer that keeps asking, and score the development days.
Version 3 of 10. Plan: research/14_stage4_plan.md, section 11.

One LightGBM model for every look (first or tenth), on the looks of pipeline/s4_6_looks.py. Same settings as R01
(pipeline/s4_3_baseline.py), nothing searched. Each spot weighs the same, however many looks it has. The number of trees
comes from the same 5-part cross-validation by groups of days. It scores every look of the development and warm-up days.
Never inputs: place, date, label, the kind of spot, and its start (NOT_INPUTS of s4_6_looks.py).

Out: R03.lgb.txt, R03_dev.parquet (every look: date, spot, ts, score), R03_report.json
Run: python -X utf8 pipeline/s4_6_train.py [--looks folder] [--out folder] [--trial]
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s4_3_baseline as B  # noqa: E402
from s4_6_looks import NOT_INPUTS  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

IDENT = ["date", "set", "event", "kind", "start", "row0", "col0", "ts", "row", "col", "label", "arg", "W02", "score"]


def by_age(df):
    """Readings per kind of look, whole region and Argentina, labelled looks only."""
    df = df[df.label.isin(["real", "false"])]
    birth = df.groupby(["date", "event"]).ts.transform("min")
    first = (df.ts == birth) & (df.kind == "new")
    age = (df.ts - birth) / 60
    out = {}
    for n, m in (("first look of new spots", first), ("10 to 30 min later", age.between(5, 35)), ("1 to 2 h later", age.between(55, 125)),
                 ("3 h or more later", age > 170), ("spots near an earlier one, first look", (age < 5) & (df.kind == "near")),
                 ("burning at 03:00 UTC, first look", (age < 5) & (df.kind == "before"))):
        g = df[m]
        if len(g) and g.label.nunique() == 2:
            out[n] = B.compare(g, "score")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--looks", default=str(DATA / "stage2" / "looks"))
    ap.add_argument("--out", default=str(RESULTS / "stage4" / "followup"))
    ap.add_argument("--trial", action="store_true", help="any days, few trees: only to check that the program runs")
    a = ap.parse_args()
    folder, out = Path(a.looks), Path(a.out)
    D = pd.read_csv(RESULTS / "stage4" / "harvest_days.csv")
    here = D.date.map(lambda d: (folder / f"{d}.json").exists())
    if not a.trial and not here.all():
        sys.exit(f"days without looks: {list(D.date[~here])}")
    D = D[here]
    T = pd.concat([pd.read_parquet(folder / f"{d}.parquet") for d in D[D.set == "train"].date], ignore_index=True)
    assert (pd.to_datetime(T.date) < pd.Timestamp("2024-01-01")).all() and set(T.label) <= {"real", "false"}
    feats = [c for c in T if c not in NOT_INPUTS]
    y = (T.label == "real").values.astype(int)
    weight = 1.0 / T.groupby(["date", "event"]).ts.transform("size").values
    part, k = B.day_parts(T.date, B.PARTS)
    if k < 2:
        sys.exit("cross-validation needs at least 2 separate groups of days")
    print(f"{T.date.nunique()} training days, {len(T)} looks of {T.groupby(['date', 'event']).ngroups} spots, {len(feats)} inputs", flush=True)
    p = T.date.map(part).values
    X = lgb.Dataset(T[feats].astype("float32"), y, weight=weight, free_raw_data=False)
    folds = [(np.nonzero(p != i)[0], np.nonzero(p == i)[0]) for i in range(k)]
    cv = lgb.cv(B.PARAMS, X, 50 if a.trial else B.MAX_TREES, folds=folds, metrics="binary_logloss",
                callbacks=[lgb.early_stopping(B.PATIENCE, verbose=False)], return_cvbooster=True)
    trees = len(cv["valid binary_logloss-mean"])
    T["score"] = np.nan
    for (_, te), m in zip(folds, cv["cvbooster"].boosters):
        T.loc[te, "score"] = m.predict(T.loc[te, feats].astype("float32"), num_iteration=trees)
    model = lgb.train(B.PARAMS, X, trees)
    out.mkdir(parents=True, exist_ok=True)
    f = out / "R03.lgb.txt"
    model.save_model(f)
    gain = pd.Series(model.feature_importance("gain"), feats).sort_values(ascending=False)
    rep = {"version": "R03", "trial": a.trial, "train_days": int(T.date.nunique()), "looks": len(T), "real": int(y.sum()), "trees": trees,
           "sha256": hashlib.sha256(f.read_bytes()).hexdigest(), "params": B.PARAMS, "inputs": feats, "cross_validation": by_age(T),
           "top_inputs": {n: round(float(v), 3) for n, v in (gain / gain.sum()).head(25).items()}}
    del X, cv
    V = []
    for d in D[D.set != "train"].date:
        v = pd.read_parquet(folder / f"{d}.parquet")
        v["score"] = model.predict(v[feats].astype("float32"))
        V.append(v[IDENT])
    if V:
        V = pd.concat(V, ignore_index=True)
        V.to_parquet(out / "R03_dev.parquet", index=False)
        rep["development"] = by_age(V[V.set == "dev"])
    (out / "R03_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k not in ("inputs", "params")}, indent=1))


if __name__ == "__main__":
    main()
