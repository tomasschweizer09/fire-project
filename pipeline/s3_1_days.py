"""Stage 3.1: pick the days for the all-hours scorecards (research/13_stage3_plan.md §4, step 3.1).

Two sets of 10 blocks of 4 days in a row: "dev" (validation period) and "test" (locked period). In each set 8 blocks
start in the fire season (July to March) and 2 in April to June. The possible start days of each season are cut into
as many equal slices as there are blocks and one day is drawn per slice, so the blocks are spread over the period.
Day 1 of a block is a warm-up (needed to know which alerts are new); days 2-4 are scored. Days are Argentine days
(UTC-3): 03:00 UTC to 03:00 UTC. Only dates are used here: no fire, image or alert is looked at.

Run:  uv run python -X utf8 pipeline/s3_1_days.py      -> results/stage3/days.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires.config import RESULTS  # noqa: E402

SEED = 3
LEN = 4
PERIODS = {"dev": ("2024-01-16", "2025-06-29"), "test": ("2025-07-16", "2026-11-28")}   # first / last usable day


def main():
    rng = np.random.default_rng(SEED)
    rows = []
    for name, (a, b) in PERIODS.items():
        starts = pd.date_range(a, pd.Timestamp(b) - pd.Timedelta(days=LEN - 1))
        quiet = starts.month.isin([4, 5, 6])
        while True:   # redraw the whole set if two blocks overlap
            pick = [rng.choice(s) for s in np.array_split(starts[~quiet].values, 8)]
            pick += [rng.choice(s) for s in np.array_split(starts[quiet].values, 2)]
            pick = np.sort(np.array(pick, dtype="datetime64[D]"))
            if (np.diff(pick).astype(int) >= LEN + 1).all():
                break
        for i, s in enumerate(pick):
            for k in range(LEN):
                d = pd.Timestamp(s) + pd.Timedelta(days=k)
                rows.append({"set": name, "block": f"{name}{i:02d}", "date": d.date(), "scored": k > 0,
                             "season": "quiet" if pd.Timestamp(s).month in (4, 5, 6) else "fire",
                             "goes": "G16" if d < pd.Timestamp("2025-04-07") else "G19"})
    out = RESULTS / "stage3" / "days.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(out, index=False)
    print(df.groupby("block").agg(start=("date", "first"), season=("season", "first"), goes=("goes", "first")).to_string())


if __name__ == "__main__":
    main()
