"""Stage 2 scoring: whole images, per pixel and per fire, with the same 3×3 tolerance as Stage 1.

Each pass is stored as a table of pixel rows (pipeline/s2_4_tables.py), every row with a weight w = 1 / (chance it was
kept): pixels near VIIRS fires and NOAA alarms are always kept (w = 1); others are kept more often the more
fire-like they look. So:
Precision counts alarms with these weights, so it estimates the false alarms of the *whole* image. Recall and
per-fire detection use the fire pixels and their neighbours, which are all present.
Columns needed: pass_id, row, col, label, label_near, w, cluster (fire cluster id within the pass, -1 = none),
cluster_frp, day.

Per-fire ("cluster"): VIIRS fire pixels of one pass that touch (8-neighbours, after a 1-pixel widening) form one
fire seen in that pass. It counts as found if any of its pixels has an alarm within 3×3.
"""
import numpy as np
import pandas as pd
from scipy.ndimage import maximum_filter


def neighbour_max(df, score):
    """Highest score in each row's 3×3 neighbourhood, same pass. Missing pixels count as -inf."""
    out = np.empty(len(df), "float64")
    score = np.asarray(score, "float64")
    rows, cols = df.row.values.astype(int), df.col.values.astype(int)
    for _, idx in df.groupby("pass_id", sort=False, observed=True).indices.items():
        r, c = rows[idx], cols[idx]
        r0, c0 = r.min() - 1, c.min() - 1
        g = np.full((r.max() - r0 + 2, c.max() - c0 + 2), -np.inf)
        g[r - r0, c - c0] = score[idx]
        out[idx] = maximum_filter(g, size=3, mode="constant", cval=-np.inf)[r - r0, c - c0]
    return out


class Scorer:
    """Precompute what's needed once per table, then score any threshold fast (for threshold searches and
    bootstraps). s: model score per row (higher = more likely fire)."""

    def __init__(self, df, s):
        self.s = np.asarray(s, "float64")
        self.w = df.w.values.astype("float64")
        self.near = df.label_near.values == 1
        self.fire = df.label.values == 1
        self.pass_codes, self.pass_names = pd.factorize(df.pass_id.astype(str))
        self.day = df.day.values.astype(bool)
        nm = neighbour_max(df, self.s)
        self.fire_nmax = nm[self.fire]
        self.fire_pass = self.pass_codes[self.fire]
        self.fire_day = self.day[self.fire]
        cl = df[self.fire].assign(nmax=self.fire_nmax).groupby(["pass_id", "cluster"], observed=True).agg(
            nmax=("nmax", "max"), frp=("cluster_frp", "first"), day=("day", "first"))
        self.cl = cl.reset_index()
        self.cl["pcode"] = pd.Index(self.pass_names).get_indexer(self.cl.pass_id.astype(str))

    def counts(self, t, pass_weights=None):
        """Weighted counts for threshold t. pass_weights: multiplicity of each pass (for bootstraps)."""
        pw = np.ones(len(self.pass_names)) if pass_weights is None else pass_weights
        a = self.s > t
        rw = self.w * pw[self.pass_codes]
        out = {}
        for name, m_rows, m_fire, m_cl in (
                ("all", slice(None), slice(None), slice(None)),
                ("day", self.day, self.fire_day, self.cl.day.values.astype(bool)),
                ("night", ~self.day, ~self.fire_day, ~self.cl.day.values.astype(bool))):
            aa, ww, nn = a[m_rows], rw[m_rows], self.near[m_rows]
            fw = pw[self.fire_pass[m_fire]]
            cw = pw[self.cl.pcode.values[m_cl]]
            cfound = self.cl.nmax.values[m_cl] > t
            big = self.cl.frp.values[m_cl] >= 50
            out[name] = {"alarms": float((ww * aa).sum()), "tp": float((ww * (aa & nn)).sum()),
                         "fire": float(fw.sum()), "found": float((fw * (self.fire_nmax[m_fire] > t)).sum()),
                         "fires": float(cw.sum()), "fires_found": float((cw * cfound).sum()),
                         "big": float((cw * big).sum()), "big_found": float((cw * (big & cfound)).sum())}
        return out

    @staticmethod
    def metrics(c):
        p = c["tp"] / c["alarms"] if c["alarms"] else np.nan
        r = c["found"] / c["fire"] if c["fire"] else np.nan
        f1 = 2 * p * r / (p + r) if p == p and r == r and (p + r) > 0 else 0.0
        return {"precision": p, "recall": r, "f1": f1, "alarms": c["alarms"],
                "fire_recall": c["fires_found"] / c["fires"] if c["fires"] else np.nan,
                "big_fire_recall": c["big_found"] / c["big"] if c["big"] else np.nan}

    def score(self, t, pass_weights=None):
        return {k: self.metrics(v) for k, v in self.counts(t, pass_weights).items()}

    def best_threshold(self, part="all", n=300):
        """Best-F1 threshold (use on validation data only). Candidates: midpoints between distinct scores if
        there are few (e.g. yes/no scores), else n quantiles spread over the top 5% of rows (log-spaced)."""
        # candidates come from the rows of the part being tuned: day and night scores may be on different
        # scales (hybrids of two models), so all-row quantiles could miss one part's range
        s = {"all": self.s, "day": self.s[self.day], "night": self.s[~self.day]}[part]
        u = np.unique(s)
        if len(u) <= n:
            cand = (u[:-1] + u[1:]) / 2
        else:
            cand = np.unique(np.quantile(s, 1 - np.geomspace(0.05, 1e-6, n)))
        best = (np.nan, -1.0)
        for t in cand:
            f1 = self.score(t)[part]["f1"]
            if f1 > best[1]:
                best = (float(t), f1)
        return best


def per_pass_counts(sc, t, part="all"):
    """The counts of Scorer.counts(t)[part], kept apart for each pass: {name: array over sc.pass_names}.
    Every count is a sum over passes, so counts(t, pw)[part][name] == (pw * per_pass[name]).sum()."""
    n_pass = len(sc.pass_names)
    out = {}
    for j in range(n_pass):
        pw = np.zeros(n_pass)
        pw[j] = 1.0
        for k, v in sc.counts(t, pw)[part].items():
            out.setdefault(k, np.zeros(n_pass))[j] = v
    return out


def _per_pass_fast(sc, t, part):
    """Same as per_pass_counts, in one pass over the rows (np.bincount)."""
    n = len(sc.pass_names)
    cday = sc.cl.day.values.astype(bool)
    m_rows = {"all": np.ones(len(sc.s), bool), "day": sc.day, "night": ~sc.day}[part]
    m_fire = {"all": np.ones(len(sc.fire_pass), bool), "day": sc.fire_day, "night": ~sc.fire_day}[part]
    m_cl = {"all": np.ones(len(cday), bool), "day": cday, "night": ~cday}[part]
    a = (sc.s > t) & m_rows
    pc, fp, cp = sc.pass_codes, sc.fire_pass[m_fire], sc.cl.pcode.values[m_cl]
    found = sc.fire_nmax[m_fire] > t
    cfound = sc.cl.nmax.values[m_cl] > t
    big = sc.cl.frp.values[m_cl] >= 50
    b = lambda codes, w: np.bincount(codes, weights=w.astype(float), minlength=n)  # noqa: E731
    return {"alarms": b(pc, sc.w * a), "tp": b(pc, sc.w * (a & sc.near)),
            "fire": b(fp, np.ones(len(fp))), "found": b(fp, found),
            "fires": b(cp, np.ones(len(cp))), "fires_found": b(cp, cfound),
            "big": b(cp, big), "big_found": b(cp, big & cfound)}


def bootstrap_diff(sa, ta, sb, tb, day_of_pass, n=2000, seed=0, part="all", metric="f1"):
    """95% interval of metric(A) - metric(B), resampling whole days (all passes of a day together).
    sa, sb: Scorers on the same table; day_of_pass: array of day labels aligned with sa.pass_names.
    Counts are summed per pass once; each draw then only reweights the passes (same result as rescoring)."""
    rng = np.random.default_rng(seed)
    days, inv = np.unique(day_of_pass, return_inverse=True)
    ca, cb = _per_pass_fast(sa, ta, part), _per_pass_fast(sb, tb, part)
    diffs = []
    for _ in range(n):
        k = np.bincount(rng.integers(0, len(days), len(days)), minlength=len(days)).astype(float)
        pw = k[inv]
        a = Scorer.metrics({key: float(pw @ v) for key, v in ca.items()})[metric]
        b = Scorer.metrics({key: float(pw @ v) for key, v in cb.items()})[metric]
        diffs.append(a - b)
    d = np.array(diffs)
    return float(np.nanpercentile(d, 2.5)), float(np.nanpercentile(d, 97.5))
