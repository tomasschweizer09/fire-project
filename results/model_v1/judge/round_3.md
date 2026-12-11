# Judge report, round 3 (stage 1.4, final)

Independent judge with fresh context. I read the prompt, judge rounds 1–2, `README.md`, the LOG.md step 1.4 entry
(lines 52–88), its scorecard row and glossary, `test_plan.md`, `test_openings.md`, `test_R3-01.json`,
`experiments.md/.csv`, `pipeline/s1_4_test.py`, `src/fires/modeling.py` and `scoring.py`. I loaded the test set
only to recompute the reported numbers, with my own dict-based 3×3 scoring. I tried no other model or threshold.

## Scores

| Criterion | Score | Why |
|---|---|---|
| Leakage | 4 | Nothing new. The non-nested CV threshold and the 2-month-to-3-month threshold transfer are now disclosed (README:82-84). |
| Scoring correctness | 5 | I reproduced every test number exactly (table below). NOAA matches step 1.3. |
| Test discipline | 5 | Plan committed at 16:57:10. The json and the opening log were written at 16:58:14 (file times) and committed at 16:59:11. One opening, logged as "Started" before scoring. Nothing was chosen on test. |
| Honesty of claims | 4 | Every number is right, and the limits section is good. A few wordings overclaim (see below). |
| Experiment quality | 4 | Unchanged since round 2. `hard_tiles` was never run, and the per-month night-score check wasn't done. Neither is listed as open. |
| Clarity for the owner | 4 | The README is one clear page, and the LOG entry and glossary are good. Small wording issues (feature importance, "19 experiments"). |

## Recomputation (test, R3-01)

| | Mine | Reported |
|---|---|---|
| Hybrid P / R / F1 / alarms | 0.6202 / 0.1933 / 0.2947 / 208 | same (json) |
| NOAA F1 / alarms | 0.1725 / 82 | same |
| Night: hybrid 64 of 215 found, 130 alarms, F1 0.3945; NOAA 0 of 215, 4 alarms | | same |
| Day: identical, F1 0.2394 | | same |
| F1 Feb / Oct | 0.382 / 0.120 (NOAA 0.244 / 0.049) | same |
| Random-tile alarms; large fires | 4; 55 large fires, 38 found | 4; 0.69 |
| Bootstrap all, by overpass (24, my seed) | [+0.039, +0.269] | [+0.039, +0.279] |
| Bootstrap all, by **day** (22 clusters) | [+0.038, +0.279] | — |
| Test overpasses / fire pixels / median FRP | 24 (12 at night) / 683 / 7.0 MW | 24 / 683 / ~7 MW |

**No number mismatches.** Every number in the README and LOG matches the json and csv. One range is wrong (overclaim 2).

## Overclaims and inaccuracies

1. README:11 "so it's better beyond chance", LOG:68 "Beats NOAA beyond chance" and LOG:46 (glossary): none adds
   the round-2 caveat. The interval holds the threshold fixed. It comes from 24 overpasses (the whole gain from
   only **12 night overpasses**) in 2 months, and February carries most of it (Oct F1 0.12).
2. README:55 "Every tree model clearly beat NOAA at night (+0.25 to +0.36)". HistGB is a tree model: R1-03 scored
   +0.18 and R2-09 +0.20 (experiments.md:24,34). The range should be +0.18 to +0.36.
3. README:75 "October is hard … Many small fires in the north". October fires are smaller (median FRP 4.0 MW vs
   9.2 MW in Feb), but not further north (median latitude −28.0° vs −26.3° in Feb). Drop "in the north".
4. LOG:78 "NOAA's product is almost silent over Argentina" at night. That was true only in the test months. On
   the training months NOAA's night F1 is 0.15 (experiments.md:21). Say "was silent at night in the test months".
5. README:53-54: "because a threshold learned on Aug–Sep floods January … by day" is a causal story that was never
   checked (round-2 fix 8). Say "probably".
6. README:57 / LOG:80: "so the model isn't just learning places" is too strong. `sza` and the other inputs can
   still carry place or time. Say "less likely".
7. README:36 / LOG:72: large-fire recall 0.69 vs 0.62 is 38 vs 34 of 55 fires. Give the n, because this
   difference is not established.
8. README:65: "share of the forest's decisions". This is impurity importance from a forest trained on day **and**
   night pixels, but the forest is used only at night. Say so.

## Status of round-2 items

| Item | Status |
|---|---|
| Bug 1: non-nested threshold | Disclosed (README:82-84) ✅ |
| Bug 2: bootstrap caveat | In experiments.md:13-14 ✅. Missing in README and LOG ❌ (overclaim 1) |
| Bug 3: "best night model" | Fixed in `s1_4_experiments.py:59`, but experiments.md:36 and the csv were not regenerated (stale) ❌ |
| Bug 4: "= NOAA (by design)" | ✅ |
| Bug 5: fragile whole-image F1 | ✅ README:52-54 |
| Bugs 6–8: log first, `why` required, JSON null | ✅ |
| Bug 9: label_near asymmetry | ✅ `scoring.py` docstring, README:85 |
| GO extras: NOAA sanity assert, pre-registered criteria | ✅ both |
| Fix 4: commit hash in each opening | ❌ not recorded |
| Fix 6: run `hard_tiles` | ❌ not run, not listed in "What to try in Stage 2" |
| Fix 7: candidate-tile counts | Partly (Stage 2 item 1, whole images) |
| Fix 8: night score distribution per month | ❌ not done, not listed |

## Stop rule

**Met.** All criteria are ≥ 4, and the final model (R3-01) was scored on test once, with 4/4 pre-registered
criteria passed. The fixes below are text only. They don't need a new round or a new test opening.

## Text fixes

1. README:11, LOG:68, LOG:46: add "given the fixed threshold; 24 overpasses (12 at night) in 2 months, mostly
   February".
2. README:55: change "+0.25 to +0.36" to "+0.18 to +0.36".
3. README:75: change to "smaller fires (median 4 MW vs 9 MW in February)". Drop "in the north".
4. LOG:78: change to "NOAA's product was silent at night in the test months". LOG:78 "8 inputs" → "7–8 inputs".
5. README:53, README:57, README:65, README:36: soften as in overclaims 5, 6, 8 and 7 (add "of 55").
6. Regenerate experiments.md and the csv, or hand-edit line 36, to read "one of the best … (within seed noise)".
7. README "What to try in Stage 2": add `hard_tiles` and the per-month night-score check. In
   test_openings.md, note the commit used (9bf586c's parent, 4e35d01).
8. LOG:83 "all 19 experiments" → "18 runs plus the NOAA reference".
