# Model v2: test plan (fixed 2026-12-14, before the test is opened)

Rules: `prompts/stage2_model_prompt.md` (rule 2: criteria committed before the first opening). Plan and criteria:
`research/12_stage2_plan.md` (fixed 2026-12-13). How the model was chosen: `README.md` (rounds 1–3).
Nothing in this file may change after the opening is logged in `test_openings.md`.

## The frozen model

| | |
|---|---|
| Model | **E13**: LightGBM (gradient-boosted trees), 23 inputs (base + time + bands + context groups of `src/fires/features2.py`), non-fire rows weighted × 0.1, `max_delta_step` 2, other settings as `src/fires/modeling2.lgb_train` (400 rounds, learning rate 0.05, 63 leaves, ≥ 200 rows per leaf), seed 0 |
| Trained | Kaggle run r3 (`kaggle_run_r3.log`), code commit `237a0c7`, on the 1,091 training passes (Apr 2019 – Dec 2023, GOES-16), Corrientes window masked with a 50 km buffer |
| File | `E13.lgb.txt` (kept in `C:\fires-data\kaggle\out_r3\out\model_v2\` and the Kaggle run output), SHA-256 `f7ef2254b70d6256fc05b9592a9f2bbcccfe7af3123f9fd721f8255019c09953` |
| Threshold | raw score (log-odds) > **1.5903062739766605** (probability 0.831), `frozen_threshold.json` |
| How the threshold was chosen | rule fixed in round 3 before any whole-image score: best F1 on the 393 validation images scored on every pixel, among thresholds whose precision ≥ NOAA strict's − 0.04. Rule met (precision 0.865 vs NOAA strict 0.896). Best F1 without the rule would have been 0.753 at precision 0.835. |

**Model v1 recipe for criterion 7: B04** (random forest on the 7 base inputs at night, max with NOAA strict; NOAA strict by
day), same Kaggle run r3, file `B04.rf.joblib`, SHA-256
`6e272166522b17e7fee7a63c6e1b9f97a129582cbba5d0da877a2df81127aad8`, threshold 0.5857764838182227 (from validation,
`experiments.csv` run r3). Loaded with scikit-learn 1.6.1, the version that saved it (checked: identical scores to
Kaggle's to 3e-8).

## The test set

- **Test split**: 500 passes, 17 Jul 2025 – 28 Nov 2026, all GOES-19; 498 have a table/cube (2 had missing NOAA
  files in step 2.3). Includes Feb and Oct 2026, the Stage 1 test months, looked at once in Stage 1.
- **Corrientes 2022** (named hold-out event): 24 passes, 7 Jan – 28 Feb 2022, GOES-16, scored **only inside the
  Corrientes box** (59.8–55.6°W, 31.0–27.2°S). Pooled with the test for the 7 criteria, and also reported alone.
- Labels: VIIRS from FIRMS for 2025 and INPE for 2026 (agreement checked in step 2.1, 97–99.9%).
- **Label source (added after judge round 3, before the opening; M1).** 319 of the 500 test passes (all of 2026)
  have INPE labels. INPE points have no confidence and no type, so `src/fires/labels2.py` counts every INPE point
  as fire: low-confidence points and static sources (industry, gas flares), which are *ignored* with FIRMS labels
  (8.6% of points on validation), become fire labels in 2026. Expected effect, for every method alike: more weak or
  non-vegetation "fires", so **recall should be lower** in 2026, and alarms on static hot spots count as hits
  instead of being ignored, so **precision may be a little higher**. **Pass / fail stays on the pooled test.** The
  2025 (FIRMS) and 2026 (INPE) parts are also reported separately for the model, NOAA (both variants) and B04.
- **Region (M2).** The 7 criteria are judged on the **whole region** scored (15–55°S, 75–44°W, every pixel VIIRS
  observed), as on validation. Argentina alone is reported in the model card as a breakdown, not as pass / fail.

## How it is scored (same code as the validation reading below)

1. Every observed pixel of every image, from the cubes, same labels as the tables (checked by judge 3: 0
   differences over 5.76 M validation rows). Exact commands (M3), from the project root, laptop, one worker:

   ```
   export FIRES_DATA_DIR=C:/fires-data      (Git Bash)
   R=C:/fires-data/kaggle/out_r3/out/model_v2
   uv run --with "scikit-learn==1.6.1" python -X utf8 pipeline/s2_6_whole_image.py --split test --tag test_v2 \
       --models E13=lgb:$R/E13.lgb.txt,B04=v1:$R/B04.rf.joblib --workers 1 --opening "Opening 1"
   (same with --split corrientes --tag corrientes_v2)
   ```

   `--with scikit-learn==1.6.1`: the version that saved B04 (the project has 1.10.0, which can't load it). B04 is
   exactly what `s2_6_whole_image.py` computes: forest on the 7 base inputs at night (sun angle ≥ 90°), run on
   pixels with anomaly ≥ 0.5 K or near a fire / NOAA alarm, max with NOAA strict; NOAA strict by day; alarm if
   > 0.5857764838182227. The script refuses to run before this file is committed and "Opening 1" is logged in
   `test_openings.md`. **If the run stops (crash, power, memory) and is resumed, that is the same opening**; passes
   already scored are skipped, nothing is rescored or changed.
2. `uv run python -X utf8 pipeline/s2_6_score_whole.py --tag test_v2 --extra_tag corrientes_v2 --model E13
   --threshold_file results/model_v2/frozen_threshold.json`: the frozen threshold only, nothing tuned. Output
   `whole_test_v2.json`, with the 7 criteria on the pooled test, Corrientes alone, and the 2025 / 2026 breakdown.
   Further breakdowns for the model card (step 2.6), descriptive only: day / night, fire size, Argentina.
3. 3×3 pixel tolerance; per-fire detection = a VIIRS fire (touching fire pixels of one pass) with an alarm on any
   of its pixels within 3×3; big fire = VIIRS fire power ≥ 50 MW; 95% intervals from 2,000 bootstrap draws over
   overpass-days, thresholds fixed.

## The 7 criteria (verbatim from the plan) and how each is read

NOAA variant per criterion, fixed in round 3: the one that scores **higher on that measure on validation** (the
harder bar).

| # | Criterion (plan, verbatim) | NOAA variant | Passes if | Validation reading (every pixel) |
|---|---|---|---|---|
| 1 | Beats NOAA overall: F1 difference (model − NOAA), interval above 0. | strict (F1 0.380 vs all codes 0.364) | 95% interval of F1 difference > 0 | 0.749 vs 0.380, [+0.308, +0.427] ✅ |
| 2 | Beats NOAA by day (what v1 couldn't do): day F1 difference, interval above 0. | all codes (day F1 0.504 vs strict 0.466) | interval of day F1 difference > 0 | 0.703 vs 0.504, [+0.172, +0.229] ✅ |
| 3 | Night: recall ≥ 0.30 with precision ≥ 0.50. | — | both point values | recall 0.756, precision 0.878 ✅ |
| 4 | Few false alarms: precision ≥ NOAA's precision − 0.05 on whole images. | strict (precision 0.896 vs all codes 0.484) | point: model precision ≥ NOAA strict − 0.05 | 0.865 vs 0.896 (−0.031) ✅; interval of difference [−0.052, −0.011] |
| 5 | Large fires (≥ 50 MW): per-fire detection ≥ NOAA's. | all codes (0.756 vs strict 0.599) | point: model ≥ NOAA all codes (interval reported) | 0.932 vs 0.756, [+0.147, +0.205] ✅ |
| 6 | Works on the satellite in use: criterion 1 holds on the GOES-19 part alone. | strict | interval > 0 on GOES-19 passes only | 61 passes: 0.481 vs 0.101, [+0.338, +0.420] ✅ |
| 7 | Beats model v1's recipe retrained on the same data: F1 difference, interval above 0. | — (B04) | interval > 0 | 0.749 vs 0.570, [+0.156, +0.208] ✅ |

Source: `whole_val_r3.json`. Cross-fitted validation F1 (threshold rule tuned on odd months, applied to even and
vice versa): 0.750 (day 0.705, night 0.812), so the frozen threshold does not flatter the validation number.

## What to expect (written before looking)

- **Validation is optimistic.** About 40 experiments were compared on the same 393 validation passes; the winner's
  validation score is biased upward by that selection. The test is the first unbiased number.
- **The test is all GOES-19.** On the 61 GOES-19 validation passes E13 scored 0.48 (on the 332 GOES-16 passes: 0.757), mostly because
  autumn 2025 had fewer and weaker fires (`diag_goes19.json`). The test covers full fire seasons on GOES-19, so its
  F1 should land between those two; a drop from 0.75 is expected and is not by itself a failure.
- **Precision** on GOES-19 validation was 0.76; criterion 4 is the one most at risk.

## Openings

At most 3 (rule 1). This is opening 1, logged in `test_openings.md` before any score is read. If a criterion fails,
the report says so plainly; the model and threshold are not changed to make it pass.
