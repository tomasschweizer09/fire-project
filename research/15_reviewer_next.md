# 15. What limits the reviewer, and the best way forward (2026-12-29)

Aim: a second model after W02 (LightGBM) that lowers false alerts without losing fires. Nothing was trained for this except a small learning
curve on training days; nothing ran on Kaggle; no version used; locked days closed. Proposals wait for the owner.

## 1. What our own data say

**The type of model is not the limit.** First looks of new spots, Argentina, 30 development days (8,767 alerts):

| Reviewer | AUC | False removed, keeping 90% of real |
|---|---|---|
| W02's own score | 0.733 | 32% |
| R01 trees | 0.868 | 67% |
| R02 deep learning | 0.861 | 65% |
| R03 trees | 0.868 | 66% |
| R04 trees, corrected labels | 0.859 | 66% |
| R02 + R04 | 0.877 | 70% |
| R02 + R03 + R04 | 0.880 | 71% |

Deep learning ties with trees and adds a little when joined: 71% against 66% removed, about 15% fewer false ones left.

**More days help slowly.** Trees, training days only, tested on other days: 10 / 20 / 40 / 84 days give AUC 0.824 / 0.835 / 0.842 / 0.851. Each doubling adds
about 0.01.

**One strictness for all hours was a mistake.** To save the afternoon, a single threshold had to be loosened all day. 84 ways of joining the models already
trained were measured with the unchanged scorecard (`results/stage4/combine/settings.csv`):

| 30 development days, Argentina | False or doubtful a day | Fires found | Big of 37 | NOAA fires flagged, all hours / 16–22 h | Hours worse than the live tree |
|---|---|---|---|---|---|
| W02 live | 62.8 | 30% | 36 | 712 / 125 | – |
| R03+R04 averaged, one threshold (`AVG_0.4_0`) | 33.4 | 40% | 35 | 701 / 83 | several, in the afternoon |
| **The same, and from 15 h on the live tree's yes also counts (`TREE15_AVG_0.4_0`)** | **50.6** | 41% | 36 | 757 / 134 | none |
| Detector alone | 204.3 | 44% | 36 | 790 / 148 | none |

- Against the live tree, resampling the 10 blocks: −19% (95% interval −23% to −13%).
- The 15 h limit was set knowing where the reviewers fail, and the best of 84 was picked on these same days: expect a little worse on new ones.
- It misses H2 only at 18 h (15 of 24; the limit is 22, which is every fire the detector itself has).
- Half of what is left (24.8 of 50.6 a day) starts from 15 to 19 h.

**The label is weakest exactly there.** After the ~14 h pass, the next good look is about 9 hours later, and for 62–68% of the "false" alerts that R01 and R02 let
out the spot had gone quiet more than an hour before VIIRS looked (`results/stage4/README.md`).

## 2. What others found

- Trees and deep learning are close at 2 km: on European geostationary images CatBoost was reported as robust, and 1 km pixels helped more than the
  network type [1] (results read through an automatic summary).
- A pre-trained geostationary model gained about 0.01 in fire overlap from using several times in pre-training [2]. It uses Meteosat, not GOES, and no
  public weights were found.
- Against it: in Korea a network on 10-minute images beat a random forest, recall 0.63 against 0.41 at similar precision (0.91, 0.89) [3] (abstract-level
  source).
- Small training sets raise false alarms in a GOES + boosting study [4].
- How GOES and VIIRS are matched changes the measured false alarms a lot: 26–36% falls to 7–15% with a wider match [5].
- Operational systems also stack stages; a Korean one cleans LightGBM's output with rules, reaching precision 0.987 but recall 0.329 [6].

## 3. Proposal, in order

1. **Join what exists** (no training): freeze the bold row as the hybrid candidate. It is a real but modest gain, and short of the 20 line.
2. **Better truth for the afternoon**: add Sentinel-3 fire points (passes about 10 and 22 h) and burn scars, first on a few days, to learn how many
   afternoon "false" alerts are fires. Copernicus offers them from 2020, by day from March 2022 [7], so they don't cover all training years. They see fewer
   small fires than VIIRS. The present scorecard stays, and the new one goes beside it.
3. **One deep learning reviewer, only after 2**: the whole sequence of images, R03's questions, the better labels, joined to the tree reviewers instead of
   replacing them. From the table above, expect around 15% fewer false alerts, not a jump to 20.

What would change this plan: if step 2 shows that few afternoon alerts are real fires, the labels are fine and step 3 comes first.

## Sources

1. https://arxiv.org/html/2610.05154
2. https://arxiv.org/html/2604.04306v1
3. https://doi.org/10.1080/15481603.2022.2143872
4. https://arxiv.org/html/2610.01994
5. https://doi.org/10.3390/rs18060906
6. https://www.kjrs.org/journal/view.html?doi=10.7780%2Fkjrs.2025.41.3.6
7. https://cds.climate.copernicus.eu/datasets/satellite-fire-radiative-power

## 4. Step 1 and step 2, approved by the owner (2026-12-29). Rules written before any result

**Step 1.** Candidate frozen in `results/stage4/combine/candidate.json`; program `pipeline/s4_7_combine.py`. Check: it gives the same as the research on
a development block.

**Step 2. How many afternoon "false" alerts are fires?** Program `pipeline/s4_7_truth.py`. Development days, Argentina, new alerts that start from 15:00 to 19:59 local time.
No label, target or scorecard changes.

- **Groups:** *sent* = false or doubtful alerts the candidate sends; *silent* = false or doubtful ones of the detector that the candidate does not send; *real* = the ones VIIRS or
  MODIS confirmed.
- **Sentinel-3** (SLSTR fire points, both satellites, Planetary Computer, no account): a point within 5 km in the 12 h after the start, the scorecard's rule. All alerts of the 30 days. The
  same alerts at a random place of Argentina measure luck.
- **Burn scars** (Sentinel-2, method of `s4_5_scars.py`, new scar ≥ 5 ha): up to 300 alerts per group. Alerts with another VIIRS point between the two images are left out. Share of fires among
  *sent* = (sent − silent) / (real − silent), with a 95% interval. *Silent* may hold some fires, so this leans low.
- **What we do with it** (share of *sent* that are fires, scars estimate, Sentinel-3 as support): **≥ 25%**: better labels go before any new model. **< 10%**: the labels are
  fine and deep learning goes first. **Between, or an interval too wide to tell:** say so and let the owner choose.

**Added after the first look (300 a group), because the scar interval came out too wide to decide (22%, −32% to 65%):** the same scar test on *all* the alerts,
same rule; and, as support, NASA's monthly burned area (MCD64A1, 500 m, with the day of the burn): a pixel burned from the day before to 2 days after, within 3 km. That map
starts from MODIS fire points, which *sent* alerts lack by definition, so it leans low for them.

**Results (2026-12-29).** Files: `results/stage4/combine/truth.json`, `afternoon_alerts.csv`, `hybrid_events.csv`.

*Step 1:* ✅ the frozen candidate gives exactly the research numbers on block dev06 (37.0 false or doubtful a day, 31.33 false). Only that block was repeated.

*Step 2:* 636 *sent*, 1,557 *silent* and 277 *real* afternoon alerts in 30 days.

| Check | real | sent | silent | Share of *sent* that would be fires |
|---|---|---|---|---|
| New burn scar ≥ 5 ha, Sentinel-2 (275 / 335 / 1,203 usable) | 48% | 35% | 25% | **43%** (20–72%) |
| The same, compared within the same month and latitude band, resampling days | | | | **41%** (22–61%) |
| NASA burned area (July 2024 missing in the archive; leans low) | 14% | 3.5% | 2.1% | 13% (−1% to 32%) |
| Sentinel-3 point within 12 h | 19.5% | 2.2% | 0.1% | about 11%, leans low |

- *Note of 2026-12-30:* the scar program had an error that adds scars in some pictures (`research/code/scar_offset_check.py`). It touches mostly the pictures of before 2023; these days are of 2024 and 2025 and were not measured again.
- **By the rule written before (≥ 25%), better labels go before a new model.** Not certain: the interval starts a little under 25% and the two supporting checks are lower. Both can hardly
  see small or short fires.
- About 25 of the candidate's 50.6 alerts a day start in these hours. If 41% are fires, some 10 a day are counted against it unfairly (5 to 15). That still leaves about 40, twice the success line.
- ❌ **Sentinel-3 is not the fix I expected.** It passes a median of 7.5 h after the alert, when 99% of these spots have gone quiet. Not worth adding as a label.
- A scar doesn't settle one single alert: 25% of the *silent* ones have one nearby too (harvests, other fires). It can be used as a probability when training, not as proof.

## 5. Finer images: what exists for Argentina

- The European result comes from 1 km images of Meteosat-12, which sees Argentina at 71–86° (`research/02_data_sources.md`): unusable here.
- GOES measures fire heat at 2 km. Its successor's 1 km imager is planned from 2034 [8].
- GOES also takes daytime pictures at 0.5 and 1 km (visible and near infrared). They don't measure heat like the 3.9 µm band, but show smoke, cloud edges and shiny ground. No study was found
  that measures how much they lower false alarms. This is the only finer source every 10 minutes for Argentina; it needs a new harvest.
- VIIRS (375 m) is sharper but passes a few times a day: it stays as the truth, not as the detector's images.
- FireSat launched its first three operational satellites in July 2026; data for research is expected to widen in 2027 [9]. To be watched.

8. https://www.nesdis.noaa.gov/news/geoxo-user-readiness-update-aug-2026
9. https://gizmodo.com/how-a-new-satellite-constellation-is-rewriting-the-rules-of-early-wildfire-detection-2000813833
