"""Stage 4, version 3 (R03), step 1: the reviewer that keeps asking (research/14_stage4_plan.md, section 11).

R01 and R02 are asked when a spot is born, and a "no" silences it for the day. R03 can be asked at every image in which
the spot still alarms, and sees what happened there up to that moment. This program makes those questions ("looks").

A look = one spot (an event of the detector, W02 raw > 0.5, rule "fast"; same day only, plus the hour before) at one
image where it alarms, at its strongest alert pixel. Every spot is asked: new ones, ones near an earlier spot, and ones
already burning at 03:00 UTC.

Inputs, all from images up to the look:
  now       the detector's inputs at that pixel
  h_...     the place's history that day: every candidate pixel within 3 pixels of it. How long it has alarmed, how often,
            how strong now / at birth / at most, the trend, how many pixels, NOAA's alarms, drift, other alarms around
  p_...     the summary of the patches when the place first alarmed (src/fires/patch_features.py), if one was saved
Label of a look at time t, as the scorecard labels an alert that goes out at t: real = a VIIRS or MODIS point within 5 km
of the spot's pixels of the next hour, in the 12 h after t; false = none, and a clear VIIRS look in those 12 h; doubtful = rest.

Training days: the looks nearest to 0, 10, 20, 30, 60, 90, 120, 180, 240, 360 and 480 minutes after the spot's birth, doubtful
ones left out. Development and warm-up days: every look (labels only at those ages; the scorecard makes its own).

Out in stage2/looks/: <date>.parquet and <date>.json (counts; written last).
Run:  python -X utf8 pipeline/s4_6_looks.py --runs train00,train01 | --dates 2022-01-06 [--workers 4] [--report out.json]
"""
import argparse
import json
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import s4_2_examples as X  # noqa: E402
from fires import alerts, labels2, orbit, patch_features  # noqa: E402
from fires.config import RESULTS  # noqa: E402

SC, S2, OUT = X.SC, X.S2, X.S2 / "looks"
AGES = np.array([0, 10, 20, 30, 60, 90, 120, 180, 240, 360, 480]) * 60
WIN, CROWD, H1 = 3, 25, 3600
NOT_INPUTS = {"date", "set", "event", "kind", "start", "row0", "col0", "ts", "row", "col", "lat", "lon", "label", "arg", "age_asked"}


def history(t, r, c, H, scans):
    """Numbers of the place up to t. H: its candidate rows (dict of arrays, any order, all with ts <= t)."""
    f = {}
    ts, w, on = H["ts"], H["W02"], H["alert"]
    first = ts[on].min()
    imgs = np.unique(ts[on])
    n_all = np.searchsorted(scans, t, "right") - np.searchsorted(scans, first)
    f["age_min"], f["images_on"], f["share_on"] = (t - first) / 60, len(imgs), len(imgs) / max(n_all, 1)
    f["images_on_60"] = int((imgs > t - H1).sum())
    f["gap_min"] = (t - imgs[-2]) / 60 if len(imgs) > 1 else np.nan
    f["cand_before_birth"] = len(np.unique(ts[(ts < first) & (ts >= first - H1)]))
    now, birth = ts == t, ts == first
    for k in ("W02", "E13", "d_anom", "t7"):
        v = H[k]
        a, b, m = v[now].max(), v[birth].max(), v.max()
        f[f"{k}_now"], f[f"{k}_birth"], f[f"{k}_max"] = a, b, m
        f[f"{k}_up"], f[f"{k}_below_max"] = a - b, m - a
        last = [v[ts == s].max() if (ts == s).any() else np.nan for s in scans[max(np.searchsorted(scans, t) - 6, 0):np.searchsorted(scans, t) + 1]]
        last = np.array(last, float)
        g = ~np.isnan(last)
        x = np.arange(len(last))[g]
        f[f"{k}_slope"] = np.polyfit(x, last[g], 1)[0] if g.sum() >= 3 else np.nan
        f[f"{k}_sd_hour"] = last[g].std() if g.sum() >= 3 else np.nan
    f["since_peak_min"] = (t - ts[np.argmax(w)]) / 60
    f["w_mean_on"] = w[on].mean()
    f["strong_images"] = len(np.unique(ts[w > 2.0]))            # images where the live tree would alarm
    f["strong_now"] = int((w[now] > 2.0).sum())
    f["px_now"], f["px_birth"] = int((on & now).sum()), int((on & birth).sum())
    f["px_max"] = np.unique(ts[on], return_counts=True)[1].max()
    pos = H["row"] * 100000 + H["col"]
    f["px_ever"] = len(np.unique(pos[on]))
    f["noaa_images"], f["noaa_now"] = len(np.unique(ts[H["fdc_fire"] > 0])), int((H["fdc_fire"][now] > 0).any())
    a, b = on & now, on & birth
    f["drift_px"] = float(np.hypot(H["row"][a].mean() - H["row"][b].mean(), H["col"][a].mean() - H["col"][b].mean()))
    return f


def labels(L, a, P, polar, cloud):
    """The scorecard's label for an alert that goes out at each look."""
    place = L.drop_duplicates("event")
    times = {}
    for e in place.itertuples():
        g = L.ts.values[L.event.values == e.event]
        c = P[(P.ts > g.min() - 1800) & (P.ts < g.max() + X.H12 + 1800)]
        got = []
        for p in c.itertuples():
            xt, tv = orbit.view_grid(np.array([e.lat0]), np.array([e.lon0]), p.t_node_s, p.ltan, bool(p.day))
            if abs(xt[0]) <= labels2.OBS_XTRACK_KM:
                got.append(float(tv[0]))
        times[e.event] = np.array(got)
    pts = polar.times(a.lat.values, a.lon.values)
    ev = {k: np.sort(v) for k, v in a.groupby("event").indices.items()}
    ats = a.ts.values
    lab, need = [], []
    for q in L.itertuples():
        i = ev[q.event]
        i = i[(ats[i] >= q.ts) & (ats[i] <= q.ts + H1)]
        real = any(SC.any_in(pts[j], q.ts, q.ts + X.H12) for j in i)
        lab.append("real" if real else "")
        t = times[q.event]
        need.append(np.empty(0) if real else t[(t >= q.ts) & (t <= q.ts + X.H12)])
    n = cloud.load(sorted({t for v in need for t in v}))
    out = [x or ("false" if any(cloud.at(t, r, c) is False for t in v) else "doubtful")
           for x, v, r, c in zip(lab, need, L.row0, L.col0)]
    return out, n


def day(date, which, folder):
    t0, info = time.time(), {"date": date, "set": which}
    try:
        X.F._setup([])
        folder, shape = Path(folder), X.F._c["keep"].shape
        a0 = int((pd.Timestamp(date) + pd.Timedelta(hours=3)).timestamp())
        log = json.loads((folder / f"{date}.json").read_text(encoding="utf-8"))
        if log.get("images_with_errors") != 0:
            raise ValueError(f"harvest with image errors: {log.get('images_with_errors')}")
        df = pd.read_parquet(folder / f"{date}.parquet")
        df["ts"] = df.scan.values.astype("datetime64[s]").astype("int64")
        df = df.astype({"row": "int64", "col": "int64"})
        with np.load(folder / f"{date}_cloud.npz") as z:
            scans = np.sort(z["scan"].astype("datetime64[s]").astype("int64"))
        a, E = alerts.events(alerts.alert_pixels(df[df.W02 > X.THR], "W02", X.THR, shape, X.RULE), shape)
        a = a.astype({"row": "int64", "col": "int64"})
        E["kind"] = np.where(E.start < a0, "before", np.where(E.new, "new", "near"))
        df = df.merge(a[["ts", "row", "col", "event"]], on=["ts", "row", "col"], how="left", validate="one_to_one")
        df["alert"] = df.event.notna()
        # one look per spot and image, at its strongest alert pixel
        L = df[df.alert & (df.ts >= a0)].sort_values("W02", ascending=False, kind="stable").drop_duplicates(["event", "ts"])
        L = L.assign(event=L.event.astype("int64")).merge(
            E[["event", "start", "row", "col", "lat", "lon", "kind"]].rename(
                columns={"row": "row0", "col": "col0", "lat": "lat0", "lon": "lon0"}), on="event")
        L = L.sort_values(["event", "ts"]).reset_index(drop=True)
        birth = L.groupby("event").ts.transform("min").values                  # first question of this day
        near = np.abs((L.ts.values - birth)[:, None] - AGES[None]).min(1) <= 120
        L["age_asked"] = near
        if which == "train":
            L = L[near].reset_index(drop=True)
        info["looks"], info["spots"] = len(L), int(L.event.nunique())
        # labels, at the ages used to train ("new": days newer than the archive of fire points, no labels here)
        lo, hi = (pd.Timestamp(a0 + d, unit="s") for d in (-X.H12, X.H24 + X.H12))
        L["label"] = ""
        if which != "new":
            P = pd.read_parquet(S2 / "passes.parquet")
            P = P[(P.t_med >= lo) & (P.t_med <= hi + pd.Timedelta(hours=1))].assign(ts=lambda d: SC.secs(d.t_med))
            m = L.age_asked.values
            lab, info["cloud_images_read"] = labels(L[m], a, P, X.points(lo, hi), X.Clouds(folder / f"{date}_cloud.npz"))
            L.loc[m, "label"] = lab
        if which == "train":
            L = L[L.label != "doubtful"].reset_index(drop=True)
        # history around each look
        cols = ["ts", "W02", "E13", "d_anom", "t7", "alert", "row", "col", "fdc_fire"]
        V = {k: df[k].values for k in cols}
        tree = cKDTree(np.c_[V["row"], V["col"]].astype(float))
        by = {s: g for s, g in a.groupby("ts")[["row", "col"]]}
        rows = []
        for q in L.itertuples():
            i = np.asarray(tree.query_ball_point([q.row, q.col], WIN + .1, p=np.inf), int)
            i = i[V["ts"][i] <= q.ts]
            f = history(q.ts, q.row, q.col, {k: V[k][i] for k in cols}, scans)
            g = by[q.ts]
            d = np.maximum(np.abs(g.row.values - q.row), np.abs(g["col"].values - q.col))
            f["others_near"] = int(((d > WIN) & (d <= CROWD)).sum())
            f["first"] = int(V["ts"][i][V["alert"][i]].min())
            rows.append(f)
        S = pd.DataFrame(rows).add_prefix("h_")
        first = S.pop("h_first").values
        # patches saved when the place first alarmed
        with np.load(folder / f"{date}_patch.npz") as z:
            Z = pd.DataFrame({k: z[k] for k in ("ts", "row", "col")}).astype("int64")
            k = (z["bands"].shape[-1] - 32) // 2
            s = slice(k, k + 32)
            Q = pd.DataFrame(patch_features.summary(z["bands"][..., s, s], z["fdc"][..., s, s], z["ok"])).add_prefix("p_")
        zt = {t: g.index.values for t, g in Z.groupby("ts")}
        pick = np.full(len(L), -1)
        for n, (t, r, c) in enumerate(zip(first, L.row, L.col)):
            j = zt.get(t)
            if j is not None:
                d = np.maximum(np.abs(Z.row.values[j] - r), np.abs(Z["col"].values[j] - c))
                if d.min() <= WIN:
                    pick[n] = j[np.argmin(d)]
        Q = Q.reindex(pick).reset_index(drop=True)
        info["share_with_patch"] = round(float((pick >= 0).mean()), 3)
        L["arg"] = np.load(S2 / "masks_s3.npz")["arg"][L.row0, L.col0]
        L["hour"] = (L.ts // 3600 - 3) % 24
        L = pd.concat([L.drop(columns=["scan", "alert", "lat0", "lon0"]), S, Q], axis=1)
        L.insert(0, "date", date)
        L.insert(1, "set", which)
        num = [c for c in L if c not in NOT_INPUTS]
        L[num] = L[num].astype("float32")
        OUT.mkdir(parents=True, exist_ok=True)
        L.to_parquet(OUT / f"{date}.parquet", index=False)
        info.update(kept=len(L), labels=L.label.value_counts().to_dict(), kinds=L.drop_duplicates("event").kind.value_counts().to_dict(),
                    inputs=len(num), status="ok")
    except Exception as e:
        info.update(status=f"error: {e!r}", trace=traceback.format_exc(limit=5))
    info["seconds"] = round(time.time() - t0, 1)
    if info["status"] == "ok":
        (OUT / f"{date}.json").write_text(json.dumps(info), encoding="utf-8")
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dates", default="")
    ap.add_argument("--runs", default="")
    ap.add_argument("--harvest", default=str(S2 / "harvest"))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--report", default=str(OUT / "looks_report.json"))
    a = ap.parse_args()
    D = pd.read_csv(RESULTS / "stage4" / "harvest_days.csv")
    D = D[D.date.isin(a.dates.split(",")) | D.run.isin(a.runs.split(","))]
    if not len(D):
        sys.exit("no days: give --dates or --runs")
    if (pd.to_datetime(D[D.set == "train"].date) >= pd.Timestamp("2024-01-01")).any() or (pd.to_datetime(D.date) >= pd.Timestamp("2025-07-01")).any():
        sys.exit("training days must be before 2024, and the locked days stay closed")
    absent = [d for d in D.date if not (Path(a.harvest) / f"{d}.json").exists()]
    if absent:
        sys.exit(f"not harvested: {absent}")
    infos = []
    with ProcessPoolExecutor(min(a.workers, len(D))) as ex:
        for x in ex.map(day, D.date, D.set, [a.harvest] * len(D)):
            infos.append(x)
            print(x, flush=True)
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text(json.dumps(infos, indent=1), encoding="utf-8")
    if any(x["status"] != "ok" for x in infos):
        sys.exit(1)


if __name__ == "__main__":
    main()
