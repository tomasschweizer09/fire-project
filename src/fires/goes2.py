"""Stage 2 GOES reader: GOES-16 (to 6 Apr 2025) and GOES-19 (from 7 Apr 2025), both at 75.2°W.

Reads only the chunks of each Full Disk file that cover our region (partial reads over HTTP from NOAA's public
AWS buckets, no account), about 3x less download than whole files (measured 2026-12-13).

One overpass -> one "cube": bands 6, 7, 14, 15 at the matching scan, bands 7 and 14 at the scans 10 and 20 min
earlier, and NOAA's FDC fire mask and fire power, all on the same 2 km grid window.
"""
import re
from datetime import datetime, timedelta

import numpy as np
import s3fs
import xarray as xr

from .goes import Grid

SWITCH = datetime(2025, 4, 7)            # GOES-19 became GOES-East (research/01 §4, [S28])
GRID_LON0 = -75.0                       # GOES-East fixed grid origin (the satellite itself sits near 75.2°W)
_fs = None


def fs():
    global _fs
    if _fs is None:
        _fs = s3fs.S3FileSystem(anon=True, default_block_size=2**20)
    return _fs


def bucket(t):
    return "noaa-goes16" if t < SWITCH else "noaa-goes19"


def list_scans(product, hour, band=None):
    b = bucket(hour)
    prefix = f"{b}/{product}/{hour:%Y}/{hour:%j}/{hour:%H}/"
    try:
        names = fs().ls(prefix)
    except FileNotFoundError:
        return []
    out = []
    for n in names:
        if band and f"M6{band}_" not in n:
            continue
        m = re.search(r"_s(\d{4})(\d{3})(\d{2})(\d{2})(\d{2})", n)
        if m and "-M6" in n:
            out.append((datetime.strptime("".join(m.groups()), "%Y%j%H%M%S"), n))
    return out


def nearest_scan(product, target, band=None, max_gap_s=150):
    hours = {(target + timedelta(hours=k)).replace(minute=0, second=0, microsecond=0) for k in (-1, 0)}
    if target.minute >= 50:
        hours.add((target + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0))
    cands = [c for h in sorted(hours) for c in list_scans(product, h, band)]
    if not cands:
        return None
    s, key = min(cands, key=lambda c: abs((c[0] - target).total_seconds()))
    return (s, key) if abs((s - target).total_seconds()) <= max_gap_s else None


def read_window(key, box, var="Rad", grid_ref=None):
    """Open a remote file, read only the box window. Returns (array, Grid, slices, ds attrs needed)."""
    with fs().open(key, "rb", cache_type="blockcache", block_size=2**20) as f:
        ds = xr.open_dataset(f, engine="h5netcdf")
        lon0 = float(ds.goes_imager_projection.attrs["longitude_of_projection_origin"])
        if abs(lon0 - GRID_LON0) > 1e-6:
            raise ValueError(f"grid origin {lon0} is not the GOES-East 75.0W grid in {key}")
        g = grid_ref or Grid(ds)
        rs, cs = g.window(box)
        out = {"lon0": lon0, "rows": (int(rs.start), int(rs.stop)), "cols": (int(cs.start), int(cs.stop))}
        if var == "Rad":
            rad = ds.Rad.isel(y=rs, x=cs).values.astype("float64")
            if "planck_fk1" in ds and np.isfinite(float(ds.planck_fk1)):
                fk1, fk2, bc1, bc2 = (float(ds[v]) for v in ("planck_fk1", "planck_fk2", "planck_bc1", "planck_bc2"))
                with np.errstate(invalid="ignore", divide="ignore"):
                    arr = (fk2 / np.log(fk1 / rad + 1) - bc1) / bc2           # brightness temperature, K
            else:
                arr = rad * float(ds.kappa0)                                   # reflectance factor (band 6)
            out["dqf_bad"] = float((ds.DQF.isel(y=rs, x=cs).values > 1).mean())
        else:
            out["power"] = ds.Power.isel(y=rs, x=cs).values.astype("float32")
            arr = ds.Mask.isel(y=rs, x=cs).values
        ds.close()
    return arr, g, out


def bt_to_u16(bt):
    """Brightness temperature (K) -> uint16 with 0.01 K steps; 0 = missing."""
    v = np.round((bt - 150.0) * 100)
    return np.where(np.isfinite(v), np.clip(v, 1, 65535), 0).astype("uint16")


def u16_to_bt(u):
    return np.where(u == 0, np.nan, u.astype("float32") / 100 + 150.0).astype("float32")


def refl_to_u16(r):
    v = np.round(r * 10000)
    return np.where(np.isfinite(v), np.clip(v, 0, 65534), 65535).astype("uint16")


def u16_to_refl(u):
    return np.where(u == 65535, np.nan, u.astype("float32") / 10000).astype("float32")
