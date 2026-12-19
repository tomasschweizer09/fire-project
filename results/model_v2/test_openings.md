# Test set openings (stage 2.6, model v2)

Limit: 3 (rule 1, `prompts/stage2_model_prompt.md`). Each opening is listed here before any score is read, and its
result is added afterwards, also if it is bad. The test is never used to choose between models or thresholds.

## Opening 1 (2026-12-15)

Why: final check of the frozen model E13 and threshold (`test_plan.md`, committed at `8b19333`). Judge round 3
said GO. Owner chose to score on the laptop overnight (2026-12-15).

Checked before starting: SHA-256 of `E13.lgb.txt` (`f7ef2254…9953`) and `B04.rf.joblib` (`6e272166…aad8`) match
`test_plan.md`; `frozen_threshold.json` = 1.5903062739766605.

Runs: `--split test --tag test_v2` and `--split corrientes --tag corrientes_v2`, exactly as in `test_plan.md`.

Run notes: Claude Code stopped the first run at test pass 357/498 (laptop low on memory); resumed the same evening
as the same opening (already-scored passes skipped). Before scoring, all 522 per-pass files were opened and each
row count matched the count logged when it was saved (0 broken files). Scored with
`s2_6_score_whole.py --tag test_v2 --extra_tag corrientes_v2 --model E13 --threshold_file
results/model_v2/frozen_threshold.json`, frozen threshold only. Output: `whole_test_v2.json`.

Passes scored: 519 = 497 test (1 of the 498 had no observed pixels) + 22 Corrientes (2 had no VIIRS pixels inside
the Corrientes box).

Result: **6 of 7 criteria pass; criterion 4 (few false alarms) fails.**

| # | Criterion | Test result | Pass? |
|---|---|---|---|
| 1 | Beats NOAA overall | F1 0.602 vs NOAA strict 0.227, difference [+0.354, +0.396] | ✅ |
| 2 | Beats NOAA by day | day F1 0.564 vs NOAA all codes 0.319, difference [+0.219, +0.271] | ✅ |
| 3 | Night recall ≥ 0.30, precision ≥ 0.50 | recall 0.600, precision 0.831 | ✅ |
| 4 | Precision ≥ NOAA strict − 0.05 | 0.852 vs 0.924 (needs ≥ 0.874), difference [−0.085, −0.059] | ❌ |
| 5 | Big fires (≥ 50 MW) ≥ NOAA all codes | 0.901 vs 0.744, difference [+0.140, +0.176] | ✅ |
| 6 | Criterion 1 on GOES-19 alone | 497 passes, difference [+0.353, +0.396] | ✅ |
| 7 | Beats model v1 recipe (B04) | F1 0.602 vs 0.342, difference [+0.238, +0.284] | ✅ |

Breakdowns (descriptive): 2025 FIRMS labels (203 passes) F1 0.616, precision 0.869; 2026 INPE labels (316 passes)
F1 0.586, precision 0.831. Corrientes alone (22 passes) F1 0.776, precision 0.954 vs NOAA strict 0.960 (passes
criterion 4 there). Validation was F1 0.749; the test landed inside the 0.48–0.76 range expected in `test_plan.md`.
Model and threshold not changed after reading these numbers.

## Reproduction 1 (Kaggle) (2026-12-15)

Not a new opening: the same frozen model (`E13.lgb.txt`, SHA-256 `f7ef2254…9953`), the same frozen threshold and the
same scoring code, run again on Kaggle from images re-downloaded from NOAA by the data factory
(`pipeline/s2_7_factory.py`), so the result no longer depends on the laptop. Nothing is chosen or tuned from it.
Owner's instruction (2026-12-15): production lives on Kaggle; reproduce the test there. Expected: the same per-pass
outputs and the same numbers as opening 1. Any difference is reported here.

Result (2026-12-16): **reproduced exactly.** Kaggle rebuilt all 522 test and Corrientes passes from NOAA (`fires-factory-test-a`, `-test-b`, `-corr`), and `fires-score-v2` (version 2, commit `20d9bc0`, model fingerprint checked) recomputed the 7 criteria: 365 of 365 numbers in `whole_test_v2.json` are identical to opening 1 (max difference 0.0). Same 6/7 result, criterion 4 still fails. The frozen threshold, re-derived on Kaggle from the validation images, is identical too. Reports: `results/factory/score_v2_run/`.

## Opening 2 (Stage 3, model v3 = V09, 2026-12-18)

Approved in advance by the owner (2026-12-16: open the locked test once for v3 when model, threshold and alert rule
are frozen and committed). Frozen before any locked day was opened: model V09 (`results/stage3/v3_frozen.json`,
SHA-256 `0d64c997…0f81`, Kaggle dataset `fires-models-v3`), raw threshold 2.0, alert after 2 of 3 images, no hot-spot
mask. Chosen on the 30 development days only (42 false or doubtful new alerts a day, 30.2% of all fires found).

What is opened: the 10 locked blocks of `results/stage3/days.csv` (40 days, 30 scored, 2025-08 to 2026-11), every
10-minute image, by the all-day factory on Kaggle. Scored with the targets of `research/13_stage3_plan.md` §2,
for v3, E13 (frozen threshold 1.5903) and NOAA strict, over Argentina (main) and the whole region.
Not measured in this opening: S4 (public report times not collected), S5 (live only), D7 (burn scars not built).
Nothing is chosen or tuned from these numbers. The third and last opening is kept for Stage 4 (deep learning).

Result (2026-12-19): `results/stage3/test_v3/README.md`. Detection ✅ except D1 (88.9% of 54 fires ≥100 MW, target 90%);
false alarms ❌ (37–47 new false alerts a day, target 10; real share 54–60% ✅); speed ✅ (S1 70%, S2 220 min,
S3 78%). Found after the opening: v3 raises no alerts at 17–20 h, the hours of its all-"no fire" training images.
Model, threshold and rule not changed after reading these numbers.
