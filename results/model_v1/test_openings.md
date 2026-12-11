# Test set openings (stage 1.4)

Limit: 3. Each opening is listed here, also if the result is bad. The test is never used to choose between models.

## Opening 1: R3-01 (2026-12-11)

Why: Final check of the model chosen on cross-validation (hybrid NOAA by day, forest at night); judge round 2 said GO; criteria in test_plan.md

Started. Code and plan at commit 4e35d01 (test_plan.md committed before this opening).
- Model F1 0.295 (precision 0.62, recall 0.19); NOAA F1 0.173.
- F1 difference model − NOAA (all): +0.122, 95% interval +0.039 to +0.279 (bootstrap over overpasses).
- F1 difference model − NOAA (day_): +0.000, 95% interval +0.000 to +0.000 (bootstrap over overpasses).
- F1 difference model − NOAA (night_): +0.394, 95% interval +0.225 to +0.555 (bootstrap over overpasses).
