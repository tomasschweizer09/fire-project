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

**Kaggle run** (2026-12-14, 2 h 57 min of run time, commit `44f293f`; log `kaggle_run_r2.log`). Validation, cross-fitted
thresholds, 2,000 bootstrap draws over days. All rows (incl. `dn`) in `experiments.csv`, run `r2`.

| | F1 all | F1 day | F1 night | Precision | Recall | Big fires found | F1 on GOES-19 passes | vs B04 (F1 all) | day vs NOAA all codes |
|---|---|---|---|---|---|---|---|---|---|
| B04 model v1 recipe | 0.564 | 0.466 | 0.684 | 0.886 | 0.413 | 68% | 0.197 | — | [−0.050, −0.025] |
| B04s1 (seed 1) | 0.570 | 0.466 | 0.690 | 0.845 | 0.430 | 68% | 0.201 | [−0.007, +0.019] | [−0.050, −0.025] |
| E05 LightGBM, new inputs | 0.557 | 0.533 | 0.586 | 0.548 | 0.566 | 87% | 0.191 | [−0.037, +0.026] | [+0.000, +0.058] |
| E05s1 (seed 1) | 0.484 | 0.474 | 0.496 | 0.454 | 0.517 | 85% | 0.224 | [−0.122, −0.034] | [−0.071, +0.012] |
| E05s2 (seed 2) | 0.580 | 0.535 | 0.642 | 0.611 | 0.552 | 86% | 0.318 | [−0.009, +0.045] | [+0.002, +0.063] |
| **R05 forest, new inputs** | **0.689** | 0.642 | 0.754 | **0.791** | 0.611 | 91% | 0.343 | **[+0.101, +0.153]** | **[+0.111, +0.166]** |
| E08 no fire neighbours in training | 0.607 | 0.576 | 0.649 | 0.570 | 0.649 | 90% | 0.306 | [+0.011, +0.077] | [+0.038, +0.102] |
| E09 LightGBM on the forest's 1.5 M rows | 0.455 | 0.409 | 0.524 | 0.383 | 0.561 | 85% | 0.162 | [−0.141, −0.071] | [−0.128, −0.059] |
| E10 LightGBM more regularised | 0.669 | 0.611 | 0.755 | 0.708 | 0.634 | 91% | 0.354 | [+0.080, +0.132] | [+0.077, +0.135] |
| E11 separate day / night LightGBM | 0.513 | 0.493 | 0.536 | 0.482 | 0.548 | 83% | 0.208 | [−0.084, −0.015] | [−0.047, +0.022] |
| **E12 LightGBM, non-fire weight × 0.1** | **0.702** | **0.648** | **0.778** | 0.765 | **0.649** | **92%** | **0.429** | **[+0.117, +0.164]** | **[+0.118, +0.172]** |
| H01 E05 by day + B04 at night | 0.586 | 0.534 | 0.682 | 0.684 | 0.512 | 85% | 0.251 | [−0.004, +0.052] | [+0.002, +0.059] |
| H02 E05 by day + R05 at night | 0.627 | 0.534 | 0.753 | 0.696 | 0.571 | 86% | 0.255 | [+0.042, +0.087] | [+0.002, +0.059] |

Direct comparisons computed on the laptop from the saved validation scores (`preds/`, same numbers as on Kaggle):
E12 − R05 [−0.006, +0.032] (day [−0.016, +0.029], night [−0.007, +0.052]); E12 − E10 [+0.014, +0.054];
R05 − E10 [+0.001, +0.041].

**Targets**

| # | Result | Target |
|---|---|---|
| ❌ Q1 | precision from tables +0.023 vs every pixel (above) | ≤ 0.02 |
| ✅ Q2 | LightGBM E05, seeds 0–2: F1 all 0.484–0.580 (spread **0.096**), day 0.474–0.535 (0.061), night 0.496–0.642 (0.146). Forest B04, seeds 0–1: spread 0.006 (all), 0.000 (day), 0.006 (night) | reported |
| ✅ Q3 | R05 +0.126 [+0.101, +0.153]; E12 +0.139 [+0.117, +0.164]; E10 +0.106 [+0.080, +0.132]: intervals above 0 and gains larger than the largest seed spread (0.096). Not passed: H01 (interval includes 0), H02 (+0.064) and E08 (+0.044), gains within the spread | interval above 0, gain > spread |
| ✅ Q4 | R05, E12, E10 beat NOAA all codes by day, e.g. E12 [+0.118, +0.172] | interval above 0 |
| ✅ Q5 | night F1: E12 0.778, R05 0.754, E10 0.755 vs B04 0.684 | ≥ B04 − 0.02 |
| ✅ Q6 | big fires vs NOAA all codes: E12 [+0.134, +0.190], R05 [+0.133, +0.181], E10 [+0.127, +0.177] | lower end ≥ −0.05 |
| ✅ Q7 | GOES-19 F1 vs NOAA strict there: E12 0.429 [+0.263, +0.404], R05 0.343 [+0.159, +0.341] | ≥ NOAA strict |

**Choice rule outcome.** R05, E12 and E10 pass Q3–Q6. The highest is E12 (0.702), but R05 (0.689) is within
the seed spread, and the direct interval E12 − R05 includes 0. Both are single models, so the tie-break ("the
simpler one") does not decide. **No final model yet: round 3 decides between E12 and R05 with seeds** (rule
written before round 3 runs).

**What it says**
- **The big step: both the forest and a re-weighted LightGBM now beat model v1's recipe clearly** (+0.13 to +0.14
  F1), by day *and* at night, and find 91–92% of big fires (NOAA all codes ≈ 76%).
- **Round 1's "LightGBM vs forest" question is answered.** Round 1's LightGBM setup was unstable: three seeds of
  the same model range 0.48–0.58. Giving the millions of non-fire pixels a smaller total weight (E12), or
  regularising more (E10), fixes it and gives the best scores. The forest was stable all along (seed spread 0.006).
- **The new inputs matter for the forest too:** R05 (forest + new inputs) is +0.126 over B04 (forest, v1 inputs).
- **Day/night hybrids are no longer needed:** single models are better at both.
- **GOES-19 is the warning sign.** On the 61 GOES-19 validation passes every method scores much lower than on
  GOES-16 (E12: 0.43 vs 0.71; NOAA strict ≈ 0.10–0.17). Precision on GOES-19 is only 0.37–0.54. Part of this is
  season (these passes are Apr–Jun 2025, autumn, few fires), part may be the satellite change. The test is mostly
  GOES-19, so expect lower test scores than validation; test criterion 6 checks exactly this.
- **Precision shifts a lot with small changes**: B04 vs B04s1 overall precision 0.886 vs 0.845, and on GOES-19
  0.96 vs 0.57. Together with Q1, precision on validation should be read as ± a few hundredths (more on GOES-19).

**Corrections after judge round 2** (`judge/round_2.md`; scores 4, 4, 4, 5, 4, 4, 4; all numbers recomputed and matching):
- *[corrected]* The 0.096 "seed spread" used in Q3 comes from E05, whose LightGBM setup is numerically broken: its
  saved trees have leaf values of ±475–750 log-odds (E12: −5 to +9), because nothing limits a leaf whose few rows
  carry huge weights (`min_sum_hessian_in_leaf` 0.001, no `max_delta_step`). So it measures a broken setup, not E12
  or R05. E12's and R05's own seed spreads are not known yet (round 3). The forest spread (0.006) comes from B04,
  whose day part is NOAA, so its day spread is 0 by construction.
- *[corrected]* "Round 1's LightGBM vs forest question is answered" was too strong: E09 (LightGBM on the forest's
  rows) used the broken setup. What is shown: a stable LightGBM (E12) is at least as good as the forest.
- *[added]* **Both finalists are less precise than B04 and NOAA strict.** E12 − B04 precision [−0.182, −0.065],
  R05 − B04 [−0.153, −0.038]. Test criterion 4 asks precision ≥ NOAA's − 0.05; NOAA strict's validation precision
  is 0.896, E12's 0.765, R05's 0.791 at their best-F1 thresholds. **At those thresholds criterion 4 would fail.**
  Round 3 decides, before the test, how the threshold handles this.
- *[added]* B04 and E05 changed between rounds (B04 F1 0.560 → 0.564, precision 0.80 → 0.89) because the 50 km
  Corrientes buffer removed ~8,800 training rows, so the forest's 1.5 M-row sample changed. Same code otherwise.
- *[added]* "Seed" means different things: for the forest it also changes which 1.5 M rows it trains on; for
  LightGBM only its internal random sampling (it always uses all rows).

## Round 3, the last round (set 2026-12-14, before running)

Follows judge round 2's recommendations. Two parts: **3a** chooses the model on the tables (Kaggle); **3b** scores
the chosen model on every pixel of the validation images (laptop), freezes the threshold, writes
`test_plan.md`, and only then opens the test.

**3a experiments** (one Kaggle run; every family with seeds 0, 1, 2; models saved, forests too)

| Family | What | Why |
|---|---|---|
| B04 | model v1 recipe (seed 0; forest saved) | reference for criterion 7, scored on whole images later |
| E12 | LightGBM, non-fire weight × 0.1 (round 2's best) | finalist |
| R05 | random forest on the new inputs | finalist |
| E13 | E12 + `max_delta_step` 2 (caps each leaf's step) | fixes the cause found by the judge; may be more stable |
| E14 | E12 + the 8 pixels around a fire left out of training (E08's change) | train/score mismatch; E08 helped E05 by +0.05 |

**Choice rule** (fixed now):
1. A family qualifies if **every** seed passes Q3–Q6 of round 2 (vs B04 of this run).
2. Its score is the **mean F1 all over its 3 seeds**. The best mean wins.
3. If the runner-up is closer than the larger of the two families' seed spreads (max − min F1 all), take the
   cheaper model to run: LightGBM before the forest (small file, fast on the laptop); among LightGBM families,
   E12 before E13 / E14 (fewer changes).
4. The final model is the chosen family's **seed 0** (fixed, never the best seed).
5. If round 3 still ends tied, rule 3 decides. No fourth round.

**3b threshold rule** (fixed now): the chosen model, NOAA (strict and all codes) and B04 are scored on **every
pixel** of the 393 validation images (no sampling). The threshold is the one with the best F1 **among thresholds
whose whole-image precision is ≥ NOAA strict's whole-image precision − 0.04** (0.01 safety margin under
criterion 4's 0.05). If no threshold reaches it, the best-F1 threshold is used and `test_plan.md` states that
criterion 4 is expected to fail. Separate day / night thresholds are used only if the family's `dn` rows were better
in round 3a.

Why this rule: the plan's criterion 4 ("few false alarms") reflects what an operational system needs; a model that
finds more fires but sends people to false alarms more often than NOAA would not be trusted. This costs some F1.

**Before the test** (`results/model_v2/test_plan.md`, committed before the opening):
- the 7 criteria verbatim; for each, which NOAA variant: the one that scores **higher on that measure on
  validation** (the harder bar): strict for 1, 3, 4, 6; all codes for 2 (day F1) and 5 (big fires);
- the frozen model: id, seed, commit, file SHA-256, threshold(s);
- B04 (this run's) as the model v1 recipe for criterion 7;
- whole-image scoring of model, NOAA and B04 on all test passes, Corrientes passes scored inside their box;
- all 7 criteria read on validation whole images first, results stated.

**Targets 3a**

| # | Check | Target |
|---|---|---|
| T1 | Reproducible | E12 and R05 seed 0 give round 2's F1 all (0.7023, 0.6894) to 3 decimals |
| T2 | Seed spreads of the finalists | reported for E12, R05, E13, E14 |
| T3 | A family qualifies | ≥ 1 family with all 3 seeds passing Q3–Q6 |

**3b tool ready** (`pipeline/s2_6_whole_image.py`, written while 3a runs): scores saved models on every pixel of
each image from the cubes; refuses the test split until `test_plan.md` and a logged opening exist. Check: round 1's
E05 on the same 40 validation passes as Q1 gives exactly the every-pixel numbers of `s2_4_check_shortcut.py`
(precision 0.2762, recall 0.3877, 6,203 alarms; NOAA strict and all codes identical too). Speed: ~25 s per pass,
2 in parallel on the laptop.

### Extra checks while 3a runs (validation only; owner asked 2026-12-14: "use this computer to decide better; get more data if needed")

**GOES-19 diagnostic** (`pipeline/s2_5_diag_goes19.py`, `diag_goes19.json`). Same months on both satellites to
separate season from satellite. E12 from round 2 at its validation threshold.

| | Passes | Fires per pass | VIIRS fire power, median / 90th pct (MW) | E12 F1 | E12 precision | E12 recall | NOAA strict F1 | NOAA strict recall |
|---|---|---|---|---|---|---|---|---|
| GOES-16, Apr–Jun 2024 | 69 | 91 | 6.4 / 48.7 | 0.694 | 0.859 | 0.582 | 0.314 | 0.187 |
| GOES-16, other months | 263 | 105 | 8.7 / 66.3 | 0.713 | 0.759 | 0.672 | 0.398 | 0.256 |
| GOES-19, Apr–Jun 2025 | 61 | **37** | **4.5 / 23.7** | **0.432** | 0.538 | 0.361 | 0.101 | 0.053 |

Background (non-fire pixels, same months), 99th percentile, G16 2024 vs G19 2025: d_anom day 7.9 vs 7.0 K, night
2.9 vs 3.1 K; t7_anom day 4.9 vs 5.0, night 4.5 vs 4.8; t7_sd similar. Fire pixels of the same strength (VIIRS
10–50 MW): d_anom median day 4.4 vs 3.6 K (n 2,270 vs 568), night 7.0 vs 6.4 K (n 661 vs 59).

What it says:
- **It's not the season**: the same months on GOES-16 (2024) scored 0.69.
- **Mostly it's the fires**: autumn 2025 had far fewer and weaker fires than autumn 2024 (37 vs 91 per pass,
  90th-percentile power 24 vs 49 MW). Weak fires are harder for any GOES method, and with fewer real fires the
  same number of false alarms means lower precision. **NOAA collapses just as much** (recall 0.19 → 0.05), and
  NOAA was never trained on GOES-16, so this is not our model memorising GOES-16.
- **A small instrument / viewing difference is possible**: the background looks the same, but fires of the same
  power stand out ~0.8 K less by day on GOES-19 (night ~0.6 K, few pixels). Small next to the effect of fire size.
- For the test (Jul 2025–Dec 2026, GOES-19, includes fire seasons) this suggests scores between the two rows.
  Relative to NOAA, E12's lead on GOES-19 is larger, not smaller (F1 0.43 vs 0.10).

**More data available**: the catalogue has 12,406 eligible passes (≥ 30% of Argentina seen) in the training years;
we use 1,100 (9%). A learning curve (`pipeline/s2_5_learning_curve.py`, laptop) measures whether more would help.

**Learning curve** (`learning_curve.csv`, laptop, E12's recipe, 2 random draws of training passes per share):

| Training passes | F1 all (draws) | F1 day | F1 night | Big fires |
|---|---|---|---|---|
| 1/8 (136) | 0.646 (0.632, 0.659) | 0.589 | 0.720 | 88% |
| 1/4 (273) | 0.644 (0.638, 0.649) | 0.595 | 0.711 | 89% |
| 1/2 (546) | 0.660 (0.658, 0.662) | 0.627 | 0.704 | 90% |
| all (1,092; E12 round 2, one run) | 0.702 | 0.648 | 0.778 | 92% |

Day F1 rises with every doubling; night is flat up to 1/2 and jumps at full size (one run only; round 3a's
seeds will show how much is noise). Read with round 3a before deciding on more data.

### Round 3a results (Kaggle 2026-12-14, 3 h 0 min, commit `237a0c7`; log `kaggle_run_r3.log`)

| Family | F1 all, seeds 0 / 1 / 2 | Mean | Spread | Day (mean) | Night (mean) | Precision (mean) | Big fires | vs B04, every seed |
|---|---|---|---|---|---|---|---|---|
| **E13** E12 + `max_delta_step` 2 | 0.745 / 0.748 / 0.746 | **0.746** | **0.003** | **0.698** | **0.815** | **0.825** | 94% | [+0.154, +0.211] … [+0.158, +0.215] |
| E14 E12 without fire neighbours | 0.697 / 0.714 / 0.716 | 0.709 | 0.019 | 0.664 | 0.768 | 0.797 | 85–90% | lowest [+0.110, +0.158] |
| R05 forest, new inputs | 0.689 / 0.692 / 0.689 | 0.690 | 0.004 | 0.647 | 0.749 | 0.786 | 91–92% | lowest [+0.100, +0.152] |
| E12 | 0.702 / 0.677 / 0.660 | 0.680 | 0.042 | 0.628 | 0.753 | 0.721 | 90–92% | lowest [+0.069, +0.125] |

B04 (this run, forest saved): F1 0.5635, same as round 2.

**Targets**

| # | Result | Target |
|---|---|---|
| ✅ T1 | E12 seed 0: 0.7023, R05 seed 0: 0.6894, identical to round 2 | same to 3 decimals |
| ✅ T2 | spreads: E13 0.003, R05 0.004, E14 0.019, E12 0.042 | reported |
| ✅ T3 | all four families qualify (every seed passes Q3–Q6) | ≥ 1 |

**Choice rule outcome: E13 (seed 0) is the model v2 candidate.** Best mean (0.746); the runner-up E14 (0.709) is
0.037 behind, more than either family's spread (0.003, 0.019), so rule 3 (tie-break) is not needed. E13's `dn` rows
are not better (0.740 vs 0.745), so one threshold is used. Capping each tree's step (`max_delta_step`, the cause
found by judge 2) made LightGBM both better and stable: seed spread 0.003 instead of 0.042.

Learning curve, corrected: with 3 seeds, E12 at full data averages 0.680 (not 0.702), so most of the "jump" from
1/2 to all data was seed noise. A clean curve with E13's stable recipe is running (laptop).

**Learning curve with E13's recipe** (laptop; the 1/2 point was stopped by Claude Code because the laptop ran low on
memory, not by an error):

| Training passes | F1 all | F1 day | F1 night | Precision | Big fires |
|---|---|---|---|---|---|
| 1/8 (136) | 0.728 | 0.681 | 0.792 | 0.807 | 92% |
| 1/4 (273) | 0.742 | 0.699 | 0.803 | 0.800 | 94% |
| all (1,092; 3-seed mean, Kaggle) | 0.746 | 0.698 | 0.815 | 0.825 | 94% |

**Decision on more data: not now.** With the stable recipe the curve is nearly flat: from 1/4 to all data (4× more)
F1 rises only +0.005 and day F1 not at all. 11× more passes of the same kind would likely add ~0.01. The earlier
E12 curve looked steeper because E12 was unstable (seed noise). Better inputs (longer time history, known hot-spot
mask, land cover) and GOES-19 training data are the better levers; they belong to model v3, after the test.

### Round 3b results: every pixel of the 393 validation images (laptop, ~4 h)

`pipeline/s2_6_whole_image.py` (E13 and B04 from Kaggle run r3, B04 loaded with scikit-learn 1.6.1, the version
that saved it; laptop scores equal Kaggle's to 5e-7) and `pipeline/s2_6_score_whole.py --freeze`
(`whole_val_r3.json`, `frozen_threshold.json`).

- **Threshold frozen** by the round-3 rule: raw score > 1.5903 (probability 0.83). Rule met: whole-image
  precision 0.865 vs NOAA strict 0.896. It costs little F1: 0.749 vs 0.753 for the best threshold without the rule.
- Cross-fitted (rule tuned on odd months, applied to even ones and back): F1 0.750, day 0.705, night 0.812.
- E13 on every pixel: F1 0.749 (day 0.703, night 0.812), precision 0.865, recall 0.661, fires found 42%, big fires
  93%. GOES-16 passes 0.757, GOES-19 passes 0.481.
- NOAA's whole-image numbers equal its table numbers exactly (as in step 2.4).
- Forest prefilter (only pixels with anomaly ≥ 0.5 K): 0 of B04's validation alarms lost (checked on the tables;
  2.0 K would have lost 2.4%).

**All 7 test criteria pass on validation** (table in `test_plan.md`). Criterion 4 has the smallest margin
(−0.031 vs the −0.05 limit).
