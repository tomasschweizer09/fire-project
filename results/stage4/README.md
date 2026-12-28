# Stage 4: a reviewer for the tree model's alerts

*State on 2026-12-25: the harvest is under way on Kaggle; all the steps up to the first deep
learning reviewer are written and tried on two or three days. There is no
reviewer yet and no result to quote.* Plan and targets: [`research/14_stage4_plan.md`](../../research/14_stage4_plan.md).

The tree model (W02), set to be sensitive, marks every suspicious spot. The reviewer looks at each new alert and says
"real fire" or "not a fire". It can remove alerts, never add them.

## The steps, and what each program does

| Step | Program | In | Out | State |
|---|---|---|---|---|
| 4.1 days | `pipeline/s4_1_days.py` | dates W02 never saw | `harvest_days.csv`, one Kaggle job per run | done |
| 4.1 harvest | `pipeline/s4_1_harvest.py` | NOAA images | alerts with 48 × 48 pixel patches of the last hour | 1 of 25 runs done, 24 in the queue, 6 to repeat |
| 4.2 examples | `pipeline/s4_2_examples.py` | harvest, VIIRS / MODIS points | one labelled example per new alert, 32 × 32 patches | tried on 2 days |
| 4.3 simple reviewer | `pipeline/s4_3_baseline.py`, `src/fires/patch_features.py` | examples | model R01, a score per alert | tried on 2 days |
| scorecard | `pipeline/s4_scorecard.py` | scores per alert, development days | false or doubtful a day, fires found, options A and B | tried with pretend scores on 3 days |
| 4.4 deep learning | `pipeline/s4_4_train.py` | examples | R02, a small convolutional network | tried on 2 days without GPU |

**Days.** 120 training days in 2019–2023 and the 30 development days. Eleven days first drawn from before 3 April 2019
were replaced: the satellite took an image every 15 minutes then, not every 10.
NOAA has gaps on 2021-12-20 (123 usable images of 144), 2023-09-11 (113) and 2024-09-08 (113, a development day).

## 4.1 First full run (`fires-harvest-train05`, commit 2027171)

| Check, set in advance | Result | Target |
|---|---|---|
| ✅ Images | 864 of 864 | ≥ 95% per day |
| ✅ Time | 8 h 35 min | < 10 h |

13,485 groups of alert pixels with patches, 1.5 GB.

**Images after the alert (added 2026-12-24).** The harvest now also saves each place 10 and 20 minutes after the alert, so
that a reviewer may look again. Checked on 3 images of 2024-02-21 (16 alerts): the old files come out identical to the
Kaggle trial, and the 64 band 7 and 14 patches compared equal NOAA's images read separately. Runs train00–05 started
before this change and are run again as `fires-harvest2-<run>`.

## 4.2 Labels

- **Real:** a VIIRS or MODIS fire point within 5 km in the 12 hours after the alert.
- **False:** no point, and VIIRS saw the place under a clear sky in those 12 hours.
- **Doubtful:** the rest. Not used to train; on development days they are kept, because the scorecard counts them.

Same rules as the scorecard (`pipeline/s3_3_scorecard.py`). On a training day only that day's history is known, so a few
alerts count as new that the scorecard would link to the day before.

| Trial day | New alerts | Real | False | Doubtful | "Real" by chance |
|---|---|---|---|---|---|
| 2020-08-12 | 1,446 | 599 | 681 | 166 | 1.4% |
| 2020-09-06 | 1,576 | 506 | 980 | 90 | 1.2% |

These cover the whole region, not only Argentina. Checks on 2020-08-12: every patch's centre equals the temperature in the
table; 300 labels recomputed another way, no error found.

Two things to know:
- **Clouds of the next day.** Afternoon alerts are checked by the 01:30 pass of the next day, which the harvest doesn't
  cover. The program reads the missing cloud masks from NOAA (7 to 10 images a day).
- **Fires that were ending.** 80 "false" alerts on each trial day had a fire point in the 12 hours *before*. They stay
  false, as in the scorecard, and are marked in the column `later_seen_before`.

## 4.3 The simple reviewer (R01)

LightGBM on 76 numbers per alert: the detector's 34 inputs and scores, and 42 summaries of the patch (how long the spot
was hot, how it grew, its shape, cloud and sunlight around it). Settings fixed in advance, nothing searched. It counts as
version 1 of 10. The deep learning model must beat it.

- **No peeking.** Only images up to the alert; columns starting with `later_`, place and date are never inputs.
- **Cross-validation in 5 parts**, with days 2 or fewer days apart kept together.

**Trial: it only shows that the program runs.** The model learned from one day and was scored on the other. Its AUC was
0.67, against 0.62 for W02's score alone (0.5 = guessing, 1 = perfect). But keeping 95% of the real alerts it removed 11%
of the false ones, against 14% for W02's score, so it did **not** clearly beat it. It says nothing about the result with
120 days.

**Later looks (2026-12-25).** A second model with the same settings scores each alert again 10 and 20 minutes later.

## Scorecard with the reviewer inside

`pipeline/s4_scorecard.py` lets out only the alerts the reviewer accepts, then measures them exactly as in Stage 3. It
compares one look per alert (A) with looking again 10 and 20 minutes later (B), over 13 fixed thresholds. The rules are in
the program's header. Results: below.

## 4.4 The first deep learning reviewer (R02)

A convolutional network on the 32 x 32 patches of the last hour plus a few numbers of the detector. Settings fixed in
advance, 12 passes over the data. It counts as version 2 of 10.

**Trained on 2026-12-27** (120 days, 132,513 alerts, 39 minutes on a Kaggle GPU). On the same alerts it ties with R01: AUC
0.842 against 0.848 on 22 training days left out, 0.868 against 0.862 on the 30 development days (whole region, first
look). In Argentina R01 is slightly ahead at the first look (0.868 against 0.861 on the development days). Details: `LOG.md`,
2026-12-27.

## Result of R01 and R02 (2026-12-28)

| 30 development days, Argentina | False or doubtful a day | All fires found | Fires ≥ 100 MW (37) | D1–D6 | H2 |
|---|---|---|---|---|---|
| W02 alone, 2.0, 2 of 3 (live today), counted as in Stage 3 | 63 | 30% | 97% | ✅ | ❌ |
| W02 alone, same setting, counted like the reviewer (no warm-up day) | 70 | 30% | 97% | ✅ | ❌ |
| Detector, reviewer always says yes | 223 | 44% | 97% | ✅ | ❌ (18 h) |
| R01, option A, keep 84% | 67 | 39% | 89% | ❌ D1 | ❌ |
| R01, option A, keep 70% (strictest tested) | **39** | 35% | 84% | ❌ D1, 5 fires more lost than the tree | ❌ |
| R02, option B, keep 75%, same threshold later (fewest alerts that meets D1–D6) | 64 | 39% | 92% | ✅ | ❌ |
| R02, option A, keep 70% | 42 | 36% | 84% | ❌ D1 | ❌ |

- ❌ **Success (≤ 20 a day): not reached** by R01 or R02 at any of the 13 thresholds, option A or B (104 settings). Lowest: 39.
- ❌ **Full target (≤ 10): not reached.**
- ❌ **By the plan's rule nothing is chosen:** no setting meets D1–D6 and H2, so the hybrid isn't shipped.
- D1–D6: met by many settings, the lowest with 64 a day (R02). R01's lowest is 116.
- S1–S3 (speed): **not measured**; the program only does it for a chosen setting.
- Sanity: the detector alone gives 204 a day and 43.8% of fires, as in Stage 3 ✅. "Always yes" gives 223 a day, not 204,
  because each block starts without a warm-up day; it is the fair comparison for the reviewer.

**A flaw in the ruler, found now.** H2 can't be passed in this scorecard, not even by a reviewer that always says yes: at
18 h the detector had 22 of NOAA's 24 fires in Stage 3 (limit 90%), and here it falls just under the limit. The likely cause,
not checked, is the missing warm-up day. It does not change the verdict: without H2 nothing reaches 20 either, and
stricter reviewers also fall short at 16 and 17 h. Changing the ruler is the owner's decision.

