"""Step 1: download NASA FIRMS key-free VIIRS 24h files and list the largest fire clusters in Argentina.

Output: C:/fires-data/explainer/firms/*.csv and C:/fires-data/explainer/fire_clusters.csv
"""
import os
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("FIRES_DATA_DIR", r"C:\fires-data"))  # big files live outside OneDrive
OUT = DATA / "explainer" / "firms"
OUT.mkdir(parents=True, exist_ok=True)

URLS = {
    "N21": "https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-21-viirs-c2/csv/J2_VIIRS_C2_South_America_24h.csv",
    "N20": "https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-20-viirs-c2/csv/J1_VIIRS_C2_South_America_24h.csv",
}
# Rough Argentina bounding box (west, south, east, north), from research/02 §4.1
W, S, E, N = -73.6, -55.1, -53.6, -21.8

frames = []
for sat, url in URLS.items():
    path = OUT / f"{sat}_South_America_24h.csv"
    r = requests.get(url, timeout=60, headers={"User-Agent": "fires-project-explainer"})
    r.raise_for_status()
    path.write_bytes(r.content)
    df = pd.read_csv(path)
    df["sat"] = sat
    frames.append(df)
    print(sat, len(df), "rows; Last-Modified:", r.headers.get("Last-Modified"))

df = pd.concat(frames)
df = df[(df.longitude.between(W, E)) & (df.latitude.between(S, N))]
df = df[df.confidence.isin(["n", "h", "nominal", "high"])]
df["t"] = pd.to_datetime(df.acq_date + " " + df.acq_time.astype(str).str.zfill(4), format="%Y-%m-%d %H%M")
print("In Argentina box, nominal/high confidence:", len(df))

# Cluster: 0.25 degree cells + same satellite pass (same sat, within 20 min)
df["cell"] = (df.latitude / 0.25).round().astype(int).astype(str) + "_" + (df.longitude / 0.25).round().astype(int).astype(str)
g = (df.groupby(["cell", "sat", df.t.dt.floor("30min")])
       .agg(n=("frp", "size"), frp_sum=("frp", "sum"), frp_max=("frp", "max"),
            lat=("latitude", "mean"), lon=("longitude", "mean"), t=("t", "min"),
            daynight=("daynight", "first"))
       .reset_index(drop=True)
       .sort_values("frp_sum", ascending=False))
g.to_csv(DATA / "explainer" / "fire_clusters.csv", index=False)
print(g.head(15).to_string())
