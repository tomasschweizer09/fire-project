"""Scoring with a 3×3-pixel tolerance (research/05_datasets.md §5.5, P6).

GOES and VIIRS often put the same fire one pixel apart, so:
- an alarm is correct (true positive) if VIIRS saw fire in it or in one of its 8 neighbours (column label_near);
- a VIIRS fire pixel is found if there is an alarm in it or in one of its 8 neighbours.
Used by the baselines (step 1.3) and the models (step 1.4), so every method is scored the same way.

Known asymmetry (same for every method): label_near was computed on the whole image, so an alarm on a tile's
edge counts as correct if VIIRS saw fire just outside the tile; for recall, only alarms inside the tiles count.
"""
import numpy as np
import pandas as pd
from scipy.ndimage import maximum_filter


def neighbour_max(df: pd.DataFrame, score: np.ndarray) -> np.ndarray:
    """For every row, the highest score in its 3×3 neighbourhood (same overpass). Rows are GOES pixels with
    columns pass_id, row, col. Pixels outside the dataset's tiles count as -inf (no alarm)."""
    out = np.empty(len(df), dtype="float64")
    score = np.asarray(score, dtype="float64")
    for _, idx in df.groupby("pass_id", sort=False).indices.items():
        r = df.row.values[idx].astype(int)
        c = df.col.values[idx].astype(int)
        r0, c0 = r.min() - 1, c.min() - 1
        grid = np.full((r.max() - r0 + 2, c.max() - c0 + 2), -np.inf)
        grid[r - r0, c - c0] = score[idx]
        out[idx] = maximum_filter(grid, size=3, mode="constant", cval=-np.inf)[r - r0, c - c0]
    return out


def score(df: pd.DataFrame, alarm: np.ndarray) -> dict:
    """Precision, recall and F1 of yes/no alarms, with the 3×3 tolerance."""
    alarm = np.asarray(alarm, dtype=bool)
    fire = df.label.values == 1
    near = df.label_near.values == 1
    found = neighbour_max(df, alarm.astype(float))[fire] > 0
    n_alarm = int(alarm.sum())
    tp = int((alarm & near).sum())
    p = tp / n_alarm if n_alarm else np.nan
    r = found.mean() if fire.any() else np.nan
    f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    return {"alarms": n_alarm, "alarms_correct": tp, "fire_pixels": int(fire.sum()),
            "fire_found": int(found.sum()), "precision": p, "recall": r, "f1": f1}


def best_threshold(df: pd.DataFrame, s: np.ndarray, n=200) -> tuple[float, dict]:
    """Threshold on score s with the best F1 on df (use on TRAINING data only).
    Searches thresholds between the 99th and 99.999th percentile of s, i.e. at most the top 1% of pixels raise
    alarms. Fire is ~0.07% of pixels, so in practice the best F1 lies inside that range."""
    s = np.asarray(s, dtype="float64")
    fire = df.label.values == 1
    near = df.label_near.values == 1
    nmax = neighbour_max(df, s)[fire]
    order = np.argsort(-s)
    s_sorted, near_sorted = s[order], near[order]
    best = (np.nan, {"f1": -1})
    for t in np.unique(np.quantile(s, np.linspace(0.99, 0.99999, n))):
        k = np.searchsorted(-s_sorted, -t, side="left")  # number of rows with s > t
        if k == 0:
            continue
        p = near_sorted[:k].mean()
        r = (nmax > t).mean()
        f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
        if f1 > best[1]["f1"]:
            best = (float(t), {"precision": p, "recall": r, "f1": f1})
    return best
