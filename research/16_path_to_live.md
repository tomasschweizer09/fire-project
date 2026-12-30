# 16. The best way to a good live model (2026-12-30)

The owner asked for a diagnosis before anything else is trained. Nothing was trained, no Kaggle run, no version used, locked days closed. **Everything below is a proposal: the candidate is unchanged.**

## 1. How the live model (W02) is really doing

Checked against NASA's near-real-time points, same rule as `pipeline/s5_2_trial_check.py`: 491 new alerts in Argentina from 23 to 29 December (6.7 days). Table: `results/stage5/live_23_29dec.csv`.

- ✅ The machinery works: 1,165 of 1,165 images scored, half of them ready within 5.6 minutes.
- ❌ 73 new alerts a day, **24% confirmed**, 56 a day not confirmed. The development days gave 46% and 63. "Not confirmed" includes clouds and fires that were out before the next pass.
- **64% of the unconfirmed start from 15 to 23 h.** Half of all alerts start at 15 and 16 h, and 14% of those are confirmed.
- Weak and short ones are the bulk: 180 of the 371 unconfirmed lasted one or two images and never passed a score of 3.

**A suspicion that was dropped.** The 15 h peak could have come from the satellite's timetable. For the same heat anomaly, W02 is not higher at 15 h, and changing only the sun's height hardly moves it. There are simply more
hot spots at that hour (4 harvest days).

## 2. What blocks the reviewer: a rule of ours

To save the afternoon, the candidate lets the tree's own yes through from 15 to 23 h. That is where the live errors are, so in summer the candidate would fix little.
NOAA's own fire code can do that job: it is already downloaded for every image, it rarely fires, and its afternoon fires are the ones H2 asks for. **New rule: a spot goes out if the reviewers say yes, or if NOAA's strict code
is on it (or next to it) and the reviewers don't find it hopeless** (score above the one that keeps 90% of real first looks). The tree's afternoon yes is removed.

Unchanged scorecard, 30 development days (`results/stage4/combine/noaa_rule.csv`; live, candidate and detector repeat their known numbers exactly ✅):

| | False or doubtful a day | Real alerts | Fires found | Big of 37 | Real spots at 15–16 h NOAA doesn't see (193) |
|---|---|---|---|---|---|
| W02 live | 62.8 | 46% | 30% | 36 | 112 |
| Candidate | 50.6 | 52% | 41% | 36 | 136 |
| **New rule, 0.4** | **38.0** | 58% | 40% | 36 | 84 |
| New rule, 0.3 | 32.9 | 61% | 40% | 36 | 64 |
| New rule, 0.1 (strictest tried) | 22.7 | 66% | 37% | 36 | 33 |

- New rule 0.4 against the candidate: −25% (95% over blocks −29% to −20%); against the live tree −40% (−44% to −32%).
- D1–D6 ✅ in all. H2 ❌ at 18 and 22 h (0.4); one NOAA fire fewer than the live tree at 22 h.
- **The price:** small afternoon fires that NOAA doesn't see. At 15–16 h, 0.4 sends 84 within an hour, the live tree 112. H2 can't show this, because it only looks at NOAA's fires and NOAA is now an input: from now on this column must
  be watched too.
- **Careful:** 21 more settings were tried on the same days as the 84 before. New days must confirm it.

## 3. Would a better network change this?

R05 joined to the trees, under the new rule: 37.1 against 38.0 a day (0.4), 32.2 against 32.9 (0.3), with the same share of fires. In strict settings it keeps more small afternoon fires (73 against 52 at about 30 a day).
So it helps a little, and R06, the same network better mixed, should not be expected to do much more. **It should wait.** What is missing is new information, not another pass over the same 2 km pictures.

## 4. The ruler has a floor

NOAA's strict alerts, under our ruler: 77% real at 7–14 h, 46% at 15–16 h, 37% at 17–19 h. A published check against Landsat gives NOAA's high-confidence pixels 4–7% false alarms [1], in mid-morning and per pixel, so it is not the
same measure. But a drop that large within one day says that many afternoon alerts are called false because nobody could look in time. The target of 20 stays; a second line with this in view would be fairer to read.

## 5. Proposal, in order

1. **One decisive test on new days:** harvest 23–29 December 2026 (GOES-19, summer, never used for anything), score R03 and R04 and compare W02 live, the candidate and the new rule 0.4, all frozen beforehand. It also shows whether the
   reviewers work on GOES-19: only 3 of the 30 development days come from it. It can run on GitHub, one day per machine. No training, no version.
   **Passes if** the new rule leaves at least 25% fewer unconfirmed alerts than W02 live and sends at least 90% as many confirmed ones.
2. **If it passes, it goes live** (owner's decision), first beside W02 for some days. The page shows the reviewed alerts as main ones and the rest as "possible".
3. **A daily check by itself:** NASA keeps near-real-time files for only 7 days, so each day's result must be saved. It gives a test that grows alone.
4. **Then deep learning, with new information:** GOES daytime pictures at 0.5 and 1 km (smoke, bare ground), first on a few hundred afternoon alerts to see if they tell fire from hot ground. If they do, the big training is done once, with them.

1. Hall et al. 2023, https://doi.org/10.1080/01431161.2023.2217983 (abstract; `13_benchmarks.md`, D2 and F3)

## 6. The test on 23–29 December: rules, written before any result (2026-12-30, approved by the owner)

Program `pipeline/s5_4_new_days.py`, job `.github/workflows/new_days.yml`. Nothing is trained, no version is spent.

- **Frozen:** W02 live (raw 2.0, 2 of 3), the candidate (`candidate.json`) and the new rule 0.4 (`results/stage4/combine/candidate_noaa.json`), with the fingerprints of W02, R03 and R04 checked by the program.
- **Days:** 23 to 29 December 2026, Argentine days; the 22nd only as history. They are in neither list of locked days (`results/stage3/days.csv`, `results/dataset_v2/passes_selected.csv`, which ends on 28 November 2026). The Stage 2 plan described
  the locked period as "Jul 2025 – Dec 2026"; the owner named and approved these days, W02 has already been live on them, and the locked lists stay closed.
- **Confirmed** = a VIIRS (NOAA-20, NOAA-21) or MODIS near-real-time point within 5 km in the 12 h after the alert starts, for all systems alike.
- **Passes if** the new rule has at least 25% fewer unconfirmed alerts than W02 live **and** at least 90% as many confirmed ones. One reading; the thresholds are not changed afterwards.
- Also reported, without deciding: the candidate, NOAA alone, 15–23 h apart, day by day, and a 95% interval over the 7 days.
- **Checks:** 2024-12-28 is made again on GitHub and its answers must equal Kaggle's; every spot must have a score; at least 95% of the images of each day.
- **What it can't say:** 7 days of one summer are few; how many fires are missed is not measured, only confirmed alerts sent; it was seen before writing this that W02 live has 24% confirmed on these days.

## 7. Result (2026-12-30): the new rule passes

GitHub run 52803443924, commit 6c7cc19; one reading, thresholds untouched. Files: `results/stage5/new_days/`.

| 23–29 December, new alerts in Argentina | W02 live | Candidate | **New rule** | NOAA's strict code |
|---|---|---|---|---|
| Alerts | 493 | 412 | **264** | 118 |
| Not confirmed, a day | 53.3 | 41.9 | **22.0** | 10.4 |
| Not confirmed from 15 to 23 h, a day | 34.7 | 29.6 | **8.9** | 5.6 |
| Confirmed | 120 | 119 | **110** | 45 |
| Share confirmed | 24% | 29% | **42%** | 38% |

- ✅ **Unconfirmed: 59% fewer than live** (needed 25%; 95% interval over the 7 days 43 to 70% fewer).
- ✅ **Confirmed: 92% as many** (needed 90%). The interval goes from 79 to 104%: with 7 days this one is not certain.
- ✅ Checks: 144 of 144 images every day; every spot has a score; 2024-12-28 remade on GitHub gives Kaggle's 10,938 answers (largest difference 2e-16).
- NASA's MODIS file ended on 30 December at 08:09 UTC, the VIIRS ones at 15:43 and 16:30: a few of the last alerts could lack a MODIS confirmation, for all systems alike.

**Looked at afterwards, decides nothing** (`kept.py`, `live_confirmed_kept.csv`): of the 120 confirmed live alerts, the new rule also flagged the place for 102, usually 10 minutes earlier (median): 15 of 15 with a NASA point of 50 MW or more, 41 of 48 from 10 to 50, 45 of 56 under 10 (one has no size).

**Still short:** 42% confirmed, when the owner's target is at least half. H2 also fails at 18 and 22 h on the development days (section 2).

**Next, for the owner to decide:** run it live beside W02. The live program doesn't ask the reviewers yet; that part has to be built and checked against these days first.
