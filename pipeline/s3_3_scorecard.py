"""Stage 3.3: the real-life scorecard (targets: research/13_stage3_plan.md §2) of one model on the all-hours days.

Input: the all-day factory's output (stage2/allday/), VIIRS and MODIS fire points, the pass catalogue and the masks.
For each alert rule (first / 2of3, with / without the hot-spot mask) and for the model and NOAA strict it reports:

Detection (D1-D6)  VIIRS fires at every overpass of the scored days: touching fire pixels = one fire, as in Stage 2;
                   found if an alert pixel lies within 3x3 of one of its pixels in the matching image. Size = the fire's
                   strongest VIIRS point (13_benchmarks.md §6.1); the sum of its points is reported as a second line.
False alarms       New events that start in scored days. Real: a VIIRS or MODIS point (type 0) within 5 km of the
(F1-F3, F5)        event's first-hour pixels in the 12 h after its start. False: a VIIRS overpass in those 12 h looked at
                   the place, NOAA's mask says it was clear, and there was no point. Otherwise doubtful. Burn scars are
                   not used yet: they could only turn false or doubtful events into real ones.
Pixel precision    F4: alert pixels at overpasses with a VIIRS fire pixel within 3x3, against NOAA strict.
Speed (S1-S3)      New VIIRS fires (no point within 5 km in the 48 h before): first alert within 5 km in the 12 h before.
Luck check         The same events moved to random places in the area: share "confirmed" by chance.

Not measured here: D7 (burned areas), S4 (public reports), S5 (live delay).
Run:  python -X utf8 pipeline/s3_3_scorecard.py --set dev --score E13 --thr 1.5903 [--area arg|region] --out file.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import binary_dilation, label as nd_label, maximum_filter
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import alerts, goes, labels2, orbit  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402
from fires.cube import row_offset_s  # noqa: E402

S2 = DATA / "stage2"
BINS = [("0-5 MW", 0, 5), ("5-10 MW", 5, 10), ("10-50 MW", 10, 50), ("50-100 MW", 50, 100), (">=100 MW", 100, 1e9)]
H12, H24, H48 = 12 * 3600, 24 * 3600, 48 * 3600
NOAA_STRICT = 3.5     # fdc_fire level 4 = codes 10, 11, 30, 31
CONF_KM = 5.0


def secs(t):
    return pd.to_datetime(t).values.astype("datetime64[s]").astype("int64")


def xyz(lat, lon):
    la, lo = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    return 6371.0 * np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


class Near:
    """Fast 'points within 5 km in a time window' lookups."""

    def __init__(self, lat, lon, ts):
        o = np.argsort(ts, kind="stable")
        self.p, self.ts = xyz(lat, lon)[o], np.asarray(ts)[o]
        self.tree = cKDTree(self.p) if len(o) else None

    def times(self, lat, lon):
        """For each query place: sorted times of all points within 5 km."""
        if self.tree is None:
            return [np.empty(0, "int64")] * len(lat)
        hits = self.tree.query_ball_point(xyz(lat, lon), CONF_KM)
        return [np.sort(self.ts[h]) if len(h) else np.empty(0, "int64") for h in hits]


def any_in(ts, a, b):
    return bool(len(ts) and np.searchsorted(ts, b, "right") > np.searchsorted(ts, a, "left"))


class World:
    def __init__(self, which, area, scores, folder="allday", block=None):
        """scores: the score columns to load; folder: where the scored pixels are (cloud masks always in allday);
        block: load only this one (less memory)."""
        scores = [scores] if isinstance(scores, str) else list(scores)
        gz = np.load(S2 / "grid.npz")
        self.grid = goes.Grid.from_saved(*gz["proj"], gz["x"], gz["y"])
        self.win = (tuple(int(v) for v in gz["rows"]), tuple(int(v) for v in gz["cols"]))
        self.lat, self.lon = gz["lat"], gz["lon"]
        self.keep = np.load(S2 / "keep_mask.npz")["keep"]
        self.shape = self.keep.shape
        m = np.load(S2 / "masks_s3.npz")
        self.hot = m["hot"]
        self.area = m["arg"] if area == "arg" else self.keep
        D = pd.read_csv(RESULTS / "stage3" / "days.csv")
        D = D[(D.set == which) & ((D.block == block) if block else True)].copy()
        D["a"] = secs(D.date) + 3 * 3600          # Argentine day, in UTC seconds
        have = {p.stem.rsplit("_", 1)[0] for p in (S2 / folder).glob("*.parquet")}
        blocks = D.groupby("block").date.apply(lambda s: set(s) <= have)
        self.missing_blocks = list(blocks[~blocks].index)
        self.D = D[D.block.isin(blocks[blocks].index)].reset_index(drop=True)
        self.px, self.scans, self.cloud = {}, {}, {}
        for b, g in self.D.groupby("block"):
            fr, sc, cl = [], [], []
            for d in g.date:
                for p in sorted((S2 / folder).glob(f"{d}_*.parquet")):
                    f = pd.read_parquet(p, columns=["scan", "row", "col", "lat", "lon", "fdc_fire", *scores])
                    fr.append(f[(f[scores] > -2).any(axis=1) | (f.fdc_fire > 0)])
                    z = np.load(S2 / "allday" / f"{p.stem}.npz")
                    sc.append(z["scan"].astype("datetime64[s]").astype("int64"))
                    cl.append(z["cloud"])
            self.px[b] = pd.concat(fr, ignore_index=True)
            self.scans[b], self.cloud[b] = np.concatenate(sc), np.concatenate(cl)
        lo, hi = pd.Timestamp(self.D.a.min() - H48 - H24, unit="s"), pd.Timestamp(self.D.a.max() + 3 * H24, unit="s")
        cols = ["lat", "lon", "t", "frp", "confidence", "type", "pass_id"]
        V = pd.read_parquet(S2 / "viirs_points.parquet", columns=cols, filters=[("t", ">=", lo), ("t", "<=", hi)])
        self.V = V
        V0 = V[(V.type == 0) & (V.confidence.astype(str) != "l")]
        M = pd.read_parquet(S2 / "modis_points.parquet", filters=[("t", ">=", lo), ("t", "<=", hi)])
        M0 = M[(M.type == 0) & ((M.confidence >= 30) | (M.confidence < 0))]
        self.viirs = Near(V0.lat, V0.lon, secs(V0.t))
        self.polar = Near(np.r_[V0.lat, M0.lat], np.r_[V0.lon, M0.lon], np.r_[secs(V0.t), secs(M0.t)])
        P = pd.read_parquet(S2 / "passes.parquet")
        self.P = P[(P.t_med >= lo) & (P.t_med <= hi)].assign(ts=lambda d: secs(d.t_med)).reset_index(drop=True)
        self._passes()

    def is_cloud(self, b, ts, row, col):
        """NOAA cloud mask at a place and time; None if we have no image within 15 minutes."""
        s = self.scans[b]
        i = int(np.argmin(np.abs(s - ts)))
        if abs(s[i] - ts) > 900:
            return None
        k = int(row) * self.shape[1] + int(col)
        return bool((self.cloud[b][i, k >> 3] >> (7 - (k & 7))) & 1)

    def _passes(self):
        """VIIRS fires at each overpass of the scored days (computed once, same for every rule)."""
        self.passes = []
        S = self.D[self.D.scored]
        for p in self.P.itertuples():
            d = S[(S.a <= p.ts) & (p.ts < S.a + H24)]
            if not len(d):
                continue
            b = d.block.iloc[0]
            g = self.V[self.V.pass_id == p.pass_id]
            if not len(g):
                continue
            r, _ = self.grid.rowcol([g.lon.median()], [g.lat.median()])
            t = p.ts - float(row_offset_s(r[0]))
            i = int(np.argmin(np.abs(self.scans[b] - t)))
            if abs(self.scans[b][i] - t) > 301:
                continue
            lab = labels2.pass_labels(g, p, self.grid, self.win, self.lat, self.lon, self.keep,
                                      pd.Timestamp(int(self.scans[b][i]), unit="s"))
            ign = binary_dilation(lab["ignore"], np.ones((3, 3), bool)) & (lab["label"] == 0)
            use = lab["observed"] & ~ign & self.area
            fire = (lab["label"] > 0) & use
            cl, n = nd_label(binary_dilation(fire, np.ones((3, 3), bool)), structure=np.ones((3, 3)))
            cl = np.where(fire, cl, 0)
            rr, cc = self.grid.rowcol(g.lon.values, g.lat.values)
            rr, cc = rr - self.win[0][0], cc - self.win[1][0]
            ok = (rr >= 0) & (rr < self.shape[0]) & (cc >= 0) & (cc < self.shape[1]) & (g.type.values == 0) \
                & (g.confidence.astype(str).values != "l")
            best = np.zeros(n + 1)
            np.maximum.at(best, cl[rr[ok], cc[ok]], np.nan_to_num(g.frp.values[ok]))
            total = np.bincount(cl.ravel(), weights=lab["frp_viirs"].ravel(), minlength=n + 1)
            fr, fc = np.nonzero(fire)
            self.passes.append({"block": b, "day": d.date.iloc[0], "ts": int(self.scans[b][i]), "n": n, "fr": fr,
                                "fc": fc, "fcl": cl[fr, fc], "max": best[1:], "sum": total[1:], "use": use,
                                "near": maximum_filter(fire, size=3)})

    def looks(self, lat, lon, t0):
        """UTC seconds of the VIIRS looks at a place in the 12 h after t0 (inside the swath)."""
        c = self.P[(self.P.ts > t0 - 1800) & (self.P.ts < t0 + H12 + 1800)]
        out = []
        for p in c.itertuples():
            xt, tv = orbit.view_grid(np.array([lat]), np.array([lon]), p.t_node_s, p.ltan, bool(p.day))
            if abs(xt[0]) <= labels2.OBS_XTRACK_KM and t0 <= tv[0] <= t0 + H12:
                out.append(float(tv[0]))
        return out


def run(w, col, thr, rule, hot, rng, speed_too=True):
    """All numbers for one score, threshold and alert rule."""
    Es, fires, pix, speed = [], [], [], []
    S = w.D[w.D.scored]
    for b, df in w.px.items():
        a = alerts.alert_pixels(df, col, thr, w.shape, rule, w.hot if hot else None)
        a, E = alerts.events(a, w.shape)
        day = np.full(len(E), "", object)
        for d in S[S.block == b].itertuples():
            day[(E.start.values >= d.a) & (E.start.values < d.a + H24)] = d.date
        E = E.assign(day=day, block=b)
        E = E[(E.day != "") & E.new & w.area[E.row.values, E.col.values]].reset_index(drop=True)
        # confirmation, with every pixel of the event's first hour
        e0 = E.set_index("event").start
        fh = a[a.event.isin(e0.index)]
        fh = fh[fh.ts.values <= e0.loc[fh.event.values].values + 3600]
        fh = fh.drop_duplicates(["event", "row", "col"])
        real, near12 = {}, {}
        for ev, ts in zip(fh.event.values, w.polar.times(fh.lat.values, fh.lon.values)):
            s = e0.loc[ev]
            real[ev] = real.get(ev, False) or any_in(ts, s, s + H12)
            near12[ev] = near12.get(ev, False) or any_in(ts, s - H12, s + H12)
        stat = []
        for e in E.itertuples():
            if real.get(e.event):
                stat.append("real")
                continue
            cl = [w.is_cloud(b, t, e.row, e.col) for t in w.looks(e.lat, e.lon, e.start)]
            stat.append("false" if any(c is False for c in cl) else "doubtful")
        E["status"] = stat
        E["real_or_seen_before"] = [bool(near12.get(e)) for e in E.event]
        # luck check: the same start times at random places of the area
        if len(E):
            ar, ac = np.nonzero(w.area)
            k = rng.integers(0, len(ar), len(E))
            tt = w.polar.times(w.lat[ar[k], ac[k]], w.lon[ar[k], ac[k]])
            E["luck"] = [any_in(t, s, s + H12) for t, s in zip(tt, E.start)]
        Es.append(E)
        # detection and pixel precision at overpasses
        by = a.groupby("ts").indices
        for p in (q for q in w.passes if q["block"] == b):
            m = np.zeros(w.shape, bool)
            idx = by.get(p["ts"])
            if idx is not None:
                m[a.row.values[idx], a["col"].values[idx]] = True
            am = m & p["use"]
            pix.append((p["day"], int(am.sum()), int((am & p["near"]).sum())))
            hit = maximum_filter(m, size=3)[p["fr"], p["fc"]]
            found = np.bincount(p["fcl"], weights=hit, minlength=p["n"] + 1)[1:] > 0
            fires.append(pd.DataFrame({"day": p["day"], "max": p["max"], "sum": p["sum"], "found": found}))
        if not speed_too:
            continue
        # speed: new VIIRS fires
        alerts_near = Near(a.lat.values, a.lon.values, a.ts.values)
        for p in (q for q in w.passes if q["block"] == b):
            if not p["n"]:
                continue
            la, lo = w.lat[p["fr"], p["fc"]], w.lon[p["fr"], p["fc"]]
            old = np.array([any_in(t, p["ts"] - H48, p["ts"] - 1800) for t in w.viirs.times(la, lo)])
            at = alerts_near.times(la, lo)
            for c in range(1, p["n"] + 1):
                i = np.nonzero(p["fcl"] == c)[0]
                if old[i].any():
                    continue
                t = np.concatenate([at[j] for j in i])
                t = t[(t >= p["ts"] - H12) & (t <= p["ts"] + H12)]
                speed.append({"day": p["day"], "ts": p["ts"], "lat": float(la[i].mean()), "lon": float(lo[i].mean()),
                              "lead": (p["ts"] - t.min()) / 60 if len(t) else np.nan})
    return {"E": pd.concat(Es, ignore_index=True), "F": pd.concat(fires, ignore_index=True),
            "pix": pd.DataFrame(pix, columns=["day", "alarms", "tp"]), "S": pd.DataFrame(speed)}


def ci(days, fn, rng, n=1000):
    """95% interval by re-drawing whole days."""
    v = [fn(rng.choice(days, len(days))) for _ in range(n)]
    v = np.array([x for x in v if x == x])
    return [round(float(np.percentile(v, q)), 4) for q in (2.5, 97.5)] if len(v) else None


def share(tab, num, den, days):
    g = tab.groupby("day")[[num, den]].sum().reindex(days, fill_value=0)
    nu, de = g[num].to_dict(), g[den].to_dict()
    return lambda ds: (sum(nu[d] for d in ds) / max(sum(de[d] for d in ds), 1e-9)) if sum(de[d] for d in ds) else np.nan


def summary(w, r, rng):
    days = list(w.D[w.D.scored].date)
    fire_days = list(w.D[w.D.scored & (w.D.season == "fire")].date)
    val = lambda f, d=days: {"value": None if (v := f(d)) != v else round(float(v), 4), "ci": ci(d, f, rng)}  # noqa: E731
    out = {"fires": {}, "fires_by_sum": {}}
    F = r["F"].assign(one=1)
    for key, name in (("fires", "max"), ("fires_by_sum", "sum")):
        for lab, lo, hi in BINS + [("any", 0, 1e9)]:
            g = F[(F[name] >= lo) & (F[name] < hi)]
            out[key][lab] = {"n": len(g), **val(share(g, "found", "one", days))}
    E = r["E"].assign(one=1)
    for s in ("real", "false", "doubtful"):
        E[s] = E.status == s
    E["known"] = E.real | E.false
    E["notreal"] = ~E.real
    E["hour"] = ((E.start // 3600) - 3) % 24
    per_day = lambda c: (lambda g: (lambda ds: sum(g.get(d, 0) for d in ds) / len(ds)))(E.groupby("day")[c].sum().to_dict())  # noqa: E731,E501
    out["events"] = {"n": len(E), **{s: int(E[s].sum()) for s in ("real", "false", "doubtful")},
                     "real_or_seen_before": int(E.real_or_seen_before.sum()) if len(E) else 0,
                     "confirmed_by_luck": round(float(E.luck.mean()), 4) if len(E) else None}
    out["precision_known"] = val(share(E, "real", "known", days))
    out["precision_strict"] = val(share(E, "real", "one", days))
    out["false_per_day_season"] = val(per_day("false"), fire_days)
    out["false_or_doubtful_per_day_season"] = val(per_day("notreal"), fire_days)
    out["false_per_day_all"] = val(per_day("false"))
    h = E.groupby("hour")[["one", "real", "false", "doubtful"]].sum().reindex(range(24), fill_value=0).astype(int)
    out["by_hour"] = h.rename(columns={"one": "events"}).to_dict("index")
    hh = h[h.one >= 20]
    out["worst_hour"] = None if not len(hh) else {
        "known": round(float((hh.real / (hh.real + hh.false).clip(lower=1)).min()), 4),
        "strict": round(float((hh.real / hh.one).min()), 4), "hour_strict": int((hh.real / hh.one).idxmin()),
        "hours_with_20_events": len(hh)}
    out["pixel_precision"] = val(share(r["pix"], "tp", "alarms", days))
    s = r["S"]
    s = s.assign(seen=s.lead.notna(), before=s.lead > 0) if len(s) else pd.DataFrame(columns=["day", "seen", "before", "lead"])
    out["speed"] = {"new_fires": len(s), "seen": int(s.seen.sum()), "flagged_before": val(share(s, "before", "seen", days)),
                    "median_lead_viirs_min": round(float(s.lead.median()), 1) if s.seen.any() else None,
                    "median_lead_firms_min": round(float(s.lead.median()) + 180, 1) if s.seen.any() else None}
    return out


def verdicts(m, n, tie):
    """The targets that can be read here. m: model summary, n: NOAA strict summary, same rule."""
    v = {}
    put = lambda k, x, t, ok: v.__setitem__(k, {"value": x, "target": t, "pass": ok})  # noqa: E731
    for k, b, t in (("D1", ">=100 MW", .9), ("D2", "50-100 MW", .75), ("D3", "10-50 MW", .4), ("D4", "5-10 MW", .15),
                    ("D5", "any", .3)):
        x = m["fires"][b]["value"]
        put(k, x, t, None if x is None else x >= t)
    put("D6", None, "beats NOAA in every size group",
        all((m["fires"][b[0]]["value"] or 0) > (n["fires"][b[0]]["value"] or 0) for b in BINS))

    def both(k, a, b, t, ok):
        put(k, [a, b], t, None if a is None or b is None else "yes" if ok(a) and ok(b) else "partly" if ok(a) else "no")
    both("F1", m["precision_known"]["value"], m["precision_strict"]["value"], .5, lambda x: x >= .5)
    wh = m["worst_hour"] or {"known": None, "strict": None}
    both("F2", wh["known"], wh["strict"], .3, lambda x: x >= .3)
    fa, fb = m["false_per_day_season"]["value"], m["false_or_doubtful_per_day_season"]["value"]
    both("F3", fa, fb, 10, lambda x: x <= 10)
    x, y = m["pixel_precision"]["value"], n["pixel_precision"]["value"]
    put("F4", [x, y], "NOAA strict - 0.05", None if x is None or y is None else x >= y - .05)
    q = n["false_per_day_all"]["value"]
    put("F5", [m["false_per_day_all"]["value"], q], "<= 3x NOAA", m["false_per_day_all"]["value"] <= 3 * (q or 0))
    x = m["speed"]["flagged_before"]["value"]
    put("S1", x, .4, None if x is None else x >= .4)
    x = m["speed"]["median_lead_firms_min"]
    put("S2", x, 60, None if x is None else x >= 60)
    put("S3", tie, .6, None if tie is None else tie >= .6)
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="dev")
    ap.add_argument("--score", default="E13")
    ap.add_argument("--thr", type=float, required=True)
    ap.add_argument("--folder", default="allday")
    ap.add_argument("--area", default="arg", choices=("arg", "region"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    w = World(a.set, a.area, a.score, a.folder)
    print(f"{w.D.block.nunique()} blocks, {int(w.D.scored.sum())} scored days, {len(w.passes)} VIIRS overpasses; "
          f"incomplete blocks left out: {w.missing_blocks}", flush=True)
    rep = {"set": a.set, "score": a.score, "threshold": a.thr, "area": a.area, "missing_blocks": w.missing_blocks,
           "scored_days": int(w.D.scored.sum()), "overpasses": len(w.passes), "rules": {}}
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    for rule in ("first", "2of3"):
        for hot in (False, True):
            name = rule + ("+mask" if hot else "")
            rng = np.random.default_rng(0)
            m, n = run(w, a.score, a.thr, rule, hot, rng), run(w, "fdc_fire", NOAA_STRICT, rule, hot, rng)
            both = m["S"].lead.notna() & n["S"].lead.notna()     # same fires, same order in both tables
            tie = round(float((m["S"].lead[both] >= n["S"].lead[both]).mean()), 4) if both.any() else None
            sm, sn = summary(w, m, rng), summary(w, n, rng)
            rep["rules"][name] = {"model": sm, "noaa_strict": sn, "fires_both_see": int(both.sum()),
                                  "targets": verdicts(sm, sn, tie)}
            m["E"].to_csv(out.with_name(f"{out.stem}_events_{name.replace('+', '_')}.csv"), index=False)
            print(name, json.dumps(rep["rules"][name]["targets"]), flush=True)
            out.write_text(json.dumps(rep, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)),
                           encoding="utf-8")


if __name__ == "__main__":
    main()
