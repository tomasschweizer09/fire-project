"""VIIRS fire points from NASA FIRMS yearly country files (free, no account; quality-controlled archive).

Source: https://firms.modaps.eosdis.nasa.gov/data/country/<sensor>/<year>/<sensor>_<year>_<Country>.csv
(checked 2026-12-13; files go up to 2025). Column meanings: FIRMS VIIRS I-band attribute table
(https://www.earthdata.nasa.gov/data/tools/firms/faq). `type`: 0 presumed vegetation fire, 1 active volcano,
2 other static land source, 3 offshore.

For 2026 (not yet in FIRMS) we use INPE monthly files (`viirs.py`), mapped to the same columns.
"""
import pandas as pd
import requests

from .config import DATA, REGION_BOX

URL = "https://firms.modaps.eosdis.nasa.gov/data/country/{s}/{y}/{s}_{y}_{c}.csv"
SENSORS = {"viirs-snpp": "SNPP", "viirs-jpss1": "N20"}
COUNTRIES = ("Argentina", "Chile", "Uruguay", "Paraguay", "Bolivia", "Brazil", "Peru")
INPE_SATS = {"NPP-375": "SNPP", "NPP-375D": "SNPP", "NOAA-20": "N20"}  # INPE names -> ours; NPP-375D = S-NPP at night (checked: only 02-07 UTC)
COLS = ["lat", "lon", "t", "sat", "frp", "confidence", "type", "daynight", "scan", "track", "country", "source"]


def _get(url, path):
    if path.exists():
        return path
    tmp = path.with_suffix(".part")
    with requests.get(url, stream=True, timeout=900) as r:
        if r.status_code == 404:
            return None
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    tmp.rename(path)
    return path


def year_points(year: int, box=REGION_BOX):
    """All S-NPP and NOAA-20 points of one year inside box, as one table (cached as Parquet)."""
    out = DATA / "firms" / f"firms_{year}.parquet"
    if out.exists():
        return pd.read_parquet(out)
    raw = DATA / "firms" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    w, s, e, n = box
    frames = []
    for sensor, sat in SENSORS.items():
        for c in COUNTRIES:
            p = _get(URL.format(s=sensor, y=year, c=c), raw / f"{sensor}_{year}_{c}.csv")
            if p is None:
                print(f"  missing: {sensor} {year} {c}", flush=True)
                continue
            df = pd.read_csv(p)
            df = df[df.longitude.between(w, e) & df.latitude.between(s, n)]
            t = pd.to_datetime(df.acq_date + " " + df.acq_time.astype(str).str.zfill(4), format="%Y-%m-%d %H%M")
            frames.append(pd.DataFrame({
                "lat": df.latitude.astype("float32"), "lon": df.longitude.astype("float32"), "t": t, "sat": sat,
                "frp": df.frp.astype("float32"), "confidence": df.confidence.astype(str),
                "type": df["type"].astype("int8"), "daynight": df.daynight.astype(str),
                "scan": df.scan.astype("float32"), "track": df.track.astype("float32"),
                "country": c, "source": "FIRMS"}))
            p.unlink()  # the filtered Parquet keeps what we need
    df = pd.concat(frames, ignore_index=True).drop_duplicates(["lat", "lon", "t", "sat"])
    df.to_parquet(out, index=False)
    return df


def inpe_points(months, box=REGION_BOX):
    """INPE monthly files mapped to the FIRMS columns (no confidence/type/scan: filled with defaults)."""
    from .viirs import month_file
    w, s, e, n = box
    frames = []
    for m in months:
        df = pd.read_csv(month_file(m), usecols=["lat", "lon", "data_hora_gmt", "satelite", "pais", "frp"])
        df = df[df.satelite.isin(INPE_SATS) & df.lon.between(w, e) & df.lat.between(s, n)]
        frames.append(pd.DataFrame({
            "lat": df.lat.astype("float32"), "lon": df.lon.astype("float32"),
            "t": pd.to_datetime(df.data_hora_gmt), "sat": df.satelite.map(INPE_SATS),
            "frp": pd.to_numeric(df.frp, errors="coerce").astype("float32"), "confidence": "?",
            "type": pd.Series(0, index=df.index, dtype="int8"), "daynight": "?",
            "scan": pd.Series(float("nan"), index=df.index, dtype="float32"),
            "track": pd.Series(float("nan"), index=df.index, dtype="float32"),
            "country": df.pais.astype(str), "source": "INPE"}))
    return pd.concat(frames, ignore_index=True)
