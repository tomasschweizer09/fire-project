"""Stage 1.4: run experiments with month-by-month cross-validation on the TRAINING months only.

Rules: prompts/stage1_4_model_prompt.md. The test set is never loaded here (only pipeline/s1_4_test.py does).
Each experiment = one config in EXPERIMENTS; results go to results/model_v1/experiments.csv (one row per id,
rerunning an id replaces its row) and C:\\fires-data\\model_v1\\oof\\<id>.npy (out-of-fold scores).

Protocol v2 (after judge round 1): folds purged by whole fire events; the main ("cv_") numbers use an honest
threshold chosen on the other two months; bootstrap vs NOAA; weighted F1 (random tiles x10). Round 1 experiments
were rerun under v2; their v1 numbers are in results/model_v1/judge/round_1.md and git history.

Run:  uv run python -I -X utf8 pipeline/s1_4_experiments.py R1-02 R1-03     (or: all, round2, table)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires.config import DATA, RESULTS  # noqa: E402
from fires.features import FEATURES  # noqa: E402
from fires.modeling import RANDOM_TILE_WEIGHT, load, metrics_at, run_cv  # noqa: E402

RES = RESULTS / "model_v1"
OOF = DATA / "model_v1" / "oof"  # out-of-fold scores, big: outside the repo
BASE = {"target": "label", "neg_rate": 0.1}
RF = {**BASE, "model": "rf"}
NO_VZA = [f for f in FEATURES if f != "vza"]

# id: (round, what changed and why, config). Config None = no model (reference).
EXPERIMENTS = {
    "R1-00": (1, "NOAA FDC on the training months (reference, nothing trained)", None),
    "R1-01": (1, "Logistic regression: simplest model, shows how much a straight-line rule gets",
              {**BASE, "model": "logreg", "params": {"class_weight": "balanced"}}),
    "R1-02": (1, "Random forest (300 trees, min 5 pixels per leaf): the planned first model", RF),
    "R1-03": (1, "Gradient boosting (sklearn HistGB): trees built one after another, often stronger than RF",
              {**BASE, "model": "hgb", "params": {"max_iter": 300, "learning_rate": 0.05}}),
    "R1-04": (1, "CatBoost (500 trees, depth 6): the boosting library used by Vanunu et al. 2026 [S9]",
              {**BASE, "model": "catboost"}),
    # Round 2: one change at a time vs R1-02 (judge round 1, fixes 5-9)
    "R2-01": (2, "R1-02 with seed 1 (how much is luck?)", {**RF, "seed": 1}),
    "R2-02": (2, "R1-02 with seed 2 (how much is luck?)", {**RF, "seed": 2}),
    "R2-03": (2, "Target = fire within 1 pixel (label_near), matching how alarms are scored",
              {**RF, "target": "label_near"}),
    "R2-04": (2, "Without vza (view angle ~ location): does the model learn place instead of fire?",
              {**RF, "features": NO_VZA}),
    "R2-05": (2, "Without vza and sza (no location, no sun angle)",
              {**RF, "features": [f for f in NO_VZA if f != "sza"]}),
    "R2-06": (2, "Separate day and night models", {**RF, "day_night": True}),
    "R2-07": (2, "Separate day and night alarm thresholds", {**RF, "dn_threshold": True}),
    "R2-08": (2, "3x more fire-free training pixels (neg_rate 0.3): fewer false alarms on quiet ground?",
              {**RF, "neg_rate": 0.3}),
    "R2-09": (2, "HistGB with balanced class weights and early stopping (fairer booster)",
              {**BASE, "model": "hgb", "params": {"max_iter": 500, "learning_rate": 0.05,
                                                  "class_weight": "balanced", "early_stopping": True}}),
    "R2-10": (2, "CatBoost depth 8 with balanced class weights (fairer booster)",
              {**BASE, "model": "catboost", "params": {"depth": 8, "auto_class_weights": "Balanced"}}),
    # Round 3: models beat NOAA only at night, so: NOAA by day, NOAA OR model at night
    "R3-01": (3, "Hybrid: NOAA by day; at night NOAA or the R2-04 forest (no vza), one of the best night models in round 2 (within seed noise)",
              {**RF, "features": NO_VZA, "hybrid": True}),
    "R3-02": (3, "Hybrid with seed 1 (is it stable?)", {**RF, "features": NO_VZA, "hybrid": True, "seed": 1}),
    "R3-03": (3, "Hybrid with seed 2 (is it stable?)", {**RF, "features": NO_VZA, "hybrid": True, "seed": 2}),
    "R3-04": (3, "Hybrid with CatBoost depth 8 balanced (R2-10) at night instead of the forest",
              {**BASE, "model": "catboost", "features": NO_VZA, "hybrid": True,
               "params": {"depth": 8, "auto_class_weights": "Balanced"}}),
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
            res = {"threshold": np.nan, "cv_ap": np.nan, **metrics_at(df, df.fdc_fire.values == 1, "cv_")}
        else:
            res, oof = run_cv(df, cfg)
            np.save(OOF / f"{eid}.npy", oof.astype("float32"))
        row = {"id": eid, "round": rnd, "protocol": 2, "what": why, "config": str(cfg), **res}
        keys = ("cv_f1", "cv_f1_w10", "cv_night_f1", "cv_vs_noaa", "cv_vs_noaa_lo", "cv_vs_noaa_hi", "pooled_f1", "seconds")
        print(eid, {k: round(float(res[k]), 3) for k in keys if k in res}, flush=True)
        table = pd.concat([table[table.id != eid] if len(table) else table, pd.DataFrame([row])], ignore_index=True)
        table.sort_values("id").to_csv(path, index=False)
    write_markdown(table.sort_values("id"))


def write_markdown(t: pd.DataFrame):
    """results/model_v1/experiments.md: the experiments table in readable form."""
    f = lambda v: "" if pd.isna(v) else f"{v:.2f}"  # noqa: E731

    def g(r, k):
        v = getattr(r, k, np.nan)
        if pd.isna(v):
            return ""
        if k == "cv_day_vs_noaa" and "'hybrid': True" in str(r.config):
            return "= NOAA (by design)"
        return f"{v:+.2f} [{getattr(r, k + '_lo'):+.2f}, {getattr(r, k + '_hi'):+.2f}]"

    w = f"cv_f1_w{RANDOM_TILE_WEIGHT}"
    lines = [
        "# Experiments (cross-validation on the training months; test set not used)", "",
        "Made by `pipeline/s1_4_experiments.py` (protocol v2). How to read it:", "",
        "- **Cross-validation:** train on two of the three training months (Jan, Aug, Sep), predict the third,",
        "  three times. Tiles sharing a fire with the predicted month are removed from training (purging).",
        "- **Threshold:** the model gives each pixel a fire score from 0 to 1; above the threshold = alarm. The",
        "  threshold for each month is chosen on the other two months, so these F1 values are honest.",
        "  'pooled F1' (one threshold chosen on all three months) is optimistic and only shown for reference.",
        f"- **F1 w{RANDOM_TILE_WEIGHT}:** each alarm on a random fire-free tile counts {RANDOM_TILE_WEIGHT} times, because the",
        "  dataset holds only a few such tiles per overpass while a real image has many (judge round 1, C1).",
        "- **vs NOAA:** F1(model) − F1(NOAA) on the same pixels, with a 95% interval from a bootstrap over overpasses.",
        "  If the interval is all above 0, the model is better beyond chance, given this threshold and these 3 months",
        "  (the interval leaves out threshold uncertainty and month-to-month change). Hybrids copy NOAA by day.",
        "- NOAA scores higher on these training months (F1 0.27) than on the test months (0.17). Compare rows here",
        "  with R1-00, not with the step 1.3 numbers.",
        "- AP: area under the precision-recall curve, top 10% of scores only. Large fires: VIIRS FRP ≥ 50 MW.", "",
        f"| id | what changed | F1 | F1 w{RANDOM_TILE_WEIGHT} | vs NOAA (all) | vs NOAA (day) | vs NOAA (night) | precision | "
        "recall | night F1 | recall large | F1 Jan / Aug / Sep | alarms on random tiles | pooled F1 | AP | s |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in t.itertuples():
        months = " / ".join(f(getattr(r, f"cv_f1_month{m}")) for m in (1, 8, 9))
        secs = getattr(r, "seconds", np.nan)
        lines.append(
            f"| {r.id} | {r.what} | **{f(r.cv_f1)}** | {f(getattr(r, w))} | {g(r, 'cv_vs_noaa')} | "
            f"{g(r, 'cv_day_vs_noaa')} | {g(r, 'cv_night_vs_noaa')} | {f(r.cv_precision)} | {f(r.cv_recall)} | "
            f"{f(r.cv_night_f1)} | {f(r.cv_recall_large)} | {months} | {int(r.cv_alarms_random_tiles)} | "
            f"{f(getattr(r, 'pooled_f1', np.nan))} | {f(r.cv_ap)} | {'' if pd.isna(secs) else int(secs)} |")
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
