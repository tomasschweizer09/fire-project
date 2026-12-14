# Judge report: step 2.5, round 1

Judge: independent agent with fresh context, 2026-12-14. I wrote none of the code. I read the rules
(`prompts/stage2_model_prompt.md`), the plan (`research/12_stage2_plan.md`), `results/model_v2/README.md`,
`experiments.csv`, `kaggle_run_r1.log`, `results/baselines_v2/README.md` and the code listed in the task. I recomputed
numbers on this laptop from the round 1 Kaggle predictions (`C:/fires-data/kaggle/out_r1/out/model_v2/preds/`).
**The test and Corrientes splits were not loaded.** Scripts: `C:/Users/nicoy/AppData/Local/Temp/claude/s/140160765099/scratchpad/judge/recompute.py`
and `hybrid.py` (scratch, not part of the repo).

## Scores

| Criterion | Score | Short reason |
|---|---|---|
| Labels and data validity | **4** | Orbit/time mask, ignore rule and importance weights are coherent and unbiased. Two weak points: (a) the training target (`label`) treats the 8 neighbours of a fire as non-fire, but scoring counts alarms on them as correct (`label_near`). (b) The Corrientes mask has no 50 km spatial buffer, although the plan asks for one (this matters for the test, not round 1). |
| Leakage | **4** | Nothing from validation, test or Corrientes reaches training. Splits are by date with gaps of 16–17 days, thresholds are cross-fitted, and the run loaded train and val only. The deductions are the missing 50 km Corrientes buffer and the fact that 14 variants were picked on the same validation set (a mild selection effect, see Honesty). |
| Scoring correctness | **4** | The same `Scorer` code scores every method, and my recomputation matches to 4 decimals (below). Open issue: rule 8 (the shortcut check) has not been repeated for a trained model. My numbers show it matters: **93% of E05's false-alarm weight comes from 555 sampled rows (97% at night, from 171 rows)**. |
| Test discipline | **5** | No test pass was read. `test_openings.md` and `test_plan.md` do not exist yet, which is correct at this point. Targets R1–R5 were committed in `a969701` before the run commit `cae6ddb`. |
| Honesty of claims | **4** | The R2 failure is reported plainly and intervals accompany the main claims. Several smaller statements are wrong or lack an interval (bugs 1–4 below). Calling E05dn "best" is a choice made after seeing the results, and nothing corrects for the 14 variants compared. |
| Experiment quality | **3** | Adding one input group at a time (R5) was well done. But there is only one seed and no tuning of LightGBM. Model type and inputs are mixed up: no random forest was trained on the new inputs. B04 trains on 1.5 M rows while LightGBM trains on 10.8 M. The night thresholds sit where the scores saturate. E06 and E07 have the same input set, yet their big-fire detection differs by 0.10, so the noise is far larger than the "~0.01" the README states. |
| Clarity for the owner | **4** | The README is clear and in plain language, the targets come before the results, and there is a "what it says" section. Missing: a `LOG.md` entry for round 1, and a sentence on why the night thresholds are about 0.998. One run-time figure is wrong. |

None of the criteria is at 4 or above yet in the sense the loop requires: experiment quality is 3. Continue to round 2.

## Independent recomputation

I loaded validation with `modeling2.load("val", ...)`: 5,757,991 rows, 393 passes, 88,794 fire pixels. These counts
equal the Kaggle log. `preds/index.parquet` matches row by row (pass_id, row, col, label): **alignment OK**.

| Number | Reported | Recomputed | Match |
|---|---|---|---|
| B04 F1 all / day / night | 0.5597 / 0.4661 / 0.6650 | 0.5597 / 0.4661 / 0.6650 | yes |
| E05 F1 all / day / night, P, R | 0.5749 / 0.5631 / 0.5895, 0.5757, 0.5741 | identical | yes |
| E05 threshold (all val) | 0.67592 | 0.67592 | yes |
| E05dn F1 all / day / night | 0.5832 / 0.5705 / 0.6143 | 0.5832 / 0.5705 / 0.6143 | yes |
| E05dn thresholds | day 0.3883, night 0.9984 | same | yes |
| E05dn big-fire recall | 0.9024 | 0.9022 | yes (rounding / float order) |
| E05 − B04 interval | [−0.015, +0.044] | [−0.0147, +0.0440] | yes |
| E05dn − B04 interval | [−0.016, +0.065] | [−0.0160, +0.0655] | yes |
| E05 day − NOAA all codes | [+0.034, +0.083] | [+0.0342, +0.0832] | yes |

Extra numbers I computed (validation only):

- **Night, E05dn − B04: [−0.093, −0.012].** The README's statement that "at night the forest is still better" is
  therefore backed by an interval, but the README does not give that interval.
- **Thresholds per half (E05):** "all" 0.726 (odd months) vs 0.841 (even); day 0.29 vs 0.41; night 0.9984 vs
  0.999998. The night F1 of the halves is 0.70 vs 0.55. The night thresholds sit in the saturated tail of the
  sigmoid, where 16,655 night rows (1.1%) score above 0.998.
- **Where false alarms come from (E05, threshold 0.5 on the cross-fitted alarms):** 47,681 alarm rows. Their
  false-alarm weight is 32,914, and 30,455 of it (93%) comes from only 555 rows with w > 1 (sampled pixels, w up
  to 250). At night it is 20,055 of 20,670 from 171 rows. **The models' precision therefore rests on a few hundred
  sampled pixels.** That is unbiased, but noisy, and rule 8 was never checked for this case.
- **GOES-19 part of validation (from 2025-04-07; 61 passes, 2,847 fire pixels, autumn, few fires).** F1 all:
  E05 0.231, B04 0.166, NOAA strict 0.101, NOAA all codes 0.162. Day: E05 0.287 vs NOAA all codes 0.218. On
  GOES-16 the scores are E05 0.590, B04 0.574, NOAA strict 0.388. Every method scores much lower on the GOES-19
  months. That is partly season, but it is an early warning for test criterion 6. These are point estimates
  without intervals; I did not bootstrap them.
- Pass-level `day` flag vs per-pixel sun angle: 0 rows disagree (B04 uses `sza >= 90`, scoring uses `day`; they are
  consistent here).
- Big fires (cluster FRP ≥ 50 MW): 5,043 of 36,084 fire clusters in validation (3,952 by day), so the big-fire
  figures rest on plenty of fires.
- **A cheap idea, tested post hoc (it is NOT a result to claim):** E05 scores for day passes, B04 scores for night
  passes, with separate cross-fitted day and night thresholds. This gives F1 all **0.614** (day 0.575, night 0.691,
  P 0.677, R 0.561, big fires 0.891), and the interval vs B04 is **[+0.022, +0.089]**. I chose this after seeing
  round 1, so it must be registered as a round 2 experiment with targets written before the run. Even so, it
  shows a likely route to R2 and to test criterion 7.

## Bugs and contradictions

1. `results/model_v2/README.md:69`: "mainly through precision (0.80 vs ~0.58)". 0.80 is B04's *overall*
   precision. At night B04 has 0.745, E05 0.515 and E05dn 0.675 (`experiments.csv`). Night recall also differs
   (B04 0.60, E05 0.69, E05dn 0.56). The sentence should give the night numbers and the night interval
   [−0.093, −0.012].
2. `results/model_v2/README.md:36` and `docs/how_it_works.html:586`: "3 h 10 min". The log ends at 4,141 s, which
   is **69 min** of kernel time (queue time, if included, should be called queue time).
3. `results/model_v2/README.md:66` ("Big-fire detection ... far above NOAA's") and `:62` (R4) have no interval.
   Rule 6 asks for one on every "better than" claim. `bootstrap_diff(..., metric="big_fire_recall")` already
   supports it.
4. `results/model_v2/README.md:77-79`: noise "~0.01". E06 and E07 have the same feature set, yet their fires found
   are 0.388 vs 0.297 and big fires 0.90 vs 0.80. Their thresholds are 0.51 vs 0.955. The noise in per-fire
   metrics, and in where the threshold lands, is about 10× larger than stated.
5. `results/model_v2/README.md:26` (R4 target "≥ 0.60, NOAA strict") vs plan criterion 5 ("≥ NOAA's"). The bar
   picks the weaker NOAA variant. The README does report 0.76 as well, but the test plan must say which NOAA
   variant criterion 5 uses. This has to be fixed in `test_plan.md` before the test.
6. `src/fires/modeling2.py:19-20` and `pipeline/s2_3_select.py:34-36`: the Corrientes training mask is the bare
   box, with no 50 km spatial buffer, while `research/12_stage2_plan.md:78` asks for a "14-day / 50 km buffer". Fires
   just outside the box in the 31 masked training passes (Dec 18 – Jan 5, Mar 1 – Mar 30) can belong to the same
   events, and the 7×7 / 15×15 features of pixels at the box edge read pixels inside it. This affects the
   Corrientes part of the test only. Fix: widen the mask by about 0.5° (or check with `events.py`) before the test.
7. Train/score target mismatch. `pipeline/s2_4_tables.py:66-70` defines `label` (fire pixel) and `label_near`
   (3×3); `src/fires/modeling2.py:103` trains on `label` only, so the 8 neighbours of every fire are training
   negatives with w = 1. `src/fires/scoring2.py:68` counts alarms on those same neighbours as true positives. The
   model is pushed away from alarms that the metric rewards. This may be part of why LightGBM's precision trails.
8. `src/fires/scoring2.py:86-99` with LightGBM probabilities: the night thresholds are 0.9984 and 0.999998 (cross-fit
   halves), in the flat top of the sigmoid. Very small changes in calibration (another seed, GOES-19) move the
   alarm count a lot. Use the raw score (`model.predict(..., raw_score=True)`) or rank-based thresholds.
9. `src/fires/modeling2.py:104` with `load(rest_frac=0.3)`: training weights reach 250 / 0.3 ≈ 833 per row, and
   `min_sum_hessian_in_leaf` is the default 0.001 (seen in `E05.lgb.txt`). A few heavy rows can drive leaves.
   This is not wrong, but it was not studied.
10. `pipeline/s2_5_experiments.py:54` vs `:62`: B04 trains on a uniform 1.5 M-row subsample, LightGBM on all
    10.8 M rows. The "LightGBM vs forest" comparison (E01 vs B04) therefore also differs in data volume. This is
    not stated in the README.
11. `pipeline/s2_5_experiments.py:137` vs `:143-144`: the `seconds` column means different things. Plain rows
    include scoring and bootstraps; `dn` rows are training plus threshold search only. Minor.
12. `kaggle/kernel/run_job.py:16` clones HEAD without logging the commit hash, and `experiments.csv` has no commit
    column. A Kaggle result cannot be tied to exact code if a push lands between kernel push and run.
13. `results/baselines_v2/README.md` ("The check gets a harder test in step 2.5") and rule 8: the shortcut check
    for a trained model has not been done in round 1. Given the 555-row finding above, it is the most important
    open check.
14. `LOG.md` has no entry for step 2.5 round 1 (the convention asks for one per session; the scorecard still
    shows 2.4 as the latest).

No bug was found that changes a reported number. Cross-fitting in `honest_val` (`modeling2.py:77-86`) tunes on
one half and applies to the other, correctly. `_per_pass_fast` reproduces the intervals. The bootstrap resamples
whole days.

## Prioritised fixes and next experiments for round 2

Write the targets first, as in round 1. The order is by expected value toward the two bars: beat B04 overall with
an interval above 0, and beat NOAA by day.

**Fixes (before or alongside round 2)**

1. **Shortcut check with a trained model (rule 8).** Score E05 (and the chosen model) on ≥ 5 validation passes
   using every pixel of the image. Pick passes where E05 alarms on sampled pixels. Report the difference in
   precision. If it is large, rebuild the **validation** tables with a higher keep rate for non-candidate pixels
   (e.g. `P_REST` 0.004 → 0.02, or keep every pixel the model scores above a low cutoff). Precision now rests on
   a few hundred rows.
2. Correct README bugs 1–4. Add intervals for big-fire claims and the night comparison.
3. Log the git commit in the Kaggle run (`git rev-parse HEAD` in `run_job.py`, and a `commit` column in the CSV).
4. Add a 50 km (≈0.5°) buffer to the Corrientes training mask before any test opening (bug 6). This needs a
   retrain, so do it now rather than later.
5. Use raw LightGBM scores (log-odds) for threshold search, so thresholds don't sit at 0.998 (bug 8).
6. Add the `LOG.md` entry and scorecard line for round 1.

**Experiments (one change at a time, ≥ 3 seeds each for the candidates)**

1. **Seed noise:** E05 with seeds 0, 1, 2 (and B04 with 2 seeds). This gives the spread of F1 all/day/night and of
   big-fire recall. No winner should be declared below that spread.
2. **Day/night hybrid, registered properly:** E05 (LightGBM) by day plus B04 (forest) at night, separate
   cross-fitted thresholds. My post-hoc look gives 0.614, [+0.022, +0.089] vs B04. Pre-register it as the main
   candidate for R2.
3. **Random forest on E05's inputs** (same rows as B04). This separates "new inputs help" from "LightGBM vs
   forest", which round 1 mixes. It may give the best night model.
4. **LightGBM night fix:** a separate night model, or `neg_weight` < 1, or train on `label_near` / mark the
   fire-neighbour pixels as ignored (bug 7). Night precision is where B04 wins.
5. **LightGBM settings:** `min_sum_hessian_in_leaf` larger, fewer leaves, more rounds with early stopping chosen by
   leave-one-year-out CV inside train (not on validation). Use the same training rows as the forest for a fair
   comparison.
6. **Per-satellite report on validation** (GOES-16 vs GOES-19, with intervals) for the candidate model. It is an
   early read on test criterion 6. If GOES-19 looks much worse than NOAA, consider the plan's fallback (Apr–Jun
   2025 GOES-19 in training would take it away from validation, so decide carefully and log it).
7. Drop the NOAA-as-input line (E06/E07) unless the hybrid needs it. Round 1 showed no gain.

**Does anything block round 2?** No. Nothing found invalidates round 1's numbers or touches the test. Fixes 1
(shortcut check) and 4 (Corrientes buffer) must be done before the test is opened. Fix 1 should be done in
round 2, because model precision currently depends on very few sampled pixels.
