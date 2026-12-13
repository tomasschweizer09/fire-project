# Stage 2.5–2.6: model v2 with a judge loop (rules first)

Written 2026-12-13, before dataset v2 existed. Based on `prompts/stage1_4_model_prompt.md`; the rules are the same
idea, scaled up. Plan and success criteria: `research/12_stage2_plan.md`.

## Mission

Train model v2 on dataset v2 (GOES-16/19 cubes 2019–2026, VIIRS labels, whole-image scoring) and end with **one
correct model** that is scored on the locked test set against NOAA's product and model v1's recipe. "Correct"
beats "best": no leaks, no luck dressed up as skill, every failure reported.

## Inputs (fixed in this stage)

- Tables: `C:\fires-data\stage2\tables\<pass_id>.parquet` (`pipeline/s2_4_tables.py`), one per pass. Each row is a
  pixel with a weight `w` so that the table stands for the whole observed image.
- Split: `results/dataset_v2/passes_selected.csv` (`split` = train / val / test / corrientes).
  The Corrientes box is masked out of training passes between 2021-12-18 and 2022-03-30; Corrientes passes are
  scored only inside the box, as part of the test.
- Scoring: `src/fires/scoring2.py` (3×3 tolerance, weighted precision, per-fire detection). Same code for every
  method, baselines included.
- Features: `src/fires/features2.py` (groups base, bands, context, time, noaa). No lat/lon or view angle as
  inputs (they mostly say *where* a pixel is, which invites memorising places).

## Rules

1. **The test set is locked.** All choices (model type, features, settings, threshold, day/night handling) are
   made on the validation split (2024-01-15 .. 2025-06-30) or by cross-validation by year inside train.
   The test (and the Corrientes passes) is opened **at most 3 times**; every opening is logged in
   `results/model_v2/test_openings.md` (date, what, why). The test only confirms a choice already made.
2. **Success criteria are those of `research/12_stage2_plan.md`** and are copied into
   `results/model_v2/test_plan.md` and committed **before** the first test opening.
3. **Baselines on the same tables:** NOAA FDC (best code set chosen on validation: strict 10/11/30/31 or all
   fire codes), and model v1's recipe (random forest on the `base` features, NOAA by day) retrained on the
   new train split.
4. **Every experiment is recorded** in `results/model_v2/experiments.csv`: id, what changed and why, validation
   precision / recall / F1 (all, day, night), per-fire recall, large-fire recall, threshold, run time.
   Failed or worse experiments stay in the table. Change one thing at a time where possible.
5. **Thresholds** are chosen on validation (best F1, or as stated per experiment) and frozen before testing.
   If a separate day and night threshold is used, both come from validation.
6. **Uncertainty:** every "better than" claim gets a bootstrap 95% interval, resampling whole days
   (2,000 draws, threshold fixed).
7. **Laptop:** < 5 GB RAM per process; each experiment < 30 minutes. Training may subsample rows, but must keep
   the weights consistent (state how).
8. **Check the shortcut:** the weighted tables must give the same scores as true whole images. Check on at least
   5 validation passes by scoring every pixel (step 2.4 check); report the difference.

## Candidate ideas (pick by expected value)

- Feature groups added one at a time to `base`: `time`, `bands`, `context`, `noaa`.
- Models: random forest (v1 recipe), LightGBM (gradient boosting), with class/row weights.
- Day/night: one model with `sza`, vs separate thresholds, vs separate models.
- Hard negatives: more weight on NOAA-only alarms and hot non-fire pixels.

## Judge loop

After each round, start a **judge subagent with fresh context** that wrote none of the code. Give it this file,
the plan, the file paths, and nothing of the reasoning. It must:

1. Score 1–5 on:
   - **Labels and data validity**: are the orbit/time mask, ignore rules and weights right? (read the code)
   - **Leakage**: can anything from validation/test (or the Corrientes window) reach training?
   - **Scoring correctness**: is scoring identical for models and baselines? Recompute at least one number.
   - **Test discipline**: test opened only as logged, never used to choose?
   - **Honesty of claims**: do claims match numbers, with intervals? Failures reported?
   - **Experiment quality**: sensible, controlled, enough to support the choice?
   - **Clarity for the owner** (basic Python and ML, new to satellites).
2. List bugs and contradictions with file and line.
3. Give a prioritised list of fixes / next experiments.
4. Save to `results/model_v2/judge/round_N.md`.

Fix, run the next round, judge again. **Stop** when every criterion is ≥ 4 and the final model has been scored
on the test, or after **3 rounds** (then list open issues in the final README).

## Deliverables

- `results/model_v2/README.md` (model card): final model, how chosen, validation table, test vs baselines with
  intervals, by day/night, region, fire size, satellite (GOES-16 vs 19), feature importance, honest limits.
- `LOG.md` entry and scorecard; `CLAUDE.md` status. A git commit per round, pushed (owner approved 2026-12-13).
