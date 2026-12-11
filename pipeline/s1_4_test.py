"""Stage 1.4: score ONE chosen experiment on the locked test set (Feb + Oct 2026), against NOAA FDC.

Rules (prompts/stage1_4_model_prompt.md): at most 3 test openings in this stage, each logged in
results/model_v1/test_openings.md; never used to choose between models. The model is trained on all training
months with the experiment's config; the alarm threshold is the one chosen in cross-validation (experiments.csv).

Run:  uv run python -I -X utf8 pipeline/s1_4_test.py R3-01 "why this opening"
"""
import ast
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires.config import RESULTS  # noqa: E402
from fires.features import FEATURES  # noqa: E402
from fires.modeling import apply_threshold, compare_noaa, fit_predict, load, metrics_at  # noqa: E402

RES = RESULTS / "model_v1"
MAX_OPENINGS = 3
HEADER = ("# Test set openings (stage 1.4)\n\nLimit: 3. Each opening is listed here, also if the result is bad. "
          "The test is never used to choose between models.\n")


def main(eid: str, why: str):
    log = RES / "test_openings.md"
    n_before = log.read_text(encoding="utf-8").count("\n## Opening ") if log.exists() else 0
    if n_before >= MAX_OPENINGS:
        sys.exit(f"Refused: the test set was already opened {n_before} times (limit {MAX_OPENINGS}).")
    if not why.strip():
        sys.exit("Refused: give the reason for this opening as the second argument.")
    if not log.exists():
        log.write_text(HEADER, encoding="utf-8")
    with open(log, "a", encoding="utf-8") as fh:  # logged BEFORE scoring, so no opening goes unrecorded
        fh.write(f"\n## Opening {n_before + 1}: {eid} ({date.today()})\n\nWhy: {why}\n\nStarted.\n")
    exp = pd.read_csv(RES / "experiments.csv").set_index("id").loc[eid]
    cfg = ast.literal_eval(exp.config)
    thr = {False: float(exp.threshold), True: float(exp.threshold_night)}  # frozen in CV (pooled threshold)

    train, test = load("train"), load("test")
    scores, models = fit_predict(train, np.arange(len(train)), np.arange(len(test)), cfg, pred_df=test)
    alarm = apply_threshold(test, scores, thr, cfg)
    noaa = test.fdc_fire.values == 1
    res = {"model": metrics_at(test, alarm), "noaa": metrics_at(test, noaa), "vs_noaa": compare_noaa(test, alarm)}
    feats = cfg.get("features", FEATURES)
    if hasattr(models[0], "feature_importances_"):
        res["feature_importance"] = dict(zip(feats, np.mean([m.feature_importances_ for m in models], 0).round(3).tolist()))
    res.update({"id": eid, "threshold_day": None if np.isinf(thr[False]) else thr[False], "threshold_night": thr[True], "opening": n_before + 1, "date": str(date.today())})
    # sanity: NOAA on the test set must match step 1.3 (results/baselines_v1/scores.csv)
    base = pd.read_csv(RESULTS / "baselines_v1" / "scores.csv")
    noaa_13 = float(base[(base.method == "NOAA FDC") & (base.subset == "all")].f1.iloc[0])
    res["noaa_matches_step_1_3"] = bool(abs(res["noaa"]["f1"] - noaa_13) < 1e-9)
    (RES / f"test_{eid}.json").write_text(json.dumps(res, indent=2, default=float), encoding="utf-8")

    m, n, v = res["model"], res["noaa"], res["vs_noaa"]
    entry = [f"- Model F1 {m['f1']:.3f} (precision {m['precision']:.2f}, recall {m['recall']:.2f}); "
             f"NOAA F1 {n['f1']:.3f}.",
             *[f"- F1 difference model − NOAA ({k or 'all'}): {v[k + 'vs_noaa']:+.3f}, 95% interval "
               f"{v[k + 'vs_noaa_lo']:+.3f} to {v[k + 'vs_noaa_hi']:+.3f} (bootstrap over overpasses)."
               for k in ("", "day_", "night_")], ""]
    with open(log, "a", encoding="utf-8") as fh:
        fh.write("\n".join(entry))
    print(json.dumps(res, indent=2, default=float))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit('Usage: s1_4_test.py <experiment id> "why this opening"')
    main(sys.argv[1], sys.argv[2])
