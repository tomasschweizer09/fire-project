# Stage 1.4: train, test and iterate a fire model (with a judge loop)

Reusable for Stage 2 (bigger data): change the data paths and the round limit, keep the rules.

## Mission

Train a first real fire-detection model on dataset v1 (GOES-19 pixel features, VIIRS labels), compare a few
model types and set-ups honestly, and end with **one basic, correct model** that is scored once on the test set
against the baselines of step 1.3. "Correct" matters more than "best": no leaks, no luck dressed up as skill.

## Inputs (fixed, don't change in this stage)

- Data: `C:\fires-data\dataset_v1\dataset_v1.parquet` (`results/dataset_v1/README.md`).
- Split: `results/split_v1/tiles.csv`. Train = Jan, Aug, Sep 2026; test = Feb, Oct 2026.
- Scoring: `src/fires/scoring.py` (3×3 tolerance). Baselines to beat (`results/baselines_v1/README.md`):
  NOAA FDC F1 0.17 (precision 0.65, recall 0.10; night 0 of 215 found), threshold rule F1 0.06.

## Rules

1. **The test set is locked.** All choices (model type, settings, features, threshold) are made with
   cross-validation on the training months only. The test set is opened **at most 3 times in this stage**;
   every opening is logged in `results/model_v1/test_openings.md` with its date, what was scored and why.
   Never pick between models by test score; the test only confirms a choice already made.
2. **Cross-validation by month, with purging.** Folds = Jan, Aug, Sep. When a month is the validation fold,
   training tiles within 50 km and 14 days of its fire pixels are removed (same rule as the split), so a fire
   is never on both sides inside the CV either.
3. **One scoring method for all**: `fires.scoring`, 3×3 tolerance. The alarm threshold is chosen on pooled
   out-of-fold predictions (best F1), then frozen.
4. **Every experiment is recorded** (`results/model_v1/experiments.csv`): id, what changed and why, CV
   precision / recall / F1 (all, day, night), CV PR-AUC, recall on large fires (≥ 50 MW), run time. Failed or
   worse experiments stay in the table.
5. **Uncertainty**: compare with NOAA by a bootstrap over overpasses (resample whole overpasses, 2,000 times);
   report the 95% interval of the F1 difference.
6. Laptop only: < 3 GB RAM, each experiment < 10 minutes. Negatives may be subsampled for training (state how).

## Candidate ideas (pick by expected value; not all must run)

- Models: logistic regression (simple reference), random forest, gradient boosting (sklearn HistGB), CatBoost.
- Set-up: separate day / night models or `sza` as a feature; class weights vs negative subsampling;
  hard negatives (NOAA-only tiles, pixels next to fires); label = VIIRS pixel vs "fire within 1 pixel".
- Features: only those already in the dataset (new bands and time history are Stage 2).

## Judge loop

After each round, start a **judge subagent with fresh context** that wrote none of the code. Give it this
prompt, the file paths, and nothing of the reasoning. It must:

1. Score 1–5 on:
   - **Leakage**: can anything from the test months, or from the validation month inside CV, reach training?
     (read the code, not just the README)
   - **Scoring correctness**: is the 3×3 scoring right and identical for models and baselines? Recompute at
     least one reported number independently.
   - **Test discipline**: was the test opened only as logged, and never used to choose?
   - **Honesty of claims**: does every claim match the numbers, with uncertainty? Are failures reported?
   - **Experiment quality**: were the experiments sensible, controlled (one change at a time) and enough
     to support the final choice?
   - **Clarity for the owner** (basic Python and ML, new to satellites): can they follow what was done and why?
2. List bugs and contradictions with file and line.
3. Give a prioritised list of concrete fixes / next experiments.
4. Save to `results/model_v1/judge/round_N.md`.

Fix what the judge found, run the next round, judge again. **Stop** when every criterion is ≥ 4 and the final
model has been scored on the test set, or after **3 rounds** (then list open issues in the final README).

## Deliverables

- `results/model_v1/README.md`: final model, how it was chosen, CV table, test scores vs baselines with the
  bootstrap interval, day/night, by fire size, feature importance, honest limits, what to try in Stage 2.
- `LOG.md` entry and scorecard row 1.4; `CLAUDE.md` status. A local git commit per round (no push).
