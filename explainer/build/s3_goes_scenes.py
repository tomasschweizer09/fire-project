"""Step 3: for each chosen fire, download the matching GOES-19 Full Disk files (band 7 = 3.9 um,
band 14 = 11.2 um, and NOAA's fire product FDCF), crop around the fire, convert to brightness
temperature, and label each GOES pixel with the VIIRS fire points (INPE copy of NOAA-20/21 detections).

Output: C:/fires-data/explainer/goes/*.nc (raw, git-ignored) and C:/fires-data/explainer/scenes/<name>.npz
"""
from datetime import datetime, timedelta
import os
from pathlib import Path
import re

import numpy as np
import pandas as pd
import s3fs
import xarray as xr
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("FIRES_DATA_DIR", r"C:\fires-data"))  # big files live outside OneDrive
RAW = DATA / "explainer" / "goes"
SCN = DATA / "explainer" / "scenes"
RAW.mkdir(parents=True, exist_ok=True)
SCN.mkdir(parents=True, exist_ok=True)

# name, centre lat, lon, VIIRS pass time (UTC), INPE month file
SCENES = [
    ("chubut_2026-01-25", -42.55, -71.52, "2026-01-25 19:46", "202601"),
    ("formosa_2026-09-27", -23.51, -61.55, "2026-09-27 17:26", "202609"),
    ("formosa_2026-09-28", -24.51, -60.02, "2026-09-28 18:02", "202609"),
]
HALF = 50  # crop = 101 x 101 GOES pixels around the fire

fs = s3fs.S3FileSystem(anon=True)


def pick_file(product, band, t_viirs):
    """GOES file whose scan started ~8 min before the VIIRS time (Argentina is scanned late in each
    10-min Full Disk sweep; research/05 §4.2 estimate)."""
    target = t_viirs - timedelta(minutes=8)
    best = None
    for h in {target - timedelta(hours=1), target, target + timedelta(hours=1)}:
        prefix = f"noaa-goes19/{product}/{h:%Y}/{h:%j}/{h:%H}/"
        try:
            names = fs.ls(prefix)
        except FileNotFoundError:
            continue
        for n in names:
            if band and f"M6{band}_" not in n:
                continue
            m = re.search(r"_s(\d{4})(\d{3})(\d{2})(\d{2})(\d{2})", n)
            s = datetime.strptime("".join(m.groups()), "%Y%j%H%M%S")
            d = abs((s - target).total_seconds())
            if best is None or d < best[0]:
                best = (d, n, s)
    return best[1], best[2]


def fetch(key):
    local = RAW / Path(key).name
    if not local.exists():
        fs.get(key, str(local))
    return local


for name, lat0, lon0, t_str, month in SCENES:
    t_viirs = datetime.strptime(t_str, "%Y-%m-%d %H:%M")
    k7, s7 = pick_file("ABI-L1b-RadF", "C07", t_viirs)
    k14, _ = pick_file("ABI-L1b-RadF", "C14", t_viirs)
    kf, _ = pick_file("ABI-L2-FDCF", None, t_viirs)
    print(name, "GOES scan start", s7, "| VIIRS", t_viirs)
    f7, f14, ff = fetch(k7), fetch(k14), fetch(kf)

    d7 = xr.open_dataset(f7)
    proj = d7.goes_imager_projection.attrs
    h = float(proj["perspective_point_height"])
    geos = f"+proj=geos +h={h} +lon_0={float(proj['longitude_of_projection_origin'])} +sweep=x +a={float(proj['semi_major_axis'])} +b={float(proj['semi_minor_axis'])}"
    to_geos = Transformer.from_crs("EPSG:4326", geos, always_xy=True)
    to_ll = Transformer.from_crs(geos, "EPSG:4326", always_xy=True)

    x = d7.x.values * h  # scan angle (rad) -> metres in the geos projection
    y = d7.y.values * h
    gx, gy = to_geos.transform(lon0, lat0)
    ci, cj = int(np.argmin(abs(y - gy))), int(np.argmin(abs(x - gx)))
    rs, cs = slice(ci - HALF, ci + HALF + 1), slice(cj - HALF, cj + HALF + 1)

    def bt(ds):
        a = ds.goes_imager_projection  # noqa: F841 (keeps the dataset open)
        rad = ds.Rad.isel(y=rs, x=cs).values.astype("float64")
        fk1, fk2 = float(ds.planck_fk1), float(ds.planck_fk2)
        bc1, bc2 = float(ds.planck_bc1), float(ds.planck_bc2)
        with np.errstate(invalid="ignore", divide="ignore"):
            return ((fk2 / np.log(fk1 / rad + 1) - bc1) / bc2).astype("float32")

    t7 = bt(d7)
    d14 = xr.open_dataset(f14)
    t14 = bt(d14)
    dfd = xr.open_dataset(ff)
    mask = dfd.Mask.isel(y=rs, x=cs).values.astype("int16")

    X, Y = np.meshgrid(x[cs], y[rs])
    lon, lat = to_ll.transform(X, Y)

    # Satellite view (zenith) angle of the crop centre, for the explainer text
    vza = float(np.degrees(np.arcsin(np.clip(
        np.sqrt((h + float(proj['semi_major_axis'])) ** 2) / float(proj['semi_major_axis'])
        * np.sin(np.hypot(x[cj], y[ci]) / h), -1, 1))))

    # VIIRS labels: NOAA-20/21 points from the same pass, mapped to the GOES pixel that contains them
    inpe = pd.read_csv(DATA / "explainer" / "inpe" / f"focos_mensal_{month}.csv",
                       usecols=["lat", "lon", "data_hora_gmt", "satelite", "frp"])
    inpe["t"] = pd.to_datetime(inpe.data_hora_gmt)
    v = inpe[inpe.satelite.isin(["NOAA-20", "NOAA-21"])
             & inpe.t.between(t_viirs - timedelta(minutes=2), t_viirs + timedelta(minutes=12))]
    vx, vy = to_geos.transform(v.lon.values, v.lat.values)
    vi = np.searchsorted(-y[rs], -vy)  # y decreases with row index
    vj = np.searchsorted(x[cs], vx)
    inside = (vi > 0) & (vi < 2 * HALF + 1) & (vj > 0) & (vj < 2 * HALF + 1)
    # nearest pixel centre
    vi = np.array([int(np.argmin(abs(y[rs] - yy))) for yy in vy[inside]])
    vj = np.array([int(np.argmin(abs(x[cs] - xx))) for xx in vx[inside]])
    label = np.zeros_like(t7, dtype="uint8")
    label[vi, vj] = 1
    print(f"  VIIRS points in crop: {inside.sum()}, GOES pixels labelled fire: {label.sum()}, "
          f"FDC fire codes 10/11/30/31: {np.isin(mask, [10, 11, 30, 31]).sum()}")

    np.savez_compressed(
        SCN / f"{name}.npz", t7=t7, t14=t14, fdc=mask, label=label, lat=lat.astype("float32"),
        lon=lon.astype("float32"), viirs_lat=v.lat.values[inside], viirs_lon=v.lon.values[inside],
        viirs_frp=v.frp.values[inside], goes_start=str(s7), viirs_time=t_str, vza=vza,
        viirs_sats=",".join(sorted(v.satelite[inside].unique())))
    for ds in (d7, d14, dfd):
        ds.close()
print("done")
