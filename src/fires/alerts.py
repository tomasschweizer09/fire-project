"""From scored pixels to the alerts a live system would send (research/13_stage3_plan.md, step 3.3).

1. Alert pixels: score > threshold, then the alert rule:
     first   every alarm counts at once
     2of3    the alarm counts if the same pixel or a neighbour also alarmed in one of the 2 images before
     fast    as 2of3, but a single image is enough when the score is above threshold + FAST_EXTRA (round 2)
   and optionally without pixels on the permanent hot-spot mask.
2. Events: alert pixels within 3 pixels (rows and columns) and less than 2 hours of each other are one event.
3. An event is NEW if no alert fell within 5 km of its first pixels in the 24 hours before it started.
"""
import numpy as np
import pandas as pd
from scipy.ndimage import binary_dilation

LINK_PX = 3
LINK_S = 2 * 3600
NEW_KM, NEW_S = 5.0, 24 * 3600
FAST_EXTRA = 2.0


def km(lat1, lon1, lat2, lon2):
    la1, lo1, la2, lo2 = (np.radians(np.asarray(v, "float64")) for v in (lat1, lon1, lat2, lon2))
    h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def alert_pixels(df, col, thr, shape, rule="first", hot=None):
    """Rows of df (columns scan, row, col, lat, lon) that raise an alert, with `ts` = image start in seconds."""
    a = df.loc[df[col] > thr, ["scan", "row", "col", "lat", "lon", col]].rename(columns={col: "_s"})
    if hot is not None:
        a = a[~hot[a.row.values, a["col"].values]]
    a = a.sort_values("scan", kind="stable").reset_index(drop=True)
    a["ts"] = a.scan.values.astype("datetime64[s]").astype("int64")
    if rule == "first" or not len(a):
        return a.drop(columns="_s")
    keep = np.zeros(len(a), bool)
    prev = []   # (time, widened alarm map) of earlier images
    for ts, g in a.groupby("ts", sort=True):
        r, c = g.row.values, g["col"].values
        prev = [(t, m) for t, m in prev if ts - t <= 1290]   # the 2 images before: up to 21.5 minutes
        for _, m in prev:
            keep[g.index.values] |= m[r, c]
        m = np.zeros(shape, bool)
        m[r, c] = True
        prev.append((ts, binary_dilation(m, np.ones((3, 3), bool))))
    if rule == "fast":
        keep |= a._s.values > thr + FAST_EXTRA
    return a[keep].drop(columns="_s").reset_index(drop=True)


def events(a, shape):
    """Adds `event` to the alert pixels; returns (pixels, event table with start, first pixels' centre, new)."""
    H, W = shape
    P = LINK_PX
    last = np.full((H + 2 * P, W + 2 * P), -10**12, "int64")   # last alert time per pixel
    eid = np.full((H + 2 * P, W + 2 * P), -1, "int64")
    parent = []

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    out = np.empty(len(a), "int64")
    first = {}      # event -> (start time, first pixel rows of a)
    quiet = {}      # event -> no earlier alert within 5 km in the 24 h before
    lat, lon = a.lat.values, a.lon.values
    plat = np.full((H + 2 * P, W + 2 * P), np.nan)
    plon = np.full((H + 2 * P, W + 2 * P), np.nan)
    for ts, idx in a.groupby("ts", sort=True).indices.items():
        r, c = a.row.values[idx] + P, a["col"].values[idx] + P
        olds = []
        for i, y, x in zip(idx, r, c):   # what was there before this image
            w = (slice(y - P, y + P + 1), slice(x - P, x + P + 1))
            t_w = last[w]
            recent = t_w > ts - NEW_S
            near = bool(recent.any() and (km(lat[i], lon[i], plat[w][recent], plon[w][recent]) <= NEW_KM).any())
            olds.append(near)
        for k, (i, y, x) in enumerate(zip(idx, r, c)):
            w = (slice(y - P, y + P + 1), slice(x - P, x + P + 1))
            ids = np.unique(eid[w][last[w] > ts - LINK_S])
            ids = {find(j) for j in ids if j >= 0}
            if ids:
                root = min(ids)   # event numbers grow with time, so the smallest is the oldest
                for j in ids:
                    parent[j] = root
            else:
                root = len(parent)
                parent.append(root)
                first[root], quiet[root] = (ts, []), True
            if first[root][0] == ts:
                first[root][1].append(i)
                quiet[root] &= not olds[k]
            last[y, x], eid[y, x], plat[y, x], plon[y, x] = ts, root, lat[i], lon[i]
            out[i] = root
    roots = np.array([find(j) for j in range(len(parent))], "int64")
    a = a.assign(event=roots[out] if len(a) else out)
    rows = []
    for j in np.unique(roots):
        t0, px = first[j]
        rows.append((j, t0, float(lat[px].mean()), float(lon[px].mean()), int(a.row.values[px[0]]),
                     int(a["col"].values[px[0]]), quiet[j]))
    E = pd.DataFrame(rows, columns=["event", "start", "lat", "lon", "row", "col", "new"])
    if len(a):
        g = a.groupby("event")
        E = E.merge(pd.DataFrame({"n_px": g.size(), "images": g.ts.nunique(), "end": g.ts.max()}), left_on="event",
                    right_index=True)
    return a, E
