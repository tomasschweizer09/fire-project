# 18. Four steps approved by the owner (2026-12-30): rules written before any result

The owner approved: saving NASA's points, checking about 150 labels by eye, a trial of new information, and putting the new rule live on the page. Nothing here opens the locked days or spends one of the 10 versions.

## 1. NASA's points, saved every day

`pipeline/s5_5_nasa_points.py`, `.github/workflows/nasa_points.yml`, branch `nasa-points`. NASA's quick files hold 7 days; the job runs twice a day on GitHub and repairs up to 6 missed days. The first days (from 23 December) come from
the copies used in the test of `16_path_to_live.md`.

## 2. The new rule, live

Program `pipeline/s5_6_live_rule.py`, workflow `live_rule.yml`. It starts when a run of the live v1 ends and has its own results (branch `live-rule`), so if it fails v1 goes on. Same frozen files as the test: W02, R03, R04 and
`results/stage4/combine/candidate_noaa.json`.

**One difference with the test.** The test grouped each day's alarms knowing the whole day. Live, only what has happened so far is known, so two spots that join later are asked apart until then. An alert is never taken back or added afterwards.

**It goes on the page only if:**
- L1. Replaying 28 and 29 December 2026 on GitHub with the live program, at least 99% of the reviewers' answers in the saved test are repeated (same place and image, difference ≤ 0.001).
- L2. Counting only what was known at each moment, 23–29 December still passes the two bars of the test: at least 25% fewer unconfirmed alerts than v1 and at least 90% as many confirmed.
- L3. On the page's own data, three images in a row without errors, ready within 20 minutes (S5).

**What it is for.** Every day gives new days nobody chose anything with, v1 and the new rule on the same images and the same NASA points. After 30 days the share of confirmed alerts, the hours and the lead over NASA can be read with a much narrower
interval than after 7. It does not make the model learn by itself. Fires missed can't be known from alerts alone; with the saved points they can be counted at each NASA pass.

**Results (2026-12-30).**

- L1 ✅ All 16,347 answers of the test on those two days are repeated, difference 0. The replay asked 425 questions more: spots that join later, as expected. The first replay crashed because it went through the images out of order; repaired and repeated.
- L2 ✅ 24.1 unconfirmed alerts a day against v1's 53.3 (45%), and 110 confirmed against 120 (92%). Knowing the whole day, the test had given 22.0 and 110.
- L3 ✅ The images of 21:00, 21:10 and 21:20 UTC, without errors, were ready 12, 7 and 7 minutes after the satellite saw Argentina. Before them it scored the whole day again, 114 images, without errors.

The page says 39 of every 100 alerts confirmed, not 42: that is the share knowing only the past, as it runs live (110 of 279).

**Daily check of both models** (added the same day): `pipeline/s5_9_daily_check.py`, after the points are saved, branch `nasa-points`, folder `check/`. Tried on the days of the test: the same alerts and the same confirmed ones, day by day, for v1 and for the new rule.

## 3. About 150 labels, checked by eye

Each card shows a place 6 km wide in Sentinel-2 (10 to 20 m) before and after the date, with the outline of the GOES pixel, and asks one question: is there a new burned patch in the outline? Our label is hidden, and the groups are mixed:

| Group | Cards | Why |
|---|---|---|
| Labelled fire, strongest point under 10 MW | 25 | Most of our fires |
| Labelled fire, 10 MW or more | 25 | The clear ones: they show how often a real fire leaves a visible scar |
| "No fire", but hotter than the fire it touches | 40 | Suspected errors (6,517 in the audit) |
| "No fire", but NOAA's strict code says fire | 30 | Suspected errors (2,503) |
| Ordinary "no fire" | 30 | How often a scar shows by chance |

Training and validation passes only. Only places with a mostly clear picture up to 20 days before and after. **How it is read:** share with a new burn, group by group, against the ordinary ones. No label changes by itself: if the suspects burn
at least half as often as the clear fires (after taking away the ordinary share), correcting them is worth a training.

**Ready (2026-12-30).** 648 of 750 places had both pictures; the first ones of each group were kept. The key was saved before any answer (`results/label_check/key.csv`), and so was the program that reads them (`pipeline/s5_7_label_cards.py read`). Waiting for
the owner's answers.

**Answered (2026-12-31).** 150 answers, 30 "can't tell". New burn inside: clear fires 15 of 21 (71%), small fires 9 of 19 (47%), hotter than the fire 9 of 31 (29%), NOAA strict 10 of 23 (43%), ordinary 4 of 26 (15%). Against the clear fires, after taking away the ordinary share:
"hotter" 0.24, below the bar of 0.5; "NOAA strict" 0.501, just on it (95% interval 0.07 to 1.03: one card fewer and it fails).

**Second reading, by program (written before running it).** The owner isn't sure of the answers and the groups are small, so all 648 places with both pictures are measured with the burn scar thresholds already in `pipeline/s4_5_scars.py`, unchanged: a new patch of at least 5 ha inside the outline.
Same bar (0.5), read on the 498 places the owner did not see, and compared with the owner's answers on the other 150. It doesn't replace the answers. `research/code/label_check_auto.py`.

**Result of the second reading.** The program and the owner agree on 85% of the 120 answers that were not "can't tell" (kappa 0.68); of 57 "no", the program sees a burn in one. On the 498 places not seen by the owner: clear fires 54%, small 18%, "hotter" 27%, NOAA strict 53%, ordinary 4%.
Against the clear fires: **NOAA strict 0.98 (0.73 to 1.33), above the bar; "hotter" 0.47 (0.30 to 0.68), just under it.** On the owner's 150 alone the program gives 0.47 and 0.30, so the 498 carry the result.

**What follows.** By the rule, the NOAA strict suspects are worth correcting and the "hotter" ones are left as they are. How big it is: 2,503 pixels against 252,633 labelled fire pixels (1%), but 8% of the strict NOAA pixels that are labelled or stand alone (2,503 of 33,170). 96% are by day.
A burn says the ground burned within about 20 days either side, not at that minute; NOAA's code gives the minute. Nothing was relabelled or trained: the owner decides.

## 4. Trial of new information

**Question:** in the afternoon, do the bands and sharper pictures we don't use tell a fire from hot ground, beyond what the reviewer already knows?

- **Alerts:** training days only (120 days of 2019–2023), Argentina, first look of new spots from 15:00 to 19:59. 1,000 confirmed ones (or seen burning up to 3 h before) and 1,000 "false" ones that a satellite did check while they alarmed or up to 1 h
  after, drawn at random. More than the few hundred approved, because with fewer the answer would be luck, and GitHub reads them for free.
- **New information:** the 12 bands we don't use, at their own sharpness (band 2 at 0.5 km; 1, 3 and 5 at 1 km), at the alert and one hour before, in 24 km around it. Turned into simple numbers: how much the spot stands out in each band, texture,
  greenness, haze, and the change in the hour.
- **Compared:** the same small tree model with and without the new numbers. Both also get the simple reviewer's score (R01, answered for days it did not learn from) and today's 122 inputs. Five groups of days; each is answered by a model that did not
  see it.
- **Measure:** false alerts left when 90% of the real ones are kept.
- **Worth a big training** if the new numbers leave at least 20% fewer, with the 95% interval over days above 0. **Not worth it** under 10%. In between, say so and let the owner choose. (R05 gave 14% at this kind of gate and 1.5 to 5% in the scorecard.)
- One reading. Which bands help is looked at afterwards and decides nothing.

**Result (2026-12-30): in between, the owner chooses.** 1,000 real and 1,000 false alerts, 118 days, 198 new numbers from 19,000 files. The pictures are the right ones: band 14 at the centre of each alert equals the stored value to 0.005 K. `results/new_bands/result.json`.

| | False alerts left when 90% of the real ones are kept | AUC |
|---|---|---|
| Without the new numbers | 22.8% | 0.918 |
| With them | 19.4% | 0.923 |
| **Fewer false alerts** | **14.9%** (95% interval 5.6 to 26.5%) | |

- The bar was 20%, and under 10% was "not worth it".
- R05 also gave 14% at this kind of gate, and then 1.5 to 5% in the scorecard. The same could happen here.
- Looked at afterwards, decides nothing: the daylight bands alone give the same 14.9%, the infrared ones 11.4%. The strongest single numbers say how much the whole surroundings brightened in the last hour, not what the spot looks like.

## 5. The main model with the NOAA labels corrected (W04; written before any result, 2026-12-31)

Approved by the owner on 2026-12-31. **One change to W02:** at the VIIRS passes used for training (2019 to 2023), a "no fire" pixel that NOAA's strict code marks as fire, with no labelled fire next to it, is taught as fire. That is the group checked in section 3. They are 3,149 pixels, against 48,878 labelled fires
with the same code and 416,178 labelled fire pixels in all. Same inputs, same recipe, same images.

Not touched: the pixels only hotter than the fire beside them (section 3 says leave them), and the images at other hours and Terra passes, where nobody checked these labels.

**Luck of the draw.** Training picks rows and inputs at random, and a change this small can be hidden by that. So W02 and W04 are each trained with the same three random seeds (W02 with seed 0 is the live one) and the averages are compared.

**How it is read** (`pipeline/s3_9_compare.py`): the 30 development days, Argentina, all hours, the usual scorecard. At the same share of fires found as W02 today, how many unconfirmed alerts a day in the fire season?

- **A:** as v1 works, 2.0 and 2 of 3 images (30.1% of fires, 62.8 unconfirmed a day).
- **B:** as the detector of v2 works, 0.5 fast (43.8%, 204.3).

**Better** = at least 10% fewer at A or at B, with the 95% interval over days above 0, no more than 5% worse at the other, and big fires kept (no more than 3 points lost in those of 50 to 100 MW or 100 and more, average of the seeds).

**The scorecard has the same problem as the labels:** an alert where NOAA sees fire and the NASA satellites don't counts against the model. So the same count is repeated leaving out, for both models, the unconfirmed alerts with NOAA's strict code within 5 km in the first hour. If it is better only that way: in between, the owner chooses.
Otherwise: not better, and it is written down as tried. One attempt. The locked days stay closed and nothing goes live, whatever the result: v2's reviewers learned from W02's alerts, so changing the detector would need its own check.

### Result (2027-01-01): not better

Read once with the program above (`results/stage3/labels_fix/result.json`). Average of three seeds, same share of fires found.

| | W02 | W04 | Fewer unconfirmed (95% interval) | Without NOAA's alerts |
|---|---|---|---|---|
| **A** (v1's setting, 30.1% of fires) | 62.1 a day | 62.1 | 0.0% (−2.1 to 2.0) ❌ | 1.0% (−1.4 to 3.3) ❌ |
| **B** (v2's detector, 43.8%) | 209.2 a day | 207.9 | 0.6% (−2.7 to 3.2) ❌ | 0.8% (−2.7 to 3.4) ❌ |

Big fires are the same (97.3% of those of 100 MW or more, in all six models at both settings). The 10% needed is outside both intervals, so it is not a matter of more days.

Checks: 3,145 labels corrected on Kaggle (3,149 expected; the Kaggle run used 1,091 VIIRS passes); W02 repeats its known numbers (62.79 and 204.29 a day, 30.1% and 43.84%); 1,560 result files, 30 days, six models.

**Why, probably (not tested):** the model already learns that pattern from 48,878 labelled fires with the same NOAA code, and 3,145 more are 0.65% of its fire examples.

**Useful for later:** the same recipe with another seed moves the unconfirmed alerts by up to 3% at A (61.0 to 62.8) and 5% at B (204 to 215). A gain smaller than that, with one training, means nothing.

The three W04 models stay in the output of `fires-train-w04-new` and are not used.
