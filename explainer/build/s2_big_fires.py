"""Step 2: download INPE monthly South America hotspot files (key-free) and find large Argentine fires
seen by VIIRS on NOAA-20 / NOAA-21.

Output: C:/fires-data/explainer/inpe/*.csv, C:/fires-data/explainer/big_fires.csv
"""
import os
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("FIRES_DATA_DIR", r"C:\fires-data"))  # big files live outside OneDrive
OUT = DATA / "explainer" / "inpe"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://dataserver-coids.inpe.br/queimadas/queimadas/focos/csv/mensal/America_Sul/"

frames = []
for month in ["202601", "202609"]:
    path = OUT / f"focos_mensal_{month}.csv"
    if not path.exists():
        with requests.get(BASE + path.name, stream=True, timeout=300) as r:
            r.raise_for_status()
            with open(path, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
    head = pd.read_csv(path, nrows=3)
    print(month, "columns:", list(head.columns))
    df = pd.read_csv(path)
    print(month, "rows:", len(df), "satellites:", df.satelite.value_counts().head(12).to_dict())
    frames.append(df)

df = pd.concat(frames)
pais_col = "pais" if "pais" in df.columns else [c for c in df.columns if "pais" in c.lower()][0]
arg = df[df[pais_col].astype(str).str.contains("Argentina", case=False)]
arg = arg[arg.satelite.isin(["NOAA-20", "NOAA-21"])].copy()
arg["t"] = pd.to_datetime(arg.data_hora_gmt)
print("Argentina NOAA-20/21 points:", len(arg))

# One "overpass cluster" = same satellite, same 0.5-degree cell, same 30-min slot
arg["cell"] = (arg.lat / 0.5).round().astype(int).astype(str) + "_" + (arg.lon / 0.5).round().astype(int).astype(str)
g = (arg.groupby(["cell", "satelite", arg.t.dt.floor("30min")])
       .agg(n=("lat", "size"), frp_sum=("frp", "sum"), lat=("lat", "mean"), lon=("lon", "mean"),
            t=("t", "min"), provincia=("estado", "first"))
       .reset_index(drop=True)
       .sort_values("n", ascending=False))
g.to_csv(DATA / "explainer" / "big_fires.csv", index=False)
print(g.head(20).to_string())
