"""Stage 2 modelling helpers: load tables by split, train, score honestly on validation.

Honest validation score ("cross-fitted threshold"): validation months are split into two halves (odd / even
months). The threshold is chosen on one half and scored on the other, and the other way round; the two halves'
counts are added. So the reported validation F1 is never graded on the threshold it was tuned on (judge 1's point
in Stage 1). The final threshold for the test is then chosen on all validation passes.
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd

from .config import DATA, RESULTS
from .scoring2 import Scorer

S2 = DATA / "stage2"
SEL = RESULTS / "dataset_v2" / "passes_selected.csv"
CORR_BOX = (-59.8, -31.0, -55.6, -27.2)
CORR_MASK = ("2021-12-18", "2022-03-30")
META = ["pass_id", "row", "col", "label", "label_near", "n_viirs", "frp_viirs", "cluster", "cluster_frp", "w",
        "cand", "day", "lat", "lon", "vza"]


def selected():
    return pd.read_csv(SEL, parse_dates=["t_med"])


def load(split, features, max_passes=None):
    """Concatenate the tables of one split (only passes whose table exists). Applies the Corrientes rules."""
    S = selected()
    S = S[S.split == split]
    paths = [(r.pass_id, S2 / "tables" / f"{r.pass_id}.parquet", r.t_med) for r in S.itertuples()]
    paths = [p for p in paths if p[1].exists()][:max_passes]
    cols = list(dict.fromkeys(META + list(features)))
    parts = []
    w, s, e, n = CORR_BOX
    for pid, path, t in paths:
        d = pd.read_parquet(path, columns=cols)
        inbox = d.lon.between(w, e) & d.lat.between(s, n)
        if split == "train" and CORR_MASK[0] <= str(t) < CORR_MASK[1]:
            d = d[~inbox]
        if split == "corrientes":
            d = d[inbox]
        d["t_med"] = t
        parts.append(d)
    df = pd.concat(parts, ignore_index=True)
    for c in features:
        df[c] = df[c].astype("float32")
    df["pass_id"] = df.pass_id.astype("category")
    return df


def honest_val(df, s, part="all"):
    """Cross-fitted threshold score on validation (see module doc). Returns (metrics dict, threshold on all val)."""
    month = pd.to_datetime(df.t_med).dt.month.values
    half = (month % 2).astype(bool)
    counts = None
    for h in (True, False):
        tune, held = df[half == h], df[half != h]
        st, sh = Scorer(tune, s[half == h]), Scorer(held, s[half != h])
        t, _ = st.best_threshold(part)
        c = sh.counts(t)
        counts = c if counts is None else {k: {m: counts[k][m] + c[k][m] for m in c[k]} for k in c}
    full = Scorer(df, s)
    t_all, _ = full.best_threshold(part)
    return {k: Scorer.metrics(v) for k, v in counts.items()}, t_all, full


def lgb_train(tr, features, params=None, neg_weight=1.0, seed=0):
    import lightgbm as lgb
    p = {"objective": "binary", "learning_rate": 0.05, "num_leaves": 63, "min_data_in_leaf": 200,
         "feature_fraction": 0.8, "bagging_fraction": 0.8, "bagging_freq": 1, "lambda_l2": 1.0,
         "verbose": -1, "seed": seed, "num_threads": 4}
    p.update(params or {})
    y = tr.label.values
    w = tr.w.values * np.where(y == 1, 1.0, neg_weight)
    ds = lgb.Dataset(tr[features].values, y, weight=w, feature_name=list(features), free_raw_data=True)
    n_rounds = p.pop("n_rounds", 400)
    return lgb.train(p, ds, num_boost_round=n_rounds)


def timer():
    t0 = time.time()
    return lambda: round(time.time() - t0, 1)
