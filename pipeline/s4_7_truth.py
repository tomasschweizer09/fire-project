"""Stage 4.7, step 2: how many of the afternoon alerts called "false" or "doubtful" were real fires?

Rules, groups and what we do with the answer: research/15_reviewer_next.md, section 4 (written before any result).
No label, target or scorecard is changed. slstr, scars and burned are independent, so they can run at the same time:

  groups   afternoon alerts (start 15:00-19:59 local) of the 30 development days, in three groups: real, sent, silent
  slstr    Sentinel-3 fire points of those days from Planetary Computer (public, no account), about 0.5 MB per file
  scars    new burn scars in Sentinel-2 for a random sample of each group, with s4_5_scars.py
  burned   NASA's monthly burned area maps, for all the alerts
  report   puts the answers together

Run:  python -X utf8 pipeline/s4_7_truth.py groups --events <pickles folder> | slstr | scars [--n 300] | burned | report
"""
import argparse
import io
import json
import pickle
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import s3_3_scorecard as S  # noqa: E402
import s4_5_scars as SCARS  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

OUT = DATA / "stage4_errors" / "truth"
H12, CANDIDATE = 12 * 3600, "TREE15_AVG_0.4_0"
PC, COL = "https://planetarycomputer.microsoft.com/api", "sentinel-3-slstr-frp-l2-netcdf"
BOX = [-74, -56, -53, -21]


def groups(folder):
    sent, det = [], []
    for f in sorted(Path(folder).glob("dev*.pkl")):
        p, V = pickle.loads(f.read_bytes())         # written by this project, on this computer
        sent.append(p["tables"][[v["name"] for v in V].index(CANDIDATE)]["E"])
        det.append(p["tables"]["detector_alone"]["E"])
    sent, det = pd.concat(sent, ignore_index=True), pd.concat(det, ignore_index=True)
    near = S.Near(sent.lat.values, sent.lon.values, sent.start.values).times(det.lat.values, det.lon.values)
    out = np.array([S.any_in(t, s - 2 * H12, e + H12) for t, s, e in zip(near, det.start, det.end)])
    A = pd.concat([sent[sent.status == "real"].assign(group="real"), sent[sent.status != "real"].assign(group="sent"),
                   det[(det.status != "real") & ~out].assign(group="silent")], ignore_index=True)
    sent.to_csv(RESULTS / "stage4" / "combine" / "hybrid_events.csv", index=False)
    A["hour"] = (A.start // 3600 - 3) % 24
    A = A[A.hour.between(15, 19)].reset_index(drop=True)
    A.to_parquet(OUT / "groups.parquet")
    print(pd.crosstab(A.group, A.status), A.day.nunique(), "days")


def slstr():
    import h5py
    A = pd.read_parquet(OUT / "groups.parquet")
    net = requests.Session()
    token = net.get(f"{PC}/sas/v1/token/{COL}", timeout=60).json()["token"]
    items = {}
    for d in sorted(A.day.astype(str).unique()):        # 15:00 local that day to 08:00 local the next one
        a = pd.Timestamp(d) + pd.Timedelta(hours=18)
        r = net.post(f"{PC}/stac/v1/search", timeout=60, json={"collections": [COL], "bbox": BOX, "limit": 250,
                     "datetime": f"{a.isoformat()}Z/{(a + pd.Timedelta(hours=17)).isoformat()}Z"})
        r.raise_for_status()
        F = r.json()["features"]
        assert len(F) < 250
        items.update({f["id"]: f for f in F})

    def get(f):
        for k in range(4):
            try:
                r = net.get(f"{f['assets']['frp-in']['href']}?{token}", timeout=90)
                r.raise_for_status()
                with h5py.File(io.BytesIO(r.content)) as h:
                    t = h["time"][:] // 1_000_000 + 946684800
                    return pd.DataFrame({"id": f["id"], "lat": h["latitude"][:], "lon": h["longitude"][:], "ts": t,
                                         "cls": h["classification"][:], "frp": h["FRP_MWIR"][:]})
            except (requests.RequestException, OSError) as e:
                last = e
                time.sleep(2 * (k + 1))
        return f"{f['id']}: {last!r}"
    with ThreadPoolExecutor(12) as ex:
        got = list(ex.map(get, items.values()))
    bad = [g for g in got if isinstance(g, str)]
    P = pd.concat([g for g in got if not isinstance(g, str)], ignore_index=True)
    P.to_parquet(OUT / "slstr.parquet")
    (OUT / "slstr_passes.json").write_text(json.dumps([{"id": i, "t": f["properties"]["datetime"], "geometry": f["geometry"]}
                                                       for i, f in items.items()]), encoding="utf-8")
    print(len(items), "files,", len(bad), "failed,", len(P), "points", P.cls.value_counts().to_dict(), bad[:3])


def scars(n):
    A = pd.read_parquet(OUT / "groups.parquet")
    B = pd.concat([g.sample(min(n, len(g)), random_state=0) for _, g in A.groupby("group")], ignore_index=True)
    done = pd.read_parquet(OUT / "scars.parquet") if (OUT / "scars.parquet").exists() else None
    if done is not None:            # a bigger sample keeps what was already looked at
        k = set(zip(done.group, done.start, done.lat, done.lon))
        B = B[[x not in k for x in zip(B.group, B.start, B.lat, B.lon)]].reset_index(drop=True)
    V = pd.read_parquet(S.S2 / "viirs_points.parquet", columns=["lat", "lon", "t", "type"],
                        filters=[("t", ">=", pd.Timestamp("2024-01-20")), ("t", "<=", pd.Timestamp("2025-05-20"))])
    V = V[V.type == 0]
    B["pts"] = S.Near(V.lat.values, V.lon.values, S.secs(V.t)).times(B.lat.values, B.lon.values)
    with ThreadPoolExecutor(16) as ex:
        R = pd.DataFrame(ex.map(SCARS.one, B.itertuples()))
    R = R if done is None else pd.concat([done, R], ignore_index=True)
    R.to_parquet(OUT / "scars.parquet")
    print(pd.crosstab(R.group, R.state))


def signed(href):
    r = requests.get(f"{PC}/sas/v1/sign", params={"href": href}, timeout=60)
    r.raise_for_status()
    return r.json()["href"]


def burned():
    """NASA's monthly burned area (MCD64A1, 500 m): a pixel burned from the day before to 2 days after, within 3 km."""
    import rasterio
    from rasterio.warp import transform
    A = pd.read_parquet(OUT / "groups.parquet")
    day = (pd.to_datetime(A.start, unit="s") - pd.Timedelta(hours=3)).dt.normalize()
    A["burned"], A["no_map"] = False, False
    months = sorted({(d + pd.Timedelta(days=k)).strftime("%Y-%m") for d in day.unique() for k in (-1, 2)})
    tiles = 0
    for m in months:
        a = pd.Timestamp(m + "-01")
        r = requests.post(f"{PC}/stac/v1/search", timeout=60, json={"collections": ["modis-64A1-061"], "bbox": BOX, "limit": 100,
                          "datetime": f"{a.isoformat()}Z/{(a + pd.offsets.MonthEnd(1)).isoformat()}Z"})
        r.raise_for_status()
        hit = np.nonzero((day - pd.Timedelta(days=1) <= a + pd.offsets.MonthEnd(1)) & (day + pd.Timedelta(days=2) >= a))[0]
        F = [f for f in r.json()["features"] if f["properties"]["start_datetime"][:7] == m]
        F = list({f["id"].split(".")[2]: f for f in F}.values())        # one version of each tile
        print(m, len(F), "tiles", flush=True)
        if not F:
            A.loc[hit, "no_map"] = True
            continue

        def load(f):
            with rasterio.open(signed(f["assets"]["Burn_Date"]["href"])) as d:
                return d.read(1), d.transform, d.crs
        with ThreadPoolExecutor(5) as ex:
            maps = list(ex.map(load, F))
        for B, T, crs in maps:
            x, y = transform("EPSG:4326", crs, list(A.lon.values[hit]), list(A.lat.values[hit]))
            tiles += 1
            c, w = (np.array(x) - T.c) / T.a, (np.array(y) - T.f) / T.e
            n = int(np.ceil(3000 / T.a))
            for i, cx, ry in zip(hit, c, w):
                r0, c0 = int(ry) - n, int(cx) - n
                if ry < -n or cx < -n or ry > B.shape[0] + n or cx > B.shape[1] + n:
                    continue
                q = B[max(r0, 0):r0 + 2 * n + 1, max(c0, 0):c0 + 2 * n + 1]
                yy, xx = np.nonzero(q > 0)
                near = np.hypot(yy + max(r0, 0) + .5 - ry, xx + max(c0, 0) + .5 - cx) * T.a <= 3000
                gap = [(pd.Timestamp(a.year, 1, 1) + pd.Timedelta(days=int(v) - 1) - day[i]).days for v in q[yy[near], xx[near]]]
                if any(-1 <= g <= 2 for g in gap):
                    A.loc[i, "burned"] = True
    A = A[~A.no_map]            # months the public archive lacks are left out, not counted as "nothing burned"
    A[["group", "status", "start", "lat", "lon", "burned"]].to_parquet(OUT / "burned.parquet")
    print(len(months), "months", tiles, "tiles", A.groupby("group").burned.agg(["size", "sum", "mean"]))


def report():
    from matplotlib.path import Path as Outline
    A, P = pd.read_parquet(OUT / "groups.parquet"), pd.read_parquet(OUT / "slstr.parquet")
    P = P[(P.cls & 1) > 0]                              # vegetation fires only
    N, rng = S.Near(P.lat.values, P.lon.values, P.ts.values), np.random.default_rng(0)
    A["s3"] = [S.any_in(t, s, s + H12) for t, s in zip(N.times(A.lat.values, A.lon.values), A.start)]
    E = pd.read_csv(RESULTS / "stage4" / "combine" / "hybrid_events.csv", usecols=["lat", "lon"])
    k = [rng.integers(0, len(E), len(A)) for _ in range(20)]        # luck: another alert's place, same time (stricter)
    A["luck_alert_place"] = np.mean([[S.any_in(t, s, s + H12) for t, s in zip(N.times(E.lat.values[i], E.lon.values[i]), A.start)] for i in k], 0)
    G = np.load(S.S2 / "grid.npz")
    lat, lon = G["lat"], G["lon"]
    ar, ac = np.nonzero(np.load(S.S2 / "masks_s3.npz")["arg"])
    k = [rng.integers(0, len(ar), len(A)) for _ in range(20)]       # luck: any place of Argentina, same time
    A["luck"] = np.mean([[S.any_in(t, s, s + H12) for t, s in zip(N.times(lat[ar[i], ac[i]], lon[ar[i], ac[i]]), A.start)]
                         for i in k], 0)
    passes = []
    for p in json.loads((OUT / "slstr_passes.json").read_text()):
        g = p["geometry"]
        for ring in ([g["coordinates"][0]] if g["type"] == "Polygon" else [q[0] for q in g["coordinates"]]):
            passes.append((pd.Timestamp(p["t"]).timestamp(), Outline(np.array(ring)[:, :2])))
    first = [min((t - s for t, g in passes if s <= t <= s + H12 and g.contains_point((lo, la))), default=np.nan)
             for la, lo, s in zip(A.lat, A.lon, A.start)]
    A["wait_h"] = np.array(first) / 3600
    A["burning"] = (A.start + A.wait_h * 3600) <= A.end + 3600       # still alarming up to 1 h before the pass
    rep = {"slstr": {}}
    for g, x in A.groupby("group"):
        rep["slstr"][g] = {"alerts": len(x), "seen_by_a_pass": round(float(x.wait_h.notna().mean()), 3),
                           "median_wait_h": round(float(x.wait_h.median()), 1), "confirmed": round(float(x.s3.mean()), 3),
                           "luck": round(float(x.luck.mean()), 3), "luck_at_other_alerts": round(float(x.luck_alert_place.mean()), 3),
                           "still_alarming_at_the_pass": round(float(x.burning.mean()), 3),
                           "confirmed_if_still_alarming": round(float(x.s3[x.burning].mean()), 3)}
    for c in ("status", "hour"):
        rep["slstr"][f"sent_by_{c}"] = A[A.group == "sent"].groupby(c).s3.agg(["size", "mean"]).round(3).to_dict("index")
    R = pd.read_parquet(OUT / "scars.parquet")
    K = R[(R.state == "ok") & ((R.group == "real") | (R.other_points == 0))]
    rep["scars"] = {}
    for ha in (5, 10):
        v = {g: (K[K.group == g].scar_ha >= ha).values for g in ("real", "sent", "silent")}
        m = {g: float(x.mean()) for g, x in v.items()}
        b = {g: rng.binomial(len(x), m[g], 20000) / len(x) for g, x in v.items()}
        est = (b["sent"] - b["silent"]) / (b["real"] - b["silent"])
        rep["scars"][f">= {ha} ha"] = {**{g: {"n": len(v[g]), "with_scar": round(m[g], 3)} for g in v},
                                       "share_of_sent_that_are_fires": round((m["sent"] - m["silent"]) / (m["real"] - m["silent"]), 3),
                                       "interval_95": [round(float(q), 3) for q in np.percentile(est, [2.5, 97.5])]}
    M = pd.read_parquet(OUT / "burned.parquet")
    g = M.groupby("group").burned
    m, k = g.mean(), g.size()
    b = {x: rng.binomial(k[x], m[x], 20000) / k[x] for x in m.index}
    est = (b["sent"] - b["silent"]) / (b["real"] - b["silent"])
    rep["burned_area_nasa"] = {**{x: {"n": int(k[x]), "burned": round(float(m[x]), 3)} for x in m.index},
                               "share_of_sent_that_are_fires": round(float((m["sent"] - m["silent"]) / (m["real"] - m["silent"])), 3),
                               "interval_95": [round(float(q), 3) for q in np.percentile(est, [2.5, 97.5])]}
    A.drop(columns=["burning"]).to_csv(RESULTS / "stage4" / "combine" / "afternoon_alerts.csv", index=False)
    (RESULTS / "stage4" / "combine" / "truth.json").write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")
    print(json.dumps(rep, indent=1, default=str))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["groups", "slstr", "scars", "burned", "report"])
    ap.add_argument("--events", default=str(DATA / "stage4_errors" / "policy"))
    ap.add_argument("--n", type=int, default=300)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    {"groups": lambda: groups(a.events), "slstr": slstr, "burned": burned, "scars": lambda: scars(a.n), "report": report}[a.part]()
