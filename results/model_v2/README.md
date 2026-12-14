# Model v2 (Stage 2.5–2.6)

Rules: `prompts/stage2_model_prompt.md`. Plan and the 7 test criteria: `research/12_stage2_plan.md`.
All numbers below are on the **validation** split (393 passes, 2024-01-15 .. 2025-06-30) unless a section says
"test". The test split stays locked until a final model is chosen and `test_plan.md` is committed.

Every experiment, including the bad ones, is a row of `experiments.csv` (`run` column: which round produced it).

## Round 1 (set 2026-12-14, before running)

**What runs** (one Kaggle job, `kaggle/job.json`):
- B04 again (model v1 recipe), as the reference every new model is compared with (test criterion 7).
- E01–E07: LightGBM (gradient boosting). E01 has model v1's 7 inputs; E02–E04 each add one input group
  (`time` = change since 10 and 20 min earlier, `bands` = bands 6 and 15, `context` = wider neighbourhood);
  E05 adds all three; E06/E07 also give NOAA's own fire product as an input.
- Each LightGBM model is scored twice: one threshold for everything, and separate day and night thresholds
  (rows `E0xdn`; same model, no retraining). Both thresholds come from validation, cross-fitted by odd/even month.

**Targets (validation):**

| # | Check | Target |
|---|---|---|
| R1 | B04 re-run gives the step 2.4 numbers | F1 all 0.5597, day 0.4661, night 0.6650 (same to 4 decimals) |
| R2 | A new model beats model v1's recipe overall | F1 all > 0.56, interval vs B04 above 0 |
| R3 | A new model beats NOAA by day | day F1 > 0.50, interval vs NOAA all codes (best day baseline) above 0 |
| R4 | Big fires (≥ 50 MW) not worse than NOAA | big-fire detection ≥ 0.60 (NOAA strict); report vs 0.76 (NOAA all codes) |
| R5 | Each input group's effect is measured on its own | E02, E03, E04 each scored against E01 |

R2–R4 are what we hope for, not what we expect for sure. If they fail, the round says what we learned and what
round 2 tries.

Intervals: 95%, 2,000 bootstrap draws over whole days, threshold fixed (rule 6). Bootstrap code was made faster
on 2026-12-14 (counts summed per pass once, then reweighted); on 20 validation passes it gives the same intervals
as before to 6 decimals.

### Round 1 results (Kaggle run 2026-12-14, 69 min of run time; log `kaggle_run_r1.log`)

Corrections after judge round 1 (`judge/round_1.md`) are marked *[corrected]*.

Validation, cross-fitted thresholds, 95% intervals from 2,000 draws over days. `dn` = same model with separate
day and night thresholds.

| | F1 all | F1 day | F1 night | Precision | Recall | Fires found | Big fires found | vs B04 (F1 all) | day vs NOAA all codes |
|---|---|---|---|---|---|---|---|---|---|
| B04 model v1 recipe | 0.560 | 0.466 | **0.665** | **0.801** | 0.430 | 21% | 68% | — | [−0.050, −0.025] |
| E01 LightGBM, v1 inputs | 0.481 | 0.467 | 0.497 | 0.463 | 0.502 | 27% | 81% | [−0.109, −0.048] | [−0.065, −0.010] |
| E02 + time | 0.509 | 0.474 | 0.553 | 0.474 | 0.549 | 32% | 86% | [−0.079, −0.020] | [−0.059, −0.000] |
| E03 + bands | 0.535 | 0.498 | 0.583 | 0.493 | 0.586 | 36% | 89% | [−0.057, +0.007] | [−0.036, +0.024] |
| E04 + context | 0.498 | 0.475 | 0.525 | 0.468 | 0.532 | 30% | 84% | [−0.092, −0.030] | [−0.056, −0.002] |
| E05 + all three | 0.575 | 0.563 | 0.590 | 0.576 | 0.574 | 33% | 88% | [−0.015, +0.044] | **[+0.034, +0.083]** |
| **E05dn** | **0.583** | **0.571** | 0.614 | 0.601 | 0.567 | 35% | **90%** | [−0.016, +0.065] | **[+0.037, +0.096]** |
| E06 all incl. NOAA input | 0.553 | 0.515 | 0.610 | 0.502 | 0.616 | **39%** | 90% | [−0.039, +0.028] | [−0.022, +0.047] |
| E07 E05 + NOAA input | 0.547 | 0.507 | 0.602 | 0.577 | 0.520 | 30% | 80% | [−0.056, +0.029] | [−0.047, +0.049] |

All `dn` rows and the importances are in `experiments.csv`.

**Targets**

| # | Result | Target |
|---|---|---|
| ✅ R1 | B04 re-run: F1 0.5597 / day 0.4661 / night 0.6650, identical to step 2.4 | same to 4 decimals |
| ❌ R2 | Best (E05dn) F1 0.583 > 0.56, but interval vs B04 [−0.016, +0.065] includes 0: not proven | > 0.56, interval above 0 |
| ✅ R3 | E05: day F1 0.563, interval vs NOAA all codes [+0.034, +0.083]; E05dn 0.571, [+0.037, +0.096] | > 0.50, interval above 0 |
| ✅ R4 | E05/E05dn find 88–90% of big fires (NOAA strict 60%, NOAA all codes 76%, B04 68%) | ≥ 0.60 |
| ✅ R5 | vs E01: time +0.028 [+0.003, +0.052]; bands +0.054 [+0.025, +0.082]; context +0.017 [−0.010, +0.042] (not proven); all three +0.094 [+0.065, +0.120] | each measured |

**What it says**
- **First model that beats NOAA by day.** E05 (LightGBM with all new inputs) is the first model in this project
  whose day F1 is above NOAA's, with the whole interval above 0. Its big-fire detection (88–90%) is also
  higher than NOAA's (60–76%); *[corrected]* that claim had no interval in round 1, round 2 adds one.
- **But at night the random forest is still better** (0.665 vs 0.614 for E05dn). *[corrected]* At night B04's
  precision is 0.745, E05's 0.515 and E05dn's 0.675 (0.80 was B04's overall precision). The judge computed the
  night interval E05dn − B04: [−0.093, −0.012], so the forest's night lead is real.
  So overall E05 and B04 are level: E05 wins by day, B04 by night.
- **The new inputs help, and they add up:** bands (6 and 15) help most, then time history; the wider
  neighbourhood alone shows no proven gain, but the three together give +0.094 over E01.
- **NOAA's answer as an extra input did not help** (E06, E07 are below E05).
- **LightGBM with the same 7 inputs as v1 (E01) is worse than the random forest (B04)**, especially at night and
  in precision. Either the settings don't suit this very imbalanced, weighted data, or the forest simply fits
  it better. Round 2 has to find out.
- **Training noise.** E06 and E07 use exactly the same inputs, only in a different column order (which changes
  LightGBM's random input sampling). Their F1 differs by 0.006 and their importances differ a lot. Differences
  between models smaller than ~0.01 should not be trusted; round 2 measures this with extra seeds.
  *[corrected]* That understated it: E06 and E07 also differ in fires found (0.39 vs 0.30) and big fires
  (0.90 vs 0.80), and their thresholds (0.51 vs 0.955). Per-fire scores are much noisier than F1.
- *[added]* LightGBM trained on all 10.8 M training rows, the forest on a 1.5 M sample, so E01 vs B04 compares
  both the method and the amount of data. Round 2 separates them (E09, R05).
- *[added]* R4 used NOAA strict (0.60) as the bar; test criterion 5 will be scored against the stronger of the
  two NOAA variants (all codes, 0.76 on validation). This is written into `test_plan.md` before the test.

## Round 2 (set 2026-12-14, before running)

Answers judge round 1 (`judge/round_1.md`). Code changes first, then experiments, one change at a time.

**Fixes in the code**
- Corrientes training mask widened by 50 km on each side (plan: "14-day / 50 km buffer"; judge bug 6). This
  changes the training data slightly, so B04 and E05 are retrained too.
- LightGBM thresholds are searched on raw scores (log-odds) instead of probabilities near 1 (bug 8).
- Threshold candidates come from the day or night rows being tuned (found in a smoke test: day and night scores
  of a hybrid are on different scales).
- Every row has the git `commit` (bug 12), GOES-16 and GOES-19 scores with an interval vs NOAA strict on that
  satellite (early read of test criterion 6), intervals vs B04 for all / day / night, and a big-fire interval
  vs NOAA all codes (bug 3). `seconds` = training + threshold search for that row, no bootstraps (bug 11).
- Shortcut check with a trained model (rule 8, bug 13): E05 (round 1) on 40 validation passes, every pixel of
  each image vs the weighted tables (`pipeline/s2_4_check_shortcut.py`, laptop, cubes on disk).

**Experiments** (one Kaggle run; ids in `pipeline/s2_5_experiments.py`)

| id | Change | Question |
|---|---|---|
| B04, B04s1 | model v1 recipe, seeds 0 and 1 | reference; training noise of the forest |
| E05, E05s1, E05s2 | LightGBM with all new inputs, seeds 0, 1, 2 | training noise of LightGBM |
| R05 | random forest on E05's inputs, same rows as B04 | new inputs vs model type (bug 10) |
| E08 | E05 without the 8 pixels around each fire in training | train/score mismatch (bug 7) |
| E09 | E05 on the forest's 1.5 M rows | data volume vs model type (bug 10) |
| E10 | E05 more regularised (31 leaves, ≥ 500 rows per leaf, L2 10, 800 rounds) | settings (bug 9) |
| E11 | separate LightGBM models for day and night | night precision |
| E12 | E05 with non-fire rows weighted × 0.1 | night precision |
| **H01** | **E05 by day + B04 at night** (day/night thresholds) | **main candidate** (judge found it after seeing round 1; registered here) |
| H02 | E05 by day + R05 at night | candidate if R05 is the better night model |

**Targets (validation)**

| # | Check | Target |
|---|---|---|
| Q1 | Shortcut check with a trained model (E05), 40 passes | precision and recall: tables vs every pixel differ ≤ 0.02 |
| Q2 | Training noise measured | spread (max − min) of F1 all / day / night over E05 seeds 0–2 and B04 seeds 0–1 reported |
| Q3 | A candidate beats B04 overall | F1 all interval vs B04 above 0, and the gain larger than the seed spread |
| Q4 | It beats NOAA by day | day F1 interval vs NOAA all codes above 0 |
| Q5 | It doesn't lose the night | night F1 ≥ B04's − 0.02 |
| Q6 | Big fires | big-fire detection interval vs NOAA all codes not below 0 (lower end ≥ −0.05 counts as "not worse") |
| Q7 | GOES-19 early read | the candidate's F1 on the GOES-19 validation passes ≥ NOAA strict's there (point value; interval reported) |

**How the final model is chosen** (fixed now): among the models that pass Q3–Q6, the highest F1 all; if two are
within the seed spread of each other, the simpler one (one model before a hybrid). If none passes, round 3 is
planned from what round 2 shows, and the test is not opened yet.

### Round 2 results

**Q1, shortcut check with a trained model ❌ (just over the limit)**: `shortcut_check_E05_r1.json`, 40 validation
passes, E05 from round 1 at its validation threshold, laptop, 22 min.

| Method | Precision, every pixel | Precision, tables | Recall, every pixel | Recall, tables |
|---|---|---|---|---|
| NOAA strict | 0.896 | 0.896 | 0.123 | 0.123 |
| NOAA all codes | 0.320 | 0.320 | 0.171 | 0.171 |
| Threshold rule | 0.069 | 0.069 | 0.043 | 0.043 |
| **E05** | **0.276** | **0.299** (+0.023) | 0.388 | 0.388 |

Recall is exact. For a trained model, the tables over-estimate precision by 0.023 on these passes (5,735 alarms
counted instead of 6,203), just above the 0.02 target. The weights are unbiased on average, but the model's
false alarms fall on sampled pixels that each stand for up to 250 pixels, so the count is noisy (judge round 1,
issue 1). The simple methods are exact because their alarms only fall on pixels the tables keep with certainty.

What we do about it:
- Validation numbers of trained models stay useful for **comparing** models (same tables for all), but their
  precision carries extra noise of a few hundredths.
- **The final model's test score is computed on every pixel of every test image**, from the cubes, not from the
  tables. The plan already asks for whole images. About 33 s per pass on the laptop, so ~4.5 h for 500 passes.
- The final threshold is checked the same way on validation before the test (score every pixel of the
  validation images for the chosen model).
