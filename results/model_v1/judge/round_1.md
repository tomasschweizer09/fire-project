# Judge report, round 1 (stage 1.4)

Independent judge with fresh context. Read: `src/fires/modeling.py`, `scoring.py`, `events.py`,
`pipeline/s1_4_experiments.py`, `results/model_v1/experiments.*`, and steps 1.1–1.3 for context. Checks run
on the training months only (Jan, Aug, Sep) with `load("train")` and the saved OOF files. The test side was not loaded.

**Bottom line.** The random forest's lead over NOAA on the training months is real, but smaller than the
table says, and it comes almost entirely from **night**. With honest threshold choice, the CV F1 drops from
0.42 to about **0.35**. With realistic weighting of fire-free tiles, it drops further, to about 0.31–0.38. By
day, at the same number of alarms, RF is **not better** than NOAA (F1 0.27 vs 0.32).

## Scores

| Criterion | Score | Why |
|---|---|---|
| Leakage | 4 | No test rows, test months or label-derived features reach training. CV purging works, but it uses the direct 50 km / 14 d distance, not the chained events used by the split. In the Aug fold, 57 of 534 validation fire pixels belong to 3 events that also have pixels in the fit set. |
| Scoring correctness | 4 | My own 3×3 implementation reproduces R1-02 and NOAA exactly. Models and NOAA go through the same `metrics_at`. However, pooled precision is not representative of a whole scene, because tile kinds are sampled at different rates (see C1). |
| Test discipline | 5 | No code in stage 1.4 loads `test`. Nothing was chosen on test. |
| Honesty of claims | 3 | The pooled-OOF threshold is optimistic by about 0.08 F1. The per-month F1 values hide that the Jan threshold fails. The required bootstrap (rule 5) is coded but never run or reported. The day/night split of the gain is not stated. |
| Experiment quality | 3 | Comparing 4 model types is sensible. But the boosters are untuned (one setting each, one seed), and the main open questions (sza/vza dependence, label_near target, day/night models) are not tested yet. One round is not enough to pick a model with confidence. |
| Clarity for the owner | 3 | `experiments.md` is a bare table: it doesn't say what the threshold means, why F1 is on training months, or that NOAA's 0.27 here differs from its 0.17 on test. There is no LOG.md entry for round 1. The `purged_tiles` column shows `np.int32(...)` noise. |

## Independent recomputation

- **R1-02 at threshold 0.28391**, using my own dict-based 3×3 rule built from `label` only (not `label_near`):
  918 alarms, 547 correct, 482 of 1,463 fire pixels found. P 0.596, R 0.329, **F1 0.4243**. This matches
  `experiments.csv` exactly.
- **NOAA (R1-00)**: 249 alarms, 195 correct. P 0.783, R 0.163, **F1 0.2703**. Matches.
- **Bootstrap over overpasses** (2,000 resamples, threshold fixed), RF − NOAA: all pixels **+0.15 [0.08, 0.23]**;
  night **+0.34 [0.28, 0.40]**. These intervals leave out threshold-choice uncertainty.

## Key findings

**C1. Tile sampling flatters the model's precision relative to NOAA.** Each overpass gets ≤12 fire tiles, ≤3
`fdc_only` tiles and 4 random tiles (`s1_1_build_dataset.py:32-35, 137-145`). Random tiles are, by definition,
tiles where NOAA had **zero** alarms. So NOAA's false alarms are fully listed (fdc_only), while the model's
false alarms in quiet areas are seen through only about 4 tiles per overpass. RF's false alarms on random
tiles: 48, all by day; NOAA's: 0. If each random tile stands for w similar unseen tiles:

| w | RF F1 at 0.284 | RF F1, threshold re-tuned | NOAA F1 |
|---|---|---|---|
| 1 (as reported) | 0.42 | 0.42 | 0.27 |
| 5 | 0.40 | 0.40 | 0.27 |
| 10 | 0.36 | 0.38 | 0.27 |
| 20 | 0.31 | 0.34 | 0.27 |

The lead survives, but it shrinks. A 64×64 tile is about 190 km across, so w ≈ 5–20 is plausible.

**C2. Threshold optimism.** I chose the threshold on two months' OOF and scored the third:

| Held-out month | Threshold | Alarms | P | R | F1 |
|---|---|---|---|---|---|
| Jan | 0.226 | 969 | 0.20 | 0.53 | 0.29 |
| Aug | 0.309 | 212 | 0.81 | 0.28 | 0.41 |
| Sep | 0.290 | 267 | 0.69 | 0.26 | 0.38 |

Pooled: **F1 0.35** (P 0.38, R 0.32), compared with 0.42 reported. Jan's score distribution differs: a threshold
learned on Aug+Sep floods Jan with false alarms. This is the most likely failure mode on Feb/Oct test.

**C3. At NOAA's operating point (249 alarms), RF ≈ NOAA overall** (F1 0.28 vs 0.27; P 0.83 vs 0.78). By day,
RF is worse (0.27 vs 0.32). At night, RF is much better (0.31 vs 0.15; 89 vs 30 alarms). Most of the headline
gain comes from RF making more alarms, plus night.

**C4. Night F1 0.49 looks genuine.** None of RF's 273 night alarms fall on random tiles. Its 85 false night
alarms are on fdc_only tiles (51) and fire tiles (34). NOAA fires only 30 times at night.

## Bugs and contradictions

1. `modeling.py:59-68`: CV purge uses the direct distance from validation fire pixels, not the chained events
   (`events.event_ids`) used by the split. The prompt says "same rule as the split". This leaks 57 Aug-fold
   validation fire pixels (3 events) and 3 Sep-fold pixels.
2. `modeling.py:168` + `s1_4_experiments.py`: the threshold is chosen on the same pooled OOF that is reported
   (C2). The per-month F1 (`modeling.py:172-174`) uses the pooled threshold, which hides the Jan problem.
3. `modeling.py:187` `bootstrap_diff` is never called. Rule 5 is not met in the outputs.
4. `modeling.py:71-81` + `features`: training target is `label` (the exact pixel), and its 8 neighbours
   (`label_near`) are kept as forced negatives. Scoring, however, counts alarms on those neighbours as correct.
   So the target and the metric disagree. This isn't a leak, but it likely costs recall and makes probabilities
   jumpy.
5. `modeling.py:149-151` (`metrics_at`): day/night subsets are scored with `neighbour_max` on the subset only,
   so a tile split by the day/night line (`night` = per-pixel sza > 90) loses neighbours across the line. This
   is minor and the same for every method.
6. `modeling.py:126-143` `tolerant_ap`: thresholds only cover the top 10% of scores, so it's a truncated AP.
   The table calls it "area under the PR curve" without that caveat.
7. `scoring.py:258` `best_threshold` searches only the top 1% of scores (≤ about 19.9k alarms). That's fine
   here, but it's a silent limit worth a comment.
8. `modeling.py:60` docstring says the function yields 3 values; it yields 4. `experiments.csv` `purged_tiles`
   stores `np.int32(..)` reprs.
9. `scoring.py` / dataset: precision uses `label_near` computed on the full image (fires just outside a tile
   count), while recall only sees alarms inside tiles. The asymmetry is identical for all methods; just document it.
10. `src/fires/modeling.py` has an uncommitted change (CatBoost `allow_writing_files=False`). Commit it so the
    run can be reproduced.

## Prioritised fixes and next experiments

1. **Honest threshold:** report CV F1 with the threshold chosen on the other two months (nested, as in C2),
   next to the pooled one. Use the nested number to compare models. Keep the pooled threshold only for the
   final frozen model.
2. **Run and report the bootstrap** RF vs NOAA (all / day / night) in `experiments.md` and the final README.
3. **Purge by chained events** in `cv_folds`: drop fit tiles that hold any pixel of an event that has pixels in
   the validation month. Re-run R1-02 and confirm the number barely moves.
4. **Tile-weighted precision:** in s1_1, save the number of candidate quiet / fdc_only / fire tiles per
   overpass. Report precision and F1 weighted by inverse sampling rate (or at least false alarms per random
   tile per overpass) for both the model and NOAA. Until then, state C1 as a known limit.
5. **Fix the Jan problem:** check the score distribution per month (Jan = summer; hot ground by day). Try
   separate day/night models or thresholds (a candidate idea already). Check whether day false alarms on random
   tiles come from hot bare ground.
6. **Target = `label_near`** (or drop the 8 neighbours from the training negatives): one controlled change vs
   R1-02.
7. **Feature ablation without `vza`** (a proxy for latitude/location), and without `vza` + `sza`, to see whether
   RF learns place instead of fire signal.
8. **Report the day result honestly:** RF does not beat NOAA by day at equal alarms. State that the gain is a
   night gain.
9. **Fair booster settings:** HistGB with `class_weight="balanced"` / early stopping, and CatBoost depth 4–8.
   Use 2–3 seeds for RF to show the spread, so "RF best" isn't one draw.
10. **Owner clarity:** add a short README in `results/model_v1/` (what the threshold is; why train NOAA 0.27 ≠
    test 0.17; what purging is) and the round-1 LOG.md entry with ✅/❌ targets.
