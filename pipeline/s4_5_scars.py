"""Stage 4 error analysis: did something really burn where the label says "false"? Burn scars in Sentinel-2.

Three random groups of the detector's alerts (130 each; R01 and R02 at A_0.7, i.e. keeping 70% of the real ones):
real ones both reviewers accept, "false" ones both accept, "false" ones both refuse. For each: the last mostly clear
Sentinel-2 image before the alert and the first after it (25 days each way, Element 84 Earth Search, public), and the
largest new patch within 3 km that lost NBR as a burn does (drop > 0.27, NBR after < 0.1, dark in near infrared).
A harvest or an old burn can look the same, so a group only means something against the refused "false" ones. False
alerts with any VIIRS point within 5 km between the two images are left out: that scar would have another owner.
This does not change any label or target.

Run:  python -X utf8 pipeline/s4_5_scars.py [--n 130]
"""
import argparse
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy.ndimage import label

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s3_3_scorecard as S  # noqa: E402
from fires.config import DATA  # noqa: E402

OUT = DATA / "stage4_errors"
KM, SIZE = 3.0, 200
HA = (KM * 2000 / SIZE) ** 2 / 1e4
os.environ.update(AWS_NO_SIGN_REQUEST="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="30",
                  GDAL_HTTP_MAX_RETRY="2")
NET = requests.Session()


def read(href, lon, lat):
    import rasterio
    from rasterio.warp import transform
    from rasterio.windows import from_bounds
    with rasterio.open(href) as d:
        x, y = transform("EPSG:4326", d.crs, [lon], [lat])
        w = from_bounds(x[0] - KM * 1e3, y[0] - KM * 1e3, x[0] + KM * 1e3, y[0] + KM * 1e3, d.transform)
        return d.read(1, window=w, out_shape=(SIZE, SIZE), boundless=True, fill_value=0).astype("float32"), d.crs.to_string()


def scene(item, lon, lat):
    a = item["assets"]
    scl, crs = read(a["scl"]["href"], lon, lat)
    ok = np.isin(scl, [4, 5, 6, 7, 11])
    if ok.mean() < .6:
        return None
    n8, s2 = read(a["nir08"]["href"], lon, lat)[0], read(a["swir22"]["href"], lon, lat)[0]
    ok &= (n8 > 0) & (s2 > 0) & (scl != 6)
    # until 2026-12-30 this took 1,000 away where the catalogue notes "offset not applied"; the files need no correction, and it made scars
    # appear that aren't there (research/code/scar_offset_check.py): results from before were measured with it
    n8, s2 = n8 / 1e4, s2 / 1e4
    return np.where(ok, (n8 - s2) / np.maximum(n8 + s2, .01), np.nan), n8, crs


def one(e):
    t = pd.Timestamp(e.start, unit="s")
    out = {"start": e.start, "lat": e.lat, "lon": e.lon, "group": e.group}
    try:
        d = pd.Timedelta(days=25)
        q = {"collections": ["sentinel-2-l2a"], "intersects": {"type": "Point", "coordinates": [e.lon, e.lat]}, "limit": 60,
             "datetime": f"{(t - d).isoformat()}Z/{(t + d).isoformat()}Z", "query": {"eo:cloud_cover": {"lt": 60}}}
        r = NET.post("https://earth-search.aws.element84.com/v1/search", json=q, timeout=40)
        r.raise_for_status()
        F = [(pd.Timestamp(x["properties"]["datetime"]).tz_localize(None), x) for x in r.json()["features"]]
        got = {}
        for k, c in (("before", sorted((x for x in F if x[0] < t), key=lambda x: t - x[0])),
                     ("after", sorted((x for x in F if x[0] > t + pd.Timedelta(hours=12)), key=lambda x: x[0]))):
            for when, item in c[:6]:
                z = scene(item, e.lon, e.lat)
                if z is not None and (k == "before" or z[2] == got["before"][1][2]):
                    got[k] = (when, z)
                    break
            if k not in got:
                return {**out, "state": f"no clear image {k}"}
        (t0, a), (t1, b) = got["before"], got["after"]
        y, x = np.mgrid[-1:1:SIZE * 1j, -1:1:SIZE * 1j]
        lab, n = label((a[0] - b[0] > .27) & (b[0] < .1) & (b[1] < .25) & (np.hypot(x, y) <= 1))
        return {**out, "state": "ok", "scar_ha": float(np.bincount(lab.ravel())[1:].max() * HA) if n else 0.0, "before": t0,
                "after": t1, "other_points": int(((e.pts >= t0.timestamp()) & (e.pts <= t1.timestamp())).sum())}
    except Exception as x:
        return {**out, "state": f"error {x!r}"[:80]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=130)
    n = ap.parse_args().n
    A = pd.read_parquet(OUT / "alerts.parquet")
    yes = {m: A[m] >= np.quantile(A[m][A.label == "real"], .3, method="lower") for m in ("R01", "R02")}
    both, none, false = yes["R01"] & yes["R02"], ~yes["R01"] & ~yes["R02"], A.label == "false"
    A["group"] = np.select([(A.label == "real") & both, false & both, false & none],
                           ["real, accepted", "false, accepted", "false, refused"], "")
    B = A[A.group != ""].groupby("group").sample(n, random_state=0).copy()
    V = pd.read_parquet(S.S2 / "viirs_points.parquet", columns=["lat", "lon", "t", "type"],
                        filters=[("t", ">=", pd.Timestamp("2024-01-20")), ("t", "<=", pd.Timestamp("2025-05-20"))])
    V = V[V.type == 0]
    B["pts"] = S.Near(V.lat.values, V.lon.values, S.secs(V.t)).times(B.lat.values, B.lon.values)
    with ThreadPoolExecutor(16) as ex:
        R = pd.DataFrame(ex.map(one, B.itertuples()))
    R.to_parquet(OUT / "scars.parquet")
    print(pd.crosstab(R.group, R.state))
    K = R[(R.state == "ok") & ((R.group == "real, accepted") | (R.other_points == 0))]
    print(K.groupby("group").scar_ha.agg(n="size", ha5=lambda x: (x >= 5).mean(), ha10=lambda x: (x >= 10).mean()))


if __name__ == "__main__":
    main()
