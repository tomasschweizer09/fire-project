"""Stage 3.1: the fixed maps the scorecard needs, on the GOES grid, saved in stage2/masks_s3.npz.

arg   pixel centre inside Argentina (Natural Earth 1:50m country outline, public domain,
      https://github.com/nvkelso/natural-earth-vector)
hot   permanent hot spot (industry, gas flares, volcanoes), from VIIRS points of the TRAINING years only (2019-2023):
      a pixel with FIRMS type 1, 2 or 3 points on >= 3 days, or with any fire point on >= 30 days spread over >= 3 years;
      widened by one pixel.
static_days   the number of those type 1-3 days per pixel (an input of model v3)

Run:  uv run python -X utf8 pipeline/s3_1_masks.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.path import Path as Poly
from scipy.ndimage import binary_dilation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import goes  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

S2 = DATA / "stage2"


def main():
    gz = np.load(S2 / "grid.npz")
    lat, lon, keep = gz["lat"], gz["lon"], np.load(S2 / "keep_mask.npz")["keep"]
    H, W = keep.shape
    ok = np.isfinite(lat)
    xy = np.stack([np.where(ok, lon, 0).ravel(), np.where(ok, lat, 0).ravel()], 1)
    world = json.loads((S2 / "ne_50m_countries.geojson").read_text(encoding="utf-8"))
    geo = next(f["geometry"] for f in world["features"] if f["properties"]["ADM0_A3"] == "ARG")
    arg = np.zeros(H * W, bool)
    for part in geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]:
        arg |= Poly(np.array(part[0])).contains_points(xy)
    arg = arg.reshape(H, W) & ok & keep

    grid = goes.Grid.from_saved(*gz["proj"], gz["x"], gz["y"])
    p = pd.read_parquet(S2 / "viirs_points.parquet", columns=["lat", "lon", "t", "type"],
                        filters=[("t", "<", pd.Timestamp("2024-01-01"))])
    r, c = grid.rowcol(p.lon.values, p.lat.values)
    r, c = r - int(gz["rows"][0]), c - int(gz["cols"][0])
    i = (r >= 0) & (r < H) & (c >= 0) & (c < W)
    q = pd.DataFrame({"px": r[i] * W + c[i], "day": p.t.values[i].astype("datetime64[D]"), "static": p.type.values[i] > 0})
    q["year"] = pd.DatetimeIndex(q.day).year
    n_static = q[q.static].groupby("px").day.nunique()
    g = q.groupby("px").agg(days=("day", "nunique"), years=("year", "nunique"))
    ids = np.union1d(n_static[n_static >= 3].index, g[(g.days >= 30) & (g.years >= 3)].index)
    hot = np.zeros(H * W, bool)
    hot[ids] = True
    hot = binary_dilation(hot.reshape(H, W), np.ones((3, 3), bool))
    sd = np.zeros(H * W, "int16")
    sd[n_static.index] = n_static.values
    np.savez_compressed(S2 / "masks_s3.npz", arg=arg, hot=hot, static_days=sd.reshape(H, W))
    rep = {"argentina_pixels": int(arg.sum()), "hot_core_pixels": int(len(ids)), "hot_pixels_in_argentina": int((hot & arg).sum()),
           "share_of_argentina_masked": round(float((hot & arg).sum() / arg.sum()), 5)}
    (RESULTS / "stage3" / "masks.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(rep)


if __name__ == "__main__":
    main()
