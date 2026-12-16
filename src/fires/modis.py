"""MODIS fire points (Terra ~10:30 / 22:30, Aqua ~13:30 / 01:30 at first, drifting later) from NASA FIRMS yearly files.

Same site and columns as the VIIRS files (src/fires/firms.py), except that confidence is a number 0-100. Used for
labels at hours VIIRS never sees and as an independent check of alerts (research/13_stage3_plan.md). FIRMS has no
2026 country files yet; for 2026 we use the Terra / Aqua rows of the INPE monthly files.
"""
import pandas as pd

from .config import DATA, REGION_BOX
from .firms import COUNTRIES, _get

URL = "https://firms.modaps.eosdis.nasa.gov/data/country/modis/{y}/modis_{y}_{c}.csv"
COLS = ["lat", "lon", "t", "sat", "frp", "confidence", "type", "scan", "track", "source"]


def year_points(year, box=REGION_BOX):
    out = DATA / "firms" / f"modis_{year}.parquet"
    if out.exists():
        return pd.read_parquet(out)
    raw = DATA / "firms" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    w, s, e, n = box
    frames = []
    for c in COUNTRIES:
        p = _get(URL.format(y=year, c=c), raw / f"modis_{year}_{c}.csv")
        if p is None:
            print(f"  missing: modis {year} {c}", flush=True)
            continue
        df = pd.read_csv(p)
        df = df[df.longitude.between(w, e) & df.latitude.between(s, n)]
        t = pd.to_datetime(df.acq_date + " " + df.acq_time.astype(str).str.zfill(4), format="%Y-%m-%d %H%M")
        frames.append(pd.DataFrame({
            "lat": df.latitude.astype("float32"), "lon": df.longitude.astype("float32"), "t": t,
            "sat": df.satellite.astype(str), "frp": df.frp.astype("float32"),
            "confidence": df.confidence.astype("int16"), "type": df["type"].astype("int8"),
            "scan": df.scan.astype("float32"), "track": df.track.astype("float32"), "source": "FIRMS"}))
        p.unlink()
    df = pd.concat(frames, ignore_index=True).drop_duplicates(["lat", "lon", "t", "sat"])
    df.to_parquet(out, index=False)
    return df


def inpe_points(months, box=REGION_BOX):
    """Terra / Aqua rows of INPE's monthly files (no confidence, type or pixel size: confidence -1, type 0)."""
    from .viirs import month_file
    w, s, e, n = box
    frames = []
    for m in months:
        df = pd.read_csv(month_file(m), usecols=["lat", "lon", "data_hora_gmt", "satelite", "frp"])
        sat = df.satelite.str.upper().str.extract(r"(TERRA|AQUA)")[0].str.title()
        df = df[sat.notna() & df.lon.between(w, e) & df.lat.between(s, n)].assign(sat=sat)
        frames.append(pd.DataFrame({
            "lat": df.lat.astype("float32"), "lon": df.lon.astype("float32"), "t": pd.to_datetime(df.data_hora_gmt),
            "sat": df.sat.astype(str), "frp": pd.to_numeric(df.frp, errors="coerce").astype("float32"),
            "confidence": pd.Series(-1, index=df.index, dtype="int16"),
            "type": pd.Series(0, index=df.index, dtype="int8"),
            "scan": pd.Series(float("nan"), index=df.index, dtype="float32"),
            "track": pd.Series(float("nan"), index=df.index, dtype="float32"), "source": "INPE"}))
    return pd.concat(frames, ignore_index=True)
