# Stage 4 plan: a deep learning reviewer for the tree model's alerts

*Approved by the owner on 2026-12-22, with the five proposals of §5 as written: success line ≤ 20 false or doubtful
new alerts a day, ~120 training days, 10 versions at most, opening 3 tests W02 alone and the hybrid, S4 / D7 optional.*

## 1. The idea in plain words

The tree model (W02, `results/stage3/MODEL_CARD.md`) is good at **not missing fires** but raises many false alarms:
it looks at one pixel and its close neighbours, so it confuses fires with sun glint, hot roofs and cloud edges.

Stage 4 adds a **reviewer**. The work is split in two:

1. **Detector (exists):** W02 set to be sensitive (raw 0.5, `fast` rule) marks every suspicious spot, every 10 minutes,
   at every hour. On the development days it caught 44% of all fires and 97% of fires ≥100 MW, with ~204 false or
   doubtful new alerts a day.
2. **Reviewer (new, deep learning):** for each new alert it looks at a **patch of image around it** (about 64 × 64 km)
   and at **the last hour of images**, and decides "real fire" or "not a fire". A fire is a hot spot that persists or
   grows; a glint or a cloud edge has a shape and comes and goes.

The reviewer can only remove alerts, never add fires: detection is capped by the detector (44% of all fires).
To reach 10 false alerts a day it must drop about 19 of every 20 false alerts while keeping almost all real ones.

On the web page the two run side by side: "tree alone" (W02 at 2.0) and "tree + reviewer".

## 2. Targets (to be fixed by the owner before any run)

Same three questions and the same scorecard as Stage 3 (`research/13_stage3_plan.md` §2), development days for all
choices, Argentina, all hours.

| | Proposal | Why |
|---|---|---|
| Detection | D1–D6 as in Stage 3 (≥90% of fires ≥100 MW, … ≥30% of all fires, beats NOAA strict in every size) | Unchanged |
| Hours | H2 (`pipeline/s3_8_hours.py`): in every hour, share of NOAA's real fires already flagged ≥ E13's − 0.10 | No blind hours, from the start |
| False alarms, **success** | ≤ 20 new false or doubtful alerts a day (W02 alone: 63) | A clear win: 3 times fewer than the tree |
| False alarms, **full target** | ≤ 10 (F3 of Stage 3) | The owner's target since 2026-12-16 |
| Speed | S1–S3 as in Stage 3 | The reviewer only uses images up to the alert, so it adds no delay |

Choice rule: among the reviewer versions meeting D1–D6 and H2, the one with the fewest false or doubtful new alerts
a day. If none reaches the success line, the result is reported as it is and the hybrid is not shipped.

## 3. Steps

| Step | What | Where | Check, fixed in advance |
|---|---|---|---|
| 4.1 | **Training days.** Pick ~120 days in 2019–2023 (fire season weighted, every month represented, none near the development or locked blocks). Run the all-day factory on them and score them with W02 | Kaggle, ~30 runs of 4 days, ~1 day wall time | ≥ 95% of images done per day |
| 4.2 | **Training examples.** Every new alert of the sensitive detector on those days becomes one example: patch of 32 × 32 pixels, 7 images (60 minutes up to the alert), bands 7, 14, 15, 6 and the 7−14 difference, plus a few numbers (W02 score, hour, sun angle, "normal for this hour", static hot spots). Label = the scorecard's confirmation: real (VIIRS/MODIS within 12 h), false (clear-sky VIIRS look, no point), doubtful left out | Kaggle | ≥ 10,000 real and ≥ 10,000 false examples; no example from 2024 or later |
| 4.3 | **Simple baseline first.** A tree model on per-alert summary numbers (how long it lasted, growth, shape, cloud nearby) | Kaggle CPU | The deep learning model must beat it, or the simple one is shipped instead |
| 4.4 | **First deep learning reviewer.** A small convolutional network (about 1 million weights) on the patches, trained on Kaggle's free GPU (weekly quota, about 30 hours; checked at launch) | Kaggle GPU | Trains in under 3 h; learning curves saved |
| 4.5 | **Up to 8 more versions** (patch size, time window, inputs, model size), each judged on the development days with the full scorecard | Kaggle | Max 10 versions in total, counted in `LOG.md` |
| 4.6 | **Freeze** the reviewer, its threshold and the detector setting; SHA-256 on Kaggle | | Committed before the locked days are opened |
| 4.7 | **Locked test, opening 3 (the last)**, once: W02 alone (its first locked test) and W02 + reviewer side by side | Kaggle | Logged in `results/model_v2/test_openings.md` before running |
| 4.8 | Model card, `LOG.md`, status | | |

## 4. What could go wrong

- **Weak labels.** "Real" needs a polar satellite to confirm within 12 h; fires under cloud become "doubtful" and are
  left out, so the reviewer sees fewer hard real cases. Same weakness as the scorecard, so measurements stay fair.
- **The detector caps detection.** Fires W02 misses even at 0.5 can't come back (56% of all fires, mostly < 10 MW).
- **Leaks.** Neighbouring days share fires; training days are kept away from the development and locked blocks.
- **GPU and 12-hour limits.** Small model and patches stored once (≈ 2 GB), so each training run is short.
- **The baseline may win.** If summary numbers per alert already remove most false alarms, the network may add little;
  4.3 measures that before spending GPU time.

## 5. Decisions for the owner

1. The false-alarm success line: 20 a day (proposal), or another number.
2. Training days: ~120 (proposal, about one day of Kaggle runs), more or fewer.
3. Experiment budget: 10 versions in total (proposal).
4. Opening 3 tests both W02 alone and the hybrid (proposal), being the last opening.
5. Optional before opening 3: collect ≥ 20 public fire report times (S4) and a burned-area map (D7), the two
   measures still missing.

## 6. How step 4.1 is done (written before running, 2026-12-22)

- Days: `pipeline/s4_1_days.py` → `results/stage4/harvest_days.csv`. 120 training days in 2019–2023 drawn at random
  among the 555 days W02 never saw in training (11 per month July–March, 12 in August, 7/7/6 in April–June), plus
  the 30 scored development days (the reviewer is judged there). 25 Kaggle runs of 6 days, one day per worker.
  *Corrected 2026-12-23, before harvesting any of them:* 11 drawn days were before 3 April 2019, when GOES-16 took a
  full image every 15 minutes, not 10, and the pipeline can't use them. Each was replaced by another random allowed day
  of the same month; the other 109 stay.
- Harvest: `pipeline/s4_1_harvest.py`. Images are read and scored exactly as in the all-day factory, then W02 is
  added; the detector (raw 0.5, `fast`) runs image by image; for each group of new alert pixels it keeps a
  48 × 48 pixel patch (cut to 32 × 32 or less by the versions) of the 7 images up to the alert, plus every
  candidate pixel with its inputs. "New" uses only the same day's history, so it keeps a few more alerts than the
  scorecard (never fewer); step 4.2 makes the exact events and matches them to patches.
- Checks: ≥ 95% of images per day; on development days, W02 computed here equals the Stage 3 scores (dev_v3c).

## 7. Where Stage 4 stands, and what to do next (2026-12-24; start here in a new session)

**Done.** Plan approved, 150 days chosen, harvest program written, trial run on Kaggle finished and checked:
- Kernel `fires-harvest-smoke` (commit b632d1b): 20 of 20 images, 311 alerts with patches, no errors.
- W02 there equals the Stage 3 scores exactly on every shared pixel (largest difference 0). The report's
  `missing_here` (2,771 and 9,026 pixels) is not a fault: those pixels were in the Stage 3 files only because W01 or
  W03 scored them above -2; W02 and E13 are below -2 on all of them, and none is a NOAA fire. `check_dev` now leaves
  them out.

**Jobs ready (2026-12-23).** `pipeline/s4_1_days.py` now also writes one job per run (`kaggle/jobs/harvest_<run>.json`)
and the queue (`C:\fires-data\kaggle\queue_harvest.json`), with the right kernels attached.

**Next, in order.**
1. Done: job files and queue.
2. Done: `fires-harvest-train05` alone, 8 h 35 min, 864 of 864 images, 13,485 alerts, 1.5 GB. Six days per run fit.
3. Launched 2026-12-24 (approved by the owner): the other 24, 5 at once, plus 6 repeats (§9), about 52 hours. If the queue stops, run
   `uv run python -X utf8 pipeline/s3_queue.py C:/fires-data/kaggle/queue_harvest.json` again: it repeats no run.
   Log: `C:\fires-data\kaggle\queue_harvest.log`.
4. Check the harvest when it is complete: at least 95% of images per day (2024-09-08 can't reach it, NOAA lacks files),
   and W02 equal on the development days.
   Also: `images_with_errors` 0 in every report, and `fires-harvest2-train00`–`05` equal to the first versions.
5. Step 4.2 (written, tried on 2 days): kernels `fires-examples-a` (`kaggle/jobs/examples_a.json`, train00–09) and
   `fires-examples-b` (the rest), each with the harvest kernels of its runs attached: **`fires-harvest2-<run>` for train00–05** (never both
   versions), `fires-harvest-<run>` for the others. It keeps the `_after` images since 2026-12-25. Check: ≥ 10,000 real and
   ≥ 10,000 false training examples in total.
6. Step 4.3 (written, tried on 2 days): kernel `fires-baseline` (`kaggle/jobs/baseline.json`) with both examples kernels
   attached. It is version 1 of 10.
7. Written 2026-12-25: scorecard with the reviewer inside, `pipeline/s4_scorecard.py`, options A and B of §9. Kernel
   `fires-scorecard-r01`. **Steps 5 to 7 are in the same queue as the harvest and start by themselves** (copy of the queue:
   `kaggle/queue_stage4.json`).
8. Step 4.4, deep learning: R02 (`pipeline/s4_4_train.py`) and its scorecard are in the queue too and start when the examples
   are ready (owner, 2026-12-25).
   The phone number of the Kaggle account is verified (owner, 2026-12-24); the weekly GPU
   quota is checked at launch.

Results and checks so far: `results/stage4/README.md`.

Limits that still hold: 10 reviewer versions at most, all choices on the development days, the locked days stay closed
until opening 3, and no new loops beyond this plan without the owner. The live page (`docs/live.md`) runs by itself and
doesn't depend on this stage.

## 8. How steps 4.2 and 4.3 are done (written before running them on all the days, 2026-12-24)

- **4.2** `pipeline/s4_2_examples.py`: the scorecard's own events and label rules on each harvested day. The cloud masks
  of the next day's passes, which the harvest lacks, are read from NOAA. Patches are cut to 32 × 32; the harvest
  keeps 48 × 48 if a version needs more.
- **4.3** `pipeline/s4_3_baseline.py`: LightGBM on 76 numbers per alert, real against false, all alerts of the region
  with the same weight. Fixed settings; the number of trees comes from a 5-part cross-validation by groups of days.
  The threshold is chosen later, on the development days, with the scorecard.

## 9. What a "no" means, and looking again (owner, 2026-12-24)

The reviewer looks at an alert when it appears. If it says "not a fire" and the spot stays hot, what then?

- **A. The "no" holds** for the event and for new alerts within 5 km during 24 hours. Simple, but live, a fire that
  starts small and unclear would stay silent all day.
- **B. Look again** 10 and 20 minutes later; after three "no" answers it holds as in A. Clear fires go out at once,
  unclear ones up to 20 minutes later. Three chances to be wrong too, so each look may need a stricter threshold.

The owner chose to collect the data for B now, while most runs had not started. Both can be compared on the development
days with the same scorecard. Live, looking again costs almost nothing (a few patches per image, on GitHub, not on Kaggle).

**What changed in the harvest:** a new file per day, `<date>_after.npz`, with the same places 10 and 20 minutes after each
alert. The other files don't change. The six runs started before the change (train00–05) are run again as
`fires-harvest2-train00` to `05`, at the end of the queue; their first versions serve as a check (patches and tables must
be identical).

## 10. Proposals for version 3 (2026-12-28; the owner approved option 1 and the warm-up harvest the same day)

Why: `results/stage4/README.md`, "What R01 and R02 get wrong". The gains are estimates, not results.

| | What | Expected gain | Cost |
|---|---|---|---|
| **1 (recommended)** | **A reviewer that keeps asking.** While a silent spot stays hot, ask again with its whole history (how long, how it grew, W02's scores), also for spots burning since the day before | Recover part of the 385 fires (of 618 lost) that the live tree does see; 7 of the 8 big ones R02 loses are among them. Fires from 33% to about 36–40% at a similar strictness, and D1 within reach. Alerts a day: similar or a few more | One training run on Kaggle; the harvest already has every candidate pixel of the day |
| 2 | **Cleaner training labels.** Leave out the "false" alerts VIIRS could not refute (the spot stopped alarming more than an hour before the look) | Mainly the afternoon (15 to 18 h, where 4 to 5 of every 10 real alerts are kept) and H2. Little change in alerts a day: the scorecard still counts them | One training run; removes up to about half of the "false" examples |
| 3 | **Average R01 and R02.** No training | 5 to 12% fewer false alerts for the same fires: about 35 to 38 a day at the strictest setting | Almost nothing |

None is expected to reach 20 a day by itself: with today's scores that means refusing half of the real alerts.

**Before version 3, not a version:** harvest the 10 warm-up days (about 2 Kaggle runs of 8.5 hours), so that the reviewer's own answer
replaces the imitation. Today D1 passes or fails by one fire that depends on it.

## 11. Version 3: the reviewer that keeps asking (written before any result, 2026-12-28)

Programs: `pipeline/s4_6_looks.py` (the questions), `s4_6_train.py` (R03), `s4_6_warm.py` (R01 and R02 on the warm-up days),
`s4_scorecard.py` option C. Queue: `kaggle/queue_r03.json`.

- **When it is asked.** At a spot's first image, and after a "no" at every later image where it still alarms. The first yes sends it.
  Every spot is asked by itself, also those near a silent one or burning since the day before and silent.
- **What it sees.** The detector's inputs now; the place's history that day within 3 pixels (duration, trend, strongest moment,
  pixels, NOAA's alarms, drift); the patch summary from when it first alarmed. Never anything after the question.
- **Model.** One LightGBM, R01's settings, 120 training days, each spot weighs the same. Labels are the same rules, applied at the
  time of each question. Nothing is searched. It counts as version 3 of 10.
- **Thresholds.** Keep 100% to 30% of the real first looks (17 values); later questions use the same threshold or a stricter one (+1, +2 in
  log-odds): 51 settings. R01 and R02 had 52 each, so the luck of picking the best is similar.
- **Verdict.** As in §2: fewest false or doubtful a day among those meeting D1–D6 and H2; success ≤ 20.
- **Is the idea better?** Compared with R01 and R02 with their own warm-up answers: fires found and big fires at a similar number of
  alerts, and the fewest alerts that meet D1–D6. Speed is watched: a late yes makes the lead shorter.
- **Checks on Kaggle:** "always yes" equals the detector alone; less than 1% of spots without a score; R01 and R02 reproduce a development day.

## 12. Version 4 (R04): labels that don't follow the satellite's timetable (written before any result, 2026-12-29)

Approved by the owner on 2026-12-29. Program: `pipeline/s4_6_train.py --name R04 --seen_hours 3 --unproven 0.5`. Queue: `kaggle/queue_r04.json`.

**Why.** R03 goes quiet from 15 to 19 h. On the 120 training days, 33% of the "false" looks of 15–16 h had a VIIRS or MODIS fire point within
5 km in the 3 h before: the rule only looks at the 12 h after, and there the next pass is about 9 h away.

**Tested first, by cross-validation on training days only** (two separate thirds of the days, 3 parts, 200 trees; no development day, no version
spent). All at the same strictness: 10% of the "false" looks that a pass did check are accepted. Share accepted, Argentina:

| Labels for training | NOAA fires confirmed, 15–19 h | Same, other hours | False never checked |
|---|---|---|---|
| As in R03 | 53–56% | 92% | 16% |
| Leave out the false never checked (option 2 of §10) | 99% | 95% | **62%: accepts almost everything at 17–23 h. Dropped** |
| Real also if seen in the 3 h before | 75–77% | 88–89% | 15% |
| The same, and the false never checked weigh half (**chosen**) | 82% | 91% | 22% |

Taking the hour and the sun's height out of the inputs changed little. "Confirmed" uses the new rule; with R03's labels 15–19 h goes from 38% to 71%.
The second and last rows were each tested on one third only.

**Rules**
- Training labels: real = a point within 5 km in the 12 h after **or the 3 h before**; a "false" that no VIIRS pass looked at while the spot still alarmed
  (up to 1 h after its last question) weighs half. Everything else is R03: inputs, settings, 120 days, thresholds, option C.
- The scorecard, its labels and the targets do not change. Verdict as in §2. One version, 4 of 10; nothing is searched on the development days.
- Reported beside it, for information only: how many "false or doubtful" alerts had a fire point in the 3 h before.
- **What would count as better than R03:** more NOAA fires flagged at 16–19 h at about 38 alerts a day (R03: 62 of 128), and fewer alerts to meet
  D1–D6 and H2 (R03: 129).
- Known limit: doubtful looks were left out when the questions were made, so those seen in the 3 h before are not recovered.

**Result (2026-12-29).** ❌ Success not reached: 100 a day with D1–D6 and H2 (R03 129, R02 126). Both "better than R03" conditions are met, by little (65 against
62 of 128 at about 38 a day). Details: `results/stage4/README.md`, "R04".

## 13. Version 5 (R05): a deep learning reviewer that sees the sequence, joined to the trees (written before any result, 2026-12-29)

Approved by the owner on 2026-12-29 (scar search, and training). Why: `research/15_reviewer_next.md`. Programs: `pipeline/s4_8_scars.py`, `s4_8_labels.py`, `s4_8_sequences.py`, `s4_8_train.py`.

**Step 1, labels.** Burn scars around every unproven afternoon "false" spot of the training days (22,812 spots, 15:00–19:59, whole region), plus 3,000 "false" ones a pass did check and 2,500
real ones. In each latitude band (north of 20°S, 20–28°S, south of 28°S), with r, b and u the share with a new scar ≥ 5 ha among real, checked and unproven spots:
- share of fires among the unproven, π = (u − b) / (r − b), kept between 0.02 and 0.6;
- the training answer of an unproven spot is a probability: with scar π·r/u, without π·(1 − r)/(1 − u), and π when there is no usable image or VIIRS saw another fire there between the two images.
- Other looks keep R04's labels and weights. If r − b < 0.10 in a band, scars say nothing there and R04's labels stay.
- Development labels, targets and the scorecard don't change.

**Step 2, network.** It answers the same questions as R03 and R04 with three views, nothing after the question: the image patches (the hour before the spot first alarmed, and 10 and 20 minutes later when
already past), the place's last 4 hours image by image, and the trees' 122 numbers. About 1 million weights, 10 passes, nothing searched.

**Step 3, joining.** Score = average, in log-odds, of the candidate's score (R03 and R04) and R05's.

**Gate, on training days only.** The first of the 5 groups of days is held out; trees and network learn from the other four. First looks of new spots, Argentina, real against checked "false" (R04's
"real", without soft labels). **The scorecard runs, and version 5 is spent, only if joining leaves at least 10% fewer false looks than the trees when 90% of the real ones are kept.** If not: stop and report.

**What counts as better than the candidate (50.6 a day):** same program as the candidate (tree's yes counts from 15 h); among the thresholds, fewest false or doubtful a day with D1–D6 and
no hour of 7–22 h below the live tree. Better = at least 10% fewer than 50.6. The success line (≤ 20 with D1–D6 and H2) stays.

**Note added on 2026-12-30: these scars were measured wrong.** The program darkened some pictures that needed no correction, and scars appeared that aren't there. On 377 spots measured both ways (Argentina), the share with a scar goes from 68 to 60% (real), 32 to 20% (checked false)
and 40 to 31% (unproven). The share of unproven spots that would be fires hardly changes (23 and 26% on that sample), but a quarter of the unproven spots R05 learned as "with scar" have none. `pipeline/s4_5_scars.py` is repaired; the labels are not remade. **Remake them before R06.** Check: `research/code/scar_offset_check.py`.

**Step 1 done (2026-12-29, before any training).** All 28,312 spots looked at (26,785 usable). Share with a scar, real / checked false / unproven: north of 20°S 51 / 23 / 34%, 20–28°S 56 / 24 / 28%,
south of 28°S 65 / 24 / 29%. So about 40%, 15% and 11% of the unproven afternoon spots would be fires (mean answer 0.20, against 0 with half weight in R04). `results/stage4/scars_train/soft.json`.

**Step 2 result (2026-12-29): the gate did not pass ❌.** Trained on Kaggle (commit 46cee8d, 47 minutes, SHA-256 2ddfc31a…2884b8). On the 22 held-out training days, first looks in Argentina, joining R05
leaves 2.3% **more** checked false looks than the trees alone, keeping 90% of the real ones (needed: at least 10% fewer; 95% interval over days: from 10% more to 8% fewer). AUC: trees 0.898, network 0.882,
joined 0.901. Over the whole region: 0.888, 0.884, 0.898, with 11% fewer. By the rule the scorecard was not run and version 5 is not spent (4 of 10 used). R05's answers for the development days were not looked at.

**Something odd, not explained.** In the last pass the training error went up (0.3752 to 0.3805; also in the second training, 0.3703 to 0.3752) and the held-out AUC of the network fell from 0.900 to 0.882, when the
learning rate is almost zero and nothing should change. After passes 5 to 9 joining left 10 to 15% fewer false looks. Taking one of those passes now would be choosing by the result, so it was not done.
Checked without finding the cause: the schedule is right, and in a small repeat without a GPU the weights hardly move in the last pass. Not checked: the GPU's reduced precision. The network's
stored averages (batch normalization) are a suspect: with one day of training data the error is 0.470 with them and 0.448 without.

**Repeat (approved by the owner and written before its result, 2026-12-29).** Once, on Kaggle, no version spent. Same days, labels, network and seed, trained twice on the four groups of days:
- **"as before"**: the same training, measuring after every pass how much the weights move, the gradients, skipped steps, and the error on 8,192 fixed training questions with stored and with fresh averages. Every pass is saved.
- **"repaired"**: the three suspects removed at once: no reduced precision, no short last batch, and the stored averages worked out again after each pass.

The gate is the same (at least 10% fewer) and reads **only the last pass of "repaired"**, whatever "as before" gives. If it passes: training on all the days, and the scorecard (version 5 is then spent). If not: R05 is
closed, without a third try. It is a second look at the same held-out days, whose uncertainty is about ±9 points, so a narrow pass is weak evidence; the scorecard decides.

**Result of the repeat (2026-12-30): the gate passes ✅, and the cause is found.** Commit 9eb8943, 88 minutes, SHA-256 cece5a9e…d5c003, `results/stage4/deep5/R05_repeat_report.json`.
- "Repaired", last pass: joined, **14.1% fewer** checked false first looks in Argentina, keeping 90% of the real (needed 10%; 95% over days: 6% to 25%). AUC: trees 0.898, network 0.906, joined 0.910.
- "As before" repeated the first run exactly (2.3% more).
- **Cause: a mistake in the program.** Two questions per spot were drawn, but the way of drawing left the questions of long-lived spots first and those of short-lived ones last: real ones go from 52% in the first
  tenth of a pass to 17% in the last. The stored averages of the batch normalization came from that last stretch, so they did not fit the rest. In the last pass the network can no longer follow the change, which also
  explains the rise in training error. Working the averages out again fixes the scores; reduced precision was not needed to explain it.
- The order itself is still uneven in the repaired training. It was not corrected and tried again: that would be a third try. It is noted for a later version.

As the rule says: scorecard launched, **version 5 of 10 spent**. The scorecard program picks R05 by its fingerprint.

**Scorecard of version 5 (2026-12-30): not better than the candidate ❌** (commit a519465, `results/stage4/scorecard_r05/`; 0 spots without a score ✅, always yes = detector alone ✅).
- By the rule: **58.2** false or doubtful a day, 42% of fires, 36 of 37 big. Candidate: 50.6, 41%, 36 of 37. Lower thresholds (49.8 and 46.3 a day) find fewer of NOAA's fires than the live tree at 9 h, by a few fires.
- Same threshold, with and without R05: 46.3 / 47.0, 49.8 / 50.6, 52.9 / 55.2, 58.2 / 59.7, 67.3 / 70.5 a day, with the same share of fires or 0.2 points less. So R05 helps, 1.5 to 5%, not the 14% of the gate.
- Meeting D1–D6 and H2: 103 a day (R04 100). Success line (≤ 20) ❌.
- **Why so little.** First looks of the development days (AUC, trees / joined): 0.875 / 0.884 outside 15–23 h, 0.848 / 0.852 at 15–19 h. And with the lowest threshold 842 of the 1,204 unconfirmed alerts (70%) start at 15–23 h,
  where the tree's own yes goes out without asking the reviewer. No reviewer can lower those while that rule stays.

The candidate doesn't change. 5 of 10 versions used.

## 14. Version 6 (R06): the same network with the questions really mixed (written 2026-12-30, ready, not launched)

The owner asked to have it done properly or left ready. `kaggle/queue_r06.json`, `pipeline/s4_8_train.py --mixed --name R06 --held 1`.
- **One change:** after drawing two questions per spot, their order is mixed again. Checked on the 120 training days: real ones per tenth of a pass were 52% to 17%, now 38–39% throughout. Everything else as in the repaired R05.
- **Gate on days not used before to decide:** group 2 of the 5 (26 days). R05's way is trained on the same days to compare. The scorecard runs, and version 6 is spent, only if R06 joined to the trees leaves at least 10% fewer
  checked false first looks in Argentina than the trees **and** at least 10% fewer than R05 joined. The second bar is high on purpose: 14% on the gate was worth 1.5 to 5% on the scorecard.
- Better = the same as in section 13: at least 10% fewer than 50.6 a day. One training; no second try.
