# Baselines v2 (Stage 2.4)

Plan: `research/12_stage2_plan.md` step 2.4; rules: `prompts/stage2_model_prompt.md` (rules 3 and 8).
Everything here is scored on the **validation** split (2024-01-15 .. 2025-06-30). The test split is not loaded.

## Targets (set 2026-12-14, before running)

| # | Check | Target |
|---|---|---|
| S1 | No fire in two sides: smallest gap between passes of different splits | ≥ 14 days (the `events.py` rule joins fires only within 14 days) |
| S2 | Corrientes box masked out of training 2021-12-18 .. 2022-03-29 | 0 training rows inside box and dates |
| S3 | Test split untouched: no test pass read by any 2.4 run | 0 test passes in the logs |
| S4 | Shortcut check: weighted tables vs every pixel of the image, ≥ 5 validation passes | precision and recall differ ≤ 0.02 for every method |
| B  | Baselines scored on validation: NOAA FDC strict (B01) and all codes (B02), threshold rule (B03), model v1 recipe retrained on the new train set (B04) | all four in `results/model_v2/experiments.csv`, with F1 all / day / night and interval vs NOAA |

There is no score target for the baselines: they set the bar that model v2 must beat in step 2.5.

## Results (2026-12-14)

### Checks: 5 of 5 ✅

| # | Result | Target |
|---|---|---|
| ✅ S1 | smallest gap between splits 16.4 days (train–val 17.0, val–test 16.4) | ≥ 14 days |
| ✅ S2 | 31 training passes in the Corrientes window, 0 rows inside the box | 0 rows |
| ✅ S3 | Kaggle run loaded train (1,091 passes) and val (393 passes) only | 0 test passes |
| ✅ S4 | 8 validation passes: precision and recall identical (difference 0.000) for NOAA strict, NOAA all, threshold rule | ≤ 0.02 |
| ✅ B | B01–B04 in `results/model_v2/experiments.csv` | all four |

Files: `split_checks.json` (S1, S2), `shortcut_check.json` (S4), `kaggle_run_v3.log` (S3, B).

S4 note: the difference is exactly 0 because every alarm of these three methods falls on a pixel the tables keep
with certainty. The check gets a harder test in step 2.5, with a trained model that also alarms on sampled pixels.

Train shows 1,091 passes, not the 1,092 that have a table: the table of SNPP_20231207T1942 has 0 rows. Its nearest
GOES scan started at 19:30, 12 minutes before VIIRS passed, so most likely no pixel met the "both satellites looked within a few
minutes" rule (`tables_log.jsonl`: use_px 0). It is the only empty table among the 2,007.

### Baselines on validation (393 passes, 2024-01-15 .. 2025-06-30; 3×3 tolerance, cross-fitted thresholds)

| | F1 all | F1 day | F1 night | Precision | Recall | Fires found | Big fires (≥ 50 MW) found | F1 − NOAA strict (95% interval) |
|---|---|---|---|---|---|---|---|---|
| B01 NOAA, strict codes | 0.38 | 0.47 | 0.23 | 0.90 | 0.24 | 12% | 60% | — |
| B02 NOAA, all codes | 0.36 | **0.50** | 0.14 | 0.48 | 0.29 | 16% | **76%** | [−0.050, +0.014] |
| B03 threshold rule | 0.12 | 0.14 | 0.09 | 0.18 | 0.09 | 3% | 21% | [−0.288, −0.220] |
| B04 model v1 recipe | **0.56** | 0.47 | **0.67** | 0.80 | 0.43 | **21%** | 68% | [+0.100, +0.252] |

What it says:
- **Model v1's recipe wins overall thanks to the night** (F1 0.67 vs NOAA 0.23). Trained on 1,091 passes instead of
  Stage 1's few dozen, the same recipe is much stronger at night.
- **By day nobody has beaten NOAA yet.** B04 uses NOAA by day, so its day score is NOAA's. The best day score is
  NOAA with all codes (0.50). This is the main job of model v2 (test criterion 2).
- NOAA strict is very precise (0.90) but finds only 12% of fires; the weaker NOAA codes find more fires, especially
  big ones (76%), but at night they are mostly false alarms (precision 0.13).
- The fixed threshold rule is far behind, as in Stage 1.

**Bar for model v2 (on validation):** overall F1 above 0.56 (B04), day F1 above 0.50 (B02), and big-fire detection
at least NOAA's.
