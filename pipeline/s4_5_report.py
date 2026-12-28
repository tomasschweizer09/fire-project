"""Stage 4 error analysis, step 2: the tables. Reads s4_5_errors.py (blocks), s4_5_alerts.py and s4_5_scars.py.

Out: results/stage4/errors/summary.json, big_fires.csv (the 37 fires >= 100 MW, one by one), false_maybe_real.csv
Run: python -X utf8 pipeline/s4_5_report.py
"""
import json
import pickle

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact
from sklearn.metrics import roc_auc_score

import s4_5_alerts as L

OUT = L.RESULTS / "stage4" / "errors"
KEYS = ["R01_A_0.7", "R02_A_0.7", "R01_B_0.75_0", "R02_B_0.75_0"]
BINS = [0, 5, 10, 50, 100, 1e9]
NAMES = ["0-5 MW", "5-10 MW", "10-50 MW", "50-100 MW", ">=100 MW"]


def clock(ts):
    return pd.Timestamp(int(ts) - 10800, unit="s").strftime("%H:%M")


def spots(det):
    """The detector's spots at a fire, in words: kind, start, scores of the three looks, and the spot it follows."""
    f = lambda x: f"{x['kind']} {clock(x['start'])} " + ("/".join(map(str, x["scores"])) if x["scores"][0] == x["scores"][0]  # noqa: E731
                                                         else "no score of its own") + (" sent" if x["ok"] < 10**12 else " silent")
    return "; ".join(f(d) + (" <- " + " + ".join(f(x) for x in d["links"][:3]) if d["links"] else "") for d in det)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    P = [pickle.load(open(L.OUT / f"dev{b:02d}.pkl", "rb")) for b in range(10)]
    A = pd.read_parquet(L.OUT / "alerts.parquet")
    D = pd.concat([p["days"] for p in P])
    D = D[D.scored]
    season, first = set(D[D.season == "fire"].date), set(D.groupby("block").date.min())
    F = pd.concat([p["fires"] for p in P], ignore_index=True)
    F["size"] = pd.cut(F.mw, BINS, right=False, labels=NAMES)
    rep = {"sources": {}, "why_lost": {}, "still_out": {}}
    ev = {}
    for k in P[0]["events"]:
        E = pd.concat([p["events"][k] for p in P], ignore_index=True)
        ev[k] = E
        e = E[E.day.isin(season)]
        rep["sources"][k] = {"false_or_doubtful_a_day": round((e.status != "real").sum() / len(season), 2),
                             "fires": round(F["found_" + k].mean(), 4), "big_fires": int(F[F.mw >= 100]["found_" + k].sum())}
    for k in KEYS:
        lost = F[F.found_detector & ~F["found_" + k]]
        rep["why_lost"][k] = {
            "by_size": pd.crosstab(F["why_" + k], F["size"]).to_dict("index"),
            "on_first_scored_day": lost[lost.day.isin(first)]["why_" + k].value_counts().to_dict(),
            "lost": len(lost), "of_them_the_live_tree_finds": int(lost.found_w02_live.sum())}
    both = F.found_detector & ~F["found_R01_A_0.7"], F.found_detector & ~F["found_R02_A_0.7"]
    rep["fires_lost"] = {"both": int((both[0] & both[1]).sum()), "only_R01": int((both[0] & ~both[1]).sum()),
                         "only_R02": int((~both[0] & both[1]).sum())}
    B = F[F.mw >= 100].copy()
    B["local"] = [pd.Timestamp(int(t) - 10800, unit="s").strftime("%Y-%m-%d %H:%M") for t in B.ts]
    for k in KEYS[:2]:
        B["spots_" + k[:3]] = B["det_" + k].map(spots)
    B["first_scored_day"] = B.day.isin(first)
    B = B[["local", "lat", "lon", "mw", "px", "first_scored_day", "w02_max", "found_noaa", "found_w02_live",
           *["why_" + k for k in KEYS], "spots_R01", "spots_R02"]].round({"lat": 3, "lon": 3, "mw": 0, "w02_max": 2})
    B.sort_values("local").to_csv(OUT / "big_fires.csv", index=False)

    att = A.rename(columns={"row0": "r0", "col0": "c0"}).drop(columns=["event", "lat", "lon", "row", "col"])
    out = {}
    for k in KEYS[:2]:
        E = ev[k].merge(att, left_on=["start", "row", "col"], right_on=["start", "r0", "c0"], how="left")
        out[k] = E
        e = E[E.status != "real"]
        f = e[e.status == "false"]
        q = f[f.n_clear > 0]
        m = lambda x: round(float(x.mean()), 3)  # noqa: E731
        near = f.point_12h_before | f.point_12_24h_after | f.low_confidence_12h | f.modis_low_12h
        rep["still_out"][k] = {
            "n": e.status.value_counts().to_dict(),
            "hours": {n: m(e.hour.isin(h)) for n, h in (("0-5", range(6)), ("6-8", range(6, 9)), ("9-11", range(9, 12)),
                                                        ("12-14", range(12, 15)), ("15-17", range(15, 18)), ("18-23", range(18, 24)))},
            "cover": e.cover.value_counts(normalize=True).round(3).to_dict(),
            "by_block": e.groupby("block").size().to_dict(),
            "cloud_near": m(e.p_cloud_11 > .1), "sun_below_horizon": m(e.sza > 90), "bright_band6": m(e.r6 > .25),
            "hot_mask": m(e.hot_mask), "static_viirs_points": m(e.static_points > 0),
            "false_only": {"one_image": m(f.images == 1), "point_12h_before": m(f.point_12h_before),
                           "point_48h_before": m(f.point_48h_before), "noaa_fire_at_start": m(f.fdc_fire > 0),
                           "point_24h_around_or_low_confidence": m(near), "or_48h_or_noaa":
                           m(near | f.point_48h_before | f.point_12_48h_after | (f.fdc_fire > 0)),
                           "stopped_1h_before_the_look": m(q.end_gap_min > 60), "still_alarming_at_the_look": m(q.end_gap_min <= 0),
                           "median_wait_h": round(float(q.wait_h.median()), 1)}}
    det = A[A.label == "false"]
    q = det[det.n_clear > 0]
    rep["all_false_of_the_detector"] = {"point_12h_before": round(det.point_12h_before.mean(), 3), "point_48h_before":
                                        round(det.point_48h_before.mean(), 3), "stopped_1h_before_the_look":
                                        round((q.end_gap_min > 60).mean(), 3), "noaa_fire_at_start": round((det.fdc_fire > 0).mean(), 3)}
    key = ["start", "row", "col"]
    m = out["R01_A_0.7"][key + ["status"]].merge(out["R02_A_0.7"][key + ["status"]], on=key, how="outer", indicator=True)
    m["real"] = m.status_x.fillna(m.status_y) == "real"
    rep["alerts_out"] = {n: {"real": int(g.real.sum()), "false_or_doubtful": int((~g.real).sum())}
                         for n, g in m.groupby(m._merge.map({"left_only": "only R01", "right_only": "only R02", "both": "both"}).astype(str))}
    # how the reviewers treat each hour and cover (first look, 70% of real alerts kept)
    real = A.label == "real"
    for k in ("R01", "R02"):
        A["yes_" + k] = A[k] >= np.quantile(A[k][real], .3, method="lower")
    H = pd.cut(A.hour, [-1, 5, 8, 11, 14, 18, 23], labels=["0-5", "6-8", "9-11", "12-14", "15-18", "19-23"])

    def split(by):
        return {str(n): {"alerts": len(g), "real_share": round((g.label == "real").mean(), 3), "wait_h": round(g.wait_h.median(), 1),
                         **{f"{k}_keeps_real": round(g[g.label == "real"]["yes_" + k].mean(), 3) for k in ("R01", "R02")},
                         **{f"{k}_lets_false": round(g[g.label != "real"]["yes_" + k].mean(), 3) for k in ("R01", "R02")}}
                for n, g in A.groupby(by, observed=True) if len(g) >= 20}
    rep["by_hour"], rep["by_cover"] = split(H), split("cover")
    lg = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))  # noqa: E731
    A["average"] = (lg(A.R01) + lg(A.R02)) / 2
    k, no, rep["alert_level"] = A.label != "doubtful", ~real & A.date.isin(season), {}
    for s in ("W02", "R01", "R02", "average"):
        at20 = np.sort(A[s][no])[::-1][20 * len(season)]
        rep["alert_level"][s] = {"auc": round(roc_auc_score(real[k], A[s][k]), 3), "real_kept_at_20_a_day": round(float((A[s][real] >= at20).mean()), 3),
                                 **{f"a_day_keeping_{c}": round((no & (A[s] >= np.quantile(A[s][real], 1 - c))).sum() / len(season), 1) for c in (.84, .7)}}
    R = pd.read_parquet(L.OUT / "scars.parquet")
    K = R[(R.state == "ok") & ((R.group == "real, accepted") | (R.other_points == 0))]
    g = {n: v.scar_ha.values for n, v in K.groupby("group")}
    rng, rep["scars"] = np.random.default_rng(0), {}
    G = [g["false, accepted"], g["false, refused"], g["real, accepted"]]
    for h in (5, 10):
        like = lambda x: ((x[0] >= h).mean() - (x[1] >= h).mean()) / ((x[2] >= h).mean() - (x[1] >= h).mean())  # noqa: E731
        bs = [like([rng.choice(x, len(x)) for x in G]) for _ in range(4000)]
        t = [[int((x >= h).sum()), int((x < h).sum())] for x in G]
        rep["scars"][f"{h}_ha"] = {"accepted_false": t[0], "refused_false": t[1], "real": t[2], "share_that_looks_real": round(float(like(G)), 2),
                                   "ci95": np.percentile(bs, [2.5, 97.5]).round(2).tolist(), "p_value": round(float(fisher_exact(t[:2])[1]), 3)}
    e = out["R02_A_0.7"].merge(R.loc[(R.state == "ok") & (R.other_points == 0), ["start", "lat", "lon", "scar_ha", "before", "after"]], on=["start", "lat", "lon"], how="left")
    e = e[(e.status == "false") & (e.point_12h_before | e.point_12_24h_after | e.low_confidence_12h | (e.fdc_fire > 0) | (e.scar_ha >= 10))]
    e["local"] = [pd.Timestamp(int(t) - 10800, unit="s").strftime("%Y-%m-%d %H:%M") for t in e.start]
    e[["local", "lat", "lon", "images", "R01", "R02", "cover", "wait_h", "end_gap_min", "point_12h_before", "point_12_24h_after",
       "low_confidence_12h", "fdc_fire", "scar_ha", "before", "after"]].round(3).to_csv(OUT / "false_maybe_real.csv", index=False)
    rep["false_maybe_real"] = len(e)
    (OUT / "summary.json").write_text(json.dumps(rep, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    print(json.dumps(rep, default=lambda o: o.item() if hasattr(o, "item") else str(o)))


if __name__ == "__main__":
    main()
