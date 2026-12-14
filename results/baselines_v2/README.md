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

## Results

(filled in after the runs)
