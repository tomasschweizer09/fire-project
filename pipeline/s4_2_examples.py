"""Stage 4.2: from the harvest to labelled examples for the reviewer (research/14_stage4_plan.md, step 4.2).

Per harvested day:
  1. Exact events: the scorecard's own code (src/fires/alerts.py) on the detector's alert pixels (W02 raw > 0.5, rule
     "fast"). Only the same day's history is known (training days stand alone), so "new" is slightly generous.
  2. Each new event gets the patch of its strongest first pixel (the harvest saved one per group of new pixels).
  3. Label, as in the scorecard (pipeline/s3_3_scorecard.py):
       real      a VIIRS or MODIS fire point within 5 km of the event's first-hour pixels in the 12 h after its start
       false     no such point, and a VIIRS overpass in those 12 h saw the place while NOAA's mask said clear
       doubtful  the rest (cloud, or no VIIRS look)
     The harvest has cloud masks of its own day only. An afternoon alert is checked by the 01:30 overpass of the NEXT
     day, so NOAA's mask for those overpasses is read from NOAA here; without it no afternoon alert could be "false".

Out in stage2/examples/:
  <date>.parquet   one row per new event: place, time, label, the detector's inputs at the strongest first pixel, and
                   columns that start with "later_" (known only after the alert: NEVER an input), and `patch`, its
                   position in the .npz (-1 = no patch kept)
  <date>_x.npz     bands (N, 7, 4, P, P) uint16, fdc (N, 7, P, P) int16, ok (N, 7), P = --patch, cut from the centre.
                   Doubtful events of training days have no patch (they are not used to train).
                   Also after_bands (N, 2, 4, P, P), after_fdc (N, 2, P, P), after_ok (N, 2): the same place 10 and 20
                   minutes AFTER the alert. Only for a second or third look (plan, section 9): never for the first.
  <date>_looks.parquet   the detector's inputs for those later looks: patch, look (1 = 10 min, 2 = 20 min) and the
                   strongest candidate pixel within 3 x 3 of the alert in that image; no row = no candidate there
  <date>.json      counts; written last = finished

Run:  python -X utf8 pipeline/s4_2_examples.py --dates 2020-08-12 | --runs train05 | --all
          [--harvest folder] [--patch 32] [--workers 4] [--report out.json]
"""
import argparse
import json
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import s3_2_allday as F  # noqa: E402
import s3_3_scorecard as SC  # noqa: E402
from fires import alerts, features2, goes2  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

S2 = DATA / "stage2"
OUT = S2 / "examples"
DET = json.loads((RESULTS / "stage3" / "tree_final.json").read_text(encoding="utf-8"))["detector_setting_for_stage4"]
THR, RULE = DET["threshold_raw"], DET["rule"]
H12, H24 = SC.H12, SC.H24


class Clouds:
    """NOAA's cloud mask at any time: the harvest's own images first, NOAA's archive for the rest."""

    def __init__(self, path):
        z = np.load(path)
        self.t, self.bits = z["scan"].astype("datetime64[s]").astype("int64"), z["cloud"]
        self.shape = tuple(z["shape"])
        self.pick, self.far = {}, {}

    def load(self, times):
        """Find the image for each look; read the missing ones."""
        lists, need = {}, {}
        todo = []
        for t in times:
            i = int(np.argmin(np.abs(self.t - t)))
            if abs(self.t[i] - t) <= 300:
                self.pick[t] = self.bits[i]
            else:
                todo.append(t)
        hour = lambda t, k: (pd.Timestamp(t, unit="s").floor("h") + pd.Timedelta(hours=k)).to_pydatetime()  # noqa: E731
        hours = sorted({hour(t, k) for t in todo for k in (-1, 0, 1)})
        with ThreadPoolExecutor(8) as th:
            for h, got in zip(hours, th.map(lambda h: goes2.list_scans("ABI-L2-FDCF", h), hours)):
                lists[h] = [s for s, _ in got]
            for t in todo:
                c = [s for k in (-1, 0, 1) for s in lists[hour(t, k)]]
                gap = [abs(pd.Timestamp(s).timestamp() - t) for s in c]
                need[t] = c[int(np.argmin(gap))] if gap and min(gap) <= 900 else None
            scans = sorted({s for s in need.values() if s})
            for s, r in zip(scans, th.map(lambda s: F._read("ABI-L2-FDCF", s, None), scans)):
                self.far[s] = None if r is None else np.packbits(r[0] >= features2.FDC_CLOUD_MIN)
        for t, s in need.items():
            self.pick[t] = self.far.get(s)
        return len(scans)

    def at(self, t, row, col):
        """True cloud, False clear, None no image within 15 minutes."""
        b = self.pick[t]
        if b is None:
            return None
        k = int(row) * self.shape[1] + int(col)
        return bool((b[k >> 3] >> (7 - (k & 7))) & 1)


def points(lo, hi):
    """Fire points that can confirm an alert: same choice as the scorecard."""
    f = [("t", ">=", lo), ("t", "<=", hi)]
    V = pd.read_parquet(S2 / "viirs_points.parquet", columns=["lat", "lon", "t", "confidence", "type"], filters=f)
    V = V[(V.type == 0) & (V.confidence.astype(str) != "l")]
    M = pd.read_parquet(S2 / "modis_points.parquet", filters=f)
    M = M[(M.type == 0) & ((M.confidence >= 30) | (M.confidence < 0))]
    return SC.Near(np.r_[V.lat, M.lat], np.r_[V.lon, M.lon], np.r_[SC.secs(V.t), SC.secs(M.t)])


def label(a, E, polar, P, cloud, rng, area):
    """Adds label, before (a point in the 12 h before) and luck (the same event moved to a random place)."""
    e0 = E.set_index("event").start
    fh = a[a.event.isin(e0.index)]
    fh = fh[fh.ts.values <= e0.loc[fh.event.values].values + 3600].drop_duplicates(["event", "row", "col"])
    real, before = {}, {}
    for ev, ts in zip(fh.event.values, polar.times(fh.lat.values, fh.lon.values)):
        s = e0.loc[ev]
        real[ev] = real.get(ev, False) or SC.any_in(ts, s, s + H12)
        before[ev] = before.get(ev, False) or SC.any_in(ts, s - H12, s)
    ns = SimpleNamespace(P=P)
    looks = {e.event: SC.World.looks(ns, e.lat, e.lon, e.start) for e in E.itertuples() if not real[e.event]}
    n_far = cloud.load(sorted({t for v in looks.values() for t in v}))
    lab, clear, unknown = [], [], []
    for e in E.itertuples():
        c = [cloud.at(t, e.row, e.col) for t in looks.get(e.event, [])]
        clear.append(sum(x is False for x in c))
        unknown.append(sum(x is None for x in c))
        lab.append("real" if real[e.event] else "false" if clear[-1] else "doubtful")
    ar, ac = np.nonzero(area)
    k = rng.integers(0, len(ar), len(E))
    luck = [SC.any_in(t, s, s + H12)
            for t, s in zip(polar.times(F._c["lat"][ar[k], ac[k]], F._c["lon"][ar[k], ac[k]]), E.start)]
    return E.assign(label=lab, later_seen_before=[before[e] for e in E.event], later_clear_looks=clear,
                    later_no_image=unknown, later_luck=luck), n_far


def later_inputs(df, E):
    """The detector's inputs 10 and 20 minutes after each alert with a patch (strongest candidate within 3 x 3)."""
    E = E[E.patch >= 0]
    keys = pd.concat([E[["patch", "start"]].assign(look=k, r=E.row + i, c=E.col + j)
                      for k in (1, 2) for i in (-1, 0, 1) for j in (-1, 0, 1)], ignore_index=True)
    scans = np.sort(df.start.unique())
    want = keys.start.values + 600 * keys.look.values
    i = np.searchsorted(scans, want).clip(1, len(scans) - 1)
    near = np.where(want - scans[i - 1] <= scans[i] - want, scans[i - 1], scans[i])
    keys = keys.assign(near=near)[np.abs(near - want) <= 120]
    X = df.astype({"row": "int64", "col": "int64"}).rename(columns={"start": "near", "row": "r", "col": "c"})
    L = keys.drop(columns="start").merge(X, on=["near", "r", "c"])
    L = L.sort_values("W02", ascending=False, kind="stable").drop_duplicates(["patch", "look"])
    return L.assign(hour=(L.near // 3600 - 3) % 24).drop(columns=["r", "c"]).rename(columns={"near": "ts"}) \
        .sort_values(["patch", "look"]).reset_index(drop=True)


def day(date, which, folder, size):
    t0 = time.time()
    info = {"date": date, "set": which}
    try:
        F._setup([])
        folder, shape = Path(folder), F._c["keep"].shape
        start = int((pd.Timestamp(date) + pd.Timedelta(hours=3)).timestamp())
        log = json.loads((folder / f"{date}.json").read_text(encoding="utf-8"))
        if log.get("images_with_errors") != 0:
            raise ValueError(f"harvest with image errors, or made before 2026-12-24: {log.get('images_with_errors')}")
        info["share_images"] = round(log["done"] / log["available"], 4)
        every = pd.read_parquet(folder / f"{date}.parquet")
        df = every[every.W02 > THR].reset_index(drop=True)
        a = alerts.alert_pixels(df, "W02", THR, shape, RULE)
        a, E = alerts.events(a, shape)
        E = E[E.new & (E.start >= start) & (E.start < start + H24)].reset_index(drop=True)
        # match: the harvest's patches sit on alert pixels, so (time, row, col) tells their event
        z = np.load(folder / f"{date}_patch.npz")
        Z = pd.DataFrame({k: z[k] for k in ("ts", "row", "col", "score")}).assign(src=np.arange(len(z["ts"])))
        Z = Z.merge(a[["ts", "row", "col", "event"]].astype({"row": "int64", "col": "int64"}),
                    on=["ts", "row", "col"], how="left")
        info["patches"], info["patches_without_event"] = len(Z), int(Z.event.isna().sum())
        Z = Z.merge(E[["event", "start"]], on="event")
        Z = Z[Z.ts == Z.start].sort_values("score", ascending=False, kind="stable").drop_duplicates("event")
        info["events_without_patch"] = int(len(E) - len(Z))
        E = E.rename(columns={"row": "row0", "col": "col0"}).merge(Z[["event", "row", "col", "src"]], on="event")
        # label at the event's first pixel, like the scorecard
        lo, hi = (pd.Timestamp(start + d, unit="s") for d in (-H12, H24 + H12))
        P = pd.read_parquet(S2 / "passes.parquet")
        P = P[(P.t_med >= lo) & (P.t_med <= hi + timedelta(hours=1))].assign(ts=lambda d: SC.secs(d.t_med))
        arg = np.load(S2 / "masks_s3.npz")["arg"]
        cloud = Clouds(folder / f"{date}_cloud.npz")
        rng = np.random.default_rng(int(date.replace("-", "")))
        L, info["cloud_images_read"] = label(
            a, E[["event", "start", "lat", "lon", "row0", "col0"]].rename(columns={"row0": "row", "col0": "col"}),
            points(lo, hi), P, cloud, rng, F._c["keep"])
        E = E.merge(L[["event", "label"] + [c for c in L if c.startswith("later_")]], on="event")
        E["arg"] = arg[E.row0, E.col0]
        E["hour"] = (E.start // 3600 - 3) % 24
        # the detector's inputs at the strongest first pixel
        df["start"] = df.scan.values.astype("datetime64[s]").astype("int64")
        X = df.drop(columns=["scan", "lat", "lon"]).astype({"row": "int64", "col": "int64"})
        E = E.merge(X, on=["start", "row", "col"], how="left", validate="one_to_one")
        E = E.rename(columns={"n_px": "later_n_px", "images": "later_images", "end": "later_end"}).drop(columns="new")
        E.insert(0, "date", date)
        E.insert(1, "set", which)
        keep = np.ones(len(E), bool) if which != "train" else (E.label != "doubtful").values
        E["patch"] = np.where(keep, np.cumsum(keep) - 1, -1)
        src, x = E.src.values[keep], {}
        for k in ("bands", "fdc"):
            v = z[k]
            m = (v.shape[-1] - size) // 2
            x[k] = v[src][..., m:m + size, m:m + size]
            del v
        with np.load(folder / f"{date}_after.npz") as za:
            if len(za["ok"]) != len(z["ts"]):
                raise ValueError("_after.npz and _patch.npz have different lengths")
            for k in ("bands", "fdc"):
                x["after_" + k] = za[k][src][..., m:m + size, m:m + size]
            x["after_ok"] = za["ok"][src]
        every["start"] = every.scan.values.astype("datetime64[s]").astype("int64")
        L = later_inputs(every.drop(columns=["scan", "lat", "lon"]), E)
        info["later_looks"] = {"with_image": round(float(x["after_ok"].mean()), 4) if len(src) else None,
                               "with_candidate": round(len(L) / max(2 * len(src), 1), 4)}
        OUT.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(OUT / f"{date}_x.npz", **x, ok=z["ok"][src])
        L.to_parquet(OUT / f"{date}_looks.parquet", index=False)
        E.drop(columns="src").to_parquet(OUT / f"{date}.parquet", index=False)
        n = E.label.value_counts()
        n_arg = E[E.arg].label.value_counts()
        info.update(events=len(E), **{k: int(n.get(k, 0)) for k in ("real", "false", "doubtful")},
                    arg={k: int(n_arg.get(k, 0)) for k in ("real", "false", "doubtful")},
                    luck=round(float(E.later_luck.mean()), 4),
                    false_seen_before=int(((E.label == "false") & E.later_seen_before).sum()),
                    looks_without_image=int(E.later_no_image.sum()),
                    by_hour=pd.crosstab(E.hour, E.label).reindex(columns=["real", "false", "doubtful"], fill_value=0)
                    .to_dict("index"),
                    mb=round((OUT / f"{date}_x.npz").stat().st_size / 1e6, 1), status="ok")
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
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--harvest", default=str(S2 / "harvest"))
    ap.add_argument("--patch", type=int, default=32)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--report", default=str(RESULTS / "stage4" / "examples_report.json"))
    a = ap.parse_args()
    D = pd.read_csv(RESULTS / "stage4" / "harvest_days.csv")
    if not a.all:
        D = D[D.date.isin(a.dates.split(",")) | D.run.isin(a.runs.split(","))]
    if not len(D):
        sys.exit("no days: give --dates, --runs or --all")
    if (pd.to_datetime(D[D.set == "train"].date) >= pd.Timestamp("2024-01-01")).any():
        sys.exit("training examples must be before 2024")
    absent = [d for d in D.date if not (Path(a.harvest) / f"{d}.json").exists()]
    if absent:
        sys.exit(f"not harvested: {absent}")
    infos = []
    with ProcessPoolExecutor(min(a.workers, len(D))) as ex:
        for x in ex.map(day, D.date, D.set, [a.harvest] * len(D), [a.patch] * len(D)):
            infos.append(x)
            print({k: v for k, v in x.items() if k != "by_hour"}, flush=True)
    ok = [x for x in infos if x["status"] == "ok"]
    rep = {"detector": DET, "patch": a.patch, "days": len(ok), "failed": [x for x in infos if x["status"] != "ok"]}
    for s in ("train", "dev"):
        g = [x for x in ok if x["set"] == s]
        rep[s] = {k: sum(x[k] for x in g) for k in ("events", "real", "false", "doubtful", "false_seen_before",
                                                    "events_without_patch", "patches_without_event", "mb")}
        rep[s]["arg"] = {k: sum(x["arg"][k] for x in g) for k in ("real", "false", "doubtful")}
    rep["days_below_95"] = [x["date"] for x in ok if x["share_images"] < 0.95]
    rep["check_10000_each"] = rep["train"]["real"] >= 10000 and rep["train"]["false"] >= 10000
    rep["detail"] = infos
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k != "detail"}, indent=1))
    if rep["failed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
