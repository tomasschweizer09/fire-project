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
- Harvest: `pipeline/s4_1_harvest.py`. Images are read and scored exactly as in the all-day factory, then W02 is
  added; the detector (raw 0.5, `fast`) runs image by image; for each group of new alert pixels it keeps a
  48 × 48 pixel patch (cut to 32 × 32 or less by the versions) of the 7 images up to the alert, plus every
  candidate pixel with its inputs. "New" uses only the same day's history, so it keeps a few more alerts than the
  scorecard (never fewer); step 4.2 makes the exact events and matches them to patches.
- Checks: ≥ 95% of images per day; on development days, W02 computed here equals the Stage 3 scores (dev_v3c).
