# Stage 4: a reviewer for the tree model's alerts

**Where it stands on 2026-12-30:** 5 of 10 versions used, success line (≤ 20 a day) not reached. A rule that joins R03, R04 and NOAA's code passed a test on new days; it is not live
([`research/16_path_to_live.md`](../../research/16_path_to_live.md) §7). What was learned, in Spanish: [`docs/lecciones.md`](../../docs/lecciones.md). Below, in order of time.

*State on 2026-12-28: R01 and R02 trained and scored, success line not reached. The valid numbers are in "Corrected
scorecard", at the end; the table of "Result of R01 and R02" is the first version, kept for the record.* Plan and targets: [`research/14_stage4_plan.md`](../../research/14_stage4_plan.md).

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

## Corrected scorecard (2026-12-28, Kaggle kernel `fires-scorecard-v2`, commit c9abdcd)

**The flaw, confirmed.** Each block has an unscored day before its 3 scored days. Stage 3 uses its alerts as history; the
first `s4_scorecard.py` left them out. The one fire that made 18 h fail (2025-04-08 18:30, -38.23, -68.64, first scored day of
its block) had its earlier alert on that day. With the day back, "always yes" equals the detector alone: 204.29 a day, 43.84% of fires, H2
passed. Leaving it out again gives the old numbers for every setting compared. No target changed.

**What can't be known yet.** The harvest has no patches of those 10 warm-up days, so the reviewer can't score them. Its
answer is imitated with W02's score, letting out the same share of alerts ("match", chosen before seeing results). The two extremes are
also given: everything goes out ("all") and nothing ("none", the first version).

| 30 development days, Argentina | False or doubtful a day: before → now | All fires | Fires ≥ 100 MW (37): before → now | D1–D6 | H2 |
|---|---|---|---|---|---|
| Always yes (= detector alone) | 223 → **204** | 44% | 36 → 36 | ✅ | ❌ → ✅ |
| W02 alone, live setting, as in Stage 3 | 63 | 30% | 36 | ✅ | ❌ |
| R02, A, keep 97%: fewest that meets D1–D6 and H2 | 137 → **127** | 43% | 35 → 35 | ✅ | ✅ |
| R01, B, keep 97%, same threshold later: the same for R01 | 173 → **160** | 43% | 35 → 35 | ✅ | ✅ |
| R02, B, keep 75%, same threshold later | 64 → **60** (57 to 64) | 38% | 34 → 33 (33 to 34) | ✅ → ❌ D1 | ❌ |
| R02, A, keep 70% | 42 → **40** (37 to 42) | 33% | 31 → 29 (29 to 31) | ❌ D1 | ❌ |
| R01, A, keep 70%: fewest of all | 39 → **37** (34 to 39) | 33% | 31 → 29 (29 to 31) | ❌ D1 | ❌ |

- ❌ **Success (≤ 20 a day): not reached**, with any of the three ways to treat the warm-up day. The verdict doesn't change.
- **H2 can now be passed, but only by lenient reviewers** (R02: 127 a day or more; R01: 160 or more). Stricter ones miss fires at 16–18 h.
- **D1 hangs on one fire.** 34 of 37 passes, 33 fails. For R02 B 75% the fires in doubt were refused by the imitation, not by the reviewer.
- ✅ **Speed, now measured** (S1–S3 pass in every setting measured):

| | New fires seen (of 2,979) | Flagged before VIIRS (S1, ≥ 40%) | Median lead over VIIRS / FIRMS (S2, ≥ 60 min) | Not later than NOAA (S3, ≥ 60%) |
|---|---|---|---|---|
| W02 alone, live setting | 1,479 | 69% | 50 / 230 min | 96% |
| Detector alone | 1,938 | 76% | 80 / 260 min | 100% |
| R01, A, keep 70% | 1,302 | 82% | 80 / 260 min | 98% |
| R02, A, keep 70% | 1,339 | 80% | 70 / 250 min | 98% |
| R02, A, keep 97% | 1,862 | 77% | 80 / 260 min | 100% |

The lead over FIRMS is the lead over VIIRS plus the 3 hours FIRMS takes to publish, as in Stage 3. Files: `scorecard_v2/`.

## What R01 and R02 get wrong (2026-12-28; nothing trained, no version spent)

Both at their strictest setting (A, keep 70%). Programs: `pipeline/s4_5_errors.py`, `s4_5_alerts.py`, `s4_5_scars.py`,
`s4_5_report.py`. Numbers: `errors/summary.json`.

**1. False or doubtful alerts that still get out** (946 for R01, 1,011 for R02 in 30 days)

- About 85% are "false", 15% doubtful.
- **Not the usual suspects.** Cloud nearby in 5–6%, bright reflection in under 1%, at night 16–17%, VIIRS static hot spots in 2%
  (15% on our own hot-spot mask). No place in Argentina repeats often. Roofs and cities are almost gone: 2–4% of what gets out.
- **They look like fires:** grass 32–34%, trees 31%, crops 14–17%, mostly from 9 to 14 h (63–66%), most in September in the north, like the real ones.
- **The label often can't tell.** For 62–68% of the "false" ones with a clear look, the spot had stopped alarming more than an hour before
  VIIRS passed (47% for all the detector's false alerts). A short fire looks the same as no fire.

**2. The 37 fires ≥ 100 MW** (`errors/big_fires.csv`, one by one). Nine are missed by at least one reviewer; today's live tree finds eight of them.

| Fire (local time of the overpass) | MW | R01 | R02 | Why |
|---|---|---|---|---|
| 2024-02-23 14:00, -25.06, -59.37 | 161 | ❌ | ❌ | W02 didn't see it (nor NOAA) |
| 2024-03-06 16:00, -35.18, -65.27 | 115 | ❌ | ❌ | silenced: near a spot already silent since the day before |
| 2024-04-05 15:50, -32.90, -63.41 | 145 | ❌ | ❌ | said no at 14:10 (scores 0.07 and 0.02), never asked again after 14:30 |
| 2024-04-05 16:10, -36.70, -65.24 | 128 | ❌ | ❌ | said no at 15:30 (0.27 and 0.17) |
| 2024-09-06 14:50, -23.23, -64.41 | 111 | ❌ | ❌ | silenced by the day before; that day is the imitated one |
| 2024-09-06 14:50, -27.01, -61.45 | 100 | ❌ | ❌ | the same |
| 2024-09-06 16:00, -36.57, -65.44 | 108 | ✅ | ❌ | said no at 15:00 (0.24); 20 minutes later it scored 0.90 |
| 2024-09-07 14:30, -29.67, -61.43 | 136 | ❌ | ❌ | said no at 11:00 (0.04 and 0.07), 3 and a half hours before |
| 2025-03-15 13:40, -27.96, -58.84 | 209 | ❌ | ✅ | said no at 11:30 (0.12) |

**The pattern: it is asked when the spot is born, and the "no" stays.** Of the 618 fires of any size that the detector sees
and R02 loses, only 263 were refused themselves; 355 stayed silent because of an earlier "no" (231 burning since the day before, 124 near
a silent spot). Without the first scored days, where the imitation weighs, it is the same: 225 of 413. The live tree sees 385 of the 618.

**3. The afternoon.** At 16 and 17 h R02 has 32 of NOAA's 92 real fires; the detector has 91. From 15 to 18 h the
reviewers keep 38–46% of the real alerts, against 77–81% from 9 to 14 h. A likely reason, not proven: an afternoon alert waits 8.6
hours (median) for the next clear VIIRS look, many fires are out by then, and training calls them "false".

**4. "False" alerts that may be real fires**

- 36% have some sign of fire: a VIIRS / MODIS point nearby within 48 h outside the label's window, a low-confidence point, or NOAA's own alarm. A
  sign is not proof: it can be a neighbour or yesterday's fire.
- Burn scars in Sentinel-2 (130 alerts per group; "false" ones with another fire point nearby left out): a new scar ≥ 5 ha in 32% (19 of 60) of the
  "false" ones both reviewers accept, 18% (20 of 112) of those both refuse, 64% of the real ones. That would mean about 30% are real fires,
  **but the margin is huge (1% to 58%, p = 0.055)**: a hint, not a proof.
- Eight of the largest scars checked by eye: two are clear new burns (2025-02-12 at -27.52, -59.41, about 174 ha; 2024-09-07 at -25.98, -58.75, about 23 ha),
  one is unclear; the others are cloud, crops or an older burn. So the automatic count is too generous. Pictures: `errors/scars_examples.png`
  (rows 1 and 3 are the clear ones). The first was already alarming the evening before, so the corrected scorecard no longer counts
  it as a new false alert; its label in the examples is still "false". List of 224 suspects of R02: `errors/false_maybe_real.csv`.
- No label or target was changed.

**5. Do R01 and R02 complement each other?** A little.

- Alerts out: 650 false or doubtful in both, 296 only R01, 361 only R02. Real: 1,114 in both, 191 only R01, 192 only R02.
- R02 is better in the afternoon and lets out more city and water; R01 is better at night and on bare or shrub land.
- Averaging the two (read per alert, not the scorecard): AUC 0.879 against 0.868 (R01) and 0.861 (R02), and 5 to 12% fewer false alerts for the
  same real ones. To get to 20 a day even the average would refuse half of the real alerts.

## R03, the reviewer that keeps asking (2026-12-29, version 3 of 10)

Kaggle: `fires-followup-r03` (commit 5f86bff), `fires-scorecard-r03`. Model SHA-256 3904bec3…2349ff,
1,989 trees, 669,864 questions of 120 days. Files: `followup/`, `scorecard_r03/`. Settings: "C 0.3 +1" keeps 30% of the real first looks, later
questions 1 stricter in log-odds.

| 30 development days, Argentina | False or doubtful a day | Fires found | Big fires (≥ 100 MW) | D1–D6 | H2 |
|---|---|---|---|---|---|
| W02 live (tree alone) | 63 | 30% | 36 of 37 | ✅ | ❌ 5 hours |
| R01, A, 70% (own answers on the warm-up days) | 36 | 34% | 30 | ❌ | ❌ |
| R02, A, 70% (same) | 39 | 34% | 29 | ❌ | ❌ |
| R02, B, 80%: its fewest that meets D1–D6 (R01: 100) | 69 | 39% | 34 | ✅ | ❌ |
| R02, A, 97%: its fewest that meets D1–D6 and H2 (R01: 159) | 126 | 43% | 35 | ✅ | ✅ |
| **R03, C 0.3 +1: fewest that meets D1–D6** | **14** | 37% | 34 | ✅ | ❌ 14 of 16 hours |
| R03, C 0.4 +1 | 19 | 38% | 34 | ✅ | ❌ 12 hours |
| R03, C 0.5 | 38 | 41% | 35 | ✅ | ❌ 16–19 and 22 h |
| **R03, C 0.97 +2: fewest that meets D1–D6 and H2 (the verdict)** | **129** | 44% | 36 | ✅ | ✅ |

**Verdict: ❌ the success line (≤ 20 with D1–D6 and H2) is not reached.** Speed passes in every setting measured (at 14 a day: 80% of the new fires
seen are flagged before VIIRS, median 250 min before FIRMS).

**Why H2 fails: it goes quiet in the afternoon.** NOAA fires confirmed by satellite and flagged at 16 to 19 h: detector 125 of 128, R03
62 at 38 a day, 34 at 19 a day. The 1,115 spots that alarm at both 14 h and 16 h keep almost the same W02 (2.6 and 2.25), but R03's median
score falls from 0.72 to 0.23. Likely cause: "real" needs a satellite pass in the next 12 h, and after the ~14 h pass the next good one is
at ~01:30, when many fires are out. Those looks are labelled "false" (share real: 42% at 14 h, 19% at 16 h), and the hour is one of
R03's main inputs. So part of its low count is learned from the satellite's timetable, not from the fire: **14 and 19 a day are too good to be
taken at face value.** The scorecard's own afternoon labels have the same weakness.

R01's and R02's rows come from `fires-scorecard-own` (commit 17d22f9, `scorecard_own/`): "always yes" equals the detector for both. With every
target met, R03 (129) is **not** better than R02 (126): its gain is lost in the afternoon.

## R04, R03 with corrected afternoon labels (2026-12-29, version 4 of 10)

Kaggle: `fires-followup-r04` (commit 82e1211), `fires-scorecard-r04` (commit 158bba3). Model SHA-256 1ca71d49…bb999e, 1,999 trees, the same
669,864 questions; 43,939 of 320,917 "false" became "real" and 157,272 weigh half. Files: `followup/R04_report.json`, `scorecard_r04/`.
Checks: always yes = detector ✅, 0 spots without score ✅.

| 30 development days, Argentina | False or doubtful a day | Fires found | Big fires of 37 | NOAA fires at 16–19 h, of 128 | D1–D6 | H2 |
|---|---|---|---|---|---|---|
| R03, C 0.4 +1 | 19.0 | 38% | 34 | 34 | ✅ | ❌ 12 of 16 hours |
| **R04, C 0.3 +1: fewest that meets D1–D6** | **19.6** | 38% | 36 | 48 | ✅ | ❌ 14 hours |
| R03, C 0.5 | 37.8 | 41% | 35 | 62 | ✅ | ❌ 5 hours |
| R04, C 0.6 +2 | 37.3 | 40% | 35 | 65 | ✅ | ❌ 10 hours |
| R03, C 0.93 +1 | 97.6 | 43% | 36 | 119 | ✅ | ❌ 16 and 18 h |
| **R04, C 0.93 +2: fewest that meets D1–D6 and H2 (the verdict)** | **100.3** | 43% | 36 | 121 | ✅ | ✅ |
| R02, A 97% / R03, C 0.97 +2: their fewest that meets everything | 126 / 129 | 43% / 44% | 35 / 36 | 120 / 124 | ✅ | ✅ |

**Verdict: ❌ the success line (≤ 20 with D1–D6 and H2) is not reached.** Speed ✅ in every setting measured.

**Against what was written in advance:** both conditions are met (65 against 62 at about 38 a day; 100 against 129), **but the gain is small.**
- 65 against 62 is three fires. In all hours together R04 flags fewer NOAA fires there (662 against 704): it gains at 16 h and loses in the
  morning, at midday and at 18–21 h.
- 129 → 100 is mostly the pass mark: at 98 a day R03 already flags 119 of the 128 and fails H2 by one fire at 16 h and one at 18 h.
- The large afternoon gain of the cross-validation (38% → 71%) did not carry over to the scorecard.

**Why H2 is so hard.** Fires the detector sees beyond the minimum H2 asks for: none at 18, 21 and 22 h, one at 7, 8, 19 and 20 h, 3 at 17 h, 4 at 16 h. So at
18 h one refused fire out of 22 fails the target. R01 to R04 all need 100 a day or more to meet it. The target stays as it is.

**Information only: unconfirmed alerts a satellite had seen burning in the 3 h before.** R04 at 19.6 a day: 5.2 a day (27%); R03 at 13.7: 1.7 (12%). With
everything met: R04 8.2 of 100, R03 7.9 of 129. So the scorecard's own rule does not explain the distance to 20.

## R05, deep learning on the sequence (2026-12-29): gate not passed

Pictures, last 4 hours and the trees' numbers in one network, with burn scar labels for the afternoon. On 22 held-out training days, joined to the trees, it leaves 2% more false first looks in Argentina
(needed: 10% fewer), so it has no scorecard and spends no version. The last training pass behaved oddly and is not explained: `research/14_stage4_plan.md` section 13, `deep5/R05_report.json`.

## R05 repaired and scored (2026-12-30, version 5): no better than the candidate

The fault was the order of the examples. Repaired, the gate passed (14% fewer), but on the development days the candidate joined with R05 gives 58 a day by the rule (candidate 51), and 1.5 to 5% fewer at equal thresholds.
70% of the unconfirmed alerts start at 15–23 h, where the tree's yes is not reviewed. `scorecard_r05/`, plan section 13. Version 6 (examples really mixed) is ready, plan section 14.
