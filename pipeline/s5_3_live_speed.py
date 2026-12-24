"""Stage 5.3: does the live model warn before the VIIRS satellites pass?

Same idea as target S1 of the Stage 3 scorecard, on the live runner's own images: every NEW fire VIIRS saw over Argentina
(points within 4 km in one pass = one fire; no VIIRS point within 5 km in the 48 h before; known heat sources left out),
and the first alert within 5 km from 12 h before to 12 h after the pass. "Photo before" uses the image time, "READY before"
the time the live result was finished. "Seen" = the fire got an alert at some point in that window. The first hours after
the start (22 Dec 2026, 13:50 UTC) have less than 12 h of history, so they can only make the result look worse.

Run (within 7 days of the images, NASA's files go no further back):  uv run python -X utf8 pipeline/s5_3_live_speed.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import s5_2_trial_check as c
from fires import alerts
from fires.config import DATA

z = np.load(DATA / "stage2" / "masks_s3.npz")
g = np.load(DATA / "stage2" / "grid.npz")
arg, hot = z["arg"], z["hot"]
xyz = lambda la, lo: (
    6371
    * np.stack(
        [
            np.cos(np.radians(la)) * np.cos(np.radians(lo)),
            np.cos(np.radians(la)) * np.sin(np.radians(lo)),
            np.sin(np.radians(la)),
        ],
        -1,
    )
)
urls = [c.FIRMS + u.format("7d") for n, u in c.SETS.items() if "VIIRS" in n] + [
    c.LIVE + "pixels.csv",
    c.LIVE + "images.csv",
]
with ThreadPoolExecutor(4) as ex:
    a, b, px, im = ex.map(c.csv, urls)
P = pd.concat([a.assign(s="20"), b.assign(s="21")])
P = P[~P.confidence.astype(str).isin(["l", "low"])].reset_index(drop=True)
P["ts"] = (
    pd.to_datetime(P.acq_date + " " + P.acq_time.astype(str).str.replace(":", "").str.zfill(4), format="%Y-%m-%d %H%M")
    .values.astype("datetime64[s]")
    .astype("int64")
)
la, lo = g["lat"], g["lon"]
fin = np.isfinite(la) & np.isfinite(lo)
idx = np.flatnonzero(fin.ravel())
d, i = cKDTree(xyz(la.ravel()[idx], lo.ravel()[idx])).query(xyz(P.latitude.values, P.longitude.values))
k = idx[i]
P["arg"] = arg.ravel()[k] & (d < 5)
P["hot"] = hot.ravel()[k]
px["scan"] = pd.to_datetime(px.scan)
al = alerts.alert_pixels(px, "W02", 2.0, arg.shape, "2of3")
done = dict(
    zip(
        pd.to_datetime(im.scan).dt.tz_localize(None).values.astype("datetime64[s]").astype("int64"),
        pd.to_datetime(im.finished).dt.tz_localize(None).values.astype("datetime64[s]").astype("int64"),
    )
)
al["done"] = al.ts.map(done)
print("alert px without finish time", al.done.isna().sum(), len(al))
allp = xyz(P.latitude.values, P.longitude.values)
AX = xyz(al.lat.values, al.lon.values)
V = P[P.arg & ~P.hot].reset_index(drop=True)
t0 = al.ts.min()
V = V[V.ts >= t0].reset_index(drop=True)
X = xyz(V.latitude.values, V.longitude.values)
pr = cKDTree(X).query_pairs(4.0, output_type="ndarray")  # ~touching 2-3 km GOES pixels
ok = (np.abs(V.ts.values[pr[:, 0]] - V.ts.values[pr[:, 1]]) < 900) & (V.s.values[pr[:, 0]] == V.s.values[pr[:, 1]])
pr = pr[ok]
n, lab = connected_components(coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(len(V),) * 2), directed=False)
tp, ta = cKDTree(allp), cKDTree(AX)
H = 3600
rows = []
for f in range(n):
    m = lab == f
    t = int(np.median(V.ts[m]))
    q = X[m]
    o = np.unique(np.concatenate(tp.query_ball_point(q, 5))).astype(int)
    ot = P.ts.values[o]
    if ((ot >= t - 48 * H) & (ot < t - 1800)).any():
        continue
    j = np.unique(np.concatenate(ta.query_ball_point(q, 5))).astype(int)
    s = al.ts.values[j]
    j = j[(s >= t - 12 * H) & (s <= t + 12 * H)]
    r = dict(t=pd.Timestamp(t, unit="s"), frp=V.frp[m].max(), seen=len(j) > 0)
    if len(j):
        r["lead_scan"] = (t - al.ts.values[j].min()) / 60
        r["lead_ready"] = (t - al.done.values[j].min()) / 60
    rows.append(r)
R = pd.DataFrame(rows)
R["win"] = R.t.dt.floor("12h")


def rep(x, name):
    s = x[x.seen]
    print(
        f"\n{name}: new fires {len(x)}, seen {len(s)}, photo before {(s.lead_scan > 0).sum()}, READY before {(s.lead_ready > 0).sum()} = {(s.lead_ready > 0).mean():.0%} of seen, {(x.lead_ready > 0).mean():.0%} of all; median ready lead {s.lead_ready.median():.0f} min (among before {s.lead_ready[s.lead_ready > 0].median():.0f})"
    )


print("images", im.scan.min(), im.scan.max(), "newest VIIRS", pd.Timestamp(P.ts.max(), unit="s"))
rep(R, "all")
for w, x in R.groupby("win"):
    rep(x, str(w) + f" passes {x.t.min()}..{x.t.max()}")
for l, h in ((0, 5), (5, 10), (10, 50), (50, 1e9)):
    rep(R[(R.frp >= l) & (R.frp < h)], f"FRP {l}-{h}")
