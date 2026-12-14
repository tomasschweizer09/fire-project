# Judge report: step 2.5, round 2

Judge: an independent agent with fresh context, 2026-12-14. I wrote none of the code. I read:
- `prompts/stage2_model_prompt.md`, `research/12_stage2_plan.md`
- `results/model_v2/README.md`, `judge/round_1.md`, `experiments.csv`, `kaggle_run_r2.log`, `shortcut_check_E05_r1.json`
- `results/baselines_v2/README.md`
- the code: `pipeline/s2_5_experiments.py`, `src/fires/modeling2.py`, `src/fires/scoring2.py`,
  `pipeline/s2_4_check_shortcut.py`, `src/fires/features2.py`, `kaggle/kernel/run_job.py`, `kaggle/job.json`
- `git diff 2b6311e 44f293f`

I recomputed numbers on this laptop from the round 2 Kaggle outputs (`C:/fires-data/kaggle/out_r2/out/model_v2/`).
**The test and Corrientes splits were not loaded.** The script is
`C:/Users/nicoy/AppData/Local/Temp/claude/s/140160765099/scratchpad/judge2/recompute.py` (scratch, not part of the repo).

## Scores

| Criterion | Score | Short reason |
|---|---|---|
| Labels and data validity | **4** | The Corrientes training mask now has the 50 km buffer (0.45° latitude, 0.52° longitude), which is correct. The 15×15 context window (about 15 km) cannot reach across 50 km. The time mask covers 18 Dec – 29 Mar, wider than the event (7 Jan – 28 Feb) ± 14 days. E08 tested the training/scoring mismatch on the fire neighbours. One weak point is still open: the weights. 82–84% of the candidates' false-alarm weight rests on about 370 sampled rows (below). |
| Leakage | **4** | Nothing from validation, test or Corrientes reaches training. Thresholds are cross-fitted. The run loaded train and val only (log line 4). Commit `44f293f` is now logged and stored per row. The deduction is that about 37 variants have been compared on one validation set. The winner's F1 is therefore optimistic (winner's curse), and only the test can remove that. |
| Scoring correctness | **4** | The same `Scorer` scores every method, and my recomputation matches to 4 decimals (below). The tables still give the wrong precision for trained models: Q1 failed (+0.023, checked on E05 round 1 only), and it has not been checked for R05 or E12. The plan's answer (score the test on every pixel) is right, but the code for it does not exist yet. The current shortcut script cannot score raw-score thresholds or a forest (bugs 2 and 3). |
| Test discipline | **5** | No test pass was read. `test_plan.md` and `test_openings.md` do not exist, which is correct at this point. Targets Q1–Q7 and the choice rule were committed in `44f293f`, and Kaggle ran that same commit (log: `code commit 44f293f…`). |
| Honesty of claims | **4** | Q1's failure is reported plainly, intervals come with every main claim, and the tie between E12 and R05 is stated honestly. Gaps: (a) the README does not say that both candidates are **less precise** than B04, with intervals below 0. (b) The tie uses E05's seed spread (0.096), which comes from a broken LightGBM setup and not from E12 or R05 (bug 1). (c) "The forest was stable all along": B04's day spread of 0.000 says nothing, because B04 uses NOAA by day. (d) The README does not say that B04 and E05 changed between rounds 1 and 2 (B04 precision 0.80 → 0.89). |
| Experiment quality | **4** | Round 2 is a big improvement. It has seeds, separates model type from inputs (R05, E09), fixes the night tail problem (raw scores), tests the neighbour mismatch (E08), and pre-registers the hybrid (H01/H02). Every round 1 experiment suggestion was run. What is missing: no seeds for the two candidates themselves, and E05's instability was measured but not diagnosed. I find its cause below: leaf values of ±500 log-odds. |
| Clarity for the owner | **4** | The tables are clear, targets come before results, and "What it says" is written in plain words. Missing: a `LOG.md` entry for round 2 (the scorecard still shows round 1), and a plain explanation of "raw score / log-odds" and of why the thresholds jump (E05s1: 14.75). |

**Verdict:** all criteria are now 4 or higher, so the loop's quality bar is met. **The stop condition is not met**: no
final model has been chosen, and the test has not been scored. Round 3 is the last round allowed, so it must end with a
frozen model, a committed `test_plan.md`, and the test opened. Below I recommend a round 3 that is small, decisive and
pre-registered.

## Independent recomputation

`modeling2.load("val", [])` gives 5,757,991 rows, 393 passes and 88,794 fire pixels, the same as the Kaggle log.
`preds/index.parquet` matches row by row (pass_id, row, col, label): **alignment OK**. I ran `honest_val` again on
the saved scores and bootstrapped with 2,000 draws over days.

| Number | Reported | Recomputed | Match |
|---|---|---|---|
| B04 F1 all / day / night, P, R | 0.5635 / 0.4661 / 0.6840, 0.8862, 0.4131 | identical | yes |
| R05 F1 all / day / night, P, R, big fires | 0.6894 / 0.6421 / 0.7542, 0.7914, 0.6107, 0.9114 | identical | yes |
| R05 threshold | 0.44928 | 0.44928 | yes |
| E12 F1 all / day / night, P, R, big fires | 0.7023 / 0.6478 / 0.7777, 0.7647, 0.6493, 0.9169 | identical | yes |
| E12 threshold (raw) | 2.4794 | 2.4794 | yes |
| E10 F1 all / day / night | 0.6692 / 0.6106 / 0.7553 | identical | yes |
| E12 − B04 (all / night) | [+0.117, +0.164] / [+0.058, +0.131] | [+0.1165, +0.1637] / [+0.0577, +0.1311] | yes |
| R05 − B04 (all / night) | [+0.101, +0.153] / [+0.035, +0.109] | [+0.1014, +0.1534] / [+0.0352, +0.1085] | yes |
| E12 − R05 (all / day / night) | [−0.006, +0.032] / [−0.016, +0.029] / [−0.007, +0.052] | [−0.0064, +0.0319] / [−0.0165, +0.0293] / [−0.0072, +0.0523] | yes |
| README arithmetic (gains +0.126 / +0.139 / +0.106; E05 spread 0.096 / 0.061 / 0.146) | as stated | identical | yes |

Extra numbers (validation only, not in the README):

- **Precision vs B04:** E12 − B04 **[−0.182, −0.065]**, R05 − B04 **[−0.153, −0.038]**, E12 − R05 [−0.075, +0.019].
  The new models win F1 through recall and give up precision. NOAA strict's validation precision is 0.896 (B01).
- **Where the candidates' false alarms come from** (cross-fitted alarms):
  - E12: false-alarm weight 20,301, of which 17,140 (**84%**) comes from **381** sampled rows (w > 1, up to 250).
  - R05: 12,175 of 14,763 (**82%**), from **360** rows.
  - B04, for comparison: by day it is NOAA (0% from sampled rows); at night 1,560 of 1,840, from 43 rows.

  So the candidates' precision, and therefore their F1 and the E12-vs-R05 comparison, rest on a few hundred sampled
  pixels. This is the same situation that made Q1 fail for E05.
- **Threshold range:** the best thresholds lie inside the candidate range (E12 alarms on 1.2% of rows, R05 on 1.0%;
  the candidates cover the top 5%). The search is not cut off.
- **Leaf values (from the saved models):** E05, E05s1 and E05s2 have leaf values up to **±475 to ±750 log-odds**. E10
  has ±60, E12 only −5.3 to +8.5. All of them use `min_sum_hessian_in_leaf = 0.001` and `max_delta_step = 0`. This is
  why E05's raw thresholds jump (E05 2.98, E05s1 **14.75**, E08dn night **18.4**) and why its seeds spread by 0.096.
  E05's setup is numerically unstable: heavy rows (w up to 833) plus near-pure fire leaves with almost no hessian
  give huge Newton steps. E12 works mostly because it tames this. Its "night precision" motivation is secondary.

## Were round 1's issues fixed?

| Round 1 issue | Status |
|---|---|
| 1. Night precision sentence | Fixed (README line 71–73, with interval). |
| 2. Run time 3 h 10 min | Fixed (69 min; round 2: 2 h 57 min, matches log 10,626 s). |
| 3. Big-fire claims without interval | Fixed (`big_fire_recall_minus_noaa_allcodes_ci` column; Q6). |
| 4. Noise "~0.01" understated | Fixed in text, and measured (Q2). |
| 5. Which NOAA variant for criterion 5 | Promised in `test_plan.md` (README line 88). **Criterion 4 has the same problem and is not mentioned** (bug 5). |
| 6. Corrientes 50 km buffer | Fixed (`modeling2.py:21-23, 44-46`); B04/E05 retrained. |
| 7. Neighbour pixels as negatives | Tested (E08: +0.050 over E05, interval [+0.022, +0.075]). Not combined with the candidates (see round 3). |
| 8. Thresholds in the saturated sigmoid | Fixed (raw scores, `s2_5_experiments.py:82`). It exposed the leaf-value problem above. |
| 9. Heavy weights / min_sum_hessian | Partly addressed: E10 (more regularised) and E12 help. `min_sum_hessian` / `max_delta_step` were not studied, and that is the root cause. |
| 10. Data volume vs model type | Fixed (E09, R05). |
| 11. `seconds` meaning | Fixed (docstring line 132; dn rows add training time). |
| 12. Commit not logged | Fixed (`run_job.py:26-27`, `commit` column). |
| 13. Shortcut check with a trained model | Done for E05 round 1 (failed, +0.023). **Not done for the candidates.** |
| 14. LOG.md entry for round 1 | Fixed (`17aa850`). Round 2 now lacks one. |

## Bugs and contradictions

1. **`results/model_v2/README.md:198-201` (choice rule) and `:192` (Q3).** The "seed spread" used for the tie and for
   Q3 is E05's (0.096). E05 is the unstable setup (leaf values ±500), not E12 or R05. E12's own seed spread is
   unknown. The forest's spread (0.006) was measured on B04 only, and B04's day part is NOAA (spread 0 by
   construction). The tie is still the right call, because the paired interval E12 − R05 [−0.006, +0.032] includes
   0. But the stated reason ("within the seed spread") uses the wrong spread.
2. **`pipeline/s2_4_check_shortcut.py:33`**: `model.predict(X)` returns **probabilities**, but all round 2 LightGBM
   thresholds are **raw log-odds** (`s2_5_experiments.py:82`). With E12's threshold 2.48, no probability exceeds it,
   so the script would report zero alarms. Add `raw_score=True` (or a flag) before using it for E12.
3. **`pipeline/s2_4_check_shortcut.py:50-51`** only loads LightGBM boosters. Also, **`s2_5_experiments.py:94-107` does
   not save the random forest** (only LightGBM models are saved at `:236-237`). If R05 is chosen, it cannot be
   checked on whole images or used on the test without retraining and saving it. A 300-tree forest with
   `min_samples_leaf=5` on 1.5 M rows is also large (likely hundreds of MB to over 1 GB pickled). Predicting every
   pixel of 500 test passes with it on an 8 GB laptop is slow. This is a real cost difference between the two
   candidates.
4. **`results/model_v2/README.md:168, 191`.** B04 changed between rounds (F1 0.5597 → 0.5635, precision 0.801 →
   0.886, night 0.665 → 0.684), and E05 changed (0.575 → 0.557). The README does not explain this. The cause is the
   buffer change: a different set of training rows gives a different 1.5 M subsample (`sample(..., random_state=seed)`
   on a smaller frame). It is also a second, larger measure of the forest's noise in precision (0.085) than the seed
   test showed.
5. **Test criterion 4 (`research/12_stage2_plan.md:102`): "precision ≥ NOAA's precision − 0.05".** NOAA strict's
   validation precision is 0.896. On the tables, E12 has 0.765 and R05 has 0.791, and on whole images both will be
   lower still (Q1). **Against NOAA strict, both candidates fail criterion 4 on validation today.** Against NOAA all
   codes (0.484) they pass easily. The README and the round 2 targets never mention this. `test_plan.md` must say
   which NOAA variant each criterion uses, and the plan should be read on validation before the test (see below).
6. **`results/model_v2/README.md:207-208`** "Round 1's LightGBM vs forest question is answered … giving the millions
   of non-fire pixels a smaller total weight fixes it". This is a likely mechanism, not a tested one. E09 (LightGBM
   on the forest's rows) used E05's unstable setup, so "forest vs LightGBM at equal data" is still untested with a
   stable LightGBM. Soften the claim, or cite the leaf values.
7. **`src/fires/modeling2.py:44`**: `CORR_MASK[0] <= str(t) < CORR_MASK[1]` compares a timestamp string with a date
   string. Passes on 2022-03-30 (e.g. 18:00) are *not* masked, because "2022-03-30 18:00" > "2022-03-30". This is
   harmless here (more than 14 days after the event's last pass on 28 Feb), but the comment says "18 Dec – 30 Mar".
8. **`src/fires/modeling2.py:51`**: the `rest_frac` subsample always uses `seed + len(parts)` with `seed = 0`, and the
   experiment seed is not passed. So LightGBM "seeds" vary only bagging and feature sampling, not the training rows.
   For B04/R05, the seed varies the 1.5 M subsample and the forest. The two "seed spreads" therefore measure different
   things. State it, or pass the seed through.
9. **README Q1 (`:140-161`) vs rule 8.** The check that failed was run on E05 round 1 at a probability threshold. It
   says nothing exact about E12 or R05, whose alarms are different (82–84% of their false-alarm weight comes from
   about 370 sampled rows). "Validation numbers stay useful for comparing models" is plausible, but it is unchecked
   for a comparison as close as E12 vs R05.
10. **`LOG.md`**: no entry for round 2. The scorecard (line 26) still says "round 1: … level with v1 overall".
11. Minor: `results/model_v2/README.md:211-212` says "NOAA strict ≈ 0.10–0.17" on GOES-19. NOAA's GOES-19 F1 is not in
    `experiments.csv` (only the intervals vs NOAA are), so the reader cannot check it. Add NOAA rows for G16 and G19.

No bug was found that changes a reported number.

## Is the decision sound? (E12 vs R05, round 3)

**Mostly yes.** E12 and R05 are both clearly better than B04 (+0.13 to +0.14, intervals well above 0) and better than
NOAA by day. Neither is proven better than the other: the paired interval is [−0.006, +0.032] overall, with similar
results by day and at night. Not declaring a winner is correct. Three corrections:

- The right noise yardstick is the **candidates' own seed spreads** plus the paired interval, not E05's spread.
- The comparison rests on about 370 sampled pixels per model, and Q1 showed the tables bias trained-model precision
  by about 0.02. A 0.013 F1 gap between E12 and R05 is inside that error. **Seeds alone cannot settle it.** Scoring
  both on every pixel of the validation images can.
- Validation precision is the weak side of both candidates, and criterion 4 may fail. Round 3 should look at this
  before the test, not after it.

## Recommendation for round 3 (the last round)

Write the targets and the choice rule into the README and commit them **before** running, as before.

**A. Experiments (one Kaggle run, about 3 h)**
1. **E12 seeds 1 and 2; R05 seeds 1 and 2.** This gives each candidate's own spread. Ideally pass the seed into
   `load(..., seed=)` as well, so LightGBM's training rows vary too (bug 8). State which choice was made.
2. **Optional, at most one or two new variants, pre-registered:** E13 = E12 + `max_delta_step` (e.g. 2) or
   `min_sum_hessian_in_leaf` (e.g. 1), and/or E14 = E12 with the fire neighbours left out (E08's change, +0.05 on
   E05). Each one only enters the choice if it also passes the seed check. Do not add more: every extra variant
   increases the winner's curse, and there is no round 4.
3. **Save the forest** (`joblib`, compressed) if R05 stays a candidate (bug 3).

**B. Whole-image validation (laptop or Kaggle, decides the tie)**
4. Fix `s2_4_check_shortcut.py` for raw scores and forests (bugs 2 and 3). Then score the 2 to 3 finalists (E12, R05,
   any E13/E14 that survives) **on every pixel of all 393 validation passes** (about 3.6 h per model at 33 s per pass;
   or run on 40 to 100 passes first). Report precision, recall and F1 from whole images next to the table values.
   The difference is Q1 for each candidate.
5. **Choose the threshold on whole-image validation scores** (cross-fitted for the reported F1, then on all
   validation for the frozen value). Use one threshold unless `dn` clearly wins (it does not today: E12dn < E12,
   R05dn ≈ R05).

**C. Choice rule (write it down first).** Among candidates whose whole-image validation F1 beats B04 with an interval
above 0 and passes Q4–Q6:
- take the highest whole-image F1 (averaged over seeds);
- if the paired interval includes 0, take the **cheaper to run**. E12 is a 2 MB LightGBM file that predicts fast;
  R05 is a large forest that predicts slowly on the laptop. I would expect this rule to pick E12 unless R05 is
  clearly better on whole images.
- Fix the seed to use (seed 0, or the median seed). **Do not pick the best seed.**

**D. Before the test is opened (must all be committed first)**
6. **`results/model_v2/test_plan.md`:**
   - the 7 criteria copied verbatim;
   - for each criterion, which NOAA variant it is compared with. Suggestion: criteria 1, 2, 4 and 6 against the
     variant with the best validation F1 on that part (rule 3), and criterion 5 against all codes (the stronger one,
     as promised).
   - the frozen model: id, seed, commit, model file and its SHA-256 hash, features, and the threshold(s) as numbers;
   - the B04 retrain used for criterion 7 (seed 0, same commit);
   - the scoring method: whole images, 3×3 tolerance, `use` mask, 2,000 day-bootstrap draws, bootstrap seed;
   - how the Corrientes passes are scored: inside the box only, reported separately *and* pooled, as decided now;
   - the regions reported (Argentina and the whole region) and the fire-size / satellite breakdowns;
   - what is reported if a criterion fails (plainly, with no re-tuning).
7. **A validation pre-read of all 7 criteria** for the chosen model on whole images, done the way the test will be
   scored. In particular, check criterion 4 against the NOAA variant chosen in step 6. If it fails, it is fair to
   decide **now, on validation**, to use a precision-constrained threshold (best F1 subject to precision ≥ NOAA −
   0.05). That decision is not allowed after the test.
8. **Whole-image scoring code for the test** that also produces per-pass counts (for the day bootstrap), day/night,
   per-fire and big-fire metrics, and GOES-19 parts. Today's shortcut script only gives pooled precision and recall.
   Validate it on validation passes: it must reproduce the `Scorer` exactly for NOAA (whose alarms are always kept)
   and for the frozen model on the table rows.
9. **Score every method on the test the same way**: model, NOAA and the B04 retrain all on whole images. B04's
   night alarms also fall on sampled pixels (1,560 of 1,840 night false-alarm weight comes from 43 rows), so its
   table precision is biased too. Rule: same code for every method.
10. Create `test_openings.md` and log opening 1 (date, commit, what, why) **before** reading any test score. Open the
    test once for the frozen model. A second opening is only for a pre-declared reason, such as a crash, and never
    for re-tuning.
11. Add the `LOG.md` round 2 entry and update the scorecard, and fix README bugs 1, 4, 5 and 6.

If round 3 ends without a clear winner after B, take E12 (cheaper, slightly higher on every point estimate) by the
written rule rather than adding a round 4. The rules allow only 3, and the remaining open issues go into the final
README.
