"""Stage 5.5: save NASA's near-real-time fire points every day, before NASA deletes them (its quick files hold 7 days).

Runs on GitHub (.github/workflows/nasa_points.yml); nothing on the laptop. The branch "nasa-points" keeps, for good:
  points/<date>.csv.gz   every fire point of that UTC day in southern South America (the project's region): VIIRS on NOAA-20 and
                         NOAA-21, and MODIS. NASA's own columns, plus "set"
  days.csv               points per day and set, and the newest one: a day with few passes shows here
Each run downloads the 7-day files, so up to 6 missed days repair themselves. NASA corrects passes for some hours: a pass that comes
again replaces the saved one; passes that are no longer in NASA's file are kept.

Run:  python -X utf8 pipeline/s5_5_nasa_points.py --state folder [--seed folder with older <set>_7d*.csv files]
"""
import argparse
import gzip
import io
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires.config import REGION_BOX  # noqa: E402

FIRMS = "https://firms.modaps.eosdis.nasa.gov/data/active_fire/"
SETS = {"VIIRS_NOAA-20": "noaa-20-viirs-c2/csv/J1_VIIRS_C2_South_America_7d.csv",
        "VIIRS_NOAA-21": "noaa-21-viirs-c2/csv/J2_VIIRS_C2_South_America_7d.csv",
        "MODIS": "modis-c6.1/csv/MODIS_C6_1_South_America_7d.csv"}
PASS = ["set", "satellite", "acq_date", "acq_time"]
ORDER = [*PASS, "latitude", "longitude"]


def clean(text, name):
    d = pd.read_csv(io.StringIO(text), dtype=str)
    if not {"latitude", "longitude", "acq_date", "acq_time", "satellite", "confidence", "frp"} <= set(d):
        raise ValueError(f"{name}: not the file expected, columns {list(d)[:5]}")
    d = d.rename(columns={"brightness": "bright_ti4", "bright_t31": "bright_ti5"})     # MODIS names, same meaning: hot and normal band
    d["acq_time"] = d.acq_time.str.replace(":", "").str.zfill(4)
    w, s, e, n = REGION_BOX
    la, lo = d.latitude.astype(float), d.longitude.astype(float)
    return d[la.between(s, n) & lo.between(w, e)].assign(set=name)


def download(name):
    r = requests.get(FIRMS + SETS[name], timeout=90)
    r.raise_for_status()
    return clean(r.text, name)


def merge(old, new):
    """The new version of every pass that comes again, and the saved passes that don't."""
    if old is None or not len(old):
        return new
    again = pd.MultiIndex.from_frame(old[PASS]).isin(pd.MultiIndex.from_frame(new[PASS]))
    return pd.concat([old[~again], new], ignore_index=True)


def write(d, f):
    b = d.drop_duplicates(ORDER).sort_values(ORDER).to_csv(index=False, lineterminator="\n").encode()
    if f.exists() and gzip.decompress(f.read_bytes()) == b:
        return False
    f.write_bytes(gzip.compress(b, 9, mtime=0))
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--seed", default="")
    a = ap.parse_args()
    P = Path(a.state) / "points"
    P.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as th:
        got = list(th.map(download, SETS))
    now = pd.concat(got, ignore_index=True)
    # one download after another, the newest last
    rounds = [pd.concat([clean(f.read_text(encoding="utf-8"), n) for n in SETS for f in sorted(Path(a.seed).glob(f"{n}_7d{x}.csv"))])
              for x in ("", "_b")] if a.seed else []
    changed = []
    for new in (*rounds, now):
        for date, g in new.groupby("acq_date"):
            f = P / f"{date}.csv.gz"
            old = pd.read_csv(f, dtype=str) if f.exists() else None
            if write(merge(old, g), f):
                changed.append(date)
    rows = []
    for f in sorted(P.glob("*.csv.gz")):
        d = pd.read_csv(f, dtype=str)
        rows.append({"date": f.name[:10], **{n: int((d.set == n).sum()) for n in SETS}, "newest": d.acq_time.max()})
    t = pd.DataFrame(rows)
    t.to_csv(Path(a.state) / "days.csv", index=False)
    print("changed:", sorted(set(changed)))
    print(t.tail(12).to_string(index=False))
    empty = [n for n, g in zip(SETS, got) if not len(g)]
    if empty:
        sys.exit(f"no points at all from {empty}: look at NASA's page")


if __name__ == "__main__":
    main()
