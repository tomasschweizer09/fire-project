"""Find, download and read GOES-19 ABI Full Disk files from NOAA's public AWS bucket (no account needed)."""
import re
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import s3fs
import xarray as xr
from pyproj import Transformer

from .config import SCAN_OFFSET_MIN

BUCKET = "noaa-goes19"
_fs = None


def fs():
    global _fs
    if _fs is None:
        _fs = s3fs.S3FileSystem(anon=True)
    return _fs


def _list(product, hour, band):
    prefix = f"{BUCKET}/{product}/{hour:%Y}/{hour:%j}/{hour:%H}/"
    try:
        names = fs().ls(prefix)
    except FileNotFoundError:
        return []
    out = []
    for n in names:
        if band and f"M6{band}_" not in n:
            continue
        m = re.search(r"_s(\d{4})(\d{3})(\d{2})(\d{2})(\d{2})", n)
        if m:
            out.append((datetime.strptime("".join(m.groups()), "%Y%j%H%M%S"), n))
    return out


def pick_scan(product, t_obs, band=None, max_gap_min=6):
    """Return (scan_start, s3_key) of the Full Disk scan that best matches an observation time over
    Argentina, or None if no scan is within max_gap_min."""
    target = t_obs - timedelta(minutes=SCAN_OFFSET_MIN)
    hours = {(target + timedelta(hours=k)).replace(minute=0, second=0, microsecond=0) for k in (-1, 0, 1)}
    cands = [c for h in sorted(hours) for c in _list(product, h, band)]
    if not cands:
        return None
    s, key = min(cands, key=lambda c: abs((c[0] - target).total_seconds()))
    return (s, key) if abs((s - target).total_seconds()) <= max_gap_min * 60 else None


def fetch(key, dest: Path) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    local = dest / Path(key).name
    if not local.exists():
        tmp = local.with_suffix(".part")
        fs().get(key, str(tmp))
        tmp.rename(local)
    return local


class Grid:
    """The GOES fixed grid: converts between lon/lat and Full Disk row/column."""

    def __init__(self, ds):
        p = ds.goes_imager_projection.attrs
        self._setup(float(p["perspective_point_height"]), float(p["semi_major_axis"]),
                    float(p["semi_minor_axis"]), float(p["longitude_of_projection_origin"]),
                    ds.x.values, ds.y.values)

    @classmethod
    def from_saved(cls, h, a, b, lon0, x, y):
        """Rebuild a Grid without the satellite file (from values saved in stage2/grid.npz)."""
        g = cls.__new__(cls)
        g._setup(h, a, b, lon0, x, y)
        return g

    def _setup(self, h, a, b, lon0, x, y):
        self.h, self.a, self.b, self.lon0 = h, a, b, lon0
        crs = f"+proj=geos +h={h} +lon_0={lon0} +sweep=x +a={a} +b={b}"
        self.fwd = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
        self.inv = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
        self.x = np.asarray(x, "float64")  # scan angles (radians)
        self.y = np.asarray(y, "float64")

    def rowcol(self, lon, lat):
        gx, gy = self.fwd.transform(np.asarray(lon, "float64"), np.asarray(lat, "float64"))
        xs, ys = np.asarray(gx) / self.h, np.asarray(gy) / self.h
        ok = np.isfinite(xs) & np.isfinite(ys)
        col = np.full(xs.shape, -1)
        row = np.full(ys.shape, -1)
        col[ok] = np.rint((xs[ok] - self.x[0]) / (self.x[1] - self.x[0])).astype(int)
        row[ok] = np.rint((ys[ok] - self.y[0]) / (self.y[1] - self.y[0])).astype(int)
        return row, col

    def window(self, box, pad=8):
        """Row/column slices covering a lon/lat box."""
        w, s, e, n = box
        t = np.linspace(0, 1, 200)
        lon = np.concatenate([w + (e - w) * t, w + (e - w) * t, np.full(200, w), np.full(200, e)])
        lat = np.concatenate([np.full(200, s), np.full(200, n), s + (n - s) * t, s + (n - s) * t])
        r, c = self.rowcol(lon, lat)
        return slice(max(r.min() - pad, 0), r.max() + pad + 1), slice(max(c.min() - pad, 0), c.max() + pad + 1)

    def lonlat(self, rs, cs):
        X, Y = np.meshgrid(self.x[cs] * self.h, self.y[rs] * self.h)
        lon, lat = self.inv.transform(X, Y)
        lon, lat = np.asarray(lon), np.asarray(lat)
        bad = ~np.isfinite(lon) | (np.abs(lon) > 360)
        lon[bad] = np.nan
        lat[bad] = np.nan
        return lon.astype("float32"), lat.astype("float32")

    def view_zenith(self, rs, cs):
        """Angle between 'straight up' at the pixel and the direction to the satellite (degrees)."""
        X, Y = np.meshgrid(self.x[cs], self.y[rs])
        theta = np.arccos(np.cos(X) * np.cos(Y))  # angle off the satellite's nadir
        s = (self.a + self.h) / self.a * np.sin(theta)
        return np.degrees(np.arcsin(np.clip(s, -1, 1))).astype("float32")


def brightness_temperature(ds, rs, cs):
    """Radiance -> brightness temperature (K) with the Planck constants stored in each L1b file."""
    rad = ds.Rad.isel(y=rs, x=cs).values.astype("float64")
    fk1, fk2, bc1, bc2 = (float(ds[v]) for v in ("planck_fk1", "planck_fk2", "planck_bc1", "planck_bc2"))
    with np.errstate(invalid="ignore", divide="ignore"):
        bt = (fk2 / np.log(fk1 / rad + 1) - bc1) / bc2
    return bt.astype("float32")


def solar_zenith(lat, lon, t: datetime):
    """Sun angle from vertical (degrees); > 90 means night. NOAA's approximate solar-position formula."""
    doy = t.timetuple().tm_yday
    hour = t.hour + t.minute / 60 + t.second / 3600
    g = 2 * np.pi / 365 * (doy - 1 + (hour - 12) / 24)
    decl = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g)
            + 0.000907 * np.sin(2 * g) - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
    eqt = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g)
                    - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
    ha = np.radians((hour * 60 + eqt + 4 * lon) / 4 - 180)
    latr = np.radians(lat)
    cosz = np.sin(latr) * np.sin(decl) + np.cos(latr) * np.cos(decl) * np.cos(ha)
    return np.degrees(np.arccos(np.clip(cosz, -1, 1))).astype("float32")


def open_nc(path):
    return xr.open_dataset(path, engine="netcdf4")
