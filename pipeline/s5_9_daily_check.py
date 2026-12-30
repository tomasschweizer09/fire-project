"""Stage 5.9: every day, were the live alerts real? v1 and v2 (the new rule) on the same days, against NASA's saved fire points.

Runs on GitHub after the points are saved (.github/workflows/nasa_points.yml) and writes, on the same branch "nasa-points":
  check/alerts.csv    every new alert over Argentina: which model, when, where, confirmed or not, minutes before NASA's pass
  check/fires.csv     NASA's fires of each day (points less than 3 km apart), and which model had an alert within 5 km
  check/days.csv      one line per day and model
  check/summary.json  all the days together, and v2 against v1 on the days both have
Same rule as the test of 23-29 December (s5_4_new_days.py): confirmed = a NOAA-20, NOAA-21 or MODIS point within 5 km of the pixels
of the alert's first hour, in the 12 h after it starts. A day (03:00 to 03:00 UTC) is counted when NASA's points reach 12 h after its
end, and only if the model handled at least 130 of its 144 images and as many the day before, needed to know what is new.
"caught" is easier than the scorecard's detection (any time from 12 h before to 12 h after): it is only for comparing the two.
Every day is recomputed from the saved pixels, so nothing depends on the last run. It changes no model.

Run:  python -X utf8 pipeline/s5_9_daily_check.py --points folder --v1 folder [--v2 folder] --out folder
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import s5_1_live as live  # noqa: E402
import s5_4_new_days as N  # noqa: E402

S, C = N.S, N.C
DAY, HOUR, ENOUGH, JOIN_KM = 86400, 3600, 130, 3.0
MODELS = {"v1": ("W02", C.TREE["threshold_raw"], C.TREE["rule"]), "v2": ("REV", .5, "first")}


def points(folder):
    P = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(Path(folder).glob("*.csv.gz"))], ignore_index=True)
    c = P.confidence.astype(str)
    P = P[np.where(P.set == "MODIS", pd.to_numeric(c, errors="coerce") >= 30, ~c.isin(["l", "low"]))]
    t = pd.to_datetime(P.acq_date + " " + P.acq_time, format="%Y-%m-%d %H%M")
    return pd.DataFrame({"lat": P.latitude.astype(float), "lon": P.longitude.astype(float), "mw": P.frp.astype(float), "ts": N.secs(t), "set": P.set}).reset_index(drop=True)


def pixels(folder, model):
    """What the model sent, and the times of the images it handled."""
    d = pd.concat([pd.read_csv(f) for f in sorted((Path(folder) / "days").glob("*.csv"))], ignore_index=True)
    if model == "v2":
        d = d.assign(scan=pd.to_datetime(d.ts, unit="s"), REV=1.0)
    d["scan"] = pd.to_datetime(d.scan, format="ISO8601", utc=True).dt.tz_localize(None).dt.floor("s")
    im = pd.read_csv(Path(folder) / "images.csv")
    im = im[im.status == "ok"]
    return d.drop_duplicates(["scan", "row", "col"]), N.secs(pd.to_datetime(im.scan, utc=True).dt.tz_localize(None))


def fires(P, inside, lo):
    """NASA's fires of one day: points joined when they are less than 3 km apart; size = the strongest pass, all its points."""
    p = P[inside & (P.ts >= lo) & (P.ts < lo + DAY)]
    if not len(p):
        return p.assign(fire=[])
    tree = S.cKDTree(S.xyz(p.lat, p.lon))
    return p.assign(fire=connected_components(tree.sparse_distance_matrix(tree, JOIN_KM), directed=False)[1])


def main():
    ap = argparse.ArgumentParser()
    for k in ("points", "v1", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--v2", default="")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    p = live.inputs(["grid.npz", "masks_s3.npz"])
    area = np.load(p["masks_s3.npz"])["arg"]
    with np.load(p["grid.npz"]) as z:
        grid = S.cKDTree(S.xyz(z["lat"][area], z["lon"][area]))
    P = points(a.points)
    inside = grid.query(S.xyz(P.lat, P.lon))[0] < 2      # Argentina: within 2 km of the centre of one of its pixels
    polar, newest = S.Near(P.lat.values, P.lon.values, P.ts.values), int(P.ts.max())
    have = {m: pixels(f, m) for m, f in (("v1", a.v1), ("v2", a.v2)) if f and (Path(f) / "images.csv").exists()}
    N.alerts.binary_dilation = C.widen
    first = min(im.min() for _, im in have.values())
    days = [d for d in range((first - 3 * HOUR) // DAY * DAY + 3 * HOUR, newest, DAY) if d + DAY + 12 * HOUR <= newest]
    rows, A, seen = [], [], []
    ok = {m: [d for d in days if min(((im >= x) & (im < x + DAY)).sum() for x in (d - DAY, d)) >= ENOUGH] for m, (_, im) in have.items()}
    near = {}
    for m, (px, _) in have.items():
        q = N.alerts.alert_pixels(px, *MODELS[m][:2], area.shape, MODELS[m][2])
        near[m] = S.Near(q.lat.values, q.lon.values, q.ts.values)
    for m, (px, im) in have.items():
        px = px[(px[MODELS[m][0]] > MODELS[m][1])]
        for d in ok[m]:
            w = px[(px.scan >= pd.Timestamp(d - DAY - 2 * HOUR, unit="s")) & (px.scan < pd.Timestamp(d + DAY + 2 * HOUR, unit="s"))]
            e = N.new_events(w, *MODELS[m], area, polar, d, d + DAY)
            lead = []
            for t, r in zip(polar.times(e.lat.values, e.lon.values), e.itertuples()):
                t = t[(t >= r.start) & (t <= r.start + 12 * HOUR)]
                lead.append(round((t[0] - r.start) / 60) if r.real and len(t) else None)
            date = str(pd.Timestamp(d, unit="s").date())
            A.append(e.assign(model=m, day=date, minutes_before_nasa=lead))
            rows.append({"day": date, "model": m, "images": int(((im >= d) & (im < d + DAY)).sum()), "alerts": len(e), "confirmed": int(e.real.sum()),
                         "unconfirmed": int((~e.real).sum()), "confirmed_15_19h": int((e.real & e.hour.between(15, 19)).sum()),
                         "unconfirmed_15_19h": int((~e.real & e.hour.between(15, 19)).sum())})
    for d in sorted(set().union(*ok.values())):
        g = fires(P, inside, d)
        f = g.groupby("fire").agg(lat=("lat", "mean"), lon=("lon", "mean"), first=("ts", "min"), last=("ts", "max"), points=("ts", "size"))
        f["mw"] = g.groupby(["fire", "ts", "set"]).mw.sum().groupby("fire").max()
        for m in have:
            if d not in ok[m]:
                f[m] = None
                continue
            hit = pd.Series([S.any_in(t, s - 12 * HOUR, s + 12 * HOUR) for t, s in zip(near[m].times(g.lat.values, g.lon.values), g.ts)], index=g.index, dtype=bool)
            f[m] = hit.groupby(g.fire).any()
        seen.append(f.assign(day=str(pd.Timestamp(d, unit="s").date())))
    R = pd.DataFrame(rows)
    if not len(R):
        print("no whole day to check yet")
        return
    A, F = pd.concat(A, ignore_index=True), pd.concat(seen, ignore_index=True)
    for m in have:
        g = F[F[m].notna()]
        g = g.assign(hit=g[m].astype(bool), big=g.mw >= 50)
        t = g.groupby("day").agg(nasa_fires=("hit", "size"), caught=("hit", "sum"))
        b = g[g.big].groupby("day").agg(nasa_big=("hit", "size"), caught_big=("hit", "sum"))
        x = R[R.model == m].day
        for c, s in {**t, **b}.items():
            R.loc[x.index, c] = x.map(s).fillna(0)
    R = R.astype({c: int for c in ("nasa_fires", "caught", "nasa_big", "caught_big")}).sort_values(["day", "model"])

    def total(r):
        n = len(r)
        return {"days": n, "alerts": int(r.alerts.sum()), "confirmed": int(r.confirmed.sum()), "share_confirmed": round(r.confirmed.sum() / max(r.alerts.sum(), 1), 3),
                "unconfirmed_per_day": round(r.unconfirmed.sum() / n, 1), "nasa_fires": int(r.nasa_fires.sum()), "caught": int(r.caught.sum()),
                "nasa_fires_50mw": int(r.nasa_big.sum()), "caught_50mw": int(r.caught_big.sum())}
    rep = {"newest_nasa_point": str(pd.Timestamp(newest, unit="s")), **{m: total(R[R.model == m]) for m in have if (R.model == m).any()}}
    both = sorted(set(R[R.model == "v1"].day) & set(R[R.model == "v2"].day))
    if both:
        x = {m: R[(R.model == m) & R.day.isin(both)] for m in have}
        rep["same_days"] = {"first": both[0], "last": both[-1], **{m: total(r) for m, r in x.items()}}
        i = np.random.default_rng(0).integers(0, len(both), (4000, len(both)))
        for c in ("unconfirmed", "confirmed"):
            u = {m: r[c].values for m, r in x.items()}
            rep["same_days"][f"{c}_v2_over_v1"] = round(u["v2"].sum() / max(u["v1"].sum(), 1), 3)
            if len(both) >= 7:
                q = u["v2"][i].sum(1) / np.maximum(u["v1"][i].sum(1), 1)
                rep["same_days"][f"{c}_interval_95"] = np.round(np.percentile(q, [2.5, 97.5]), 2).tolist()
    A = A[["day", "model", "start", "hour", "lat", "lon", "images", "real", "minutes_before_nasa"]].sort_values(["start", "model"])
    A["start"] = pd.to_datetime(A.start, unit="s")
    F["first"], F["last"] = pd.to_datetime(F["first"], unit="s"), pd.to_datetime(F["last"], unit="s")
    A.round({"lat": 3, "lon": 3}).to_csv(out / "alerts.csv", index=False, lineterminator="\n")
    F[["day", "lat", "lon", "first", "last", "points", "mw", *have]].round({"lat": 3, "lon": 3, "mw": 1}).to_csv(out / "fires.csv", index=False, lineterminator="\n")
    R.to_csv(out / "days.csv", index=False, lineterminator="\n")
    (out / "summary.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(R.to_string(index=False))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
