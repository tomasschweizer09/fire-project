"""VIIRS fire points (NOAA-20 / NOAA-21) from INPE's free monthly South America files."""
import pandas as pd
import requests

from .config import DATA

INPE_URL = "https://dataserver-coids.inpe.br/queimadas/queimadas/focos/csv/mensal/America_Sul/focos_mensal_{m}.csv"
SATS = ("NOAA-20", "NOAA-21")


def month_file(month: str):
    folder = DATA / "viirs_inpe"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"focos_mensal_{month}.csv"
    old = DATA / "explainer" / "inpe" / path.name  # downloaded earlier for the explainer
    if not path.exists() and old.exists():
        old.rename(path)
    if not path.exists():
        tmp = path.with_suffix(".part")
        with requests.get(INPE_URL.format(m=month), stream=True, timeout=600) as r:
            r.raise_for_status()
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        tmp.rename(path)
    return path


def load_points(months, box):
    """All NOAA-20/21 points inside box (any country, so labels near borders are right)."""
    w, s, e, n = box
    frames = []
    for m in months:
        df = pd.read_csv(month_file(m), usecols=["lat", "lon", "data_hora_gmt", "satelite", "pais", "estado", "frp"])
        df = df[df.satelite.isin(SATS) & df.lon.between(w, e) & df.lat.between(s, n)]
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df["t"] = pd.to_datetime(df.data_hora_gmt)
    df["frp"] = pd.to_numeric(df.frp, errors="coerce")
    return df.drop(columns="data_hora_gmt")


def assign_passes(df, gap_min=20):
    """Group points into satellite overpasses: same satellite, no time gap longer than gap_min."""
    df = df.sort_values(["satelite", "t"]).copy()
    new = (df.satelite != df.satelite.shift()) | (df.t.diff() > pd.Timedelta(minutes=gap_min))
    df["pass_n"] = new.cumsum()
    first = df.groupby("pass_n").t.transform("min")
    df["pass_id"] = df.satelite.str.replace("NOAA-", "N") + "_" + first.dt.strftime("%Y%m%dT%H%M")
    return df.drop(columns="pass_n")
