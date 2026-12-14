"""Stage 2.5 learning curve: would more training data help? (validation only; test untouched)

Trains E12's recipe (LightGBM, E05's inputs, non-fire weight x 0.1, seed 0; --recipe E13 adds max_delta_step 2) on a random share of the training
passes and scores it on validation exactly as pipeline/s2_5_experiments.py does (cross-fitted threshold).
If F1 still rises clearly from 1/2 to all passes (all = Kaggle's E12), more passes should help; if it is flat,
more of the same data won't.
Run:  uv run python -X utf8 pipeline/s2_5_learning_curve.py --fracs 0.125 0.25 0.5 --draws 2
Writes results/model_v2/learning_curve.csv (appends).
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fires import modeling2 as M  # noqa: E402
from fires.config import RESULTS  # noqa: E402
from s2_5_experiments import NEW  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fracs", type=float, nargs="+", default=[0.125, 0.25, 0.5])
    ap.add_argument("--draws", type=int, default=2)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--recipe", default="E12", choices=["E12", "E13"])
    a = ap.parse_args()
    va = M.load("val", NEW + ["fdc_fire"])
    S = M.selected()
    tr_ids = np.array(sorted(p for p in S[S.split == "train"].pass_id
                             if (M.S2 / "tables" / f"{p}.parquet").exists()))
    out = RESULTS / "model_v2" / "learning_curve.csv"
    print(f"val {len(va):,} rows; {len(tr_ids)} training passes", flush=True)
    for frac in a.fracs:
        for draw in range(a.draws):
            t0 = time.time()
            rng = np.random.default_rng(100 + draw)
            ids = rng.choice(tr_ids, int(round(frac * len(tr_ids))), replace=False)
            tr = M.load("train", NEW, rest_frac=0.3, only=ids)
            params = {"num_threads": a.threads}
            if a.recipe == "E13":
                params["max_delta_step"] = 2.0
            model = M.lgb_train(tr, NEW, params, neg_weight=0.1, seed=0)
            n_rows = len(tr)
            del tr
            s = model.predict(va[NEW].values, raw_score=True)
            m, t, *_ = M.honest_val(va, s)
            row = {"recipe": a.recipe, "frac": frac, "draw": draw, "passes": len(ids), "rows": n_rows,
                   "f1_all": round(m["all"]["f1"], 4), "f1_day": round(m["day"]["f1"], 4),
                   "f1_night": round(m["night"]["f1"], 4), "precision": round(m["all"]["precision"], 4),
                   "recall": round(m["all"]["recall"], 4), "big_fire_recall": round(m["all"]["big_fire_recall"], 4),
                   "seconds": round(time.time() - t0)}
            print(row, flush=True)
            pd.DataFrame([row]).to_csv(out, mode="a", header=not out.exists(), index=False)


if __name__ == "__main__":
    main()
