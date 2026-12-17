"""Where and when did VIIRS look? A simple orbit model for S-NPP and NOAA-20.

FIRMS/INPE files list fire points only, not the area the satellite observed. To score whole images we must know
where "no fire" means "VIIRS looked and saw nothing" (inside the swath) and where it means "VIIRS didn't look".

Model: circular sun-synchronous orbit (inclination 98.7°, period 101.4 min, ascending node at ~13:30 local
mean solar time; JPSS/S-NPP orbit parameters, https://www.nesdis.noaa.gov/our-satellites/currently-flying/joint-polar-satellite-system).
Each overpass is fitted to its fire points: the node time is chosen so that every point lies under the satellite
at the time it was recorded. The local time of the node (LTAN, nominally 13:25) is calibrated per satellite and
year: the LTAN that puts all fire points inside the 3,040 km swath (middle of the range that does).

Everything uses a spherical Earth; errors of a few km don't matter for 2 km GOES pixels and a 3,000 km swath.
"""
import numpy as np
import pandas as pd

R_EARTH = 6371.0
INCL = np.radians(98.7)
PERIOD_S = 101.44 * 60
N_MOTION = 2 * np.pi / PERIOD_S          # rad/s along the orbit
OMEGA_E = 7.2921159e-5                   # Earth rotation, rad/s
SWATH_HALF_KM = 1520.0                   # VIIRS swath 3,040 km


class Orbit:
    """Constants of one satellite's orbit. `day` in the functions below means "day pass"; VIIRS day passes fly north
    (ascending), Terra's fly south, so for Terra the direction is flipped."""

    def __init__(self, incl_deg, period_min, day_ascending, swath_half_km):
        self.incl = np.radians(incl_deg)
        self.n = 2 * np.pi / (period_min * 60)
        self.day_asc = day_ascending
        self.half = swath_half_km


VIIRS = Orbit(98.7, 101.44, True, SWATH_HALF_KM)
# Terra: 705 km orbit, 98.2 degrees, 98.88 min; MODIS swath 2,330 km (https://modis.gsfc.nasa.gov/about/specifications.php)
TERRA = Orbit(98.2, 98.88, False, 1165.0)


def _unit(lat, lon):
    la, lo = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


def _secs(t):
    return np.asarray(pd.to_datetime(t).values.astype("datetime64[ns]").astype("int64")) / 1e9


def _node_lon(t_node_s, ltan_h):
    """Longitude (rad) of the ascending node: local mean solar time there = LTAN."""
    utc_h = (t_node_s / 3600.0) % 24
    return np.radians(((ltan_h - utc_h) * 15 + 180) % 360 - 180)


def _geometry(p, t_s, t_node_s, ltan_h, o=VIIRS):
    """Cross-track distance (km, signed) and along-track angle u (rad) of unit vectors p seen at times t_s."""
    om = _node_lon(t_node_s, ltan_h) - OMEGA_E * (t_s - t_node_s)  # node longitude in the Earth frame at t
    N = np.stack([np.cos(om), np.sin(om), np.zeros_like(om)], -1)
    h = np.stack([np.sin(om) * np.sin(o.incl), -np.cos(om) * np.sin(o.incl), np.full_like(om, np.cos(o.incl))], -1)
    hn = np.cross(h, N)
    s = np.clip((p * h).sum(-1), -1, 1)
    u = np.arctan2((p * hn).sum(-1), (p * N).sum(-1))
    return R_EARTH * np.arcsin(s), u


def fit_pass(lat, lon, t, ltan_h, day: bool, time_offset_s=30.0, iters=6, o=VIIRS):
    """Fit the ascending-node time of one overpass. Returns (t_node_s, xtrack_km, dt_s) where dt_s is the
    point time minus the model time (should be within about ±60 s: FIRMS times are rounded to the minute)."""
    day = day == o.day_asc      # from here on: ascending?
    p = _unit(np.asarray(lat, float), np.asarray(lon, float))
    ts = _secs(t) + time_offset_s
    # Starting guess from the median point. Day passes over the south are ascending (u in -90..0),
    # night passes descending (u in 180..270).
    s = np.clip(np.sin(np.radians(np.median(lat))) / np.sin(o.incl), -1, 1)
    u0 = np.arcsin(s) if day else np.pi - np.arcsin(s)
    t_node = np.median(ts) - u0 / o.n
    for _ in range(iters):
        xt, u = _geometry(p, ts, t_node, ltan_h, o)
        u = np.where(day, u, np.mod(u, 2 * np.pi))  # keep descending passes on the 0..2π branch
        dt = ts - (t_node + u / o.n)
        t_node += np.median(dt)
    xt, u = _geometry(p, ts, t_node, ltan_h, o)
    u = np.where(day, u, np.mod(u, 2 * np.pi))
    return t_node, xt, ts - time_offset_s - (t_node + u / o.n)


def view_grid(lat, lon, t_node_s, ltan_h, day: bool, n_iter=3, o=VIIRS):
    """For every pixel (lat, lon arrays): cross-track km and the UTC second VIIRS saw it (iterated, because
    the Earth turns while the satellite moves)."""
    day = day == o.day_asc
    p = _unit(lat, lon)
    s = np.clip(np.sin(np.radians(np.nan_to_num(lat))) / np.sin(o.incl), -1, 1)
    u = np.arcsin(s) if day else np.pi - np.arcsin(s)
    tt = t_node_s + u / o.n
    for _ in range(n_iter):
        xt, u = _geometry(p, tt, t_node_s, ltan_h, o)
        u = u if day else np.mod(u, 2 * np.pi)
        tt = t_node_s + u / o.n
    return xt.astype("float32"), tt


def calibrate_ltan(pts, passes, grid=np.arange(13.0, 14.0, 1 / 60), o=VIIRS):
    """Pick the LTAN (hours): every fire point must lie inside the swath, so we keep the LTANs that put the
    most points inside it and take the middle of that range. (Pixel size, FIRMS `scan`, is no ruler here:
    VIIRS merges pixels in zones across the swath, so the size goes up and down; checked 2026-12-13.)
    pts needs lat, lon, t, pass_id; passes is indexed by pass_id with a bool column `day`.
    Returns (ltan_h, share of points inside the swath at that LTAN)."""
    fits = []
    for L in grid:
        inside = n = 0
        for pid, g in pts.groupby("pass_id", observed=True):
            _, xt, _ = fit_pass(g.lat.values, g.lon.values, g.t, L, bool(passes.loc[pid, "day"]), o=o)
            inside += int((np.abs(xt) <= o.half).sum())
            n += len(g)
        fits.append(inside / n)
    fits = np.array(fits)
    ok = grid[fits >= fits.max() - 0.0005]
    L = float(np.median(ok))
    return L, float(fits[np.argmin(np.abs(grid - L))])
