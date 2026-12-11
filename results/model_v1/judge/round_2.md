# Judge report, round 2 (stage 1.4)

Independent judge with fresh context. Read: `prompts/stage1_4_model_prompt.md`, `judge/round_1.md`,
`src/fires/modeling.py`, `scoring.py`, `events.py`, `pipeline/s1_4_experiments.py`, `pipeline/s1_4_test.py`,
`results/model_v1/experiments.*`, and the split and baseline READMEs. All checks used the training months only
(Jan, Aug, Sep). The test set was not loaded, and `s1_4_test.py` was not run.

**Bottom line.** The hybrid's honest CV result is **correct**: I reproduced it exactly with my own code. The
lead over NOAA is consistent across all three months and is not a seed or threshold artefact. Selection optimism
is small. `s1_4_test.py` is correct as written. **GO** for one test opening of R3-01, after two small changes to
the test script (5 minutes; recommended, not blocking).

## Scores

| Criterion | Score | Why |
|---|---|---|
| Leakage | 4 | Event-chained purge now works (`modeling.py:66-76`). One second-order shortcut remains: the "honest" threshold for month m is chosen on the other months' OOF scores, and those scores come from models that were trained with month m (`modeling.py:234-238`). |
| Scoring correctness | 5 | I reproduced R3-01 exactly (F1, P, R, alarms, per month, bootstrap). The NOAA-top-score trick in `choose` is correct. Models and NOAA go through the same `metrics_at`. |
| Test discipline | 5 | Nothing in stage 1.4 loads `test` except `s1_4_test.py`, which has not been run. There is no `test_openings.md`. Nothing was chosen on test. |
| Honesty of claims | 4 | Honest thresholds are used, the bootstrap is reported, and failed runs (R2-06, R2-08, R2-02) stay in the table. There are a few overclaims (see bugs 3–5). The bootstrap leaves out threshold uncertainty and the fact that there are only 3 months. |
| Experiment quality | 4 | Changes are made one at a time. The table has seeds, ablations, day/night variants, fairer boosters, and the hybrid with 3 seeds. Missing: hard-negative tiles (`hard_tiles` exists but was never run) and a check of the per-month score distribution. |
| Clarity for the owner | 3 | `experiments.md` now explains how to read it, but its table has 16 columns. There is still no `results/model_v1/README.md` and no LOG.md entry for stage 1.4 (round-1 fix 10). The hybrid's day column reads "+0.00 [+0.00, +0.00]" with no note that this is true by construction. |

## Status of round-1 items

| Round-1 item | Status |
|---|---|
| Bug 1 / fix 3: purge by chained events | **Fixed** (`modeling.py:66-76`; purged tiles Jan 0, Aug 31, Sep 29). |
| Bug 2 / fix 1: honest threshold | **Fixed** (`modeling.py:233-238`; the per-month F1 now uses the honest alarms). |
| Bug 3 / fix 2: run the bootstrap | **Fixed** (all / day / night in the table). |
| Bug 4 / fix 6: label_near target | **Tested** (R2-03: worse, 0.29). |
| Bug 5: day/night subset neighbours | Documented (`modeling.py:161-162`). |
| Bug 6: truncated AP | Documented (docstring and md). |
| Bug 7: `best_threshold` searches the top 1% only | Documented (`scoring.py:44-46`). |
| Bug 8: docstring, `np.int32` noise | **Fixed**. |
| Bug 9: label_near uses the full image, recall uses tiles only | **Not done** (not documented in `scoring.py`). |
| Bug 10: uncommitted change | **Fixed** (working tree clean). |
| Fix 4: tile-weighted precision | **Partly done**: fixed w = 10 F1 plus the count of alarms on random tiles. Candidate-tile counts were not saved. |
| Fix 5: Jan problem | **Partly done**: the hybrid fixes Jan (0.47), but the per-month score distribution was not examined. |
| Fix 7: vza / vza+sza ablation | **Done** (R2-04, R2-05). |
| Fix 8: say the gain is a night gain | Only in the table and in the hybrid's design; no prose. |
| Fix 9: fair boosters, seeds | **Done** (R2-01/02, R2-09/10). |
| Fix 10: README + LOG entry | **Not done**. |

## Independent recomputation (my own code; R3-01 OOF; training months only)

I wrote my own dict-based 3×3 neighbour lookup and my own threshold search. At night the alarm is
(score > t) OR NOAA; by day it is NOAA. The night t for each month is chosen on the other two months' night
pixels.

| | Mine | experiments.csv |
|---|---|---|
| Night thresholds Jan / Aug / Sep (pooled) | 0.221 / 0.212 / 0.251 (0.2475) | pooled 0.24749 |
| Hybrid all: F1, P, R, alarms | **0.3888**, 0.645, 0.278, 657 | 0.3888, 0.645, 0.278, 657 |
| Night F1 / day F1 | 0.502 / 0.3175 (= NOAA) | 0.502 / 0.3175 |
| F1 Jan / Aug / Sep | 0.47 / 0.35 / 0.36 | 0.47 / 0.35 / 0.36 |
| Alarms on random tiles | 30 | 30 |
| NOAA all | F1 0.2703 (249 alarms) | 0.27 |
| Bootstrap hybrid − NOAA, by overpass (seed 123) | +0.12 [+0.057, +0.213] | +0.12 [+0.06, +0.21] |
| Same, resampling **days** (32 clusters) | +0.12 [+0.061, +0.214] | — |

Further checks:

- **Exhaustive threshold search** (every distinct score instead of a 200-point grid): F1 0.391. The grid costs
  nothing.
- **Per month, hybrid − NOAA:** Jan +0.10, Aug +0.12, Sep +0.11. All three months are positive, which is the
  strongest evidence here.
- **Threshold sensitivity** (night, pooled OOF, union): the curve is flat. Night F1 is 0.49 / 0.52 / 0.53 /
  0.50 / 0.51 at t = 0.18 / 0.22 / 0.247 / 0.27 / 0.30.
- **R3-01 OOF is byte-identical to R2-04** (the `hybrid` flag only changes alarm-making), as it should be.
- **NOAA-top-score trick** (`modeling.py:212-217`): correct. NOAA night pixels get max + 1, so they are alarms at
  every candidate t. If they are more than 0.001% of night pixels, the top grid point equals max + 1 and is
  skipped (k = 0), which is harmless. `apply_threshold` ignores the day threshold (`inf`) for the hybrid, so the
  `inf` stored in the csv is harmless.

## Selection optimism and "is the hybrid overfit to CV?"

There is low risk from selection:

- The day half is NOAA unchanged, with nothing fitted.
- The night half has one fitted threshold, and the F1 curve around it is flat.
- Three seeds give 0.39 / 0.39 / 0.39.
- The design choice (models lose by day, win at night) is backed by every RF and CatBoost run: night diff
  +0.25 to +0.36 with intervals above 0, day diff ≤ 0. One bit of design chosen on strong evidence is not much
  of a garden of forking paths.
- Picking R2-04 (no vza) as the night model was chosen on noise (0.51 vs 0.47–0.48 across seeds), but it costs
  at most about 0.02.

I estimate optimism at about 0.01–0.03 F1. The bigger risk is **shift**: NOAA scores 0.27 on train but 0.17 on
test, and NOAA found 0 of 215 night fire pixels on test. So on test, the hybrid's night part is the forest
alone. Expect test F1 below 0.39.

## Bugs and contradictions

1. `modeling.py:234-238`: the honest threshold is not fully nested. The other months' OOF scores come from
   models trained with month m. This is minor and the same for every experiment. Say so in the README.
2. `modeling.py:269-288` / `s1_4_experiments.py:110-111`: the bootstrap holds the threshold fixed and resamples
   overpasses (36, or 32 days, all from 3 months). "If the interval is all above 0, the model is better beyond
   chance" overstates it. Add "given this threshold and these 3 months".
3. `s1_4_experiments.py:59`: "best night model in round 2" is within seed noise (R2-04 0.51 vs R1-02 seeds
   0.47–0.48). Say "one of the best".
4. `s1_4_experiments.py:95-97`: for hybrids the day column prints "+0.00 [+0.00, +0.00]". Print "= NOAA (by
   design)".
5. Not stated anywhere: whole-image models have fragile honest F1 across seeds (R1-02 0.32 vs R2-02 0.25 with
   the same pooled 0.42; Jan 0.16). This is a real finding for the README, and part of why the hybrid is the
   safer choice.
6. `s1_4_test.py:45` vs `:54-58`: results are written to `test_<id>.json` **before** the opening is logged. A
   crash or Ctrl-C between them leaves an unlogged opening. Log a "started" line first.
7. `s1_4_test.py:63`: `why` is optional (it defaults to ""). Make it required.
8. `s1_4_test.py:45`: `json.dumps` writes `Infinity` for the day threshold, which is not valid JSON. Store
   `None`, or a string.
9. `scoring.py`: round-1 bug 9 (label_near uses the full image, recall uses tiles only) is still undocumented.

## Review of `pipeline/s1_4_test.py` (before running)

- **Training:** `fit_predict(train, arange(len(train)), …)` uses every kept training row of all 3 months, with
  the same config and seed as R3-01 and the same negative subsampling. Test tiles were already purged by the
  split. ✅
- **Thresholds:** it reads `threshold = inf` and `threshold_night = 0.2475` from the csv, which is the pooled CV
  value. That matches the prompt ("frozen"). ✅
- **2-month vs 3-month calibration:** the honest CV already applies thresholds learned from other fold models'
  scores, and still gets 0.39. The night F1 curve is flat between 0.18 and 0.30, and the negative rate is the
  same. So the risk is low. Optional, more exact alternative: average the three fold models' test scores, which
  matches the threshold's calibration exactly. Decide **before** opening, not after.
- **Scoring:** `metrics_at(test, ·)` and `compare_noaa(test, ·)` are the same functions as in CV. ✅
- **Opening limit:** it counts `\n## Opening ` in the log and refuses at 3. ✅ The limit relies on the file, so
  commit the log right after the run.
- **Memory:** train (2.0M rows) plus test, about 1 GB. Fine on 8 GB.

## Verdict: **GO** for opening the test with `s1_4_test.py R3-01`

Must-fix before running: **none blocking**. Strongly recommended (5 minutes):

1. Write the log entry (date, id, thresholds, why) **before** scoring, then append the results (bug 6). Make
   `why` required (bug 7).
2. Add a sanity assert: NOAA test F1 must equal the step-1.3 value 0.1725 (`results/baselines_v1/scores.csv`).
   This is already-public information, and it proves the same rows and scoring are used.
3. Pre-register in the log what counts as success (for example: hybrid − NOAA interval above 0; night recall
   > 0), so the result can't be reinterpreted afterwards.

## Further fixes (prioritised)

1. Write `results/model_v1/README.md` and the LOG.md stage 1.4 entry. Clarity is the only criterion below 4.
2. In the README, state that the whole gain is at night and that by day the hybrid is NOAA (bugs 4 and 5).
3. Soften the bootstrap and "best night model" wording (bugs 2 and 3), and note the non-nested threshold
   (bug 1).
4. Fix the JSON `Infinity` (bug 8). Record the git commit hash in each opening.
5. Document the label_near asymmetry in `scoring.py` (round-1 bug 9).
6. Next round or Stage 2: run `hard_tiles=True` (fdc_only tiles as hard negatives), since the code already
   exists.
7. Save candidate-tile counts per overpass in s1_1, so tile weights replace the fixed w = 10.
8. Plot the night score distribution per month (Jan vs Aug/Sep), to understand the threshold shift that sank
   R2-02 and R2-06.
