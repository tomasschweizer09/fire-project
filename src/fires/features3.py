"""Extra inputs for model v3 (research/13_stage3_plan.md, step 3.5). All are computed from a row's place and time plus
fixed maps, so they can be added to any stage 2 / stage 3 pixel table without downloading images again.

  sun     solar_h   local solar time in hours (0-24)
          rising    how fast the sun climbs: change of sun height over the next hour, degrees (negative = setting)
          glint     angle between the satellite's view and the mirror reflection of the sun, degrees (small = glare);
                    180 at night
  normal  compared with the usual value for this month and hour (maps of pipeline/s3_4_normal.py, interpolated in time):
          t7_dep, d_dep     band 7 and band 7 - band 14, minus their usual value
          d_norm_anom       how much the pixel usually stands out from its neighbours (hot bare ground, industry)
          d_anom_dep        how much it stands out now, minus that
  static  static_days       days with FIRMS "static source" points (industry, volcano) near the pixel, 2019-2023
"""
from datetime import datetime

import numpy as np
import pandas as pd
from scipy.ndimage import maximum_filter, median_filter

from . import goes2
from .config import DATA
from .goes import solar_zenith

S2 = DATA / "stage2"
GROUPS = {"sun": ["solar_h", "rising", "glint"], "normal": ["t7_dep", "d_dep", "d_norm_anom", "d_anom_dep"],
          "static": ["static_days"]}
SAT_LON = -75.2
SAT_R = 42164.0 / 6371.0
_c = {}


def _sun_vector(sza, lat, lon, t):
    """Unit vector to the sun in local east / north / up axes, from the zenith angle and the solar time."""
    doy = t.timetuple().tm_yday
    g = 2 * np.pi / 365 * (doy - 1 + (t.hour - 12) / 24)
    decl = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g)
            + 0.000907 * np.sin(2 * g) - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
    ha = np.radians((_solar_h(lon, t) - 12) * 15)
    la = np.radians(lat)
    e = -np.cos(decl) * np.sin(ha)
    n = np.sin(decl) * np.cos(la) - np.cos(decl) * np.cos(ha) * np.sin(la)
    return e, n, np.cos(np.radians(sza))


def _solar_h(lon, t):
    doy = t.timetuple().tm_yday
    hour = t.hour + t.minute / 60 + t.second / 3600
    g = 2 * np.pi / 365 * (doy - 1 + (hour - 12) / 24)
    eqt = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g) - 0.014615 * np.cos(2 * g)
                    - 0.040849 * np.sin(2 * g))
    return (hour + eqt / 60 + np.asarray(lon, "float64") / 15) % 24


def sun(lat, lon, t: datetime):
    sza = solar_zenith(lat, lon, t).astype("float64")
    later = solar_zenith(lat, lon, t + pd.Timedelta(hours=1)).astype("float64")
    se, sn, su = _sun_vector(sza, lat, lon, t)
    la, dl = np.radians(lat), np.radians(SAT_LON - np.asarray(lon, "float64"))
    # satellite direction in local axes
    up = SAT_R * np.cos(la) * np.cos(dl) - 1
    north, east = -SAT_R * np.cos(dl) * np.sin(la), SAT_R * np.sin(dl)
    r = np.sqrt(up ** 2 + north ** 2 + east ** 2)
    cosg = (-se * east - sn * north + su * up) / r      # mirror direction of the sun = (-e, -n, +u)
    glint = np.where(sza < 90, np.degrees(np.arccos(np.clip(cosg, -1, 1))), 180.0)
    return {"solar_h": _solar_h(lon, t), "rising": sza - later, "glint": glint}


def _map(month, hour):
    key = (month, hour)
    if key not in _c:
        z = np.load(S2 / "normal" / f"{month:02d}_{hour:02d}.npz")
        t7, d = goes2.u16_to_bt(z["t7"]), goes2.u16_to_bt(z["d"]) - 150.0
        filled = np.where(np.isfinite(d), d, np.nanmedian(d))
        anom = np.where(np.isfinite(d), d - median_filter(filled, 7), np.nan).astype("float32")
        if len(_c) > 8:
            _c.pop(next(k for k in _c if k != "static"))
        _c[key] = (t7, d, anom)
    return _c[key]


def normal(row, col, t7, d, d_anom, t: datetime):
    """The hour before and after are mixed by how close they are. Missing map values give NaN (LightGBM handles it)."""
    t = pd.Timestamp(t)
    h0 = t.floor("h")
    f = (t - h0).total_seconds() / 3600
    a, b = _map(t.month, h0.hour), _map(t.month, (h0.hour + 1) % 24)
    u = [(1 - f) * x[row, col] + f * y[row, col] for x, y in zip(a, b)]
    return {"t7_dep": t7 - u[0], "d_dep": d - u[1], "d_norm_anom": u[2], "d_anom_dep": d_anom - u[2]}


def static(row, col):
    if "static" not in _c:
        _c["static"] = maximum_filter(np.load(S2 / "masks_s3.npz")["static_days"], size=3)
    return {"static_days": _c["static"][row, col]}


def add(df, t, groups):
    """Adds the chosen groups to df (rows of ONE image taken at UTC time t)."""
    row, col = df.row.values.astype(int), df["col"].values.astype(int)
    t = pd.Timestamp(t).to_pydatetime()
    new = {}
    if "sun" in groups:
        new.update(sun(df.lat.values.astype("float64"), df.lon.values.astype("float64"), t))
    if "normal" in groups:
        new.update(normal(row, col, df.t7.values, df.d.values, df.d_anom.values, t))
    if "static" in groups:
        new.update(static(row, col))
    return df.assign(**{k: np.asarray(v, "float32") for k, v in new.items()})
