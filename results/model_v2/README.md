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

### Round 1 results (Kaggle run 2026-12-14, 3 h 10 min; log `kaggle_run_r1.log`)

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
  whose day F1 is above NOAA's, with the whole interval above 0. Its big-fire detection (88–90%) is also far
  above NOAA's (60–76%).
- **But at night the random forest is still better** (0.665 vs 0.61), mainly through precision (0.80 vs ~0.58).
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
