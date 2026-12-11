"""Stage 1.4: training, cross-validation and comparison helpers.

The rules these functions enforce are in prompts/stage1_4_model_prompt.md:
- cross-validation by month on the TRAINING months only, with purging (a fire never on both sides);
- one scoring method (fires.scoring, 3×3 tolerance) and one way to pick the alarm threshold (best F1 on pooled
  out-of-fold predictions);
- the test set is only loaded by pipeline/s1_4_test.py.
"""
import time

import numpy as np
import pandas as pd

from fires.config import DATA, RESULTS
from fires.features import FEATURES
from fires.scoring import best_threshold, neighbour_max, score

PURGE_KM = 50
PURGE_DAYS = 14
LARGE_MW = 50
COLS = ["pass_id", "tile", "tile_kind", "row", "col", "lat", "lon", *FEATURES, "label", "label_near",
        "frp_viirs", "fdc_fire", "scan_start"]


def load(side: str) -> pd.DataFrame:
    """Rows of the kept tiles of one side ('train' or 'test') of results/split_v1/tiles.csv."""
    df = pd.read_parquet(DATA / "dataset_v1" / "dataset_v1.parquet", columns=COLS)
    tiles = pd.read_csv(RESULTS / "split_v1" / "tiles.csv")
    keep = tiles[tiles.kept & (tiles.side == side)][["pass_id", "tile"]]
    df = df.merge(keep, on=["pass_id", "tile"]).reset_index(drop=True)
    df["night"] = df.sza > 90
    df["month"] = df.scan_start.dt.month
    return df


def _haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(a))


def tiles_near_fires(df: pd.DataFrame, tile_mask: np.ndarray, fire: pd.DataFrame) -> set:
    """(pass_id, tile) pairs among rows tile_mask whose tile area is within PURGE_KM and PURGE_DAYS of any
    pixel in `fire`."""
    if fire.empty:
        return set()
    box = (df[tile_mask].groupby(["pass_id", "tile"])
           .agg(lat0=("lat", "min"), lat1=("lat", "max"), lon0=("lon", "min"), lon1=("lon", "max"),
                t=("scan_start", "first")).reset_index())
    flat, flon, ft = fire.lat.values[None, :], fire.lon.values[None, :], fire.scan_start.values[None, :]
    lat = np.clip(flat, box.lat0.values[:, None], box.lat1.values[:, None])
    lon = np.clip(flon, box.lon0.values[:, None], box.lon1.values[:, None])
    km = _haversine_km(lat, lon, flat, flon)
    days = np.abs((box.t.values[:, None] - ft) / np.timedelta64(1, "D"))
    near = ((km <= PURGE_KM) & (days <= PURGE_DAYS)).any(axis=1)
    return set(zip(box.pass_id[near], box.tile[near]))


def cv_folds(df: pd.DataFrame):
    """Yield (month, fit_index, val_index). Folds = months. Fit tiles within 50 km / 14 days of a fire pixel of
    the validation month are purged, so one fire is never on both sides."""
    for m in sorted(df.month.unique()):
        val = df.month.values == m
        val_fire = df[val & (df.label.values == 1)]
        purge = tiles_near_fires(df, ~val, val_fire)
        key = pd.MultiIndex.from_arrays([df.pass_id, df.tile])
        purged = key.isin(list(purge)) if purge else np.zeros(len(df), bool)
        yield m, np.where(~val & ~purged)[0], np.where(val)[0], len(purge)


def training_rows(df: pd.DataFrame, idx: np.ndarray, cfg: dict, seed=0) -> np.ndarray:
    """Subsample negatives for training. Keeps every positive (by cfg target), every pixel within 1 pixel of a
    fire, every pixel NOAA flagged (hard negatives), and a random cfg['neg_rate'] share of the rest."""
    rng = np.random.default_rng(seed)
    y = df[cfg.get("target", "label")].values[idx] == 1
    hard = (df.label_near.values[idx] == 1) | (df.fdc_fire.values[idx] == 1)
    if cfg.get("hard_tiles", False):
        hard |= df.tile_kind.values[idx] == "fdc_only"
    rest = ~y & ~hard
    take = y | hard | (rest & (rng.random(len(idx)) < cfg.get("neg_rate", 0.1)))
    return idx[take]


def make_model(cfg: dict):
    name, p = cfg["model"], cfg.get("params", {})
    if name == "logreg":
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        return make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, **p))
    if name == "rf":
        from sklearn.ensemble import RandomForestClassifier
        return RandomForestClassifier(n_jobs=-1, random_state=0, **{"n_estimators": 300, "min_samples_leaf": 5, **p})
    if name == "hgb":
        from sklearn.ensemble import HistGradientBoostingClassifier
        return HistGradientBoostingClassifier(random_state=0, **p)
    if name == "catboost":
        from catboost import CatBoostClassifier
        return CatBoostClassifier(verbose=0, random_seed=0, thread_count=-1, **{"iterations": 500, **p})
    raise ValueError(name)


def fit_predict(df: pd.DataFrame, fit_idx: np.ndarray, pred_idx: np.ndarray, cfg: dict, pred_df=None, seed=0):
    """Train on (subsampled) fit rows, return fire scores for pred rows (of pred_df, default df).
    With cfg['day_night'], one model for day and one for night."""
    pred_df = df if pred_df is None else pred_df
    feats = cfg.get("features", FEATURES)
    target = cfg.get("target", "label")
    rows = training_rows(df, fit_idx, cfg, seed)
    out = np.zeros(len(pred_idx))
    models = []
    for night in ([None] if not cfg.get("day_night") else [False, True]):
        r = rows if night is None else rows[df.night.values[rows] == night]
        p = np.arange(len(pred_idx)) if night is None else np.where(pred_df.night.values[pred_idx] == night)[0]
        model = make_model(cfg)
        model.fit(df[feats].values[r], df[target].values[r])
        if len(p):
            X = pred_df[feats].values[pred_idx[p]]
            # logistic regression probabilities saturate at exactly 1.0 for very hot pixels (ties); its raw
            # score (log-odds) ranks the same pixels without ties
            out[p] = model.decision_function(X) if cfg["model"] == "logreg" else model.predict_proba(X)[:, 1]
        models.append(model)
    return out, models


def tolerant_ap(df: pd.DataFrame, s: np.ndarray, n=300) -> float:
    """Average precision (area under the precision-recall curve) with the 3×3 tolerance, over n thresholds."""
    s = np.asarray(s, dtype="float64")
    fire = df.label.values == 1
    nmax = neighbour_max(df, s)[fire]
    near = df.label_near.values == 1
    order = np.argsort(-s)
    s_sorted, near_sorted = s[order], near[order]
    ts = np.unique(np.quantile(s, np.linspace(0.9, 0.99999, n)))[::-1]  # high to low: recall grows
    ap, r_prev = 0.0, 0.0
    for t in ts:
        k = np.searchsorted(-s_sorted, -t, side="left")
        if k == 0:
            continue
        p, r = near_sorted[:k].mean(), (nmax > t).mean()
        ap += (r - r_prev) * p
        r_prev = r
    return float(ap)


def metrics_at(df: pd.DataFrame, alarm: np.ndarray, prefix="") -> dict:
    """Scores overall, by day/night and recall on large fires."""
    out = {}
    for name, m in [("", np.ones(len(df), bool)), ("day_", ~df.night.values), ("night_", df.night.values)]:
        sub = df[m].reset_index(drop=True)
        s = score(sub, alarm[m])
        out.update({f"{prefix}{name}{k}": s[k] for k in ("precision", "recall", "f1", "alarms")})
    fire = df.label.values == 1
    found = neighbour_max(df, alarm.astype(float))[fire] > 0
    big = df.frp_viirs.values[fire] >= LARGE_MW
    out[f"{prefix}recall_large"] = float(found[big].mean()) if big.any() else np.nan
    return out


def run_cv(df: pd.DataFrame, cfg: dict) -> tuple[dict, np.ndarray]:
    """Out-of-fold scores for every training row, threshold chosen on them, and the metrics."""
    t0 = time.time()
    oof = np.full(len(df), np.nan)
    purged = {}
    for m, fit_idx, val_idx, n_purged in cv_folds(df):
        oof[val_idx], _ = fit_predict(df, fit_idx, val_idx, cfg)
        purged[m] = n_purged
    thr, _ = best_threshold(df, oof)
    alarm = oof > thr
    res = {"threshold": thr, "cv_ap": tolerant_ap(df, oof), **metrics_at(df, alarm, "cv_")}
    # per-fold F1 at the pooled threshold: shows how much the score moves between months
    for m in sorted(df.month.unique()):
        sub = df.month.values == m
        res[f"cv_f1_month{m}"] = score(df[sub].reset_index(drop=True), alarm[sub])["f1"]
    res["purged_tiles"] = str(purged)
    res["seconds"] = round(time.time() - t0, 1)
    return res, oof


def _f1(arr: dict) -> np.ndarray:
    """F1 from summed per-overpass counts; arrays shaped (samples, overpasses)."""
    p = arr["tp"].sum(1) / np.maximum(arr["alarm"].sum(1), 1)
    r = arr["found"].sum(1) / np.maximum(arr["fire"].sum(1), 1)
    return np.where(p + r > 0, 2 * p * r / np.maximum(p + r, 1e-12), 0.0)


def bootstrap_diff(df: pd.DataFrame, alarm_a: np.ndarray, alarm_b: np.ndarray, n=2000, seed=0) -> dict:
    """F1(a) - F1(b), resampling whole overpasses with replacement n times. Returns the observed difference,
    a 95% interval and the share of resamples where a is better.
    Counts per overpass: alarms, correct alarms (VIIRS fire within 1 pixel), VIIRS fire pixels, fire pixels found
    (alarm within 1 pixel); the same 3x3 rule as fires.scoring.score."""
    fire = df.label.values == 1
    near = df.label_near.values == 1
    cols = ("alarm", "tp", "fire", "found")
    per = []
    for alarm in (np.asarray(alarm_a, bool), np.asarray(alarm_b, bool)):
        found = np.zeros(len(df), bool)
        found[fire] = neighbour_max(df, alarm.astype(float))[fire] > 0
        per.append(pd.DataFrame({"pass_id": df.pass_id.values, "alarm": alarm, "tp": alarm & near,
                                 "fire": fire, "found": found}).groupby("pass_id").sum().sort_index())
    a, b = per
    idx = np.random.default_rng(seed).integers(0, len(a), size=(n, len(a)))
    d = _f1({c: a[c].values[idx] for c in cols}) - _f1({c: b[c].values[idx] for c in cols})
    obs = _f1({c: a[c].values[None, :] for c in cols})[0] - _f1({c: b[c].values[None, :] for c in cols})[0]
    lo, hi = np.percentile(d, [2.5, 97.5])
    return {"diff": float(obs), "lo": float(lo), "hi": float(hi), "p_better": float((d > 0).mean())}
