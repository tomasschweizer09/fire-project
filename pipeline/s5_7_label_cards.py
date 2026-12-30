"""Stage 5.7: about 150 labels to check by eye (research/18_next_steps.md, section 3). Makes the cards; the person answers on a page.

  list   draws the places, four times as many as needed -> results/label_check/list.csv. Training and validation passes only
  run    one part of the list: the last clear Sentinel-2 picture up to 20 days before the pass and the first clear one up to 20 days
         after, 6 x 6 km around the GOES pixel, in the bands where burned ground shows (short-wave infrared, near infrared, red).
         One JPEG per place, before | after, and the outline of the GOES pixel (.github/workflows/label_cards.yml)
  pick   the first places with both pictures, as many as each group needs, mixed -> cards.json and the pictures for the page, and
         key.csv with each card's group, which the page doesn't have
  read   the answers against the key, by the rule written beforehand -> results/label_check/result.json

Run:  python -X utf8 pipeline/s5_7_label_cards.py list --audit <folder of research/code/label_audit_0_collect.py>
      ... run --part 0 --parts 8 --out folder        ... pick --got folder --out folder        ... read --got answers.csv (card,answer)
"""
import argparse
import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
FOLDER = HERE.parent / "results" / "label_check"
NEED = {"fire_small": 25, "fire_big": 25, "no_fire_hotter": 40, "no_fire_noaa": 30, "no_fire": 30}
MORE, DAYS, HALF, SIZE, CLEAR = 5, 20, 3000, 420, .85
os.environ.update(AWS_NO_SIGN_REQUEST="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="30", GDAL_HTTP_MAX_RETRY="2")


def corners(row, col, lat, lon):
    """Corners of the GOES pixel: half way to the diagonal neighbours."""
    return [[(lat[row, col] + lat[row + i, col + j]) / 2, (lon[row, col] + lon[row + i, col + j]) / 2] for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))]


def make_list(audit):
    sys.path.insert(0, str(HERE.parent / "src"))
    from fires.config import DATA
    a = Path(audit)
    C = pd.read_parquet(a / "cand.parquet", columns=["pid", "row", "col", "lat", "lon", "label", "label_near", "cluster", "cluster_frp", "day", "d_anom", "fdc_fire", "split"])
    N, P = pd.read_parquet(a / "neg.parquet"), pd.read_parquet(a / "pid.parquet")
    assert set(C.split) == {"train", "val"}
    C = C.astype({"row": "int64", "col": "int64"})
    q = {d: N[N.day == d].d_anom.quantile(.99) for d in (True, False)}          # as research/code/label_audit_1_heat.py
    C["hot"] = C.d_anom > C.day.map(q)
    k = lambda p, r, c: (p * 10000 + r) * 10000 + c  # noqa: E731
    F = C[C.label == 1]
    z = C[(C.label == 0) & (C.label_near == 1) & C.hot]
    best = np.full(len(z), -np.inf)
    heat = pd.Series(F.d_anom.values, k(F.pid.values.astype("int64"), F.row.values, F["col"].values)).sort_index()
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            v = heat.reindex(k(z.pid.values.astype("int64"), z.row.values + i, z["col"].values + j)).values
            best = np.fmax(best, np.where(np.isnan(v), -np.inf, v))
    G = {"fire_small": F[F.cluster_frp < 10], "fire_big": F[F.cluster_frp >= 10], "no_fire_hotter": z[(z.d_anom.values > best) & np.isfinite(best)],
         "no_fire_noaa": C[(C.label == 0) & (C.label_near == 0) & (C.fdc_fire == 4)], "no_fire": C[(C.label == 0) & (C.label_near == 0) & (C.fdc_fire == 0) & ~C.hot]}
    out = []
    for n, g in G.items():
        g = g.sample(frac=1, random_state=0).drop_duplicates("pid" if g.pid.nunique() >= MORE * NEED[n] else ["pid", "cluster", "row"])   # one per pass
        print(n, len(G[n]), "pixels,", len(g), "separate")
        out.append(g.head(MORE * NEED[n]).assign(group=n))
    A = pd.concat(out, ignore_index=True)
    A["time"] = pd.to_datetime(P.t_med).loc[A.pid].dt.strftime("%Y-%m-%dT%H:%M").values
    with np.load(DATA / "stage2" / "grid.npz") as z:
        lat, lon = z["lat"], z["lon"]
    A["outline"] = [json.dumps([[round(float(x), 5) for x in p] for p in corners(r, c, lat, lon)]) for r, c in zip(A.row, A["col"])]
    A = A[["group", "time", "row", "col", "lat", "lon", "cluster_frp", "d_anom", "outline"]].sample(frac=1, random_state=1).reset_index(drop=True)
    A.insert(0, "id", [f"p{i:03d}" for i in A.index])
    FOLDER.mkdir(parents=True, exist_ok=True)
    A.round({"lat": 5, "lon": 5, "cluster_frp": 1, "d_anom": 2}).to_csv(FOLDER / "list.csv", index=False)


def picture(item, lon, lat):
    """RGB as burned ground is usually shown (12, 8A, 4), the share of clear ground, and the projection."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.warp import transform
    from rasterio.windows import from_bounds

    def read(name, how=Resampling.bilinear):
        with rasterio.open(item["assets"][name]["href"]) as d:
            x, y = transform("EPSG:4326", d.crs, [lon], [lat])
            w = from_bounds(x[0] - HALF, y[0] - HALF, x[0] + HALF, y[0] + HALF, d.transform)
            return d.read(1, window=w, out_shape=(SIZE, SIZE), boundless=True, fill_value=0, resampling=how).astype("float32"), d.crs.to_string(), (x[0], y[0])
    scl, crs, mid = read("scl", Resampling.nearest)
    if np.isin(scl, [4, 5, 6, 7, 11]).mean() < CLEAR:
        return None
    # no offset to take away: this catalogue's files are already on one scale, also where its own note says they aren't (checked 2026-12-30
    # on the same pass in two tiles, one with each note: same values)
    b = [read(n)[0] / 1e4 for n in ("swir22", "nir08", "red")]
    if min((x <= 0).mean() for x in b) > .05:
        return None
    rgb = np.stack([np.clip(x / top, 0, 1) ** .8 for x, top in zip(b, (.45, .45, .25))], -1)
    return (rgb * 255).astype("uint8"), crs, mid


def one(e, out):
    import requests
    from PIL import Image
    from rasterio.warp import transform
    t, r = pd.Timestamp(e.time), {"id": e.id, "group": e.group}
    try:
        d = pd.Timedelta(days=DAYS)
        q = {"collections": ["sentinel-2-l2a"], "intersects": {"type": "Point", "coordinates": [e.lon, e.lat]}, "limit": 60,
             "datetime": f"{(t - d).isoformat()}Z/{(t + d).isoformat()}Z", "query": {"eo:cloud_cover": {"lt": 70}}}
        for n in range(3):
            a = requests.post("https://earth-search.aws.element84.com/v1/search", json=q, timeout=40)
            if a.ok:
                break
        a.raise_for_status()
        F = [(pd.Timestamp(x["properties"]["datetime"]).tz_localize(None), x) for x in a.json()["features"]]
        got = {}
        for k, c in (("before", sorted((x for x in F if x[0] < t), key=lambda x: t - x[0])), ("after", sorted((x for x in F if x[0] > t + pd.Timedelta(hours=3)), key=lambda x: x[0]))):
            for when, item in c[:6]:
                z = picture(item, e.lon, e.lat)
                if z is not None and (k == "before" or z[1] == got["before"][1][1]):
                    got[k] = (when, z)
                    break
            if k not in got:
                return {**r, "state": f"no clear picture {k}"}
        (t0, a), (t1, b) = got["before"], got["after"]
        Image.fromarray(np.concatenate([a[0], b[0]], 1)).save(out / f"{e.id}.jpg", quality=84)
        p = json.loads(e.outline)
        x, y = transform("EPSG:4326", a[1], [v[1] for v in p], [v[0] for v in p])
        shape = [[round((i - a[2][0] + HALF) / (2 * HALF), 4), round((a[2][1] + HALF - j) / (2 * HALF), 4)] for i, j in zip(x, y)]
        return {**r, "state": "ok", "before": str(t0.date()), "after": str(t1.date()), "shape": shape}
    except Exception as x:  # noqa: BLE001
        return {**r, "state": f"error {x!r}"[:120]}


def run(part, parts, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    A = pd.read_csv(FOLDER / "list.csv").iloc[part::parts]
    with ThreadPoolExecutor(16) as ex:
        R = list(ex.map(lambda e: one(e, out), A.itertuples()))
    (out / f"part_{part}.json").write_text(json.dumps(R), encoding="utf-8")
    s = pd.Series([r["state"][:60] for r in R]).value_counts()
    print(s)
    if s[s.index.str.startswith("error")].sum() > .05 * len(R):
        sys.exit("more than 5% errors")


def pick(got, out):
    got, out = Path(got), Path(out)
    (out / "img").mkdir(parents=True, exist_ok=True)
    R = pd.DataFrame([r for f in sorted(got.glob("**/part_*.json")) for r in json.loads(f.read_text(encoding="utf-8"))])
    A = pd.read_csv(FOLDER / "list.csv").merge(R.drop(columns="group"), on="id", validate="one_to_one")
    print(pd.crosstab(A.group, A.state.str[:32]))
    ok = A[A.state == "ok"].sort_values("id")
    K = pd.concat([ok[ok.group == g].head(n) for g, n in NEED.items()]).sample(frac=1, random_state=2).reset_index(drop=True)
    where = {f.stem: f for f in got.glob("**/*.jpg")}
    cards = []
    for i, e in enumerate(K.itertuples(), 1):
        shutil.copy(where[e.id], out / "img" / f"c{i:03d}.jpg")
        cards.append({"id": f"c{i:03d}", "day": e.time[:10], "before": e.before, "after": e.after, "shape": e.shape})
    K.insert(0, "card", [c["id"] for c in cards])
    K.drop(columns=["shape", "outline", "state"]).to_csv(FOLDER / "key.csv", index=False)
    (out / "cards.json").write_text("[\n" + ",\n".join(json.dumps(c) for c in cards) + "\n]\n", encoding="utf-8")
    print(K.group.value_counts())


def read(got):
    """Share with a new burn, group by group. "Can't tell" is left out. Suspects are worth correcting if they burn at least half as often as
    the clear fires, after taking away the ordinary share."""
    K = pd.read_csv(FOLDER / "key.csv").merge(pd.read_csv(got), on="card", validate="one_to_one")
    A = K[K.answer.isin(["in", "out", "no"])].assign(burn=lambda d: d.answer == "in")
    rng, rep = np.random.default_rng(0), {"answered": len(K), "cant_tell": int((K.answer == "unsure").sum()), "groups": {}}
    B = {}
    for g in NEED:
        x = A[A.group == g].burn.values
        if not len(x):
            sys.exit(f"no answers in {g}")
        B[g] = rng.beta(x.sum() + .5, (~x).sum() + .5, 20000)           # what the share can be with so few cards
        rep["groups"][g] = {"cards": len(x), "new_burn": int(x.sum()), "share": round(float(x.mean()), 3), "interval_95": np.round(np.percentile(B[g], [2.5, 97.5]), 2).tolist()}
    s = {g: v["share"] for g, v in rep["groups"].items()}
    base = s["fire_big"] - s["no_fire"]
    for g in ("no_fire_hotter", "no_fire_noaa"):
        q = (B[g] - B["no_fire"]) / np.maximum(B["fire_big"] - B["no_fire"], .01)
        v = (s[g] - s["no_fire"]) / base if base > 0 else None
        rep[g] = {"against_clear_fires": None if v is None else round(v, 2), "interval_95": np.round(np.percentile(q, [2.5, 97.5]), 2).tolist(),
                  "worth_correcting": bool(v is not None and v >= .5)}
    (FOLDER / "result.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["list", "run", "pick", "read"])
    for k in ("audit", "got", "out"):
        ap.add_argument(f"--{k}", default="")
    ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--parts", type=int, default=8)
    a = ap.parse_args()
    {"list": lambda: make_list(a.audit), "run": lambda: run(a.part, a.parts, a.out), "pick": lambda: pick(a.got, a.out), "read": lambda: read(a.got)}[a.what]()
