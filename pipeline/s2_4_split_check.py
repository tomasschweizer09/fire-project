"""Stage 2.4 split checks (targets in results/baselines_v2/README.md, set before running).

S1: smallest time gap between passes of different splits (train / val / test) is >= 14 days, so the events.py rule
    (fires within 14 days are one fire) can't put one fire on two sides.
S2: the training loader drops every row inside the Corrientes box between 2021-12-18 and 2022-03-29.
Also counts, per split, selected passes and passes with a table.

Run:  uv run python -X utf8 pipeline/s2_4_split_check.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import modeling2 as M  # noqa: E402
from fires.config import RESULTS  # noqa: E402

S = M.selected()
S["has_table"] = [(M.S2 / "tables" / f"{p}.parquet").exists() for p in S.pass_id]
out = {"passes": {k: {"selected": int(len(g)), "with_table": int(g.has_table.sum()),
                      "first": str(g.t_med.min()), "last": str(g.t_med.max())}
                  for k, g in S.groupby("split")}}

# S1: gaps between consecutive splits in time
main = S[S.split.isin(["train", "val", "test"])]
gaps = {}
for a, b in (("train", "val"), ("val", "test"), ("train", "test")):
    gaps[f"{a}-{b}"] = round((main[main.split == b].t_med.min() - main[main.split == a].t_med.max())
                             / pd.Timedelta(days=1), 2)
out["S1_gap_days"] = gaps
out["S1_pass"] = bool(min(gaps.values()) >= 14)

# S2: Corrientes mask applied to training rows
w, s, e, n = M.CORR_BOX
t = S[(S.split == "train") & (S.t_med >= M.CORR_MASK[0]) & (S.t_med < M.CORR_MASK[1]) & S.has_table]
inside = 0
if len(t):
    sel_ids = set(t.pass_id)
    tr = M.load("train", [])
    tr = tr[tr.pass_id.astype(str).isin(sel_ids)]
    inside = int((tr.lon.between(w, e) & tr.lat.between(s, n)).sum())
out["S2_train_passes_in_mask_window"] = int(len(t))
out["S2_rows_inside_box"] = inside
out["S2_pass"] = inside == 0

dst = RESULTS / "baselines_v2" / "split_checks.json"
dst.write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
