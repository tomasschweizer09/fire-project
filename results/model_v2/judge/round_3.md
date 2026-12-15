# Judge report: step 2.5, round 3 (last round, pre-test check)

Judge: an independent agent with fresh context, 2026-12-14. I wrote none of the code. I read:
- `prompts/stage2_model_prompt.md`, `research/12_stage2_plan.md`, `judge/round_1.md`, `judge/round_2.md`
- `results/model_v2/README.md`, `test_plan.md`, `experiments.csv`, `kaggle_run_r3.log`, `whole_val_r3.json`,
  `frozen_threshold.json`, `learning_curve.csv`, `diag_goes19.json`, `LOG.md`
- the code: `pipeline/s2_6_whole_image.py`, `pipeline/s2_6_score_whole.py`, `pipeline/s2_5_experiments.py`,
  `pipeline/s2_4_tables.py`, `src/fires/modeling2.py`, `src/fires/scoring2.py`, `src/fires/labels2.py`,
  `src/fires/features2.py`, `src/fires/firms.py`, `kaggle/kernel/run_job.py`, `kaggle/job.json` (all versions)
- git history of the README, test plan, scorers and Kaggle job

**The test and Corrientes splits were not loaded and not scored.** I only read the split list
(`passes_selected.csv`: pass counts, dates and satellite per split). My scripts are in
`C:/Users/nicoy/AppData/Local/Temp/claude/s/140160765099/scratchpad/judge3/` (`recompute.py`, `check_labels.py`,
`lock_test.py`); they are scratch files, not part of the repo.

## Scores

| Criterion | Score | Short reason |
|---|---|---|
| Labels and data validity | **4** | The whole-image scorer gives exactly the same labels, "near fire" flags, clusters, cluster fire power and NOAA values as the tables on all 393 validation passes (check below). The Corrientes mask (50 km, 18 Dec – 30 Mar) is unchanged and correct. Deduction: **64% of the test (319 of 500 passes, all of 2026) is labelled from INPE files, which have no confidence or type.** So the "ignore" rule (low confidence, static industrial sources) is switched off there, while validation and training always used it. On validation, 8.6% of the VIIRS points are of this kind (7.2% low confidence, 1.5% static/other). `test_plan.md` mentions the source change but presents it as harmless ("agreement 97–99.9%"). |
| Leakage | **5** | Nothing from validation, test or Corrientes reaches training. Every Kaggle job in git history ran `s2_5_experiments.py`, which loads only `train` and `val`. Kaggle run r3 used commit `237a0c7` (log line 3), and that commit came after the round 3 rules. Thresholds were chosen on validation only. The winner's-curse bias is acknowledged in `test_plan.md`. |
| Scoring correctness | **5** | I recomputed from the whole-image parquet files with my own code (not `scoring2`), and every number in `whole_val_r3.json` matches to 4 decimals (below). The same `Scorer` scores all four methods on the same pixels. The forest prefilter loses 0 of B04's alarms on validation (checked against Kaggle's scores row by row). |
| Test discipline | **5** | The test was never loaded (evidence in checklist (a)). The choice rule, the threshold rule and the NOAA variant per criterion were committed in `af036d2`, before the Kaggle run and before any whole-image score. `test_plan.md` was committed before the opening, and `test_openings.md` does not exist yet. The lock works. |
| Honesty of claims | **4** | Claims match the numbers, every comparison has an interval, and failures (Q1) and corrections are written down. Criterion 4's interval [−0.052, −0.011] crosses the −0.05 line, and the plan says so. Deductions: the INPE label difference is not mentioned (see above); "laptop scores equal Kaggle's to 5e-7" (README) vs "3e-8" (`test_plan.md`) (I find exact equality, 0.0, on all table rows); the GOES-19 explanation ("mostly the fires") is a plausible hypothesis, and it is written as a finding. |
| Experiment quality | **4** | Round 3 does what judge 2 asked: 3 seeds per family, a pre-registered rule, fixed seed 0, two targeted variants, and whole-image validation with a cross-fitted check. E13's win (+0.037 over E14, seed spread 0.003) is far larger than the table precision bias (~0.02), so choosing on tables was safe. Deductions: the learning-curve 1/2 point is missing (stopped for lack of RAM), and the choice was made on tables rather than whole images (harmless here). |
| Clarity for the owner | **4** | `test_plan.md` is short, with one row per criterion, the variant, the pass rule and the validation reading. Missing: a `LOG.md` entry for round 3 (the scorecard still says "round 3 running"). The "Your call" in LOG.md about the precision-first threshold rule has no recorded answer. |

All criteria are ≥ 4. The loop's stop condition can be met once the test is scored.

## Task 2: independent recomputation (whole-image validation, 393 passes)

`recompute.py` reads each `val_r3/<pass>.parquet`, builds a dense grid per pass, and applies a 3×3 maximum filter
(missing pixels = −∞). It counts alarms, true alarms (`label_near`), found fire pixels, fires found per cluster and
big fires (cluster FRP ≥ 50 MW) per pass and per day/night. The bootstrap is my own: 2,000 draws over 290 days,
with a different random seed from the project's.

| Number | `whole_val_r3.json` / `test_plan.md` | Recomputed | Match |
|---|---|---|---|
| E13 at frozen threshold 1.5903: F1 / precision / recall | 0.7492 / 0.8653 / 0.6605 | 0.7492 / 0.8653 / 0.6605 | yes |
| E13 day F1 / night F1 / night recall / night precision | 0.703 / 0.8121 / 0.7555 / 0.8778 | identical | yes |
| E13 alarms (all) | 87,036 | 87,036 | yes |
| E13 big fires; NOAA all codes big fires (criterion 5) | 0.9318; 0.7561 | 0.9318; 0.7561 | yes |
| NOAA strict precision / F1 | 0.8963 / 0.3802 | identical | yes |
| B04 at 0.58578: F1 | 0.5696 | 0.5696 | yes |
| GOES-19 (61 passes): E13 F1, NOAA strict F1 | 0.481 / 0.101 | 0.4812 / 0.1011 | yes |
| Best F1 without the precision rule | 0.753 at precision 0.835 | 0.7534 at precision 0.830 (coarser grid) | yes |
| Criterion 1 interval | [+0.308, +0.427] | [+0.305, +0.427] | yes (RNG) |
| Criterion 2 interval | [+0.172, +0.229] | [+0.173, +0.231] | yes |
| **Criterion 4**: precision diff interval | [−0.052, −0.011] | [−0.052, −0.011] | yes |
| Criterion 5 interval | [+0.147, +0.205] | [+0.146, +0.205] | yes |
| **Criterion 7**: E13 − B04 F1 interval | [+0.156, +0.208] | [+0.157, +0.209] | yes |

Extra fairness check for criterion 7: B04's threshold comes from the tables (Kaggle r3), not from whole images.
B04's best whole-image F1 over a sweep of 91 thresholds is 0.5715 (at 0.54), only 0.002 above its F1 at the
threshold used (0.5696). So criterion 7 is not made easier by an unlucky B04 threshold.

## Task 3: pre-test checklist

**(a) Has the test never been loaded? YES.**
- `results/model_v2/test_openings.md` does not exist, and git history has no commit of it.
- `C:/fires-data/stage2/whole/` holds only `check_E05r1` and `val_r3`. There is no `test*` or `corrientes*` folder.
- All 6 versions of `kaggle/job.json` run `s2_5_experiments.py`, which calls `M.load("train")` and `M.load("val")`
  only (`s2_5_experiments.py:198-199`). The r3 log shows train 1,091 / val 393 passes.
- Laptop scripts: `s2_5_learning_curve.py` and `s2_5_diag_goes19.py` load train/val only; `s2_4_check_shortcut.py`
  loads val only; `s2_4_split_check.py` reads test metadata only (dates), plus train tables.
- Laptop logs (`run_whole_val.log`, `run_score_val.log`, `run_learning_curve*.log`, `run_shortcut*.log`) contain no
  "test" or "corrientes" run.
- `val_r3/log.jsonl`: 393 lines, all `ok`, all validation passes (my script asserts `split == "val"` for each).

**(b) Were the choice rule and threshold rule committed before the results they govern? YES.**
- `af036d2` (2026-12-14 15:52:28) adds the round 3 choice rule, the 3b threshold rule ("best F1 with whole-image
  precision ≥ NOAA strict − 0.04") and the NOAA variant per criterion (strict for 1, 3, 4, 6; all codes for 2, 5).
- Kaggle r3 ran commit `237a0c7` (15:52:53, a LOG-only commit after `af036d2`). Its results were committed in
  `6abcde9` (19:00).
- The whole-image tool was committed in `0744617` (16:01). The threshold was frozen and the plan committed in
  `4013490` (22:31).
- `git diff af036d2 4013490 -- README.md` only **adds** text after the rules. The rule paragraphs were not edited
  afterwards.

**(c) Does the whole-image scorer give the same labels and clusters as the tables? YES.** I joined all 393 validation
tables (5,757,991 rows) to the whole-image outputs on (pass, row, col):
- every one of the 1,195,949 `cand` rows (near a fire or a NOAA alarm) is present in the whole-image output;
- 0 differences in `label`, `label_near`, `cluster_frp` and `fdc_fire`;
- clusters are the same partition (one-to-one id mapping, 0 conflicts);
- fire pixels: 88,794 in both;
- E13 and B04 scores equal Kaggle's validation predictions exactly on every matched row (max |diff| 0.0);
- 0 table rows where Kaggle's B04 alarms (or E13 ≥ the −3 floor) are missing from the whole-image output. So the
  write floors and the 0.5 K forest prefilter lose nothing on validation.

The code is identical too: `s2_6_whole_image.py:94-102` is a copy of `s2_4_tables.py:66-76`, with the same
`labels2.pass_labels` and `features2.compute`.

**(d) Is the test scoring fully specified, so nothing can be tuned on the test? MOSTLY. Three gaps must be closed
in writing first** (M1–M3 below). What is fixed:
- the model file and its SHA-256: I verified both hashes, `f7ef2254…` (E13) and `6e272166…` (B04);
- the threshold (`> 1.5903062739766605`; strict `>` is used both when freezing and when testing,
  `scoring2.py:56`);
- B04's threshold;
- the NOAA variant per criterion;
- point vs interval per criterion;
- pooling of Corrientes;
- bootstrap: 2,000 draws over days, seed 0 (`scoring2.bootstrap_diff` default).

What is not fixed:
- which **region** the criteria are judged on;
- how the **2026 INPE labels** are handled and reported;
- the exact **run command and environment** (the scikit-learn version for B04, full model paths, the
  `--opening` text, what a crash/resume counts as).

**(e) Does the lock in `s2_6_whole_image.py` work? YES.** I tested it by calling `check_unlocked` directly; no
data was loaded and `main()` was not run:

| Case | Result |
|---|---|
| Real repo, `test` or `corrientes` | refused |
| Plan only | refused |
| Plan + log + matching `--opening` | unlocked |
| Wrong text | refused |

Two weak points (fine for a personal project, fix later):
- any substring passes, e.g. `--opening " "` unlocks once the log exists;
- the code checks that `test_plan.md` exists, not that it is committed (the docstring says "committed").

`modeling2.load("test")` and `s2_6_score_whole.py` have no lock. The discipline there is the honour system plus
git history.

**(f) Anything in `test_plan.md` that is wrong, ambiguous, or could be read two ways after seeing results? YES, three
items** (M1–M3), plus minor ones:
- **Criteria 3–5** are clear: point values; criterion 4 against NOAA strict − 0.05; criterion 5 against NOAA all
  codes. Intervals are reported but do not decide. This matches the plan's wording (only 1, 2, 6 and 7 say
  "interval above 0").
- **Pooling of Corrientes** is clear: pooled for criteria 1–5 and 7; criterion 6 is GOES-19 only, so it is the
  2025–26 test alone; Corrientes is also reported alone (`s2_6_score_whole.py:167-171`).
- **NOAA variant** is clear and was fixed in `af036d2` (validation values: strict F1 0.380 vs all 0.364; day all
  0.504 vs strict 0.466; big fires all 0.756 vs strict 0.599; precision strict 0.896). Small wording issue: the
  table lists "strict" for criterion 3, which uses no NOAA number.

## Task 4: bugs and contradictions

### MUST fix before the opening (text only, in `test_plan.md`, committed; no model, threshold or code change)

**M1. Label source change in the test is not stated or broken down.**
- Code: `src/fires/firms.py:67-82` and `src/fires/labels2.py:8, 185`.
- INPE points get `type = 0` and `confidence = "?"`, so every 2026 point counts as fire, and nothing is "ignored".
- On validation (all FIRMS), 8.6% of points are ignored: 7.2% low confidence, 1.5% type 2 (static industrial, e.g.
  gas flares), 0.3% other.
- In the test, 319 of 500 passes (2026) use INPE, 181 (Jul–Dec 2025) use FIRMS.
- Expected effects, which apply to every method alike:
  - more weak "fire" pixels, so recall goes down;
  - static hot spots become fires, so an alarm on a gas flare counts as correct in 2026 but is ignored in 2025.
- `test_plan.md` ("Labels: … agreement checked, 97–99.9%") suggests the two sources are equivalent; they are only
  equivalent in point positions.
- Write now:
  - (i) the pass/fail reading stays the pooled test, as planned;
  - (ii) the 2025-FIRMS and 2026-INPE parts are also reported separately for all methods;
  - (iii) the expected direction of the effect.
- Without this, a bad 2026 number could be blamed on the labels after the fact, or a good one credited to them.

**M2. The region of the criteria is not stated.**
- The plan says "scoring reported for Argentina and for the whole region" (`12_stage2_plan.md:20`).
- `s2_6_score_whole.py` scores every observed pixel of the whole region (15–55°S, 75–44°W), with no Argentina mask.
- Write: "The 7 criteria are judged on the whole region; Argentina is reported alongside as a breakdown, not as a
  criterion" (or the opposite, but decide now).

**M3. The run procedure is not exact enough to rule out a second reading.** `test_plan.md` "How it is scored" step 1
gives bare file names and no environment. Add:
- the full model paths;
- that it runs as `uv run --with "scikit-learn==1.6.1" …`. The project lock has scikit-learn 1.10.0, and loading a
  1.6.1 forest pickle with 1.10 may warn, fail, or behave differently. A different B04 would change criterion 7.
- the exact `--opening` string;
- that resuming after a crash is the same opening;
- that B04 for criterion 7 is defined **as computed by `s2_6_whole_image.py`**: forest only on pixels with anomaly
  ≥ 0.5 K or near a fire/NOAA alarm, 0 elsewhere (`s2_6_whole_image.py:45, 114`), with the table threshold
  0.5857764838182227. The prefilter is a deviation from "B04 on every pixel" and is not in `test_plan.md`. It lost 0
  alarms on validation, but name it in the plan.

### SHOULD do before the opening (owner-facing, cheap)

- **S1.** `LOG.md`: add the round 3 entry and update the scorecard (line 26 still says "round 3 running").
- **S2.** Owner question: `LOG.md:89-91` asked the owner to object to the precision-first threshold rule before the
  test. No answer is recorded; record it, or note "no objection by <date>".
- **S3.** List in `test_plan.md` the descriptive breakdowns the model card will show: day/night, fire size, GOES-19,
  Argentina, 2025/2026, Corrientes alone. They are not criteria, but naming them now prevents picking flattering
  slices later.

### Can wait for the model card (step 2.6)

1. `pipeline/s2_6_whole_image.py:152`: the lock accepts any substring and does not check that the plan is
   committed; the docstring (line 20) says "commit".
2. `src/fires/modeling2.py:184` (`load`): no lock on `split="test"`. Honour system.
3. `src/fires/modeling2.py:198`: string comparison of a timestamp with a date (judge 2 bug 7). Still harmless.
4. `results/model_v2/README.md` (round 3b, "equal Kaggle's to 5e-7") vs `test_plan.md` ("3e-8"): I measure exact
   equality on all 5.76 M table rows. Use one consistent statement.
5. `pipeline/s2_6_score_whole.py:115`: hard-coded scratchpad path for smoke tests. Use a temporary folder or the
   data dir.
6. `pipeline/s2_6_score_whole.py:37-45`: Corrientes is cut to the box at pixel level. A fire cluster crossing the
   box edge keeps its full-cluster FRP, but alarms just outside the box are dropped. Minor; mention it in the card.
7. `test_plan.md` NOAA-variant column: "strict" for criterion 3 is meaningless (it uses no NOAA number).
8. Learning curve: the 1/2 point is missing. The "nearly flat" conclusion rests on 1/8, 1/4 and the full-data
   3-seed mean from Kaggle (different machine, rest_frac). Fine for "no more data now", but say it.
9. Criterion 4 on validation is a point pass (−0.031) with an interval of [−0.052, −0.011] that reaches the limit.
   On GOES-19 validation, E13's precision was 0.76 vs NOAA strict's 0.95. `test_plan.md` already flags this as the
   criterion most at risk; the model card should report it plainly if it fails.

### Round 1 and round 2 issues: resolved?

| Issue | Status |
|---|---|
| R2 bug 1: wrong seed spread | Fixed: every family has its own 3-seed spread (E13 0.003). |
| R2 bugs 2–3: shortcut script cannot do raw scores or forests; forests not saved | Fixed: new `s2_6_whole_image.py` handles `lgb` raw, `rf` and `v1`; forests saved (`s2_5_experiments.py:249-251`). |
| R2 bug 4: B04/E05 changed between rounds unexplained | Fixed (README "[added]"). |
| R2 bug 5: NOAA variant per criterion, criterion 4 | Fixed: precision-constrained threshold rule pre-registered; variant per criterion fixed in `af036d2`. |
| R2 bug 6: "LightGBM vs forest answered" too strong | Fixed (README "[corrected]"). |
| R2 bug 7: string date comparison | Open, harmless (above, item 3). |
| R2 bug 8: "seed" means different things | Stated in README, not changed. Acceptable. |
| R2 bug 9: shortcut check not done for candidates | Superseded: the final model was scored on every validation pixel. |
| R2 bug 10: LOG entry round 2 | Fixed (`237a0c7`). Round 3 entry missing (S1). |
| R2 bug 11: NOAA G16/G19 numbers | Fixed (`whole_val_r3.json` `goes19`, `diag_goes19.json`). |
| R2 recommendation D: `test_plan.md` contents | Mostly done; the Argentina/region breakdown, the label-source breakdown and the exact environment are missing (M1–M3). |
| R1 issues 1–14 | All fixed or superseded (see round 2's table; nothing reopened). |

## Verdict

**GO for opening the test, after M1–M3 are written into `test_plan.md` and committed.** They are text-only and need
no new computation. They must not change the model, the threshold, B04, the NOAA variants or any pass rule. They only
fix the region, the label-source breakdown and the exact run command.

The model choice, threshold and scoring are sound. Every validation number I recomputed matches. Labels in the
whole-image scorer are identical to the training/validation tables, and the test has never been touched. Expect lower
test scores than validation: the test is all GOES-19, and 64% of it uses INPE labels. Criterion 4 is the one most
likely to fail.
