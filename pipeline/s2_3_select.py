"""Stage 2.3: choose the overpasses for dataset v2 and assign train / validation / test (research/12_stage2_plan.md).

Split by time, with 14-day gaps so a fire can't sit on both sides of a boundary (VIIRS fires are linked into one
event when within 14 days, src/fires/events.py):
  train       2019-04-02 .. 2023-12-31   (GOES-16)
  validation  2024-01-15 .. 2025-06-30   (GOES-16, and GOES-19 from 7 Apr 2025)
  test        2025-07-15 .. 2026-11-30   (GOES-19), locked
  + named hold-out fire: Corrientes, Jan-Feb 2022. Passes in that window are scored as test inside the
    Corrientes box only; that box is masked out of training from 2021-12-18 to 2022-03-29 (14-day buffers).

Which passes: those where VIIRS saw >= 30% of Argentina (orbit model, s2_1). Validation and test: a plain random
sample, so they look like real operations (most passes have few or no fires in Argentina). Training: half random,
half weighted towards passes with many fire points in Argentina (more fire examples to learn from).
Download order: a first batch of train + validation (so modelling can start), then the rest, test last.

Run:  uv run python -X utf8 pipeline/s2_3_select.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires.config import DATA, RESULTS  # noqa: E402

S2 = DATA / "stage2"
RES = RESULTS / "dataset_v2"
SEED = 0
N = {"train": 1100, "val": 400, "test": 500}
N_CORRIENTES = 24
SPLITS = {"train": ("2019-04-02", "2024-01-01"), "val": ("2024-01-15", "2025-07-01"),
          "test": ("2025-07-15", "2026-12-01")}
CORRIENTES_BOX = (-59.8, -31.0, -55.6, -27.2)        # w, s, e, n (Corrientes province, rough)
CORRIENTES_TEST = ("2022-01-05", "2022-03-01")
CORRIENTES_MASK = ("2021-12-18", "2022-03-30")


def main():
    RES.mkdir(parents=True, exist_ok=True)
    P = pd.read_parquet(S2 / "passes.parquet")
    P = P[P.cover_arg >= 0.3].copy()
    rng = np.random.default_rng(SEED)
    out = []
    for split, (a, b) in SPLITS.items():
        c = P[(P.t_med >= a) & (P.t_med < b)]
        if split == "train":
            c = c[~c.t_med.between(*CORRIENTES_TEST)]
            n_r = N[split] // 2
            pick_r = rng.choice(c.index, n_r, replace=False)
            rest = c.drop(pick_r)
            wts = np.sqrt(rest.n_arg + 1.0)
            pick_w = rng.choice(rest.index, N[split] - n_r, replace=False, p=wts / wts.sum())
            sel = pd.concat([P.loc[pick_r].assign(how="random"), P.loc[pick_w].assign(how="fire-weighted")])
        else:
            sel = P.loc[rng.choice(c.index, min(N[split], len(c)), replace=False)].assign(how="random")
        out.append(sel.assign(split=split, candidates=len(c)))
    pts = pd.read_parquet(S2 / "viirs_points.parquet", columns=["pass_id", "lat", "lon", "t"])
    w, s, e, n = CORRIENTES_BOX
    cp = pts[pts.lon.between(w, e) & pts.lat.between(s, n) & pts.t.between(*CORRIENTES_TEST)]
    cn = cp.groupby("pass_id", observed=True).size()
    cand = P[P.pass_id.isin(cn[cn >= 5].index)]
    sel = cand.loc[rng.choice(cand.index, min(N_CORRIENTES, len(cand)), replace=False)]
    out.append(sel.assign(split="corrientes", how="named event", candidates=len(cand)))
    S = pd.concat(out, ignore_index=True)

    med = pts[pts.pass_id.isin(S.pass_id)].groupby("pass_id", observed=True)[["lat", "lon"]].median()
    S = S.merge(med.rename(columns={"lat": "lat_med", "lon": "lon_med"}), left_on="pass_id", right_index=True)
    # download order: first 40% of train and val, then the rest of train/val/corrientes, test last
    S["order_key"] = rng.random(len(S))
    S["priority"] = np.select([S.split == "test", S.order_key < 0.4], [3, 1], 2)
    S = S.sort_values(["priority", "order_key"]).drop(columns="order_key")
    S.to_csv(RES / "passes_selected.csv", index=False)
    print(S.groupby(["split", "how"]).agg(n=("pass_id", "size"), day=("day", "mean"), n_arg=("n_arg", "median"),
                                          candidates=("candidates", "first")).to_string())
    print(S.groupby(["split", "goes"]).size().to_string())


if __name__ == "__main__":
    main()
