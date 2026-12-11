"""Stage 1.4: run experiments with month-by-month cross-validation on the TRAINING months only.

Rules: prompts/stage1_4_model_prompt.md. The test set is never loaded here (only pipeline/s1_4_test.py does).
Each experiment = one config in EXPERIMENTS; results go to results/model_v1/experiments.csv (one row per id,
rerunning an id replaces its row) and C:\\fires-data\\model_v1\\oof\\<id>.npy (out-of-fold scores).

Run:  uv run python -I -X utf8 pipeline/s1_4_experiments.py R1-02 R1-03     (or: all, or: round1)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires.config import DATA, RESULTS  # noqa: E402
from fires.modeling import load, metrics_at, run_cv  # noqa: E402

RES = RESULTS / "model_v1"
OOF = DATA / "model_v1" / "oof"  # out-of-fold scores, big: outside the repo
BASE = {"target": "label", "neg_rate": 0.1}

# id: (round, what changed and why, config). Config None = no model (reference).
EXPERIMENTS = {
    "R1-00": (1, "NOAA FDC on the training months (reference, nothing trained)", None),
    "R1-01": (1, "Logistic regression: simplest model, shows how much a straight-line rule gets",
              {**BASE, "model": "logreg", "params": {"class_weight": "balanced"}}),
    "R1-02": (1, "Random forest (300 trees, min 5 pixels per leaf): the planned first model",
              {**BASE, "model": "rf"}),
    "R1-03": (1, "Gradient boosting (sklearn HistGB): trees built one after another, often stronger than RF",
              {**BASE, "model": "hgb", "params": {"max_iter": 300, "learning_rate": 0.05}}),
    "R1-04": (1, "CatBoost (500 trees, depth 6): the boosting library used by Vanunu et al. 2026 [S9]",
              {**BASE, "model": "catboost"}),
}


def main(ids):
    RES.mkdir(parents=True, exist_ok=True)
    OOF.mkdir(parents=True, exist_ok=True)
    df = load("train")
    print(f"train rows {len(df):,}, fire pixels {int(df.label.sum())}, months {sorted(df.month.unique())}")
    path = RES / "experiments.csv"
    table = pd.read_csv(path) if path.exists() else pd.DataFrame()
    for eid in ids:
        rnd, why, cfg = EXPERIMENTS[eid]
        if cfg is None:
            alarm = df.fdc_fire.values == 1
            res = {"threshold": np.nan, "cv_ap": np.nan, **metrics_at(df, alarm, "cv_")}
            from fires.scoring import score
            for m in sorted(df.month.unique()):
                sub = df.month.values == m
                res[f"cv_f1_month{m}"] = score(df[sub].reset_index(drop=True), alarm[sub])["f1"]
        else:
            res, oof = run_cv(df, cfg)
            np.save(OOF / f"{eid}.npy", oof.astype("float32"))
        row = {"id": eid, "round": rnd, "what": why, "config": str(cfg), **res}
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items() if k != "config"})
        table = pd.concat([table[table.id != eid] if len(table) else table, pd.DataFrame([row])], ignore_index=True)
        table.sort_values("id").to_csv(path, index=False)
    write_markdown(table.sort_values("id"))


def write_markdown(t: pd.DataFrame):
    """results/model_v1/experiments.md: the experiments table in readable form."""
    f = lambda v: "" if pd.isna(v) else f"{v:.2f}"  # noqa: E731
    lines = ["# Experiments (cross-validation on the training months; test set not used)", "",
             "Made by `pipeline/s1_4_experiments.py`. F1 etc. at the threshold chosen on the pooled out-of-fold scores.",
             "AP = area under the precision-recall curve (3×3 tolerance). Large = VIIRS FRP ≥ 50 MW.", "",
             "| id | what changed | AP | precision | recall | F1 | day F1 | night F1 | recall large | F1 Jan / Aug / Sep | seconds |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in t.itertuples():
        months = " / ".join(f(getattr(r, f"cv_f1_month{m}")) for m in (1, 8, 9))
        lines.append(f"| {r.id} | {r.what} | {f(r.cv_ap)} | {f(r.cv_precision)} | {f(r.cv_recall)} | **{f(r.cv_f1)}** | "
                     f"{f(r.cv_day_f1)} | {f(r.cv_night_f1)} | {f(r.cv_recall_large)} | {months} | "
                     f"{'' if pd.isna(r.seconds) else r.seconds} |")
    (RES / "experiments.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    args = sys.argv[1:] or ["all"]
    if args == ["table"]:
        write_markdown(pd.read_csv(RES / "experiments.csv").sort_values("id"))
        sys.exit()
    if args == ["all"]:
        args = list(EXPERIMENTS)
    elif len(args) == 1 and args[0].startswith("round"):
        args = [k for k, v in EXPERIMENTS.items() if v[0] == int(args[0][5:])]
    main(args)
