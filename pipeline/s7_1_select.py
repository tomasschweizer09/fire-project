"""Stage 7, step 1: the images the network detector learns from (research/21_network_detector.md). Training years only.

6,000 images of Apr 2019 - Dec 2023, against the 2,374 W02 learned from (all of those are in):
  viirs  3,400 passes: the 1,091 of stage 2 and new ones by the same rule (half at random, half towards passes with many fires)
  terra  1,300 passes: the 393 of stage 3 and new ones, same rule
  off    1,300 images at hours no satellite sees, where a fire is what NOAA's strict code marks and a satellite confirms in 12 h
The Corrientes hold-out window is left out. About one day in twenty is never learned from, only watched while training.

Run:  uv run python -X utf8 pipeline/s7_1_select.py    -> results/stage7/images.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
from fires.config import DATA, RESULTS  # noqa: E402
from s3_4_select import HOLD, OFF_HOURS, TRAIN  # noqa: E402

S2, SEED = DATA / "stage2", 7
N = {"viirs": 3400, "terra": 1300, "off": 1300}
COLS = ["pass_id", "sat", "t_med", "day", "ltan", "t_node_s", "lat_med", "lon_med", "n_arg", "kind", "how"]


def more(P, old, n, rng):
    """The old ones and new ones up to n: half at random, half weighted by the root of the fire points in Argentina."""
    P = P[(P.cover_arg >= .3) & (P.t_med >= TRAIN[0]) & (P.t_med < TRAIN[1]) & ~P.t_med.between(*HOLD)].set_index("pass_id")
    keep = [p for p in old if p in P.index]
    rest = P.drop(keep)
    a = rng.choice(rest.index, (n - len(keep)) // 2, replace=False)
    rest = rest.drop(a)
    w = np.sqrt(rest.n_arg + 1.)
    b = rng.choice(rest.index, n - len(keep) - len(a), replace=False, p=w / w.sum())
    return pd.concat([P.loc[keep].assign(how="before"), P.loc[a].assign(how="random"), P.loc[b].assign(how="fire-weighted")]).reset_index()


def main():
    rng = np.random.default_rng(SEED)
    sel = pd.read_csv(RESULTS / "dataset_v2" / "passes_selected.csv")
    s3 = pd.concat([pd.read_csv(RESULTS / "stage3" / f, parse_dates=["t_med"]) for f in ("train_images.csv", "train_images_r2.csv")])
    V = more(pd.read_parquet(S2 / "passes.parquet"), sel[sel.split == "train"].pass_id, N["viirs"], rng).assign(kind="viirs")
    pts = pd.read_parquet(S2 / "viirs_points.parquet", columns=["pass_id", "lat", "lon"])
    med = pts[pts.pass_id.isin(V.pass_id)].groupby("pass_id", observed=True)[["lat", "lon"]].median()
    V = V.merge(med.rename(columns={"lat": "lat_med", "lon": "lon_med"}), left_on="pass_id", right_index=True)
    T = more(pd.read_parquet(S2 / "terra_passes.parquet"), s3[s3.kind == "terra"].pass_id, N["terra"], rng).assign(kind="terra")
    O = s3[s3.kind.str.startswith("off")].assign(kind="off", how="before")
    days = pd.date_range(TRAIN[0], TRAIN[1] - pd.Timedelta(days=1))
    days = days[~((days >= HOLD[0]) & (days <= HOLD[1]))]
    k = N["off"] - len(O) + 20
    t = pd.DatetimeIndex(rng.choice(days.values, k)) + pd.to_timedelta(rng.choice(OFF_HOURS, k) + 3, "h") + pd.to_timedelta(rng.integers(0, 6, k) * 10, "min")
    new = pd.DataFrame({"pass_id": "OFF_" + t.strftime("%Y%m%dT%H%M"), "sat": "none", "t_med": t, "lat_med": -35., "lon_med": -64., "kind": "off", "how": "random"})
    new = new.drop_duplicates("pass_id")
    O = pd.concat([O, new[~new.pass_id.isin(O.pass_id)].head(N["off"] - len(O))])
    A = pd.concat([x.reindex(columns=COLS) for x in (V, T, O)], ignore_index=True)
    assert A.pass_id.is_unique and A.t_med.max() < pd.Timestamp("2024-01-01") and not A.t_med.between(*HOLD).any()
    d = (A.t_med - pd.Timedelta(hours=3)).dt.floor("D")
    A["watch"] = d.isin(rng.choice(d.unique(), d.nunique() // 20, replace=False))
    A = A.sample(frac=1, random_state=SEED)            # any part of the list is a fair sample of all of it
    (RESULTS / "stage7").mkdir(exist_ok=True)
    A.to_csv(RESULTS / "stage7" / "images.csv", index=False)
    print(A.groupby(["kind", "how"]).size().to_string()); print(A.groupby(A.t_med.dt.year).size().to_dict(), "watched:", int(A.watch.sum()))


if __name__ == "__main__":
    main()
