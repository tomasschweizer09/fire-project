"""Stage 2 labels on the whole image: which pixels VIIRS observed, which had fire, which to ignore.

For one overpass and its GOES cube:
  observed  VIIRS looked at this pixel close in time to GOES: inside the swath (|cross-track| <= 1,500 km),
            |VIIRS time - GOES time| <= 5 min, stored land pixel, valid coordinates. Only observed pixels are
            used for training and scoring ("no VIIRS point" means "no fire" only there).
  label     1 if at least one VIIRS point of normal or high confidence, type 0 (presumed vegetation fire),
            falls in the pixel. INPE points (2026) have no confidence/type and count as fire.
  ignore    pixels whose only points are low confidence or type 1-3 (volcano, static industrial source,
            offshore). Neither fire nor non-fire: left out of training and scoring (Stage 3 will handle static
            sources with a mask).
"""
import numpy as np
import pandas as pd

from . import orbit
from .cube import row_offset_s

OBS_XTRACK_KM = 1500.0
OBS_MAX_DT_S = 300.0


def pass_labels(pts, p, grid, win, lat, lon, keep, scan_start, o=orbit.VIIRS, half_km=OBS_XTRACK_KM):
    """pts: VIIRS points of this pass; p: catalogue row (ltan, t_node_s, day); win: ((r0, r1), (c0, c1))."""
    (r0, r1), (c0, c1) = win
    H, W = r1 - r0, c1 - c0
    r, c = grid.rowcol(pts.lon.values, pts.lat.values)
    r, c = r - r0, c - c0
    inside = (r >= 0) & (r < H) & (c >= 0) & (c < W)
    conf = pts.confidence.astype(str).values
    typ = pts["type"].values
    good = inside & (conf != "l") & (typ == 0)
    other = inside & ~good

    n_good = np.zeros((H, W), "int16")
    n_other = np.zeros((H, W), "int16")
    frp = np.zeros((H, W), "float32")
    np.add.at(n_good, (r[good], c[good]), 1)
    np.add.at(n_other, (r[other], c[other]), 1)
    np.add.at(frp, (r[good], c[good]), np.nan_to_num(pts.frp.values[good]))

    ok = np.isfinite(lat)
    xt, tv = orbit.view_grid(np.where(ok, lat, 0), np.where(ok, lon, 0), p.t_node_s, p.ltan, bool(p.day),
                             o=o)
    rows_full = np.arange(r0, r1, dtype=float)[:, None]
    t_goes = pd.Timestamp(scan_start).value / 1e9 + row_offset_s(rows_full)
    dt = (tv - t_goes).astype("float32")
    observed = ok & keep & (np.abs(xt) <= half_km) & (np.abs(dt) <= OBS_MAX_DT_S)

    label = (n_good > 0).astype("uint8")
    ignore = (n_other > 0) & (n_good == 0)
    return {"label": label, "ignore": ignore, "observed": observed, "n_viirs": n_good, "frp_viirs": frp,
            "xtrack_km": xt, "dt_s": dt,
            "points_inside": int(inside.sum()), "points_good": int(good.sum()),
            "points_good_observed": int(observed[r[good], c[good]].sum())}
