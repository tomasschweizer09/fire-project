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
# Training mask = Corrientes box widened by 50 km on every side (plan: "14-day / 50 km buffer"; added 2026-12-14
# after judge round 1). 50 km = 0.45 deg of latitude, and 0.52 deg of longitude at 29 S (cos 29 deg = 0.875).
CORR_MASK_BOX = (CORR_BOX[0] - 0.52, CORR_BOX[1] - 0.45, CORR_BOX[2] + 0.52, CORR_BOX[3] + 0.45)
META = ["pass_id", "row", "col", "label", "label_near", "n_viirs", "frp_viirs", "cluster", "cluster_frp", "w",
        "cand", "day", "lat", "lon", "vza"]


def selected():
    return pd.read_csv(SEL, parse_dates=["t_med"])


def load(split, features, max_passes=None, rest_frac=1.0, seed=0, only=None):
    """Concatenate the tables of one split (only passes whose table exists). Applies the Corrientes rules.
    rest_frac < 1 (training only): keep each row that isn't near a fire / NOAA alarm with this chance and divide
    its weight by it (still unbiased, less memory). only: optional list of pass ids to keep."""
    S = selected()
    S = S[S.split == split]
    if only is not None:
        S = S[S.pass_id.isin(set(only))]
    paths = [(r.pass_id, S2 / "tables" / f"{r.pass_id}.parquet", r.t_med, r.goes) for r in S.itertuples()]
    paths = [p for p in paths if p[1].exists()][:max_passes]
    cols = list(dict.fromkeys(META + list(features)))
    parts = []
    for pid, path, t, sat in paths:
        d = pd.read_parquet(path, columns=cols)
        if split == "train" and CORR_MASK[0] <= str(t) < CORR_MASK[1]:
            w, s, e, n = CORR_MASK_BOX
            d = d[~(d.lon.between(w, e) & d.lat.between(s, n))]
        if split == "corrientes":
            w, s, e, n = CORR_BOX
            d = d[d.lon.between(w, e) & d.lat.between(s, n)]
        if rest_frac < 1.0:
            rng = np.random.default_rng(seed + len(parts))
            k = d.cand.values | (rng.random(len(d)) < rest_frac)
            d = d[k].copy()
            d.loc[~d.cand, "w"] = d.loc[~d.cand, "w"] / rest_frac
        d["t_med"] = t
        d["goes"] = sat
        parts.append(d)
    df = pd.concat(parts, ignore_index=True)
    for c in features:
        df[c] = df[c].astype("float32")
    df["pass_id"] = df.pass_id.astype("category")
    df["goes"] = df.goes.astype("category")
    return df


def honest_val(df, s, part="all", fixed=None, day_night=False, scorers=None):
    """Cross-fitted threshold score on validation (see module doc).
    Returns (metrics, threshold tuned on all validation, Scorer of the cross-fitted yes/no alarms).
    The returned Scorer scores the alarms each half got from the *other* half's threshold; use it with t = 0.5 for
    bootstraps, so intervals and the reported F1 come from the same alarms.
    fixed: use this threshold instead of tuning (yes/no methods such as NOAA's product).
    day_night: two thresholds, one tuned on day F1 for day rows, one on night F1 for night rows (each half again
    tuned on the other half). The threshold returned is then a dict {"day": t, "night": t}.
    scorers: optional precomputed (Scorer half True, Scorer half False, Scorer all) for the same s (saves time)."""
    s = np.asarray(s, "float64")
    month = pd.to_datetime(df.t_med).dt.month.values
    half = (month % 2).astype(bool)
    day = df.day.values.astype(bool)
    if scorers is None and fixed is None:
        scorers = (Scorer(df[half], s[half]), Scorer(df[~half], s[~half]), Scorer(df, s))
    alarm = np.zeros(len(df))
    for h, sc_h in ((True, scorers[0] if scorers else None), (False, scorers[1] if scorers else None)):
        other = half != h
        if fixed is not None:
            alarm[other] = s[other] > fixed
        elif day_night:
            for p, m in (("day", day), ("night", ~day)):
                t = sc_h.best_threshold(p)[0]
                alarm[other & m] = s[other & m] > t
        else:
            alarm[other] = s[other] > sc_h.best_threshold(part)[0]
    sc = Scorer(df, alarm)
    if fixed is not None:
        t_all = fixed
    elif day_night:
        t_all = {p: scorers[2].best_threshold(p)[0] for p in ("day", "night")}
    else:
        t_all = scorers[2].best_threshold(part)[0]
    return sc.score(0.5), t_all, sc, scorers


def lgb_train(tr, features, params=None, neg_weight=1.0, seed=0):
    import lightgbm as lgb
    p = {"objective": "binary", "learning_rate": 0.05, "num_leaves": 63, "min_data_in_leaf": 200,
         "feature_fraction": 0.8, "bagging_fraction": 0.8, "bagging_freq": 1, "lambda_l2": 1.0,
         "verbose": -1, "seed": seed, "num_threads": 4, "deterministic": True, "force_row_wise": True}
    p.update(params or {})
    y = tr.label.values
    w = tr.w.values * np.where(y == 1, 1.0, neg_weight)
    ds = lgb.Dataset(tr[features].values, y, weight=w, feature_name=list(features), free_raw_data=True)
    n_rounds = p.pop("n_rounds", 400)
    return lgb.train(p, ds, num_boost_round=n_rounds)


def timer():
    t0 = time.time()
    return lambda: round(time.time() - t0, 1)
