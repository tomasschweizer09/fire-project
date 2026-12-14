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
