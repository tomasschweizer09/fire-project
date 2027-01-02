"""Stage 6.1, the count: v1, v2, NOAA and NASA against Córdoba's official record. Rules: research/20_cordoba_test.md.
Called by pipeline/s6_1_cordoba.py judge. Everything is moved to the coordinates of the crop, which makes it fast."""
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import rasterio.features as rf
from rasterio.transform import from_origin

import s5_4_new_days as N
import s6_1_cordoba as K

C, S, alerts = N.C, N.S, N.alerts
DAY = 86400
SHIFTS = [d * DAY for d in (-28, -14, 14, 28)]
SIZES = [(0, 5), (5, 10), (10, 50), (50, 100), (100, 500), (500, 1e9)]
NEAR_KM, NASA_KM = 3.0, 1.0
start_of = lambda d: int(pd.Timestamp(d).timestamp()) + 3 * 3600  # noqa: E731


def inside(geom, res=.002):
    """Points every 200 m that cover an outline, at least its own corners."""
    c = np.concatenate([np.array(r)[:, :2] for p in geom["coordinates"] for r in p])
    w, n = c[:, 0].min() - res, c[:, 1].max() + res
    shape = int((n - c[:, 1].min()) / res) + 2, int((c[:, 0].max() - w) / res) + 2
    i, j = np.nonzero(rf.rasterize([geom], out_shape=shape, transform=from_origin(w, n, res, res), all_touched=True))
    return np.r_[n - (i + .5) * res, c[:, 1]], np.r_[w + (j + .5) * res, c[:, 0]]


def record(folder):
    F = []
    for y in (2024, 2025):
        for x in json.loads((Path(folder) / f"aq_{y}.json").read_text(encoding="utf-8"))["features"]:
            p = x["properties"]
            d = p["fecha_deteccion"][:10]
            if K.FIRST <= d <= K.LAST:
                F.append({"layer": y, "fid": p.get("fid"), "date": d, "ha": float(p["area_deteccion"] or 0), "place": p["localidad_proxima"], "geom": x["geometry"]})
    return pd.DataFrame(F)


class Places:
    """Which of many points with a time are within some km of an outline."""

    def __init__(self, lat, lon, ts):
        self.ts, self.tree = np.asarray(ts), S.cKDTree(S.xyz(lat, lon))

    def times(self, la, lo, km):
        hit = self.tree.query_ball_point(S.xyz(la, lo), km)
        return np.sort(self.ts[np.unique(np.concatenate([np.asarray(h, int) for h in hit]))]) if len(hit) else np.empty(0)


def hit(t, a, b):
    return bool(np.searchsorted(t, b, "left") > np.searchsorted(t, a, "left"))


def new_alerts(px, col, thr, rule, prov, polar, rec, looks, lo, hi):
    """New alerts inside the province, each with what backs it, also with the time moved."""
    a, E = alerts.events(alerts.alert_pixels(px, col, thr, prov.shape, rule), prov.shape)
    E = E[E.new & (E.start >= lo) & (E.start < hi)]
    E = E[prov[E.row.values, E["col"].values]].reset_index(drop=True)
    e0 = E.set_index("event").start
    f = a[a.event.isin(e0.index)]
    f = f[f.ts.values <= e0.loc[f.event.values].values + 3600].drop_duplicates(["event", "row", "col"])
    pts = dict(list(zip(f.index, polar.times(f.lat.values, f.lon.values))))
    fires = dict(list(zip(f.index, rec["tree"].query_ball_point(S.xyz(f.lat.values, f.lon.values), NEAR_KM))))
    by, out = f.groupby("event").groups, []
    for e in E.itertuples():
        t = [pts[i] for i in by[e.event]]
        r = np.unique(rec["fire"][np.unique(np.concatenate([np.asarray(fires[i], int) for i in by[e.event]])).astype(int)])
        day = lambda s: (s - 3 * 3600) // DAY  # noqa: E731
        nasa = lambda s: any(S.any_in(x, s, s + S.H12) for x in t)  # noqa: E731
        reco = lambda s: bool((np.abs(rec["day"][r] - day(s)) <= 1).any())  # noqa: E731
        q = {"nasa": nasa(e.start), "record": reco(e.start)}
        s = [e.start + d for d in SHIFTS if lo <= e.start + d < hi]
        q["luck"] = float(np.mean([nasa(x) or reco(x) for x in s]))
        q["clear_look"] = not (q["nasa"] or q["record"]) and looks(e)
        out.append(q)
    E = pd.concat([E, pd.DataFrame(out)], axis=1)
    E["backed"] = E.nasa | E.record
    E["date"] = [str(pd.Timestamp((s - 3 * 3600) // DAY * DAY, unit="s").date()) for s in E.start]
    return E.assign(hour=(E.start // 3600 - 3) % 24)


def judge(a):
    d, out = Path(a.days), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    days = [str(x.date()) for x in pd.date_range(K.BEFORE, K.LAST)]
    log = {x: json.loads((d / f"{x}.json").read_text(encoding="utf-8")) for x in days}
    done = {x: (v["harvest"]["done"], v["harvest"]["available"], v["harvest"]["images_with_errors"]) for x, v in log.items()}
    gz = np.load(S.S2 / "grid.npz")
    R0, C0 = K.crop((gz["rows"], gz["cols"]))
    area = np.load(S.S2 / "masks_s3.npz")["arg"][R0, C0]
    move = lambda t: t.assign(row=t.row.astype("int64") - R0.start, col=t["col"].astype("int64") - C0.start)  # noqa: E731
    # the first filter of C.only_argentina, already at reading: same rows, and the 18 months fit in memory
    can = lambda t: t[(t.W02 > C.THR) | (t.E13 > C.H.E13_THR) | (t.fdc_fire > S.NOAA_STRICT)] if "scan" in t else t  # noqa: E731
    read = lambda k: pd.concat([can(pd.read_parquet(d / f"{x}_{k}.parquet")) for x in days], ignore_index=True)  # noqa: E731
    R = move(N.reviewers(read("looks"), a.r03, a.r04))
    R["date"] = R.date.astype(str)
    alerts.binary_dilation = C.widen
    px = C.only_argentina(move(read("pixels").drop_duplicates(["scan", "row", "col"])), "W02", area)
    ts, lo, hi = N.secs(px.scan), start_of(K.FIRST), start_of(K.LAST) + DAY
    px = px.iloc[np.argsort(ts, kind="stable")].reset_index(drop=True)
    ts = np.sort(ts)
    D, empty = [], []
    for x in days:
        a0 = start_of(x)
        i, j = np.searchsorted(ts, [a0 - 3600, a0 + DAY])
        if not len(alerts.alert_pixels(px.iloc[i:j], "W02", C.THR, area.shape, C.RULE)):
            r = R[R.date == x]                      # a day without a single spot in Argentina: nothing goes out
            assert not area[r.row, r["col"]].any(), x
            empty.append(x)
            continue
        D.append(N.Day(px.iloc[i:j], "W02", x, a0, area.shape, R[R.date == x], warm=x == K.BEFORE))
    sent = C.stream(D, N.VARIANTS[1])

    # NASA's points, as the scorecard takes them
    t0, t1 = pd.Timestamp(lo - 40 * DAY, unit="s"), pd.Timestamp(hi + 40 * DAY, unit="s")
    box = lambda t: t[t.lat.between(-36.5, -28) & t.lon.between(-67.5, -60)]  # noqa: E731
    V = box(pd.read_parquet(S.S2 / "viirs_points.parquet", columns=["lat", "lon", "t", "frp", "confidence", "type"], filters=[("t", ">=", t0), ("t", "<=", t1)]))
    V = V[(V.type == 0) & (V.confidence.astype(str) != "l")]
    M = box(pd.read_parquet(S.S2 / "modis_points.parquet", filters=[("t", ">=", t0), ("t", "<=", t1)]))
    M = M[(M.type == 0) & ((M.confidence >= 30) | (M.confidence < 0))]
    nasa = np.r_[V.lat, M.lat], np.r_[V.lon, M.lon], np.r_[S.secs(V.t), S.secs(M.t)]
    polar = S.Near(*nasa)
    P = pd.read_parquet(S.S2 / "passes.parquet")
    P = P[(P.t_med >= t0) & (P.t_med <= t1)].assign(ts=lambda x: S.secs(x.t_med)).sort_values("ts").reset_index(drop=True)

    cloud = {}

    def clear_look(e):
        """Did a VIIRS satellite look in the 12 h after, with NOAA's mask saying clear?"""
        i, j = np.searchsorted(P.ts.values, [e.start - 1800, e.start + S.H12 + 1800])
        for t in S.World.looks(SimpleNamespace(P=P.iloc[i:j]), e.lat, e.lon, e.start):
            x = str(pd.Timestamp((t - 3 * 3600) // DAY * DAY, unit="s").date())
            if x not in cloud:
                if len(cloud) > 4:
                    cloud.pop(next(iter(cloud)))
                f = d / f"{x}_cloud.npz"
                cloud[x] = None                         # a look just after the last day: nothing says if it was clear
                if f.exists():
                    with np.load(f) as z:
                        cloud[x] = (z["scan"].astype("datetime64[s]").astype("int64"), z["cloud"])
            if cloud[x] is None:
                continue
            s, b = cloud[x]
            k, p = int(np.argmin(np.abs(s - t))), int(e.row) * area.shape[1] + int(e.col)
            if abs(s[k] - t) <= 900 and not (b[k, p >> 3] >> (7 - (p & 7))) & 1:
                return True
        return False

    F = record(a.idecor)
    pts = [inside(g) for g in F.geom]
    F["day"] = [(start_of(x) - 3 * 3600) // DAY for x in F.date]
    rec = {"tree": S.cKDTree(S.xyz(np.concatenate([p[0] for p in pts]), np.concatenate([p[1] for p in pts]))),
           "fire": np.repeat(np.arange(len(F)), [len(p[0]) for p in pts]), "day": F.day.values}
    g = json.loads((Path(a.idecor) / "provincia.json").read_text(encoding="utf-8"))["features"]
    la, lo_ = gz["lat"][R0, C0], gz["lon"][R0, C0]
    res = .005
    m = rf.rasterize([x["geometry"] for x in g], out_shape=(1800, 1700), transform=from_origin(-67.5, -28, res, res))
    prov = m[((-28 - la) / res).astype(int).clip(0, 1799), ((lo_ + 67.5) / res).astype(int).clip(0, 1699)].astype(bool)

    T = C.TREE
    systems = {"v1": (px, "W02", T["threshold_raw"], T["rule"]), "v2": (sent, "REV", .5, "first"), "noaa": (px, "fdc_fire", S.NOAA_STRICT, C.RULE)}
    out_px = {k: alerts.alert_pixels(x, c, t, area.shape, r) for k, (x, c, t, r) in systems.items()}
    where = {k: Places(x.lat.values, x.lon.values, x.ts.values) for k, x in out_px.items()} | {"nasa": Places(*nasa)}
    for k, w in where.items():
        got, luck, first = [], [], []
        for f, (y, x) in zip(F.itertuples(), pts):
            t, a0 = w.times(y, x, NASA_KM if k == "nasa" else NEAR_KM), start_of(f.date)
            got.append(hit(t, a0 - DAY, a0 + 2 * DAY))
            s = [a0 + q for q in SHIFTS if lo <= a0 + q - DAY and a0 + q + 2 * DAY <= hi]
            luck.append(float(np.mean([hit(t, q - DAY, q + 2 * DAY) for q in s])))
            u = t[(t >= a0 - DAY) & (t < a0 + 2 * DAY)]
            first.append(u[0] if len(u) else np.nan)
        F[k], F[f"{k}_luck"], F[f"{k}_first"] = got, luck, first
    used = pd.read_csv(C.RESULTS / "stage4" / "harvest_days.csv")      # the 30 days that chose v2's rule and their 10 warm-up days
    used = set(used[used.set.isin(["dev", "warm"])].date)
    assert len(used) == 40
    F["used"] = F.date.isin(used)
    lake = K.gap(np.load(S.S2 / "keep_mask.npz")["keep"][R0, C0], 7)     # the middle of Mar Chiquita: not the numbers of the whole image
    E = {k: new_alerts(*v, prov & ~lake, polar, rec, clear_look, lo, hi) for k, v in systems.items()}
    for k, e in E.items():
        e["used"] = e.date.isin(used)
        e.drop(columns=["new"]).to_csv(out / f"alerts_{k}.csv", index=False)
    F.drop(columns=["geom", "day"]).to_csv(out / "fires.csv", index=False)

    rng = np.random.default_rng(0)
    week = lambda x: (pd.to_datetime(x) - pd.Timestamp(K.FIRST)).dt.days // 7  # noqa: E731
    nw = (pd.Timestamp(K.LAST) - pd.Timestamp(K.FIRST)).days // 7 + 1
    draw = rng.integers(0, nw, (4000, nw))

    def ratio(date, num, den):
        """Share and its interval, redrawing weeks. num can be negative parts (a difference)."""
        w = week(date).values
        n, q = np.bincount(w, np.asarray(num, float), nw), np.bincount(w, np.asarray(den, float), nw)
        b = n[draw].sum(1) / np.maximum(q[draw].sum(1), 1e-9)
        return {"value": round(float(n.sum() / q.sum()), 3) if q.sum() else None, "ci": np.round(np.percentile(b, [2.5, 97.5]), 3).tolist(), "n": int(q.sum())}

    def tables(F, E, n_days):
        r = {"fires": {}, "alerts": {}}
        one = np.ones(len(F))
        for k in (*systems, "nasa"):
            x = {f"{a_}-{b_:g}": ratio(F.date, F[k] & F.ha.between(a_, b_, inclusive="left"), F.ha.between(a_, b_, inclusive="left")) for a_, b_ in SIZES}
            for h in (10, 50, 100):
                x[f">={h}"] = ratio(F.date, F[k] & (F.ha >= h), F.ha >= h)
            x["all"], x["all_luck"] = ratio(F.date, F[k], one), ratio(F.date, F[f"{k}_luck"], one)
            r["fires"][k] = x
        for k, e in E.items():
            o = np.ones(len(e))
            r["alerts"][k] = {"n": len(e), "per_day": round(len(e) / n_days, 2), "backed": ratio(e.date, e.backed, o), "luck": ratio(e.date, e.luck, o),
                              "backed_minus_luck": ratio(e.date, e.backed - e.luck, o), "nasa": int(e.nasa.sum()), "record": int(e.record.sum()),
                              "record_only": int((e.record & ~e.nasa).sum()), "clear_look_nothing": int(e.clear_look.sum()),
                              "nobody_could_look": int((~e.backed & ~e.clear_look).sum()), "not_backed_per_day": round(float((~e.backed).sum() / n_days), 2),
                              "by_hour": e.groupby("hour").agg(n=("backed", "size"), backed=("backed", "sum")).reindex(range(24), fill_value=0).to_dict("index")}
        return r
    clean_F, clean_E = F[~F.used].reset_index(drop=True), {k: e[~e.used].reset_index(drop=True) for k, e in E.items()}
    n_all = (hi - lo) // DAY
    n_used = len([x for x in used if K.FIRST <= x <= K.LAST])
    rep = {"clean": tables(clean_F, clean_E, n_all - n_used), "every_day": tables(F, E, n_all)}
    q, big = clean_F, (clean_F.ha >= 100) & clean_F.nasa
    c1 = {k: ratio(q.date, q[k] & big, big) for k in systems}
    half = q.ha >= 50
    c2 = {k: ratio(q.date, (q[k].astype(int) - q.noaa.astype(int)) * half, half) for k in ("v1", "v2")}
    c3 = {k: rep["clean"]["alerts"][k]["backed_minus_luck"] for k in systems}
    share = np.array([x[0] / max(x[1], 1) for x in done.values()])
    lead = {k: (q.nasa_first - q[f"{k}_first"]) / 60 for k in systems}
    rep = {"C1": {**c1, "target": .8, "pass": (c1["v2"]["value"] or 0) >= .8}, "C2": {**c2, "pass": c2["v2"]["ci"][0] > 0}, "C3": {**c3, "target": .5, "pass": (c3["v2"]["value"] or 0) >= .5},
           "checks": {"days": len(days), "days_without_spots": empty, "days_below_95": [x for x, s in zip(done, share) if s < .95], "images": int(sum(x[0] for x in done.values())),
                      "image_errors": int(sum(x[2] for x in done.values())), "without_score": sum(x.unmatched for x in D), "spots": sum(len(x.start) for x in D)},
           "minutes_before_nasa_first_point": {k: {"both": int(x.notna().sum()), "before": int((x > 0).sum()), "median": None if not x.notna().any() else round(float(x.median()), 0)} for k, x in lead.items()},
           **rep}
    (out / "cordoba.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("C1", "C2", "C3", "checks", "minutes_before_nasa_first_point")}, indent=1))
