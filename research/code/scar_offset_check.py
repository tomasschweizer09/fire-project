"""Did the brightness correction in pipeline/s4_5_scars.py change the burn scars? (2026-12-30, docs/lecciones.md)

s4_5_scars.py took 0.1 of reflectance away when the catalogue said "offset not applied". The same pass in two tiles, one with each note,
has the same values, so there was nothing to take away. Here: the same places and pictures, measured both ways.
Run:  python -X utf8 research/code/scar_offset_check.py <per group> <out.csv>
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.ndimage import label
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline"))
import s4_5_scars as X  # noqa: E402


def scene(item, lon, lat):
    a = item["assets"]
    scl, crs = X.read(a["scl"]["href"], lon, lat)
    ok = np.isin(scl, [4, 5, 6, 7, 11])
    if ok.mean() < .6:
        return None
    n8, s2 = X.read(a["nir08"]["href"], lon, lat)[0], X.read(a["swir22"]["href"], lon, lat)[0]
    ok &= (n8 > 0) & (s2 > 0) & (scl != 6)
    return n8, s2, ok, crs, not item["properties"].get("earthsearch:boa_offset_applied", True)


def index(z, off):
    n8, s2 = ((v + off) / 1e4 for v in z[:2])
    return np.where(z[2], (n8 - s2) / np.maximum(n8 + s2, .01), np.nan), n8


def scar(a, b, fixed):
    (i0, _), (i1, n1) = (index(z, -1000 if z[4] and not fixed else 0) for z in (a, b))
    y, x = np.mgrid[-1:1:X.SIZE * 1j, -1:1:X.SIZE * 1j]
    lab, n = label((i0 - i1 > .27) & (i1 < .1) & (n1 < .25) & (np.hypot(x, y) <= 1))
    return float(np.bincount(lab.ravel())[1:].max() * X.HA) if n else 0.0


def one(e):
    t, d = pd.Timestamp(e.start, unit="s"), pd.Timedelta(days=25)
    try:
        q = {"collections": ["sentinel-2-l2a"], "intersects": {"type": "Point", "coordinates": [e.lon, e.lat]}, "limit": 60,
             "datetime": f"{(t - d).isoformat()}Z/{(t + d).isoformat()}Z", "query": {"eo:cloud_cover": {"lt": 60}}}
        r = X.NET.post("https://earth-search.aws.element84.com/v1/search", json=q, timeout=40)
        F = [(pd.Timestamp(x["properties"]["datetime"]).tz_localize(None), x) for x in r.json()["features"]]
        got = {}
        for k, c in (("b", sorted((x for x in F if x[0] < t), key=lambda x: t - x[0])),
                     ("a", sorted((x for x in F if x[0] > t + pd.Timedelta(hours=12)), key=lambda x: x[0]))):
            for _, item in c[:6]:
                z = scene(item, e.lon, e.lat)
                if z is not None and (k == "b" or z[3] == got["b"][3]):
                    got[k] = z
                    break
            if k not in got:
                return {"state": "no clear image"}
        return {"state": "ok", "taken_before": got["b"][4], "taken_after": got["a"][4], "old": scar(got["b"], got["a"], False), "fixed": scar(got["b"], got["a"], True)}
    except Exception as x:  # noqa: BLE001
        return {"state": f"error {x!r}"[:60]}


if __name__ == "__main__":
    A = pd.read_csv(X.Path(__file__).resolve().parents[2] / "results" / "stage4" / "scars_train" / "list.csv")
    A = A[A["arg"]].groupby("group").sample(int(sys.argv[1]), random_state=0).reset_index(drop=True)
    with ThreadPoolExecutor(16) as ex:
        R = pd.concat([A, pd.DataFrame(ex.map(one, A.itertuples()))], axis=1)
    R.to_csv(sys.argv[2], index=False)
    print(R.state.value_counts().head())
    K = R[R.state == "ok"].astype({"taken_before": bool, "taken_after": bool})
    K["o"], K["f"], K["year"] = K.old >= 5, K.fixed >= 5, K.date.str[:4]
    print(K.groupby("group")[["o", "f"]].agg(["mean", "size"]).round(3))
    print(pd.crosstab([K.group, K.o], K.f))
    print(pd.crosstab([K.year], [K.taken_before, K.taken_after]))
