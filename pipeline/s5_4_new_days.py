"""Stage 5.4: the test on new days (rules written before any result: research/16_path_to_live.md, section 6).

Three systems on 23 to 29 December 2026, days no model or rule was chosen with, all frozen beforehand:
  live       W02 raw > 2.0, 2 of 3 images: what runs today
  candidate  results/stage4/combine/candidate.json (reviewers, or the tree's own yes from 15 to 23 h)
  new        results/stage4/combine/candidate_noaa.json (reviewers, or NOAA's strict code there)
plus NOAA's strict code alone and the detector alone, for reference. 22 December is only the day before (history).

  harvest   one day, on GitHub (.github/workflows/new_days.yml): every image scored and the reviewer's questions made with the
            programs of Stage 4 (s4_1_harvest.py, s4_6_looks.py). Nothing is labelled here.
            2024-12-28, a development day, is made too: its answers must equal the ones known from Kaggle.
  judge     the three systems with the scorecard's own code (s4_scorecard.py), and NASA's near-real-time points: confirmed = a VIIRS
            (NOAA-20, NOAA-21) or MODIS point within 5 km of the alert's first-hour pixels in the 12 h after it starts.
These days are not among the locked ones (results/stage3/days.csv, results/dataset_v2/passes_selected.csv end on 28 November 2026).

Run:  python -X utf8 pipeline/s5_4_new_days.py harvest --date 2026-12-23 --out folder
      python -X utf8 pipeline/s5_4_new_days.py judge --days folder --r03 R03.lgb.txt --r04 R04.lgb.txt --firms folder --out folder
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import s4_7_combine as J  # noqa: E402

C, S, alerts = J.C, J.C.S, J.C.alerts
DAYS = [f"2026-12-{d}" for d in range(22, 30)]          # the first one only as history
CHECK = "2024-12-28"
RULE = json.loads((C.RESULTS / "stage4" / "combine" / "candidate_noaa.json").read_text(encoding="utf-8"))
prob = lambda x: float(1 / (1 + np.exp(-x)))  # noqa: E731
KEEP = ["scan", "row", "col", "lat", "lon", "fdc_fire", "E13", "W02"]
secs = lambda t: pd.to_datetime(t).values.astype("datetime64[s]").astype("int64")  # noqa: E731


def harvest(date, out):
    import s4_1_harvest as H
    import s4_6_looks as L
    import s5_1_live as live
    if date not in (*DAYS, CHECK):
        sys.exit("not a day of this test")
    m = pd.Timestamp(date).month
    p = live.inputs(["grid.npz", "keep_mask.npz", "masks_s3.npz", "E13.lgb.txt", "W02.lgb.txt", *(f"normal_{m:02d}_{h:02d}.npz" for h in range(24))])
    H.OUT.mkdir(parents=True, exist_ok=True)
    H.THREADS = os.cpu_count()
    x = H.day(date, p["E13.lgb.txt"], p["W02.lgb.txt"])
    print(json.dumps(x, default=str), flush=True)
    if x["status"] != "ok":
        sys.exit(1)
    y = L.day(date, "new", H.OUT)
    print(json.dumps(y, default=str), flush=True)
    if y["status"] != "ok":
        sys.exit(1)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    pd.read_parquet(H.OUT / f"{date}.parquet", columns=KEEP).to_parquet(out / f"{date}_pixels.parquet", index=False)
    (L.OUT / f"{date}.parquet").rename(out / f"{date}_looks.parquet")
    (out / f"{date}.json").write_text(json.dumps({"harvest": x, "looks": y}, indent=1, default=str), encoding="utf-8")


class Day(J.Day):
    """The new rule beside the candidate, which stays as it is in s4_7_combine.py."""

    def __init__(self, df, det, date, a0, shape, R, warm=False):
        super().__init__(df, det, date, a0, shape, R, warm)
        ts = df.scan.values.astype("datetime64[s]").astype("int64")
        n = df[(ts >= a0 - 3600) & (ts < a0 + S.H24) & (df.fdc_fire.values > S.NOAA_STRICT)]
        n = pd.DataFrame({"ts": secs(n.scan), "row": n.row.values.astype("int64"), "col": n["col"].values.astype("int64")})
        n = pd.concat([n.assign(row=n.row + i, col=n["col"] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]).drop_duplicates()
        m = self.px[["ts", "row", "col", "i"]].astype("int64").merge(n, on=["ts", "row", "col"])
        self.noaa = {i: np.unique(g.ts.values) for i, g in m.groupby("i")}

    def decide(self, v, sent_before):
        if v["name"] != "NOAA_RULE":
            return super().decide(v, sent_before)
        ok = np.full(len(self.start), C.NEVER)
        old = self.px[self.px.ts < self.a0]
        before = {i for i, t, r, c in zip(old.i, old.ts, old.row, old["col"]) if (t, r, c) in sent_before}
        for i in range(len(ok)):            # in time order
            if i in before:
                ok[i] = self.start[i]
                continue
            if i in self.asked:
                t, p = self.asked[i]
                yes = (p >= v["t0"]) | (np.isin(t, self.noaa.get(i, [])) & (p >= v["noaa_min"]))
                if yes.any():
                    first_own = np.argmax(p >= v["t0"]) if (p >= v["t0"]).any() else None
                    k = np.argmax(yes)
                    ok[i] = self.start[i] if k == 0 and first_own == 0 else t[k]
            near = min((ok[j] for j in self.links.get(i, [])), default=C.NEVER)
            if near < C.NEVER:
                ok[i] = min(ok[i], max(near, self.start[i]))
        return ok


VARIANTS = [{"option": "C", "keep": 0.4, "later": 0.0, "t0": t, "t1": t, "name": n, "warmup": "own", "id": n, **x} for n, t, x in (
    ("HYBRID", prob(J.FROZEN["threshold_log_odds"]), {}),
    ("NOAA_RULE", prob(RULE["threshold_log_odds"]), {"noaa_min": prob(RULE["noaa_min_log_odds"])}))]


def points(folder):
    """NASA's near-real-time files, all the downloads together (each holds 7 days)."""
    P = []
    for name in ("VIIRS_NOAA-20", "VIIRS_NOAA-21", "MODIS"):
        d = pd.concat([pd.read_csv(f) for f in sorted(Path(folder).glob(f"{name}_7d*.csv"))]).drop_duplicates(["latitude", "longitude", "acq_date", "acq_time"])
        c = d.confidence.astype(str)
        d = d[(pd.to_numeric(c, errors="coerce") >= 30) if name == "MODIS" else ~c.isin(["l", "low"])]
        t = pd.to_datetime(d.acq_date + " " + d.acq_time.astype(str).str.replace(":", "").str.zfill(4), format="%Y-%m-%d %H%M")
        P.append(pd.DataFrame({"lat": d.latitude, "lon": d.longitude, "ts": secs(t)}))
        print(name, len(d), "points, from", t.min(), "to", t.max())
    P = pd.concat(P, ignore_index=True)
    return S.Near(P.lat.values, P.lon.values, P.ts.values), int(P.ts.max())


def new_events(px, col, thr, rule, area, polar, lo, hi):
    """New alerts over Argentina that start in [lo, hi), confirmed or not: s3_3_scorecard.run without clouds."""
    a, E = alerts.events(alerts.alert_pixels(px, col, thr, area.shape, rule), area.shape)
    E = E[E.new & (E.start >= lo) & (E.start < hi) & area[E.row.values, E["col"].values]].reset_index(drop=True)
    e0 = E.set_index("event").start
    f = a[a.event.isin(e0.index)]
    f = f[f.ts.values <= e0.loc[f.event.values].values + 3600].drop_duplicates(["event", "row", "col"])
    real = {}
    for ev, ts in zip(f.event.values, polar.times(f.lat.values, f.lon.values)):
        real[ev] = real.get(ev, False) or S.any_in(ts, e0.loc[ev], e0.loc[ev] + S.H12)
    return E.assign(real=[real.get(e, False) for e in E.event], hour=(E.start // 3600 - 3) % 24, day=(E.start - lo) // S.H24)


def reviewers(looks, r03, r04):
    import lightgbm as lgb
    s = []
    for n, f in (("R03", r03), ("R04", r04)):
        assert hashlib.sha256(Path(f).read_bytes()).hexdigest() == RULE["reviewers"][n] == J.FROZEN["reviewers"][n], n
        m = lgb.Booster(model_file=str(f))
        s.append(J.logit(m.predict(looks[m.feature_name()].astype("float32"))))
    return looks[["date", "ts", "row", "col"]].assign(R03=s[0], R04=s[1], score=1 / (1 + np.exp(-(s[0] + s[1]) / 2)))


def judge(a):
    d, out = Path(a.days), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    read = lambda k: pd.concat([pd.read_parquet(d / f"{x}_{k}.parquet") for x in DAYS], ignore_index=True)  # noqa: E731
    area = np.load(S.S2 / "masks_s3.npz")["arg"]
    log = {x: json.loads((d / f"{x}.json").read_text(encoding="utf-8")) for x in DAYS}
    R = reviewers(read("looks"), a.r03, a.r04)
    polar, newest = points(a.firms)
    px = C.only_argentina(read("pixels").drop_duplicates(["scan", "row", "col"]), "W02", area)
    a0 = {x: int(pd.Timestamp(x).timestamp()) + 3 * 3600 for x in DAYS}
    lo, hi = a0[DAYS[1]], a0[DAYS[-1]] + S.H24
    assert newest >= hi + S.H12, f"NASA's points end {pd.Timestamp(newest, unit='s')}: the last alerts can't be checked yet"
    alerts.binary_dilation = C.widen
    days = [Day(px, "W02", x, a0[x], area.shape, R, warm=x == DAYS[0]) for x in DAYS]
    E = {"live": new_events(px, "W02", C.TREE["threshold_raw"], C.TREE["rule"], area, polar, lo, hi),
         "detector": new_events(px, "W02", C.THR, C.RULE, area, polar, lo, hi),
         "noaa": new_events(px, "fdc_fire", S.NOAA_STRICT, C.RULE, area, polar, lo, hi)}
    for n, v in zip(("candidate", "new"), VARIANTS):
        E[n] = new_events(C.stream(days, v), "REV", 0.5, "first", area, polar, lo, hi)
    n_days, rows = len(DAYS) - 1, {}
    for n, e in E.items():
        aft = e.hour.between(15, 23)
        rows[n] = {"alerts": len(e), "confirmed": int(e.real.sum()), "share_confirmed": round(float(e.real.mean()), 3),
                   "unconfirmed_per_day": round(float((~e.real).sum() / n_days), 1), "unconfirmed_per_day_15_23h": round(float((~e.real & aft).sum() / n_days), 1),
                   "confirmed_15_23h": int((e.real & aft).sum()), "unconfirmed_by_day": np.bincount(e.day[~e.real], minlength=n_days).tolist(),
                   "confirmed_by_day": np.bincount(e.day[e.real], minlength=n_days).tolist()}
        e.to_csv(out / f"new_days_{n}.csv", index=False)
    u, c = (np.array([rows[n][k] for n in ("live", "new")], float) for k in ("unconfirmed_by_day", "confirmed_by_day"))
    i = np.random.default_rng(0).integers(0, n_days, (4000, n_days))
    boot = lambda x: np.round(np.percentile(x[1][i].sum(1) / x[0][i].sum(1), [2.5, 97.5]), 2).tolist()  # noqa: E731
    left, kept = u[1].sum() / u[0].sum(), c[1].sum() / c[0].sum()
    rep = {"days": DAYS[1:], "systems": rows, "unconfirmed_new_over_live": round(left, 3), "confirmed_new_over_live": round(kept, 3),
           "interval_95": {"unconfirmed": boot(u), "confirmed": boot(c)}, "pass": bool(left <= 0.75 and kept >= 0.90),
           "without_score": sum(x.unmatched for x in days), "images": {x: [log[x]["harvest"]["done"], log[x]["harvest"]["available"]] for x in DAYS},
           "newest_nasa_point": str(pd.Timestamp(newest, unit="s"))}
    if (d / f"{CHECK}_looks.parquet").exists() and a.known:
        k = reviewers(pd.read_parquet(d / f"{CHECK}_looks.parquet"), a.r03, a.r04)
        o = pd.read_parquet(a.known, columns=["date", "ts", "row", "col", "score"]).rename(columns={"score": "known"})
        o = o[o.date.astype(str) == CHECK]
        m = k.astype({"row": "int64", "col": "int64"}).merge(o.astype({"row": "int64", "col": "int64"}).drop(columns="date"), on=["ts", "row", "col"], how="outer")
        rep["check_2024_12_28"] = {"questions": len(k), "known": len(o), "not_matched": int(m[["score", "known"]].isna().any(axis=1).sum()),
                                   "max_difference_R03": float(np.nanmax(np.abs(1 / (1 + np.exp(-m.R03)) - m.known)))}
    (out / "new_days.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))


C.Day = Day

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["harvest", "judge"])
    ap.add_argument("--out", required=True)
    for k in ("date", "days", "r03", "r04", "firms", "known"):
        ap.add_argument(f"--{k}", default="")
    a = ap.parse_args()
    harvest(a.date, a.out) if a.what == "harvest" else judge(a)
