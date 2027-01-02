# Project log

This is the place to follow what we are doing, why, and whether it worked. Newest entries are at the top.

**How to read it.** Every work session adds one entry with the same parts:

- **What we did**, in plain words.
- **Why**: which step of the plan (`research/11_model_plan.md`) it belongs to.
- **Checks**: numbers compared with a target that was written down *before* we looked at the results, marked ✅ or ❌. If a check fails, the entry says so and what we do about it.
- **Look at this**: a picture or file you can open to see it yourself.
- **Your call**: decisions that are yours, if any.

**Best way to open it:** in VS Code press `Ctrl+Shift+V` for the formatted view with pictures. It also opens in Notepad (plain text).

---

## Scorecard

| Step | What | Done when (decided in advance) | Status |
|---|---|---|---|
| 0 | Research, tools, explainer | Research judged ≥ 4/5 on every criterion; Python works | ✅ done |
| 1.1 | Dataset v1 | ≥ 50 overpasses, ≥ 50 separate fires, labels line up, fits in memory (full list: `results/dataset_v1/README.md`) | ✅ done, 9/9 checks |
| 1.2 | Train/test split | Split by date; no fire in both sides | ✅ done, 7/7 checks |
| 1.3 | Baselines (NOAA product, simple rule) | Precision, recall and F1 on the test set | ✅ done (to beat: NOAA F1 0.17, rule F1 0.06); 1 sanity check ❌, explained |
| 1.4 | Random forest, then CatBoost | Beats the simple rule on the test set | ✅ done: hybrid (NOAA by day, forest at night) F1 0.30 vs NOAA 0.17 on test, 4/4 pre-set criteria |
| 2 | Better data: 2019–2026, GOES-16 + 19, new inputs, whole-image scoring | 7 test criteria set in advance (`research/12_stage2_plan.md`), incl. beating NOAA **by day** | 🟡 2.1 ✅ 4/4, 2.2 ✅ 6/6, 2.3 ✅ 2,007 passes, 2.3b ✅ on Kaggle, 2.4 ✅ 5/5 (bar: F1 0.56 all, 0.50 day), 2.5 ✅ model E13 frozen: validation F1 0.749 (every pixel) vs NOAA 0.38, all 7 criteria pass on validation; 2.6 test ✅ 6/7 (F1 0.602 vs NOAA 0.227; ❌ criterion 4, precision 0.852 vs 0.924); 2.7 ✅ production on Kaggle, test reproduced exactly |
| 3 | The model in real life, at all hours, then model v3 | 17 targets set in advance (`research/13_stage3_plan.md` §2) | ✅ closed: W02 (raw 2.0, 2 of 3): detection ✅, false alarms ❌ 63 a day (E13 147, target 10), sees all hours; next: deep learning reviewer |
| 4 | Deep learning reviewer of the tree's alerts | `research/14_stage4_plan.md` §2: D1–D6, H2, false or doubtful ≤ 20 a day (success) / ≤ 10 (full), S1–S3 | 🟡 harvest and examples ✅ (150 days); R01 (simple) and R02 (deep learning) scored 2026-12-28: ❌ lowest 37 a day with the corrected scorecard (target 20), and it loses big fires there; at the tree's alert level they find 38% of fires vs 30%; speed ✅; R03 (keeps asking) scored 2026-12-29: 14 a day meeting D1–D6, but ❌ H2 (quiet at 15–22 h); fewest meeting everything 129; R04 (corrected afternoon labels) scored the same day: ❌ 100 meeting everything, a small gain; R05 (network on the sequence) 58 against the candidate's 51: ❌; 5 versions left. New rule with NOAA's code: 38 a day on development days, ✅ test on 23–29 December; live beside v1 since 2026-12-30 |
| 5 | The model live, on a web page | 9 trial images without errors, ready within 20 min, alerts checked against NASA fire points | 🟡 W02 (v1) live since 2026-12-22, the new rule (v2) since 2026-12-30 (`docs/live.md`); on 23–29 December 24% of v1's alerts were confirmed and 42% of the new rule's (39% as it runs live, knowing only the past). Both are checked every day against NASA's points |
| 6 | The Córdoba test: fires confirmed by someone else | Three criteria set in advance (`research/20_cordoba_test.md` §4) | ✅ 3 of 3 (2027-01-02): v2 finds 98% of the big fires NASA saw, 79% of those of 50 ha or more (NOAA 64%), and 59% of its alerts are backed (54% without luck) |

## Words you will see

- **Pixel**: one square of a satellite image. GOES-19 pixels are about 2 km wide (bigger in Patagonia).
- **Band**: one "colour" of infrared light the satellite measures. Band 7 (3.9 µm) is where fires shine; band 14 (11 µm) is normal heat.
- **Overpass**: a moment when the sharp VIIRS satellite flew over Argentina. Its fire points become our labels.
- **Label**: the right answer for a pixel: fire (1) or no fire (0).
- **Feature**: a number the model uses to decide, e.g. "how much hotter than its neighbours is this pixel?".
- **Train / test**: the model learns on the training part and is scored on the test part, which it never saw.
- **Precision**: of the alarms the model raised, the share that were real fires.
- **Recall**: of the real fires, the share the model found.
- **F1**: one score combining precision and recall (1.0 = perfect).
- **Baseline**: a simple method we must beat (NOAA's own product, or a threshold rule). Without it, a score means nothing.
- **Overfitting**: when a model memorises its training data and does worse on new data.
- **Leak**: when something from the test set sneaks into training (e.g. the same fire on both sides). Scores then look better than they really are.
- **Cross-validation (CV)**: train on two of the three training months, predict the third, rotate. Lets us compare models without touching the test set.
- **Threshold**: the model gives every pixel a fire score from 0 to 1; above the threshold, it raises an alarm.
- **Bootstrap interval**: redo the comparison 2,000 times on random re-draws of the overpasses. If 95% of the results are above 0, the gain is unlikely to be luck (for these overpasses and this threshold).
- **Judge**: a separate AI agent that wrote none of the code, checks it for leaks and errors, and scores it.
- **FRP**: fire radiative power, in megawatts (MW): how strongly a fire burns, as measured by VIIRS.

---

## 2027-01-02: the Córdoba test, read: v2 passed

**What.** v1, v2 and NOAA against the official record of fires of the province of Córdoba, every day from January 2024 to June 2025, leaving out the 40 days used to choose v2's rule: 710 fires in 507 days. Nothing was trained and nothing live changed. Details: [`results/stage6/README.md`](results/stage6/README.md).

**Checks, all written before**

| | Result |
|---|---|
| ✅ C1. v2 finds 80% of the fires of 100 ha or more that NASA saw | 98% (41 of 42) |
| ✅ C2. v2 finds more fires of 50 ha or more than NOAA | 79% against 64% (difference between 10 and 23 points) |
| ✅ C3. Half of v2's alerts backed, luck taken away | 54% (50 to 58); 59% before taking luck away |
| ✅ Images with errors, spots without a score | none |
| ❌ 95% of the images on every day | 10 of 548 days are below, NOAA's files are missing; without them the answers are the same |

**In plain words.** In Córdoba, 6 of every 10 alerts of v2 were a fire that NASA or the province also recorded. With v1 it was 4 of 10. v2 gives half of v1's unconfirmed alerts there (0.9 a day against 1.9) and finds the same fires or a few more. Small fires are still missed: 23% of those under 5 hectares, the same as NASA.

**The network.** One of the five parts that cut the images fell on a machine four times slower and would have left about 250 images out. The same images were shared among smaller parts.

**Your call.** Nothing yet. Next: which network won.

---

## 2027-01-01 (night): two tests the owner asked for, both running

**What.** The owner asked how v2 does on fires confirmed by someone else, and for a neural network that looks at the images itself. Both approved. For the network, the owner asked to doubt every choice first and then launch.

**The Córdoba test** (`research/20_cordoba_test.md`). Every image of 18 months (January 2024 to June 2025) over Córdoba, against the province's official record: 755 fires with date and outline. Rules saved before any result. Running on GitHub, 548 days, about 6 hours.

**The network** (`research/21_network_detector.md`). The investigation changed the plan:
- The small U-Net is no longer the favourite. It shrinks the picture, and 68% of our fires are a single pixel. Four networks compete with the same examples.
- 6,000 images instead of 2,374, all from 2019–2023: 12,392 usable passes exist there and we had used 1,091. 2024 and 2025 are our exams, so they only come in at the end, if the network passes.
- The pieces of those images are being cut on Kaggle. Then the trainings and the choice start by themselves.

**Checks**

| | Result |
|---|---|
| ✅ Córdoba read in pieces = the whole image, 28 December 2024 | 81,722 pixels and 465 questions identical |
| ❌ then explained | next to a gap in the middle of the lake Mar Chiquita the numbers differ (2% of the pixels compared); no recorded fire is there and it is left out |
| ✅ NOAA's all-bands file = the files used so far | within 0.03 K on three dates; it arrives 2 to 5 seconds later |
| ✅ New reader = the old one | no difference in 7 bands, two satellites, day and night; about 5 times faster |
| ✅ The whole chain of the network on a small trial | pieces, 4 trainings and scoring on 6 validation images |
| ✅ The exam's count | given W04's finished results, it repeats W04's known answer |

**Your call.** Nothing now. Next message: the result of Córdoba and which network won.

---

## 2027-01-01: the training with corrected labels (W04), read

**What.** W04 is v1's model with 3,145 wrong "no fire" labels taught as fire and nothing else changed. Three random seeds of each, on the 30 development days. Read once with the rule saved before (`research/18_next_steps.md`, section 5). Locked days closed, nothing live changed, no Stage 4 version spent.

**Checks.** Better = at least 10% fewer unconfirmed alerts a day at the same share of fires found.

| Setting | Today's model | W04 | Fewer |
|---|---|---|---|
| v1's (30% of fires) | 62.1 | 62.1 | ❌ 0.0% (−2.1 to 2.0) |
| v2's detector (44% of fires) | 209.2 | 207.9 | ❌ 0.6% (−2.7 to 3.2) |

- ❌ Leaving out the alerts that NOAA also sees: 1.0% and 0.8%. The same answer.
- ✅ Big fires kept. ✅ Today's model repeats its known numbers.
- **Not better.** The labels were wrong, but too few to change the model.
- Learned: luck alone moves these numbers by 3 to 5% from one training to the next.

**Look at this.** `results/stage3/labels_fix/result.json`.

**Your call.** Nothing to decide from this one: v1 and v2 stay as they are.

---

## 2026-12-31: the 150 labels, answered

**What.** The owner answered the 150 places. Read once with the program and the rule saved before. Because the owner wasn't sure and the groups are small, a program then measured all 648 places, with its rule also written before (`research/18_next_steps.md`, section 3). No training, no version spent, locked days closed.

**Checks.** A suspect group is worth correcting if it burns at least half as often as the clear fires (0.5), after taking away chance.

| "No fire" labels under suspicion | The owner's answers | The program, on 498 other places |
|---|---|---|
| NOAA's strict code says fire | ✅ 0.501, just on the bar (0.07 to 1.03) | ✅ 0.98 (0.73 to 1.33) |
| Hotter than the fire they touch | ❌ 0.24 (−0.21 to 0.64) | ❌ 0.47 (0.30 to 0.68) |

- The owner and the program agree on 85% of the clear answers. The answers are good.
- The error is real but small: 2,503 pixels, 1 for every 100 labelled as fire.

**Look at this.** `results/label_check/result.json` (the owner) and `auto.json` (the program).

**Your call.** One training of the main model with those NOAA labels corrected. Expect a small gain. → Approved the same day.

**W04 launched on Kaggle.** W02 with 3,149 labels corrected and nothing else changed, three random seeds of each. Better = at least 10% fewer unconfirmed alerts at the same share of fires found (`research/18_next_steps.md`, section 5, written before any result). Nothing goes live from this.

---

## 2026-12-30 (last session): the new rule goes live, and three more steps

**What.** The four steps the owner approved. Rules written before any result: `research/18_next_steps.md`. Nothing big was trained, no version was spent, the locked days stay closed.

1. **NASA's points are saved by themselves**, twice a day, on GitHub (branch `nasa-points`). Nothing on the laptop.
2. **The new rule (v2) is live beside v1.** The page has a switch between the two. v1 was not touched.
3. **A daily check of both models** against NASA's points, on days nobody chose anything with (`check/` in the same branch).
4. **150 places ready to check by eye**, on a private page: before and after pictures, one question, our answer hidden.
5. **The bands we don't use**, tried on 2,000 afternoon alerts.

**Checks.**

| What | Target, written before | Result |
|---|---|---|
| L1. The live program repeats the test's answers | at least 99% | ✅ 100% of 16,347 |
| L2. Knowing only the past, 23–29 December: unconfirmed alerts against v1 | at most 75% | ✅ 45% (24 a day against 53) |
| L2. The same, confirmed alerts | at least 90% | ✅ 92% (110 against 120) |
| L3. Live: three images in a row without errors, ready within 20 min | yes | ✅ 12, 7 and 7 min; 117 of 117 images without errors |
| New bands: fewer false alerts in the afternoon, keeping 90% of the real ones | 20% worth it, under 10% not | 🟡 14.9% (6 to 27%): in between |

**What went wrong.**

- The first replay crashed: it went through the images out of order. Repaired and repeated.
- **An old error found while making the pictures:** the burn scar program darkened some pictures that were fine, and scars appeared that aren't there. On spots that were not fires, a scar shows in 20%, not 32%. R05 learned from those labels, and a quarter of its "with scar" doubtful spots had none. The program is
  repaired; the labels must be remade before R06.

**Look at this.** The page's "Live" tab. `docs/live.md`, "The new rule" and "The daily check of both models".

**Your call.**

- Answer the 150 places (about 25 minutes, in as many sittings as you like).
- Whether the new bands deserve a big training. Suggestion: not yet. R05 gave 14% at the same kind of gate and ended in 1.5 to 5%.

---

## 2026-12-30 (late night): are the labels on the right pixel?

**What.** The owner asked how we know the pixels are labelled well. Measured on every second overpass of training and validation (743 passes, 252,633 fire pixels). No training, no Kaggle run, locked days not read.
No targets were set beforehand: this is a look, not a test.

- **Position is right.** At night the GOES heat sits on the labelled pixel, mean shift 0.02 pixel (1,412 isolated fires). Andes and west: about 0.3 pixel south, only 48 cases.
- **Small fires too, on average.** Under 5 MW the labelled pixel is warmer than its surroundings in 78% (day) and 88% (night) of cases; luck gives 50%.
- **Most labelled pixels can't be seen clearly in GOES:** 79% are not hotter than 99% of ordinary pixels. Fires with at least one clear pixel: 1% under 5 MW, 14% from 10 to 50, 85% from 100.
- **E13's misses are there.** Validation: it finds 96% of the fire pixels with clear heat in the 3 × 3, 41% of the rest; 95% of its misses have no clear heat.
- **Real label errors found:** 6,517 "no fire" pixels hotter than the fire they touch; 2,503 NOAA-strict pixels taught as "no fire", 45% with a satellite fire point within 5 km and 12 h (luck 7%); 29% of ordinary pixels are under NOAA's cloud flag and
  count as "no fire".
- **Never done:** a person checking a sample of labels.

**Look at this.** `docs/lecciones.md`, sections 4 and 5. Programs: `research/code/label_audit_*.py`.

**Your call.** Whether to check about 150 labels by eye before anything else is trained.

---

## 2026-12-30 (night): everything learned, in one place

**What.** The owner is reviewing everything and asked that the discoveries stay in the repo, so mistakes aren't repeated. Nothing was trained or run, and **nothing goes to production for now**.

- New `docs/lecciones.md`, in Spanish: mistakes made, paths already tried, what worked, what is still unknown, and a checklist before launching anything. `CLAUDE.md` now says to read it before proposing a test.
- The analysis programs behind `research/15`, `16` and `17` were only on the laptop. They are now in `research/code/`, as they were run; their data stays in `C:\fires-data`.

**Look at this.** `docs/lecciones.md`.

**Your call.** Nothing for now.

---

## 2026-12-30 (evening): the new rule passes its test on new days

**What.** The test approved this morning: W02 live against the new rule (reviewers, or NOAA's strict code) on 23–29 December, days nothing was chosen with. Rules written before the result. Details: `research/16_path_to_live.md`, section 7.

- ✅ **At least 25% fewer unconfirmed alerts. Result: 59% fewer** (53 a day → 22).
- ✅ **At least 90% as many confirmed alerts. Result: 92%** (120 → 110). With 7 days the interval is 79 to 104%, so this one is less certain.
- ✅ Every image present, every spot scored, and the repeated day equals Kaggle's answers.
- Confirmed alerts go from 24% to 42%. ❌ Still under the owner's target of half.
- Looked at afterwards: all 15 confirmed live alerts of 50 MW or more are also flagged by the new rule.

**Look at this.** `results/stage5/new_days/new_days.json`.

**Your call.** Whether to build the live version of the new rule and run it beside the current model. Nothing live was changed.

---

## 2026-12-30 (late afternoon): a fairer benchmark, and the test on new days running

**What.** The owner asked for a benchmark better than NOAA's product. Full text: `research/17_benchmark.md`. Also approved and launched: the test of the new rule on 23–29 December (GitHub, run 52803443924; rules in `research/16_path_to_live.md`, section 6).

- **NASA against NASA:** of the fires one VIIRS satellite sees, another one minutes apart sees 58%. The live model finds 30%, the proposed rule 40%. With the proposed rule we are level from 10 MW up; the gap is in the small ones.
- **The best published peers, same ruler:** F1 0.53 live and 0.62 with the proposed rule, against 0.56–0.61 of networks with 1 km images in Europe. Other places and dates: the same league, not a victory.
- **What the good ones do:** join more satellites, use more bands, and let the network look at the whole picture instead of only reviewing.

**Decided by the owner the same day:** the panel of section 5 is adopted, beside the targets, which don't change.

---

## 2026-12-30 (afternoon): diagnosis before training anything else

**What.** The owner asked for the best way to a good live model instead of more small tests. Nothing trained, no Kaggle run, no version used. Full text: `research/16_path_to_live.md`.

- ✅ **The live system runs well:** 1,165 of 1,165 images, half of them within 5.6 minutes.
- ❌ **Live alerts, 23 to 29 December:** 73 a day, 24% confirmed, 56 a day not confirmed. 64% of those start from 15 to 23 h, where the candidate would not review them.
- ✅ **A better rule found:** in the afternoon, NOAA's own fire code replaces the tree's automatic yes. On the development days, 38 false or doubtful a day against 51 (candidate) and 63 (live), with 40% of fires and 36 of 37 big ones.
- ⚠️ **Its price:** at 15–16 h it sends 84 small fires NOAA doesn't see, the live tree 112. And it was found on days already used many times: new days must confirm it.
- **Version 6 should wait:** under the new rule the network lowers 38.0 to 37.1. It needs new information, not another training.

**Your call.** Whether to run the test on 23–29 December, on GitHub, with everything frozen beforehand.

---

## 2026-12-30: the network's fault found, version 5 scored, version 6 ready

**What.** The training of R05 was repeated once with measurements (approved by the owner), scored, and the next version prepared. Rules before results: `research/14_stage4_plan.md`, sections 13 and 14.

- ✅ **Cause found, a mistake in the program:** the examples were not well mixed (52% real at the start of each pass, 17% at the end), which spoiled averages the network stores.
- ✅ **Gate:** repaired, it leaves 14% fewer false alerts than the trees on 22 training days kept apart (needed 10%; between 6% and 25%).
- ❌ **Scorecard, version 5 of 10:** 58 false or doubtful a day by the rule, against 51 of the candidate. At equal thresholds it is 1.5 to 5% better than the trees alone. The candidate stays.
- **Why so little:** 70% of the unconfirmed alerts that remain start between 15 and 23 h, where the tree's yes goes out without asking the reviewer.
- ✅ **Version 6 ready and tried on a small sample, not launched:** the same network with the examples really mixed (38–39% real throughout), and a stricter gate on other days.

**Your call.** Whether to launch the training of version 6.

---

## 2026-12-29 (late night): better labels, and a deep learning reviewer that did not pass its gate

**What.** The owner approved the burn scar search on the training days and training a model. Rules written before any result: `research/14_stage4_plan.md`, section 13.

- ✅ **Burn scars for 28,312 training alerts**, on GitHub (12 minutes or less, laptop not used). About 40% (north of 20°S), 15% (20–28°S) and 11% (south) of the afternoon alerts nobody could check look like real fires.
  Each now has a probability as its label (`results/stage4/scars_train/`).
- ✅ **R05 trained on Kaggle** (GPU, 47 minutes): a network of 1 million weights that sees the pictures, the last 4 hours image by image, and the trees' numbers.
- ❌ **Gate: at least 10% fewer false alerts than the trees on 22 training days kept apart. Result: 2% more** (between 10% more and 8% fewer). So the scorecard was not run, and version 5 is not spent (4 of 10 used).
- ⚠️ **The last pass of the training got worse when it should not change**, in both trainings. Passes 5 to 9 were 10 to 15% better than the trees. The cause was not found, so the ❌ is not firm, but a better pass was not
  picked by hand: that would be choosing by the result.
- The candidate stays the same: 51 false or doubtful a day, 41% of fires, 36 of 37 big ones. Not live.

**What it means.** Even in its good passes the network removes about 12% more false alerts than the trees. That would bring 51 a day to about 45, not to 20.

**Your call.** Whether to repeat this training once, with extra measurements to find what fails in the last pass (about 50 minutes of Kaggle, no version spent), with the same gate.

---

## 2026-12-29 (night): hybrid candidate frozen, and the afternoon "false" alerts checked

**What.** Two steps the owner approved. Nothing trained, no Kaggle run, no version used, not live. Rules written first: `research/15_reviewer_next.md`, section 4.

- ✅ **Candidate frozen** (`results/stage4/combine/candidate.json`, `pipeline/s4_7_combine.py`): 51 false or doubtful a day, 41% of fires, 36 of 37 big ones. It repeats the
  research numbers exactly on one development block.
- **Afternoon alerts (15 to 19 h) it sends without confirmation:** burn scars suggest about 41% were real fires (22% to 61%). Above the 25% fixed before, so better labels go before a
  new model. NASA's burned area (13%) and Sentinel-3 (about 11%) say less, but they can hardly see small or short fires.
- So about 10 of the 51 a day would be fires counted as false. The real number would be near 40: still twice the target. The scorecard was not changed.
- ❌ Sentinel-3 is no use as a label: it passes about 7.5 h later, when almost every spot is out.
- The scar check was first done on 300 alerts per group; the interval was too wide, so it was extended to all of them with the same rule.

**Finer images.** The 1 km European satellite doesn't see Argentina usefully. GOES has 0.5 and 1 km daytime pictures (no heat) that could help the reviewer; section 5 of the same file.

**Your call.** Whether to look for burn scars around the afternoon alerts of the training days, to train the deep learning reviewer with better labels.

---

## 2026-12-29 (evening): research on the best way forward (no training, no Kaggle, no version used)

**What.** The owner asked to stop small tests and find out what is really limiting the reviewer. Papers, the repo and the scores already saved were
studied. Full text: `research/15_reviewer_next.md`.

- The four reviewers, trees or deep learning, sort alerts equally well (AUC 0.86 to 0.87). The model type is not the limit.
- Joining the live tree and the reviewers better: 51 false or doubtful a day against 63 today, 41% of fires found against 30%, the same 36 of 37
  big fires, and no hour (7 to 22 h) worse than today. ❌ H2 still fails at 18 h. ❌ The 20 a day line is still far.
- Half of those 51 start between 15 and 19 h, where the next satellite look is hours away and "false" is hard to prove.

**Careful:** 84 ways of joining were compared on the development days, so the best one looks a little better than it is.

**Your call.** Approve or not the three steps in the research file.

---

## 2026-12-29 (afternoon): version 4 scored: a little better, still far from the target

**What.** R04 (R03 with corrected afternoon labels) was trained and scored on Kaggle, launched from GitHub. Versions used: 4 of 10. Locked days closed.

**Checks**
- ✅ Always yes equals the detector alone; no spot without a score; both runs ended without errors.
- ✅ More NOAA fires at 16–19 h than R03 at about 38 alerts a day: 65 against 62 of 128. Only three fires, and fewer over the whole day (662 against 704).
- ✅ Fewer alerts to meet D1–D6 and H2: 100 a day (R03 129, R02 126). Partly luck: R03 missed H2 at 98 a day by one fire at 16 h and one at 18 h.
- ❌ Success line (≤ 20 a day with D1–D6 and H2): not reached. At 19.6 a day R04 finds 36 of 37 big fires but fails H2 in 14 of 16 hours.

**What we learned.** Correcting the labels helps much less than the test on training days suggested. H2 leaves no room at 18, 21 and 22 h: one
refused fire fails it. The target was not touched.

**Look at this.** `results/stage4/README.md`, section "R04".

**Your call.** Whether version 5 takes the same questions to deep learning, after a small test on training days. Nothing was launched.

---

## 2026-12-29 (midday): research before version 4, and version 4 launched

**What.** The owner asked to investigate before iterating. The version 4 proposed below (leave out the false alerts nobody could refute) was tested by
cross-validation on training days and **dropped**: it accepts almost everything in the hours without satellite passes. A better fix was found: a third of
the "false" examples of 15–16 h were fires seen by a satellite less than 3 h before. R04 corrects those labels. Rules, numbers and what would
count as better, written before the result: `research/14_stage4_plan.md` §12. Versions used: 4 of 10. Locked days closed.

**Checks before launching:** ✅ the label program gives the same as the test on 5 training days; ✅ a small trial run works.

---

## 2026-12-29: version 3 scored: far fewer false alerts, but it goes quiet in the afternoon

**What.** The night's five Kaggle steps finished without errors, the last ones started from GitHub with the laptop off. Versions used: 3 of 10.
Locked days closed.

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

**Checks**
- ✅ Harvest of the 10 warm-up days: 138 to 144 images a day of 144 (≥ 95%), 0 with errors.
- ✅ R03 "always yes" equals the detector alone; 0 spots without a score. ✅ R01 and R02 reproduce a development day.
- ❌ "Always yes" of R01 and R02 with their own warm-up answers did **not** equal the detector (206.67 against 204.29 a day, 32 against 36 big
  fires): spots already burning when the warm-up day starts were never asked, and stayed silent for the whole block. Fixed and run again
  (`fires-scorecard-own`): ✅ equal for both, and the table has the final numbers. R03 is not affected. With every target met, R03 (129 a day) does
  not beat R02 (126): its gain is lost in the afternoon.

**Your call: version 4.** Recommended: R03 again with cleaner labels: leave out of the training the "false" looks that no satellite could
refute in time (option 2 of plan §10), so that it stops learning the timetable.

---

## 2026-12-28 (afternoon): version 3 launched, the reviewer that keeps asking

**What.** The owner approved harvesting the 10 missing days and training option 1. Both are running on Kaggle, one step after another
(`kaggle/queue_r03.json`). Rules written before any result: `research/14_stage4_plan.md` §11. Versions used: 3 of 10.

**Checks before launching**
- ✅ The label of a spot's first question equals the one of R01's examples (1,058 of 1,058 on 2024-02-21).
- ✅ No peeking: with everything after a moment removed, the history of the 117 spots of that moment is the same.
- ✅ In a dry run with made-up scores, "always yes" still equals the detector alone.
- ✅ The saved R01 and R02 give their stored scores again, so they can answer on the 10 missing days too.

**The laptop is no longer needed (evening).** The owner asked for it: a GitHub workflow (`.github/workflows/kaggle_queue.yml`) now starts each
Kaggle step; the Kaggle key is a repository secret, approved by the owner. A run lasts at most 6 hours. To go on after that, or after a
failure: `gh workflow run kaggle_queue.yml -f queue=kaggle/queue_r03.json`. Not on the laptop at the same time.

---

## 2026-12-28 (later): the scorecard corrected, and what the reviewers get wrong

**What.** Two things the owner approved: correct the Stage 4 scorecard, and study the errors of R01 and R02. Nothing was trained, no version
spent (2 of 10 used), locked days closed. One Kaggle run (`fires-scorecard-v2`, commit c9abdcd).

**1. The scorecard.** The cause is confirmed: the unscored day before each block was left out. One fire (2025-04-08 18:30) had its
earlier alert on that day, and without it 18 h fell below the limit.

| | Before | Now |
|---|---|---|
| Always yes | 223 a day, H2 ❌ | 204 a day, 44% of fires, H2 ✅ |
| Lowest, R01 (A, 70%) | 39 a day, 31 of 37 big fires | 37 a day, 29 of 37 |
| R02 (B, 75%), the fewest that met D1–D6 before | 64 a day, 34 of 37 | 60 a day, 33 of 37: D1 now fails by one fire |
| Fewest meeting D1–D6 and H2 | none | R02: 127 a day. R01: 160 |

**Checks**
- ✅ Always yes = the detector alone of Stage 3, exactly (204.29 a day, 43.84% of fires), and passes H2. No target changed.
- ✅ With the day left out again, the old numbers come back.
- ❌ Success (≤ 20 a day): still not reached.
- ✅ Speed S1–S3, now measured: pass in every setting measured. R02 at its strictest warns 70 minutes before VIIRS (median); W02 alone, 50.

**A limit.** Those days have no patches, so the reviewer's answer there is imitated with W02's score. The rule was fixed before seeing
results; with the two extremes the strictest settings give 34 to 42 a day and 29 to 31 big fires. The fires in doubt depend on this.

**2. The errors** (details and the big fires one by one: `results/stage4/README.md`)
- **Main problem: a "no" lasts too long.** The reviewer is asked when a spot is born, small and unclear. Of the 618 fires R02 loses at
  its strictest, 355 were silenced by an earlier "no" for the same place. The live tree sees 385 of the 618.
- **What still gets out looks like fire:** grass, forest and crops, 9 to 14 h, clear sky. Clouds, reflections, roofs and fixed hot spots are few.
- **The afternoon is weak:** at 16 and 17 h R02 has 32 of NOAA's 92 real fires; the detector 91.
- **Some "false" alerts are real fires.** Two clear burn scars seen in Sentinel-2. How many can't be said well: about 30%, margin 1% to 58%.
- **R01 and R02 complement each other a little:** averaging them would give 5 to 12% fewer false alerts.

**Look at.** `results/stage4/errors/scars_examples.png` (rows 1 and 3), `results/stage4/errors/big_fires.csv`, `results/stage4/scorecard_v2/`.

**Your call.** Which version 3 (three options in `research/14_stage4_plan.md` §10; recommended: the reviewer that keeps asking), and whether to
harvest the 10 missing days first.

---

## 2026-12-28: first scorecards with the reviewer: better than the tree, target not reached

**What.** The scorecards of R01 (simple) and R02 (deep learning) finished on Kaggle. Rules and thresholds were fixed before.

| 30 development days, Argentina | False or doubtful a day | All fires found | Fires ≥ 100 MW (37) | D1–D6 | H2 |
|---|---|---|---|---|---|
| W02 alone, 2.0, 2 of 3 (live today), counted as in Stage 3 | 63 | 30% | 97% | ✅ | ❌ |
| W02 alone, same setting, counted like the reviewer (no warm-up day) | 70 | 30% | 97% | ✅ | ❌ |
| Detector, reviewer always says yes | 223 | 44% | 97% | ✅ | ❌ (18 h) |
| R01, option A, keep 84% | 67 | 39% | 89% | ❌ D1 | ❌ |
| R01, option A, keep 70% (strictest tested) | **39** | 35% | 84% | ❌ D1, 5 fires more lost than the tree | ❌ |
| R02, option B, keep 75%, same threshold later (fewest alerts that meets D1–D6) | 64 | 39% | 92% | ✅ | ❌ |
| R02, option A, keep 70% | 42 | 36% | 84% | ❌ D1 | ❌ |

**Checks**
- ❌ **Success (≤ 20 a day): not reached** by R01 or R02 at any of the 13 thresholds, option A or B (104 settings). Lowest: 39.
- ❌ **Full target (≤ 10): not reached.**
- ❌ **By the plan's rule nothing is chosen:** no setting meets D1–D6 and H2, so the hybrid isn't shipped.
- D1–D6: met by many settings, the lowest with 64 a day (R02). R01's lowest is 116.
- S1–S3 (speed): **not measured**; the program only does it for a chosen setting.
- Sanity: the detector alone gives 204 a day and 43.8% of fires, as in Stage 3 ✅. "Always yes" gives 223 a day, not 204,
  because each block starts without a warm-up day; it is the fair comparison for the reviewer.

**What it means.** At about the same number of false or doubtful alerts as the tree (64 to 70 a day), the reviewer finds 39%
of the fires instead of 30%. Or it cuts them to 39 a day and still finds 35%, but then it misses more of the big fires. R01
and R02 are close; R02 holds the big fires better. The numbers are a little optimistic: they are the best of 104 settings on
the same 30 days.

**A flaw in the ruler, found now.** H2 can't be passed in this scorecard, not even by a reviewer that always says yes: at
18 h the detector had 22 of NOAA's 24 fires in Stage 3 (limit 90%), and here it falls just under the limit. The likely cause,
not checked, is the missing warm-up day. It does not change the verdict: without H2 nothing reaches 20 either, and
stricter reviewers also fall short at 16 and 17 h. Changing the ruler is the owner's decision.

**Look at.** `results/stage4/R01_scorecard.json`, `results/stage4/R02_scorecard.json`.

**Your call.** What to try next (8 versions left). Proposal: first look at which false alerts still get through and which
big fires are lost, without spending a version.

---

## 2026-12-27: harvest and examples complete, simple reviewer R01 trained

**What.** The last harvest runs finished (31 of 31). The examples of all 150 days were made and R01 (version 1 of 10) was
trained on Kaggle on the 120 training days.

**Checks**
- ✅ Harvest: 0 failed days, 0 images with errors in the runs that count them. All six repeated runs have the same images,
  rows and alerts per day as their first versions.
- ✅ Training examples: 38,309 real and 94,204 false (target: at least 10,000 of each); 7,293 doubtful, left out.
- ✅ Development examples: 7,328 real, 25,724 false, 2,221 doubtful, 30 days.

**R01 on training days it did not learn from** (cross-validation; not the scorecard, which decides)

| Whole region | W02's score alone | R01, first look | R01, 10 min | R01, 20 min |
|---|---|---|---|---|
| AUC (0.5 = guessing, 1 = perfect) | 0.700 | 0.840 | 0.852 | 0.856 |
| False alerts removed, keeping 95% of the real ones | 16% | 45% | 45% | 44% |
| False alerts removed, keeping 90% of the real ones | 29% | 60% | 60% | 60% |

Argentina alone is similar (first look: AUC 0.845). A little better than the early reading with 36 days (0.822).

**R02, the first deep learning reviewer (21:12).** It trained on Kaggle's GPU without errors, in 39 minutes. Compared with R01
on exactly the same alerts (AUC; 0.5 = guessing, 1 = perfect):

| Alerts | R01, first look | R02, first look | R01, 10 min | R02, 10 min | R01, 20 min | R02, 20 min |
|---|---|---|---|---|---|---|
| 22 training days left out, whole region | 0.848 | 0.842 | 0.858 | 0.856 | 0.862 | 0.859 |
| 22 training days left out, Argentina | 0.852 | 0.837 | 0.861 | 0.850 | 0.863 | 0.855 |
| 30 development days, whole region | 0.862 | 0.868 | 0.868 | 0.881 | 0.871 | 0.882 |
| 30 development days, Argentina | 0.868 | 0.861 | 0.872 | 0.873 | 0.872 | 0.873 |

A tie: each wins in some rows, by little. The first deep learning version does **not** clearly beat the simple reviewer.
In Argentina, on the development days, removing 90% of the false alerts at the first look keeps 59% of the real ones with
R01 and 55% with R02. What decides is the scorecard.

**Running now (21:47):** the scorecards of R01 and R02 (real fires and false alarms per day).

---

## 2026-12-25 (afternoon): early reading of the simple reviewer, 36 of 120 training days

**What.** While Kaggle still refuses new runs (last try 13:22), the laptop made the examples of the harvest runs train06 to
train11 and cross-validated R01 with its real settings (`s4_3_baseline.py --partial`).

**Why.** To test the programs at real scale and get a first hint. It is **not** R01's result, it uses training days only,
and **no setting changes because of it**.

**Examples.** 38,936 alerts: 10,967 real, 25,755 false, 2,214 doubtful (left out of training). All 36 days complete, no
failures.

| Whole region, scored on days the model did not train on | W02's score alone | R01, first look | R01, 10 min | R01, 20 min |
|---|---|---|---|---|
| AUC (0.5 = guessing, 1 = perfect) | 0.693 | 0.822 | 0.837 | 0.843 |
| False alerts removed, keeping 95% of the real ones | 15% | 41% | 41% | 40% |
| False alerts removed, keeping 90% of the real ones | 27% | 55% | 57% | 55% |
| Real alerts kept, removing 90% of the false ones | 25% | 47% | 53% | 56% |

Argentina alone looks the same (AUC 0.676 for W02, 0.817 for R01).

**Checks**
- ✅ At least 10,000 real and 10,000 false examples: already met with 36 days.
- No target was set for this reading, so R01 against W02 has no pass or fail.

**What it hints.**
- Reviewing works: R01 separates real from false clearly better than the detector's own score.
- It is probably not enough alone. Going from about 204 false or doubtful a day to 20 means removing about 90%, and there
  R01 loses about half of the real **alerts**. A fire usually gives several alerts, so the loss in **fires** is not known
  until the scorecard runs on the development days.
- Waiting 10 or 20 minutes helps only when the reviewer is very strict.

**Decided by the owner (2026-12-25, 17:30).** R02 (deep learning, version 2 of 10) and its scorecard start by themselves when
the examples are ready: the queue now has 37 entries. And no requests to Kaggle until it calms down: the queue was refused
again at 13:52, 14:52, 15:52 and 16:52, so it is paused and tries again on 26 December at 09:30.
**Update, 26 December:** Kaggle accepted again at the first try (09:30). train12 to train16 finished between
17:58 and 18:33: 4,304 of 4,314 images, 0 images with errors ✅, 0 failed days ✅, 37,013 alerts. The next five started by themselves.
**Update, 27 December, 03:47:** train17 to train19, dev00 and dev01 finished: 4,271 of 4,288 images, 0 images with errors ✅,
0 failed days ✅, 47,187 alerts. On the 12 development days the detector's scores equal Stage 3's exactly (largest difference
0) ✅. One day is under 95%: 2023-09-11 (109 of 116 images), where files are missing at NOAA. 22 of 31 harvest runs are done.
**Update, 27 December, 12:47:** dev02 to dev04 and the repeats of train00 and train01 finished; 27 of 31 are done.
- 4,288 of 4,320 images, 0 images with errors ✅, 0 failed days ✅.
- All 30 development days: detector scores equal Stage 3's exactly (difference 0) ✅.
- The repeated train00 and train01 have the same images, rows and alerts per day as their first versions ✅.
- One day under 95%, known since the plan: 2024-09-08 (113 of 144; NOAA's fire product is missing for 31 images).
- **4.2, second part (`fires-examples-b`, 90 days, 27 min):** training 15,839 real, 46,065 false, 3,315 doubtful: at least
  10,000 of each ✅. Development 7,328 real, 25,724 false, 2,221 doubtful. The 12 days also made on the laptop have the same counts ✅.

---

## 2026-12-25 (midday): everything after the harvest is written and tried

**What.** While Kaggle refuses new runs (still at 12:18), the rest of Stage 4 was prepared on the laptop:
- **4.2** now also keeps the images 10 and 20 minutes after each alert, and refuses a harvest with image errors.
- **4.3** the simple reviewer R01 has a second model for those later looks. The first look is unchanged.
- **Scorecard with the reviewer inside** (`pipeline/s4_scorecard.py`): options A and B, same rules as Stage 3.
- **4.4** the first deep learning reviewer, R02 (`pipeline/s4_4_train.py`).
- 4.2, 4.3 and R01's scorecard are now in the queue behind the harvest. R02 waits for the owner (`kaggle/queue_stage4_r02.json`).

**Checks.** ✅ Reports of the 12 finished runs: 10,302 of 10,336 images, no failed day, 101,724 alerts. Image errors are 0 in
the 6 runs that count them. One day is under 95% (2020-06-18, NOAA lacks images).
✅ 1,441 of 1,441 later looks of 2020-12-15 match the saved images. ✅ R02's first look doesn't change if the later
images are altered. ✅ Scorecard on 3 development days with a stand-in detector: a reviewer that always says yes finds
exactly the detector's fires (37.7%); a perfect one leaves 0 false alerts.
❌ then fixed: spots already burning when a block starts were silenced, which hid some fires found (34.6% instead of 37.7%).

**Not tried yet:** R02 on a GPU, and the scorecard on all 30 days with W02. The two-day trials only show the programs run.

**For the owner.** Start R02 as soon as the examples are ready, or look at R01's result first (the plan's order).

## 2026-12-25: the harvest queue got stuck overnight, fixed

**What happened.** 12 of 31 runs are complete (`train00` to `train11`), but Kaggle refused to start new ones: "too many
requests" (error 429). ❌ The last start was at 23:52 on 24 December, and by 08:53 on the 25th nothing was running. The
likely cause is our queue: with the slots full, it still asked Kaggle to start all the waiting runs, every 5 minutes.
No run failed and no data was lost, only time.

**The fix** (`pipeline/s3_queue.py`). It asks only when one of our 5 slots is free, and after a refusal it waits 30
minutes, then 60. ✅ Tried against a pretend Kaggle: never more than 5 at once, no run started twice, recovers after
refusals. Restarted at 09:18, first try about 09:48. Whether Kaggle accepts by then is not known yet.

## 2026-12-24 (later): the v1 log on the website, shorter

**What.** At the owner's request, the tab "Log 22/12/2026 (v1)" has wider text on the left, fewer tables and charts, and a
"next steps" section about the Stage 4 deep learning reviewer. False alarms (63 a day, about half of the alerts right) and the
limits of the speed check stay in the text. The full numbers removed from the page are in `docs/modelo_v1.md` and in this log.

## 2026-12-24 (later): the harvest also saves the 20 minutes after each alert

**What.** The owner asked which option is better live when the reviewer says "no" and the spot stays hot. Looking again 10
and 20 minutes later is better than staying silent for 24 hours, but it needs images the harvest didn't save. They were
added now, before the queued runs start, because later all 25 runs would have to be repeated.

**What it costs.** Six runs had started without them and will be repeated at the end of the queue: about 9 hours more.
Nothing running on Kaggle was stopped.

**Checks, on 3 images of 2024-02-21 (16 alerts).** ✅ The old files are identical to the Kaggle trial. ✅ 64 of 64 patches
after the alert equal NOAA's images read separately.
❌ then fixed: the first try failed silently, because an image with an error still counted as done. The report now
counts those images (`images_with_errors`, must be 0). The finished run `train05` had none.

## 2026-12-24 (afternoon): Stage 4.3 written, the simple reviewer that deep learning must beat

**What.** `pipeline/s4_3_baseline.py` trains a tree model on 76 numbers per alert (how long the spot was hot, growth,
shape, clouds, sunlight, and what W02 saw). Tried on the laptop with the two example days. Everything of Stage 4 is now
described in `results/stage4/README.md`.

**Checks.** ✅ The program runs from start to end. ✅ Every patch number is filled in. ✅ None of its inputs is known only
after the alert. No target applies yet: with two days, the scores mean nothing about the final result.

**What the trial showed, for honesty.** Learning from one day and scored on the other, it did not clearly beat W02's own
score: keeping 95% of the real alerts it removed 11% of the false ones, W02's score 14%. The target needs about 90%
removed (204 to 20 a day), so 120 days of data have to make a big difference.

**Look at this.** `results/stage4/README.md`.

**Your call.** What a "no" of the reviewer means if the spot stays hot (answered in the entry above).

## 2026-12-24 (midday): Stage 4.2 written and tried on two days, while the harvest runs

**What.** `pipeline/s4_2_examples.py` turns the harvest into labelled examples: one per new alert, marked real, false or
doubtful with the scorecard's own rules. Tried on the laptop with 2 of the 6 days of `train05`.

| Day | New alerts | Real | False | Doubtful |
|---|---|---|---|---|
| 2020-08-12 | 1,446 | 599 | 681 | 166 |
| 2020-09-06 | 1,576 | 506 | 980 | 90 |

**Checks.** ✅ Every alert found its image patch. ✅ The patch's centre equals the table's temperature exactly (all
1,280 patches of 12 Aug). ✅ Labels of 300 alerts recomputed another way: no false or doubtful alert has a fire point
within 5 km. ✅ Chance check: moved to random places, only 1.4% and 1.2% would look "real".
The target (≥ 10,000 real and ≥ 10,000 false) can only be checked with all the days; these two are peak season.

**A gap found and closed.** The harvest has cloud masks of its own day only, but afternoon alerts are checked by the
satellite pass of 01:30 the next day. Without that mask no afternoon alert could be called "false" by that pass. The
program now reads those few masks from NOAA (7 to 10 images per day).

**To keep in mind.** About 1 in 10 "false" alerts (80 of 681, 80 of 980) had a fire point in the 12 hours *before*: they may
be fires that were ending. They stay "false", as in the scorecard, and are marked in the table.

## 2026-12-24: Stage 4.1, the first full harvest run passed; the other 24 launched

**What.** `fires-harvest-train05` (6 days of Aug–Oct 2020) finished. The owner approved launching the other 24 runs, 5 at
a time (`pipeline/s3_queue.py`, about 43 hours; the laptop has to stay on to start each one).

| Check, set in advance | Result | Target |
|---|---|---|
| ✅ Time | 8 h 35 min | < 10 h (Kaggle stops at 12) |
| ✅ Images | 864 of 864, all 6 days complete | ≥ 95% per day |

It gave 13,485 alerts with patches, in 1.5 GB. How many are real fires is decided in step 4.2.

## 2026-12-23 (late night): the owner's v1 journal, and a first look at the live model's speed

**What.** The owner's story of v1 is published in the tab "Log 22/12/2026 (v1)" of the
[wildfire page](https://tomasschweizer09.github.io/wildfire.html), in Spanish and English, with real satellite pictures,
charts and tables. New script `pipeline/s5_3_live_speed.py`: does the live model warn before the VIIRS satellites pass?

**Why.** Stage 5. Speed had never been measured for W02, and the live run now allows it.

**First look** (images 22 Dec 13:50 to 23 Dec 22:00 UTC, VIIRS up to 18:45; no target was set in advance for the live run):
- 107 new fires seen by VIIRS over Argentina. The model alerted on 40 of them, and for 28 of those the result was ready before
  VIIRS passed: 70% of the ones it saw, 26% of all. E13 and V09 had about 70% (of the ones seen) in the Stage 3 tests.
- When it was earlier, the median lead was about 2 h 30 min (147 min).
- Alerts old enough to check: 32 of 89 confirmed (36%); 27 of 42 with 3 or more images, 5 of 47 with 1 or 2.

**Careful.** It is little more than one day, so it can move a lot. Repeat after 1 or 2 weeks, running it at least every 7 days
because NASA's quick files go no further back.

## 2026-12-23 (night): the About tab of the website

**What.** The owner's own text is now in the About tab of the wildfire page, in Spanish and English, with four drawings
made of dots in the style of the live globe. No model or result changed.

**Why.** Stage 5, the public page: it had no introduction.

**Also.** The live list shows 5 more alerts at a time and nothing else moves. New guide to the live model in plain Spanish,
`docs/modelo_v1.md`, as source for the owner's own v1 log. It also says what the NOAA comparison depends on: asked for a
second image, like our model, NOAA finds 73% of the biggest fires; without that, 92%, with 34 false or doubtful a day.

**Look at this.** https://tomasschweizer09.github.io/wildfire.html

## 2026-12-23 (evening): Stage 4.1, harvest jobs ready and the first full run launched

**What.** Wrote the 25 Kaggle jobs and their queue, and launched one run alone (`fires-harvest-train05`, 6 days of
Aug–Oct 2020, peak fire season) to measure how long it takes before launching the other 24.

**Problem found and fixed before launching.** 11 of the 120 training days were before 3 April 2019. Back then GOES-16
took a full image every 15 minutes instead of 10, and our program only reads the 10-minute mode: those days would have
come out empty. Each was replaced by another random day of the same month that W02 never saw. The other 109 are the same.

**Also checked:** NOAA's file lists for all 150 days. 147 are practically complete. Three have gaps at NOAA that no rerun
can fix: 2021-12-20 (123 usable images of 144), 2023-09-11 (113) and 2024-09-08 (113, a development day). They stay,
with the images that exist; 2024-09-08 will show up as below 95%.

**Checks set in advance for this run.** At least 95% of images per day; under 10 hours in total (Kaggle stops at 12).
Result pending.

## 2026-12-23 (later): Stage 4 harvest trial checked, handoff written

**What.** Checked the short Kaggle trial of the harvest that was left pending on 22 Dec, and wrote where Stage 4 stands
and the exact next steps in `research/14_stage4_plan.md` §7.

**Checks set in advance.** ✅ ≥ 95% of images: 20 of 20. ✅ W02 equal to Stage 3: largest difference 0. The report also
listed missing pixels (2,771 and 9,026): they were in the Stage 3 files only because of the models W01 and W03; the
check now leaves them out.

**Still unknown.** How long a full run takes (Kaggle's limit is 12 hours): one run goes first, to measure it.

**Your call.** Say when to launch the harvest.

## 2026-12-23: Stage 5.2, the first day of live alerts against NASA's fire points

**What.** Compared the live alerts with VIIRS (NOAA-20, NOAA-21) and MODIS points: real = a point within 5 km in the
12 hours after the alert. Newest NASA point: 08:34 UTC on 23 Dec, so only alerts up to 20:34 UTC on 22 Dec had their
full 12 hours.

| Check | Result | Expected |
|---|---|---|
| ✅ Images | 142 of 142 scored, no gaps; 1 run of 142 failed and the next one caught up | no errors |
| ✅ Own delay | median 5.7 min; 99% within 20 min once the timer ran | ≤ 20 min |
| ⚠️ Alerts that are real | 24 of 74 with full 12 hours (32%); all alerts so far 32 of 112 | no target; 46% on development days, also counting cloudy cases as not real; but two satellites that helped confirm then (Suomi-NPP, Terra) have since stopped |

Of the 74: alerts seen in 3 or more images 19 of 30 real; in 1 or 2 images 5 of 44. It is one day only.

**Look at this.** `results/stage5/trial_check.json`.

**Published.** The owner published the page the same day (About and the v1 tab are still empty).

**Your call.** Whether the page should mark or hide alerts that have lasted fewer than 3 images.

## 2026-12-22 (later that afternoon): the timer, NOAA's count, and the project written down

**What.**
- **Timer.** GitHub's schedule had started no run about 40 minutes after being set up. A Google Apps Script in the
  owner's account (`pipeline/s5_1_trigger.gs`) now tells GitHub to run every 10 minutes. Its first run, started by the
  owner from Google, worked.
- **NOAA's count** in the same image is now in the live results, grouped much like our alerts, so the page can compare.
- **Fix.** The runner no longer goes back to images from before its first one.
- **Website** (on the laptop, not published): lighter layout, NOAA's count next to ours, empty About tab.
- **Documentation.** New `README.md`, `docs/story.md` (the whole process) and `docs/live.md` (the live part).

**Why.** The page can't stay live if somebody has to start each run, and the owner will write the website from this repo.

**Checks.**

| Check | Result | Target |
|---|---|---|
| ✅ Google script reaches GitHub | run of 15:07 UTC started and finished | works |
| ✅ The timer fires with nobody touching it | runs at 15:52 and 16:02 UTC, after the owner ran `setup` (the first try had run `start`, which makes no timer) | a run every ~10 min |
| ✅ Trial images | 9 of 9, no errors | 9 |

**After the trial (same day).** The owner removed the 9-image limit before the check against NASA: the model now runs
all the time. The website is still not published. The NASA check stays planned for tonight and 23 Dec.

**Look at this.** `README.md`, then `docs/story.md`.

**Your call.** Write the About text; after the check against NASA, decide on publishing.

## 2026-12-22 (afternoon): Stage 5.1, the model runs live for the first time (trial of 9 images)

**What.** The owner wants a "Live (v1)" tab on the website, and approved building the live runner before the trial
results are in (this changes the 2026-12-15 order). The owner cut the trial from 5 days to 8 or 9 images.
- **Runner** (`pipeline/s5_1_live.py`, `.github/workflows/live.yml`): GitHub starts it about every 10 minutes, for free.
  It scores the newest NOAA images with W02 and puts the results on the branch `live`. It stops by itself after 9 images.
- **Inputs** (model files, maps) are now public, in the release `live-inputs`, with fingerprints in
  `results/stage5/live_inputs_sha256.txt`.
- **Website** (on the laptop, not published): a slowly turning dotted globe with the real clouds, the latest satellite
  picture of Argentina as black dots, the numbers and the alerts, all from the `live` branch.

**Checks.**

| Check | Result | Target |
|---|---|---|
| ✅ Live code = Kaggle code | 1,074 of 1,074 pixels of a 2024 image have the same score (difference 0) | identical |
| ⏳ S5, our own delay, image to alert | first run: 6 min for its newest image; to be read over the 9 images | ≤ 20 min |
| ⏳ Alerts that are real | `pipeline/s5_2_trial_check.py`, same rule as the scorecard (a polar satellite within 5 km, 12 h) | reported, no target: 90 minutes are too few to judge |

**Look at this.** `wildfire.html` in the website folder, tab "Live (v1)".

**Your call.** After the check: let it run all the time and publish the tab, or not.

## 2026-12-22 (website): tabs on the wildfire page

**What.** The wildfire page of the owner's website (repo `tomasschweizer09.github.io`, `wildfire.html`) now has tabs
like a browser: "About" (four headings waiting for the owner's text) and "22 Dec 2026 (v1)" (blank). On the website,
"v1" means the final tree model W02, not the Stage 1 "model v1" of this repo.

**Why.** The owner wants to tell the story of the first model in their own words before going on with deep learning.

**Checks.** No targets set in advance. Tab clicks, keyboard and the EN/ES switch work in a local test; not published yet.

**Your call.** Write the About text; say when to publish.

## 2026-12-22 (later): Stage 4 plan approved, the harvest starts

**What.** The owner approved the Stage 4 plan with the five proposals: success = 20 false or doubtful new alerts a day
or fewer (without losing detection or hours), 120 training days, 10 versions at most, the last locked opening tests
W02 alone and W02 + reviewer. Step 4.1 started:
- 120 training days drawn in 2019–2023 among the 555 days W02 never saw (every month, more in the fire season), plus
  the 30 development days (`results/stage4/harvest_days.csv`).
- New program `pipeline/s4_1_harvest.py`: goes through every image of a day, runs W02 at the sensitive setting
  (0.5, fast) and keeps, for each new alert, the patch of image around it for the last hour (7 images).
- First a short trial on Kaggle (16 images of 2 development days) checks that W02 gives exactly the Stage 3 scores.

**Checks set in advance.** ≥ 95% of images per day; on development days, W02 here = W02 in Stage 3.

**For the owner.** Nothing to decide now. The harvest is about 25 Kaggle runs of ~8 hours, 5 at a time: about 2 days.

## 2026-12-22: Stage 3 closed: the tree model is W02

**What.** Your choice after the hour check: W02 at raw 2.0 with the 2-of-3 rule is the final tree model (shown alone,
taken live); the same file at raw 0.5 is the sensitive detector of the Stage 4 hybrid, whose deep learning reviewer
will remove false alarms. Wrote the model card and the frozen record.

| Check (development days) | Target | W02 | ✅/❌ |
|---|---|---|---|
| Fires ≥100 / 50–100 / 10–50 / 5–10 MW | 90 / 75 / 40 / 15% | 97 / 94 / 59 / 30% | ✅ |
| All fires | ≥30% | 30.1% | ✅ |
| False or doubtful new alerts a day | ≤10 | 63 | ❌ |
| Sees every hour | no blind hours | 63–90% of NOAA's evening fires (v3: 0–30%) | ✅ |

**Look at.** `results/stage3/MODEL_CARD.md`, `results/stage3/tree_final.json`.

**Your call.** Approve the Stage 4 plan (`research/14_stage4_plan.md`) before any run.

## 2026-12-21: Stage 3.8b, the fairer hour check: the trees can't have both

**What.** As approved: hour check H2 (of NOAA strict's real fires starting at each hour, the share the model had
already flagged; must be within 0.10 of E13 in every hour with ≥5 NOAA fires), on V09 and W01-W03, no new training.

| Setting (development days) | False or doubtful a day | All fires | Evening 17-21 h, share of NOAA's fires (E13 = 100%) | H2 |
|---|---|---|---|---|
| V09 (v3), 2.0, 2 of 3 | 42 | 30% | 0-30% | ❌ 12 hours |
| W02, 2.0, 2 of 3 | 63 | 30% | 63-90% | ❌ 5 hours |
| W02, 1.0, 2 of 3 | 126 | 38% | 79-100% | ❌ 2 hours |
| **W02, 0.5, fast (chosen by the rule)** | **204** | 44% | 92-100% | ✅ |

By the rule fixed in advance the winner is W02 at threshold 0.5, but that setting has more false alarms than E13
(147 under the same search). H2 asks for E13's coverage at every hour, and the trees only reach it by becoming as
loose as E13. Evening samples are small (5-37 NOAA fires an hour), so the per-hour shares move a lot.

Saved: W02 in Kaggle dataset `fires-models-v3` (SHA-256 `f96ca9d3…d92b`); results in `results/stage3/v3_hours/`.

**Your call.** Which W02 setting the tree line keeps (see the chat): the rule's 0.5, the balanced 2.0, or one
threshold for the evening and another for the rest of the day.

## 2026-12-19 (night): Stage 3.8, fixing v3's blind hours: blind spot gone, hour check not passed

**What.** As approved: unlabelled-hour training images now carry fires (NOAA strict confirmed by VIIRS/MODIS within
12 h; about 26,000 fire pixels where there were none). Three versions W01-W03, compared on the development days with
the old rule plus the new hour check H, written before running (`research/13_stage3_plan.md`, Stage 3.8).

| Real new fire events at 17-20 h (development days) | NOAA strict | V09 (v3) | W01 | W02 | W03 |
|---|---|---|---|---|---|
| Count | 84 | 0 | 59 | 68 | 77 |
| False or doubtful new alerts a day (threshold 2.0, 2 of 3) | 14 | 42 | 50 | 63 | 66 |
| D1-D6 | | ✅ | ✅ | ✅ | ✅ |
| Hour check H | | ❌ 7 hours short | ❌ 8, 17, 20 h | ❌ 8, 17 h | ❌ 8, 17, 18 h |

By the rule fixed in advance: **none passes, v3 stays as it is.** The blind spot itself is mostly gone in W01-W03.
Caveat found after reading: H counts *new* events by start hour, so a model that already alerted a fire earlier in the
afternoon loses it at 17 h, while NOAA (which sees it later) gains it. H is unfair to early detection; a better check
is "of NOAA's real fires at each hour, the share the model also flagged by then". Not applied: needs your call.

**Look at.** `results/stage3/v3_r3_select/`.

**Your call.** Keep v3 (blind 17-20 h, 42 a day), or take W02 (sees all hours, 63 a day), or rerun the choice with the
fairer hour check.

## 2026-12-19: Stage 3.6, locked test (opening 2): fewer false alarms, but v3 has a blind spot

**What.** Opened the locked test once for the frozen v3 (V09), as approved: 30 days, every image, on Kaggle.

| Check (fixed before) | Target | v3 | E13 | ✅/❌ (v3) |
|---|---|---|---|---|
| Fires ≥100 MW found (D1) | ≥90% | 88.9% (48 of 54) | 96.3% | ❌ |
| Fires 50–100 / 10–50 / 5–10 MW | 75 / 40 / 15% | 81 / 59 / 30% | 93 / 68 / 38% | ✅ |
| All fires (D5) | ≥30% | 30.6% | 35.6% | ✅ |
| New false alerts a day (F3) | ≤10 | 37–47 | 121–172 | ❌ |
| Alerts that are real (F1) | ≥50% | 54–60% | 28–35% | ✅ |
| Flagged before VIIRS / lead over FIRMS / vs NOAA | 40% / 60 min / 60% | 70% / 220 min / 78% | 69% / 220 / 95% | ✅ |

**The blind spot.** v3 raised zero alerts from 17 to 20 h, the hours of its 890 training images labelled "no fire"
everywhere. It learned the hour, not the fire: NOAA found 95 real fires at those hours, v3 none. So part of the false
alarm drop is blindness. E13 has no such gap. This was not checked before choosing (only totals were), my mistake.

**Look at.** `results/stage3/test_v3/README.md`.

**Your call.** Stage 3 is finished as planned (12 experiments, opening 2 used). Fixing the blind spot needs a new
round, which needs your criteria. See the proposal in the chat.

## 2026-12-18: Stage 3.5, model v3 chosen and frozen: about 3.5 times fewer false alarms than E13

**What.** Trained and compared 10 versions of the tree model (the 12-experiment budget used up: 8 versions in round 1,
2 more plus a fast alert rule and finer thresholds in round 2), on the 30 development days, all hours, over Argentina.
Kaggle's 12-hour limit cut two long runs; the work was split into shorter parallel runs and nothing was lost.

**Why.** E13 had 136 false alarms a day against a target of 10 (2026-12-17 entry).

| Check (fixed before running) | Target | v3 = V09 on development days | ✅/❌ |
|---|---|---|---|
| Fires found, all sizes (D5) | ≥30% | 30.2% | ✅ |
| Fires ≥100 MW / 50–100 / 10–50 / 5–10 (D1–D4) | 90 / 75 / 40 / 15% | 97 / 90 / 58 / 30% | ✅ |
| Beats NOAA in every size (D6) | yes | yes | ✅ |
| New false or doubtful alerts a day (F3) | ≤10 | 42 (E13 under the same search: 147) | ❌ |
| Share of alerts that are real (F1) | ≥50% | 55% | ✅ |

What helped most: images from hours with no reference satellite, labelled "no fire" (V01 125 → V02 88 a day; 890 such
images in V09), then sun position and normal-for-this-hour inputs. The 2-of-3-images alert rule halves false alarms.
A heavier weight on non-fire rows (V10) did not beat V09 once tested at its proper thresholds (I had first tried it
only at high thresholds, a mistake fixed before choosing).

Frozen: V09, raw threshold 2.0, alarm when the pixel or a neighbour also alarmed in one of the 2 previous images.
SHA-256 `0d64c997…0f81`, Kaggle dataset `fires-models-v3`, `results/stage3/v3_frozen.json`. Opening 2 of the locked
test logged in `results/model_v2/test_openings.md` and started on Kaggle (10 blocks, 40 days).

**Look at.** `results/stage3/v3_r1_select/`, `results/stage3/v3_r2_select/`.

**Your call.** None now. Expected: false alarms stay well above 10 a day; that becomes the main job for Stage 4.

## 2026-12-17: Stage 3.3, E13 in real life: good at finding fires, far too many false alarms

**What we did.**
- Built a factory mode for all 144 images a day and ran it on 40 development days (30 scored) on Kaggle.
- Built the scorecard for the three real-life questions and ran E13 and NOAA through it.
- Prepared model v3: 691 new training images at hours E13 never saw (labels from Terra MODIS), "normal for this hour" maps,
  and 8 experiments written down before seeing any score. Training is running.

**Why.** Stage 3 plan, steps 3.1 to 3.5.

**Checks (targets fixed 2026-12-16; alert at first detection, Argentina).**

| Question | Result | Target |
|---|---|---|
| ✅ Detection (D1-D6) | 97% of fires >= 100 MW, 33% of all fires; beats NOAA in every size | 90%, 30% |
| ❌ False alerts per day, fire season | 136 (176 with doubtful ones) | 10 |
| ❌ Alerts that are real | 29% (24%) | 50% |
| ❌ False alerts vs NOAA | 6.2x | 3x |
| ✅ Speed (S1-S3) | 73% flagged before VIIRS; median 60 min before it | 40% |
| ✅ All-day factory | 144/144 trial images; scores identical on 36 of 36 overpasses | 95%; identical |

**In plain words.** The model sees fires early and well, but a live version would cry wolf over 100 times a day. Half of the
false alerts last one image, and many come in the morning, when E13 was never trained. Waiting for a second image halves them.

**Look at this.** `results/stage3/README.md`.

**Your call.** Nothing now. v3 is compared next, by the rule already fixed.

---

## 2026-12-16 (later): Stage 3 targets set, plan written

**What we did.**
- The owner set the Stage 3 targets: the "minimum" column of `research/13_benchmarks.md` §6.
- Wrote the Stage 3 plan (`research/13_stage3_plan.md`): measure E13 at all hours, then improve it, then one locked test.
- Counted the hours E13 was trained on: only 0:00–3:59 and 13:00–16:59, Argentine time.

**Why.** Targets come before any run, so the results can't bend them.

**Checks.** None: no model was run. One finding: NASA FIRMS has free Terra MODIS fire points at about 10:00–12:59 and
22:00–0:59 (1,745 days with fires in Argentina, 2019–2023), so we can get labels at new hours without a new account.

**Look at this.** `research/13_stage3_plan.md`, sections 1 and 2.

**Your call.** Plan approved the same day; training may follow the scorecard without a stop.

---

## 2026-12-16: Stage 2.7, production now runs on Kaggle and reproduces the test exactly

**What we did.**
- Built the "data factory" (`pipeline/s2_7_factory.py`): on Kaggle it downloads the GOES images straight from
  NOAA, makes the pixel table, scores every pixel with the models, and throws the images away. Nothing is stored
  on the laptop.
- Put the production models in a private Kaggle dataset (`fires-models`) with their fingerprints. Every run checks
  them first and stops if one differs.
- Ran it on Kaggle: a 10-image trial, then all 915 validation, test and Corrientes images in 5 batches (about 2 hours,
  running at the same time). Then one run recomputed the official numbers and compared each one with the laptop's.
- How to start runs from the laptop: `kaggle/README.md`.

**Why.** Owner's decision (2026-12-15): production lives on Kaggle; the laptop is for development.

**Checks (written before the runs, `results/factory/README.md`).**

| Check | Result | Target |
|---|---|---|
| ✅ F0 Factory on the laptop | 2/2 tables, 1/1 whole-image output identical | identical |
| ✅ F1 Kaggle trial | 10/10 images built, fingerprints OK | 10/10 |
| ✅ F2 Trial tables | 10/10 identical to the laptop's | identical |
| ✅ F3 Trial whole-image outputs | 6/6 identical | identical |
| ✅ F4 Speed | 138 images per hour (129–171 in production) | reported |
| ✅ F5 Test reproduced | 915/915 images built, 915 tables identical; 365/365 test numbers identical | same to 4 decimals |
| ✅ F6 Threshold reproduced | identical (difference 0.0); validation 156/156 numbers identical | same threshold |
| ⚠️ F7 Outputs kept | kept as versioned Kaggle run outputs, not yet as a separate dataset | versioned private dataset |

**In plain words.**
- The test result (F1 0.602, 6 of 7 criteria) no longer depends on the laptop. Kaggle rebuilt it from NOAA's
  archive, a fixed version of the code and the fingerprinted model, and got exactly the same numbers.
- One hiccup: the first scoring run reported a "difference" that was a bug in my comparison script (all numbers
  were equal). Fixed it and ran again to get a clean pass.
- Not done yet: the factory only builds the images at the VIIRS overpass times. Making alarms for all 144 images a
  day (needed for the false-alarm question) needs new code. It is planned with Stage 3.

**Look at this.** `results/factory/README.md`, `results/factory/score_v2_run/` (the Kaggle reports),
`results/model_v2/test_openings.md` ("Reproduction 1").

**Your call.** Set the Stage 3 targets for the three real-life questions (`research/13_benchmarks.md` §6). The
next steps are listed in the chat.

---

## 2026-12-15: Stage 2.6, the locked test (opening 1): 6 of 7 criteria pass; new project goals

**What we did.**
- Opened the test once (logged first in `results/model_v2/test_openings.md`). Scored the frozen E13, NOAA and
  model v1's recipe on every pixel of 497 test images (Jul 2025 – Nov 2026, GOES-19) and 22 Corrientes 2022 images, on
  the laptop.
- The run was stopped once by Claude Code (laptop low on memory) at image 357 and resumed as the same opening. All
  522 result files were checked complete before scoring.
- Talked through the project with the owner and wrote down new goals in `CLAUDE.md` (below).

**Why.** Plan step 2.6 (`results/model_v2/test_plan.md`, fixed before the opening).

**Checks (the 7 criteria from `research/12_stage2_plan.md`, fixed 2026-12-13).**

| Check | Test result | Target |
|---|---|---|
| ✅ 1 Beats NOAA overall | F1 0.602 vs 0.227, [+0.354, +0.396] | interval above 0 |
| ✅ 2 Beats NOAA by day | 0.564 vs 0.319, [+0.219, +0.271] | interval above 0 |
| ✅ 3 Night | recall 0.600, precision 0.831 | ≥ 0.30 and ≥ 0.50 |
| ❌ 4 Few false alarms | precision 0.852 vs NOAA strict 0.924 | ≥ 0.874 (NOAA − 0.05) |
| ✅ 5 Big fires | 90% found vs NOAA 74% | not worse than NOAA |
| ✅ 6 GOES-19 | [+0.353, +0.396] | interval above 0 |
| ✅ 7 Beats model v1 recipe | 0.602 vs 0.342, [+0.238, +0.284] | interval above 0 |

**In plain words.**
- On images it had never seen, E13 still beats NOAA by far: it finds **47% of VIIRS fire pixels and 90% of big
  fires**, NOAA finds 13% and 54% (strict) or 74% (all codes).
- **Criterion 4 fails**: 85 of 100 alarms are real, NOAA strict 92. Our precision held (0.865 on validation), but
  NOAA's went up. We report it as failed and change nothing.
- **F1 0.60, down from 0.75 on validation**: expected (validation flattered the winner, and the test is all
  GOES-19). It landed inside the range written before the test.
- 2026 labels from INPE give slightly lower scores for every method, as expected.

**New goals (owner, written into `CLAUDE.md`).**
- End product: a web page with live detection from two models (trees + deep learning), their metrics and the whole
  project as documentation.
- From now on tests answer **three real-life questions**: share of real fires caught (by size), false alarms per
  day at all hours, minutes ahead of VIIRS / FIRMS.
- **Production lives on Kaggle**; the laptop is for development. This test gets reproduced on Kaggle once the data
  factory exists.
- No new experiment loops until the owner sets the criteria. Before the live part: a few days of scoring on the
  newest images.

**Look at this.** `results/model_v2/test_openings.md` (full table and breakdowns), `whole_test_v2.json`.

**Your call.** Next steps proposed: benchmark research for the three questions (you set the targets) and the Kaggle
data factory, in parallel. Nothing starts until you say so.

---

## 2026-12-14 (night): Stage 2.5 round 3, model v2 chosen and frozen; test plan ready

**What we did.**
- **Kaggle, round 3a** (3 h): the finalists and two variants, 3 seeds each, chosen by a rule written before the run.
- **Laptop**:
  - GOES-19 diagnostic;
  - learning curves;
  - the chosen model, NOAA and model v1's recipe scored on **every pixel** of the 393 validation images (about 4 h);
  - threshold frozen;
  - `results/model_v2/test_plan.md` written.
- Judge round 3 (`results/model_v2/judge/round_3.md`): every score ≥ 4; **GO** for the test after 3 text
  clarifications, now done.
- New explanations in `docs/how_it_works.html` sections 7–8 (why this model, how we score it).

**Why.** Plan step 2.5; judge round 2's list; owner's request to use the laptop to decide better and to get more
data if needed.

**Checks.**

| Check | Result | Target |
|---|---|---|
| ✅ T1 Same code, same numbers | E12 and R05 round 2 scores reproduced exactly | same to 3 decimals |
| ✅ T2 Training noise | E13 seeds within 0.003, forest 0.004, E12 0.042 | reported |
| ✅ T3 A model qualifies | E13 wins: F1 0.746 (3-seed mean), runner-up 0.709 | ≥ 1 |
| ✅ Whole-image check | laptop scores equal Kaggle's; judge found 0 label differences over 5.76 M rows | equal |
| ✅ All 7 test criteria on validation (every pixel) | F1 0.749 vs NOAA 0.380 and v1 0.570; day 0.703 vs 0.504; precision 0.865 vs 0.896 | each passes |

**In plain words.**
- **The model is E13**: LightGBM with a cap on how big a step each tree can take. That cap fixed the instability
  of earlier versions.
- On validation it finds **two thirds of VIIRS fire pixels and 93% of big fires**, with 87% of its alarms
  correct. NOAA finds a quarter of fire pixels and 76% of big fires.
- **More data: not now.** With the stable recipe, 4× more data added only +0.005.
- **GOES-19: lower scores** come mostly from autumn 2025 having fewer, weaker fires, not from the satellite.

**Your call.**
1. The precision-first threshold rule (asked in the round 2 entry): no objection received, so it stands. It cost
   only 0.004 F1.
2. Where to score the test (522 images, every pixel): laptop overnight (~5–6 h), or build the Kaggle data
   factory first.

---

## 2026-12-14 (evening): Stage 2.5 round 2, two models clearly beat model v1's recipe

**What we did.**
- Fixed what judge round 1 found:
  - added the 50 km buffer around the Corrientes fire;
  - thresholds are now searched on raw scores;
  - every result row records the git commit and gives GOES-16 and GOES-19 scores separately;
  - added intervals for day, night and big fires.
- Ran 13 experiments on Kaggle (2 h 57 min).
- Scored 40 validation images on every pixel to test the weighted-table shortcut with a trained model.
- Judge round 2: `results/model_v2/judge/round_2.md`.

**Why.** Plan step 2.5; judge round 1's list.

**Checks (targets Q1–Q7 written before running, `results/model_v2/README.md`).**

| Check | Result | Target |
|---|---|---|
| ❌ Q1 Tables vs every pixel, trained model | precision +0.023 too high (recall exact) | ≤ 0.02 |
| ✅ Q2 Training noise measured | LightGBM (old setup) 0.48–0.58; forest 0.564–0.570 | reported |
| ✅ Q3 Beats model v1's recipe overall | E12 +0.139 [+0.117, +0.164]; R05 +0.126 [+0.101, +0.153] | interval above 0 |
| ✅ Q4 Beats NOAA by day | E12 day F1 0.648 vs 0.504 | interval above 0 |
| ✅ Q5 Night not worse | E12 0.778, R05 0.754 vs 0.684 | ≥ B04 − 0.02 |
| ✅ Q6 Big fires | 91–92% found vs NOAA 76% | not worse |
| ✅ Q7 GOES-19 | E12 0.43 vs NOAA strict ~0.15 | ≥ NOAA strict |

**In plain words.** Two models now beat everything before them by a wide margin: a random forest with the new
inputs (R05, F1 0.69) and a LightGBM that gives the millions of non-fire pixels less weight (E12, F1 0.70). Round
1's LightGBM was unstable for a technical reason the judge found (some tree leaves had absurd values), and the
re-weighting fixes it. Two problems remain:
- **Precision:** both models raise more false alarms than NOAA strict (precision 0.77–0.79 vs 0.90), so test
  criterion 4 would fail at their best-F1 threshold.
- **GOES-19:** on GOES-19 images every method scores much lower than on GOES-16.

**Judge round 2:** every score 4 or 5, numbers recomputed and matching. Round 3 (the last) chooses between E12 and
R05 with seeds, then scores the winner on every pixel and freezes the threshold before the test.

**Your call.** The threshold rule for round 3 favours **fewer false alarms** (precision at most 0.04 below NOAA's)
over the best F1, so that test criterion 4 can pass. If you'd rather maximise F1 and accept failing criterion 4,
say so **before the test is opened**. Otherwise nothing needed.

---

## 2026-12-14 (afternoon): Stage 2.5 round 1, model v2 experiments (first day-time win over NOAA)

**What we did.**
- Trained 7 LightGBM models (gradient boosting) on Kaggle, adding the new input groups one at a time, and re-ran
  model v1's recipe (B04) as the reference. 69 minutes on Kaggle; nothing heavy on the laptop.
- Each model scored twice: one alarm threshold, and separate day / night thresholds.
- Made the bootstrap intervals about 150× faster (same results to 6 decimals), so we can afford 2,000 draws.
- A fresh judge agent reviewed the round: `results/model_v2/judge/round_1.md`.
- Wrote sections 7 and 8 of `docs/how_it_works.html`: why this model, how it works, and how we score it (why not
  accuracy or R²).

**Why.** Plan step 2.5 (`research/12_stage2_plan.md`); rules in `prompts/stage2_model_prompt.md`.

**Checks (targets written in `results/model_v2/README.md` before running).**

| Check | Result | Target |
|---|---|---|
| ✅ R1 Same code, same numbers | B04 re-run identical (F1 0.5597) | same to 4 decimals |
| ❌ R2 Beats model v1's recipe overall | best F1 0.583 vs 0.560, but the interval [−0.016, +0.065] includes 0 | interval above 0 |
| ✅ R3 Beats NOAA by day | day F1 0.571 vs 0.504, interval [+0.037, +0.096] | interval above 0 |
| ✅ R4 Big fires | 90% found (NOAA 60–76%) | ≥ 60% |
| ✅ R5 Effect of each input group | bands +0.054, time +0.028, wider context +0.017 (not proven), all three +0.094 | measured |

**In plain words.** The new inputs (bands 6/15 and the 10–20 minute history) gave **the first model that beats
NOAA by day**. But at night the old random forest is still better, so overall the new model and model v1's recipe are level.

**Judge round 1:** scores 4, 4, 4, 5, 4, 3, 4 (experiment quality 3, so we do another round). It recomputed the
main numbers and they all match. Main points:
- precision rests on few sampled pixels, so the whole-image check must be redone with a trained model;
- training noise is larger than I wrote;
- model type and inputs were mixed in the comparison;
- the Corrientes 50 km buffer was missing;
- a few README errors, now corrected.

**Round 2** is running on Kaggle with all of these addressed, and targets Q1–Q7 written in advance.

**Look at this.** `results/model_v2/README.md` (round 1 table), `docs/how_it_works.html` sections 7–9.

**Your call.** Nothing needed.

---

## 2026-12-14 (midday): Stage 2.4, split checks and baselines v2 (first run on Kaggle)

**What we did.**
- **First real run on Kaggle.** The account is no longer blocked. The notebook downloaded the code from GitHub, read the 2,007 tables from the private dataset and scored four baselines on the validation passes in 47 minutes. The laptop only started it and fetched the results.
- **Split checks** on the laptop: are training, validation and test far enough apart in time? Is the Corrientes fire kept out of training?
- **Shortcut check:** the tables keep only a sample of each image's pixels, each with a weight. We scored 8 full validation images pixel by pixel and compared with the tables.

**Why.** Plan step 2.4 (`research/12_stage2_plan.md`); rules 3 and 8 of `prompts/stage2_model_prompt.md`.

**Checks (targets written in `results/baselines_v2/README.md` before running).**

| Check | Result | Target |
|---|---|---|
| ✅ S1 No fire on two sides | smallest gap between splits 16.4 days | ≥ 14 days |
| ✅ S2 Corrientes kept out of training | 0 training rows in the box | 0 |
| ✅ S3 Test untouched | only train and validation loaded | 0 test passes |
| ✅ S4 Tables score like whole images | difference 0.000 on 8 passes | ≤ 0.02 |
| ✅ B All four baselines scored | B01–B04 | all four |

**Results on validation** (F1 combines precision and recall; 1.0 = perfect):

| | F1 all | F1 day | F1 night | Fires found |
|---|---|---|---|---|
| NOAA, strict codes | 0.38 | 0.47 | 0.23 | 12% |
| NOAA, all codes | 0.36 | **0.50** | 0.14 | 16% |
| Threshold rule | 0.12 | 0.14 | 0.09 | 3% |
| Model v1 recipe (NOAA by day, forest at night) | **0.56** | 0.47 | **0.67** | 21% |

In plain words: with much more data, model v1's recipe now clearly beats NOAA at night (0.67 vs 0.23), so it wins overall. **By day nobody beats NOAA yet**, which is the main job of model v2. The bar for step 2.5: overall F1 above 0.56 and day F1 above 0.50.

**What went wrong and got fixed.**
- PowerShell saved `kaggle/job.json` with an invisible marker at the start (a "BOM"), which Python refuses. Caught before the run did anything; rewritten and restarted.
- The shortcut-check script used a pandas operation that newer pandas no longer allows. One-line fix.
- One training pass (SNPP_20231207T1942) has an empty table: GOES and VIIRS looked too far apart in time. Harmless; it's the only one.

**Note.** The shortcut check matched exactly because all alarms of these simple methods fall on pixels the tables always keep. It gets a harder test in step 2.5 with a trained model.

**Look at this.** `results/baselines_v2/README.md` (full table with precision, recall and big fires).

**Your call.** None.

**Next.** Step 2.5: model v2, run as in Stage 1 (rules-first prompt, experiments on Kaggle, fresh judge each round).

---

## 2026-12-14 (morning): Stage 2.3 download finished, tables uploaded to Kaggle

**What we did.**
- **Download finished (2.3)** at 00:05 overnight: 2,007 of the 2,024 passes are now pixel tables (2.9 GB). 17 failed because NOAA's archive is missing files for those moments (no scan found, or a missing band or fire product). Nothing on our side can fix that.
- **Upload (2.3b):** all 2,007 tables plus the catalogue, labels, grid and sea mask went to the private Kaggle dataset `tomasschweizer09/fires-tables-v2` (version 2, 2.9 GB). Upload took about 10 minutes.

**Why.** Plan steps 2.3 and 2.3b (`research/12_stage2_plan.md`, "Infrastructure").

**Checks.**

| Check | Result | Target |
|---|---|---|
| ✅ Passes downloaded | 2,007 of 2,024 (99.2%) | ≥ 95% |
| ✅ Every downloaded pass has a table | 2,007 of 2,007, no errors | all |
| ✅ Tables on Kaggle (counted file by file) | 2,007 | 2,007 |

**Look at this.** The dataset page: https://www.kaggle.com/datasets/tomasschweizer09/fires-tables-v2

**Your call.** None. The image cubes (about 31 GB in `C:\fires-data\stage2\cubes`) stay on the laptop as a backup until step 2.8.

**Next.** Step 2.4: baselines v2 (NOAA product, threshold rule) scored on Kaggle.

---

## 2026-12-13 (afternoon): Stage 2.1–2.3, labels, orbit model, new downloader, full download started

**What we did.**
- **Labels (2.1):** downloaded 13.5 million VIIRS fire points (2019–2026) for southern South America. Grouped them into 25,600 satellite passes.
- **Where VIIRS looked:** the fire files list fires only, never the ground the satellite covered. So I wrote a small orbit model (`src/fires/orbit.py`) that works it out for every pass. Now "no fire point" counts as "no fire" only where VIIRS actually looked. That's what makes whole-image scoring honest.
- **New downloader (2.2):** for each pass it reads, only for our region, 4 GOES bands at the matching scan, bands 7 and 14 from 10 and 20 minutes earlier, and NOAA's fire product. It saves them as one compact "cube" (about 16 MB with the sea masked out).
- **Selection (2.3):** 2,024 passes. 1,100 for training (2019–2023), 400 for validation (2024 to mid-2025), 500 for the locked test (mid-2025 to Nov 2026, GOES-19), and 24 for the Corrientes 2022 fire as a named test. There are 14-day gaps between the sides.
- **Full download started** at 15:08 as two Windows processes that keep running without this session. About 10–11 hours.

**Why.** Plan steps 2.1–2.3 (`research/12_stage2_plan.md`).

**Checks (targets set before running).**

| Check | Result | Target |
|---|---|---|
| ✅ Passes per year and satellite | at least 1,297 | ≥ 1,000 |
| ✅ Fire points inside the area the orbit model says VIIRS saw | 99.5% | ≥ 99% |
| ✅ Fire point times match the orbit model (±90 s) | 99.6% | ≥ 99% |
| ✅ NASA (FIRMS) and INPE fire files agree on 2025 | 97.5% / 99.9% | ≥ 90% |
| ✅ Trial: fire pixels warmer than their neighbours | +5.6 K | ≥ +1 K |
| ✅ Trial: earlier images (−10, −20 min) found | 10 of 10 passes | ≥ 95% |
| ✅ Trial: fire points lost to the sea mask | 0 | ≤ 0.5% |
| ✅ Trial: fire points inside the "VIIRS looked" area | 93% | ≥ 50% |
| ✅ Trial: time inputs react to fire | +0.03 K vs 0.00 | fire > non-fire |

The last one passes only barely: most fires VIIRS sees have been burning for a while and don't change much in 10 minutes. We'll see in step 2.5 whether the time inputs help.

**What went wrong and got fixed (before it could matter).**
- The first orbit calibration used VIIRS pixel size as a distance ruler, which it isn't: up to 11% of points fell outside. Fixed.
- Three downloader bugs caught by the trial run (grid check, scan search window, a pass marked finished too early).
- The first pixel tables kept 17% of all pixels, which would be 220 million rows, too big for 8 GB. Each pixel is now kept with a probability that rises with how fire-like it looks, and given a matching weight. The scores stay unbiased, and the tables are 10 times smaller.
- The model-runner smoke test showed the uncertainty interval was computed on different alarms than the reported score. Fixed.

**Look at this.** `results/dataset_v2/README.md` and `results/dataset_v2_trial/trial_example.png` (white = where VIIRS looked; red = fire pixels).

**Your call.** Nothing needed. Please leave the laptop on and connected tonight. If it restarts, the download can resume where it stopped.

---

## 2026-12-13: Stage 2 starts, plan and targets (step 2.0)

**What we did.**
- Pushed all work to GitHub (`tomasschweizer09/fire-project`, public), so the project can continue on any computer. Checked first: no keys or `.env` in git, and commits use GitHub's private noreply email.
- Checked the data for older years before planning:
  - **GOES-16** images exist on NOAA's free storage for 2019 to April 2025, same file layout as GOES-19 (about 21–26 MB per band image).
  - **INPE's** monthly VIIRS files only start in January 2023, so they can't label older years.
  - **NASA FIRMS** has free yearly VIIRS files per country back to 2012, without an account. They're quality-controlled and mark industrial hot spots separately. They currently go up to 2025; 2026 still comes from INPE.
  - Download speed on the laptop: 1–6 MB/s. Reading only our region of each GOES image needs about 8 MB instead of 25 MB.
- Wrote `research/12_stage2_plan.md`: years 2019–2026, a wider training region, new inputs (time history, bands 6 and 15), scoring on whole images and per fire, gradient boosting, and 7 success criteria fixed now.

**Why.** You asked for a model that is properly good, not a toy. Stage 1's model only helped at night, and its test was small and scored on tiles.

**Checks.** No results yet: this step only sets the targets. They're in the plan, before any data.

**Look at this.** `research/12_stage2_plan.md`, especially the "Success criteria" section.

**Your call.**
- **No accounts or passwords are needed.** All data is free and open.
- Optional, only if the laptop proves too slow (step 2.2 measures it): a **Kaggle API token** (a file `kaggle.json` from your Kaggle settings, not your password). It would let me start download jobs on Kaggle's computers myself. Kept outside git.
- Next session: steps 2.1 (labels and list of overpasses) and 2.2 (new downloader and a 10-overpass trial).

---

## 2026-12-11: Step 1.4, the first real model (3 rounds, 2 judges, 1 test opening)

**What we did.**
- Wrote the rules first (`prompts/stage1_4_model_prompt.md`). All choices are made with cross-validation on the training months. The test set is opened at most 3 times, and every opening is logged. A fresh judge agent reviews each round.
- **Round 1:** four model types. The random forest looked best (F1 0.42 vs NOAA 0.27 on the training months).
- **Judge 1** reproduced the numbers exactly but found the 0.42 too rosy: the threshold was graded on the same scores it was chosen on, and the uncertainty wasn't measured. Fixed all of it (protocol v2).
- **Round 2:** 10 controlled experiments. Under the honest rules, no model beat NOAA overall. But **every tree model beat NOAA clearly at night, and none did by day.**
- **Round 3:** a hybrid that uses each where it's strong: NOAA by day, NOAA or the forest at night. Cross-validation: F1 0.39 vs 0.27, +0.12 [+0.06, +0.21], identical with 3 seeds.
- **Judge 2** recomputed it independently (exact match) and said GO. Success criteria were written and committed **before** opening the test (`results/model_v1/test_plan.md`).

**Why.** Plan step 1.4: a real model, honestly tested against the baselines of step 1.3.

**Test result (opened once): 4 of 4 criteria ✅**

| Check | Result | Target |
|---|---|---|
| ✅ Beats NOAA beyond chance (on this test: 24 overpasses, threshold fixed) | F1 **0.30 vs 0.17**, difference +0.12 [+0.04, +0.28] | interval above 0 |
| ✅ Finds night fires | night recall **0.30** (NOAA 0.00: 0 of 215) | ≥ 0.10 |
| ✅ Alarms mostly right | precision 0.62 (NOAA 0.65) | ≥ 0.40 |
| ✅ Same scoring as step 1.3 | NOAA F1 0.1725, identical | equal |

- Large fires (≥ 50 MW): the hybrid finds 69%, NOAA 62% (only 55 such fire pixels, so not a proven difference).
- As judge 2 predicted, the test score (0.30) is below cross-validation (0.39): the test months are harder.
- The old target, "beat the simple rule (0.06)", was easy. The real bar was NOAA, and it's beaten too.

**What we learned.**
- **GOES + a random forest adds real value at night**, where NOAA's product was almost silent in the test months (4 night alarms, none correct; on the training months its night F1 was 0.15). By day, our 8 inputs aren't enough to beat NOAA.
- The forest's most used inputs compare a pixel with its neighbours (`d_anom`, `t7_anom`, `t7_sd`), like the classic fire algorithms.
- Leaving out the view angle (`vza`, which mostly says *where* the pixel is) didn't hurt, a hint that the model isn't just memorising places.
- Being honest cost about 0.1 F1 on paper (0.42 → 0.32 for the plain forest). Without the judge we would have believed a number that wasn't real.

**Look at this.** `results/model_v1/README.md` (everything in one page), `results/model_v1/experiments.md` (all 19 experiments, failures included), `results/model_v1/judge/` (the two judge reports).

**Your call.**
- Stage 1 is done. Next is **Stage 2 (more data)**: more dates, whole images instead of tiles, and new inputs for the day (more bands, each pixel 10–20 minutes earlier). Downloads should move to Colab or Kaggle then. That needs a Google or Kaggle account and, later, pushing the repo to GitHub, with your OK.
- Optional: a third judge round on this write-up (it checks clarity and claims only, not the model).

---

## 2026-12-11: Steps 1.2 and 1.3, train/test split and baselines

**What we did.**
- **Split (1.2):** training = overpasses in January, August and September 2026; test = February and October. February adds Patagonia and summer fires to the test, October the northern spring. The plan suggested "October + one held-out fire"; taking all of February gives a bigger and more varied test.
- A fire that burns across the boundary stays only on the side holding most of it; its tiles on the other side are dropped. Code: `pipeline/s1_2_split.py`, `src/fires/events.py`.
- **Baselines (1.3):** scored NOAA's own fire product and a simple threshold rule on the test set, with the 3×3-pixel tolerance. The rule's two thresholds (day, night) were picked on the training set only. Code: `pipeline/s1_3_baselines.py`, `src/fires/scoring.py` (step 1.4 will reuse it, so the model is scored exactly the same way).

**Why.** Plan steps 1.2 and 1.3: without an honest exam and a score to beat, a model score means nothing.

**Two leaks found and fixed along the way.**
1. The first "same fire" rule used fixed ~100 km map cells. The Chubut fire (42.5°S 71.5°W) sat on a cell border, so it counted as two fires: one in train, one in test. Now pixels within 50 km and 14 days of each other, chained, are one fire.
2. I had dropped the February tiles where VIIRS saw the Chubut fire, but kept the ones where only NOAA saw it. Those showed up as NOAA "false alarms" in the test. Now any fire-free tile within 50 km and 14 days of a fire on the other side is dropped too (26 tiles).

**Checks, split (targets written before running): 7 of 7 ✅**

| Check | Result | Target |
|---|---|---|
| ✅ Fires on both sides | 0 (19 crossed the boundary and were fixed) | 0 |
| ✅ Test overpasses | 24 | ≥ 15 |
| ✅ Test day / night | 12 / 12 | ≥ 5 each |
| ✅ Test fire pixels | 683 | ≥ 300 |
| ✅ Test includes Patagonia | 32 fire pixels south of 37°S | ≥ 20 |
| ✅ Train fire pixels | 1,463 | ≥ 1,000 |
| ✅ Fire pixels dropped | 8.4% | < 25% |

Note: Patagonia passes, but only just. The big Chubut fire stayed in training, so the test has little Patagonia. Stage 2 (more dates) will fix that.

**Scores on the test set: the numbers to beat**

| Method | Precision | Recall | F1 | Recall on large fires (≥ 50 MW) |
|---|---|---|---|---|
| NOAA product | 0.65 | 0.10 | **0.17** | 0.62 |
| Threshold rule (`d_anom` > 26.8 K by day, > 10.2 K at night) | 0.15 | 0.04 | **0.06** | 0.29 |

- Recall is low for everyone, as expected from step 1.1: most VIIRS fires are small (median ~7 MW) and invisible to a 2 km GOES pixel. On **large** fires NOAA finds 62%.
- **At night NOAA raised only 4 alarms (0 correct) for 215 VIIRS fire pixels.** That's the clearest gap a model could fill.
- The simple rule is far behind NOAA. So the real target for step 1.4 is NOAA's F1 of 0.17, not the rule's.

**Sanity check: ❌ NOAA precision 0.65, target ≥ 0.70** (published studies: 0.85–0.95 with the same 3×3 tolerance).
- It's **not** misaligned labels: widening the tolerance to 5×5 changes nothing. Inside fire tiles NOAA is right 93% (test) to 97% (train) of the time, which matches the studies.
- All of NOAA's "wrong" alarms are in tiles where only NOAA saw fire (25 in test). Each is either a real NOAA false alarm or a fire VIIRS missed (cloud, timing, too small). With two satellites we can't tell which; a third source (Sentinel-2, Stage 3) could.
- The test has only 82 NOAA alarms, so this number moves by about ±0.05 by chance (training months: 0.77).
- Decision: keep going. NOAA and our model are scored on the same tiles, so the comparison stays fair.

**Look at this.** `results/split_v1/README.md` (incl. the list of fires that crossed the boundary) and `results/baselines_v1/README.md`.

**Your call.** Nothing blocking. Next: step 1.4, random forest. It's trained on the training months and tuned without touching the test set, then scored once on the test.

---

## 2026-12-11: Step 1.1, building dataset v1

**What we did.**
- Moved all satellite data out of the OneDrive folder to `C:\fires-data`, so OneDrive doesn't upload gigabytes.
- Wrote the reusable code in `src/fires/` (finding and reading GOES files, VIIRS points, features) and the step itself in `pipeline/s1_1_build_dataset.py`.
- Picked 60 VIIRS overpasses of 2026, spread evenly: 5 months (Jan, Feb, Aug, Sep, Oct) × day/night × 6 overpasses from small to large fire activity, never two on the same date in a group. The list is in `results/dataset_v1/passes_selected.csv`.
- For each overpass: downloaded the GOES-19 scan, cut out Argentina, labelled pixels with VIIRS, kept 64 × 64-pixel tiles (fire, "only NOAA saw fire", and random fire-free), then deleted the raw files.

**Why.** Plan step 1.1: the model needs many varied examples with known answers.

**Trial run (2 overpasses, 1 Jan 2026), before the full run.**
- ✅ VIIRS-labelled pixels are warmer than their neighbours (+2.5 K at night, +1.4 K by day), so labels land on the right GOES pixels.
- ✅ Sun angle 109–118° on the night overpass (sun below the horizon), 11–25° by day.
- ✅ Satellite view angle 31–48°, as expected for Argentina.

**Full run (60 overpasses, about 35 minutes, all on the laptop): 9 of 9 checks passed.**

| Check | Result | Target |
|---|---|---|
| ✅ Overpasses built | 60 of 60 | ≥ 50 |
| ✅ Separate fires | 528 (strict count; 1,335 with a looser rule) | ≥ 50 |
| ✅ Day and night | 30 / 30 | ≥ 20 each |
| ✅ Regions | 17 provinces | ≥ 6 |
| ✅ Labels line up with GOES | fire pixels +1.6 K warmer than neighbours | ≥ +1 K |
| ✅ Fire-free examples | in 100% of overpasses | ≥ 80% |
| ✅ Missing pixels | 0.00% | < 1% |
| ✅ Fits in memory | 0.44 GB | < 3 GB |
| ✅ Raw files cleaned up | 0 GB left; dataset 0.13 GB | < 5 GB |

**What's in it:** 3.5 million pixels (rows), of which 2,343 are labelled fire (0.07%).

**Important finding.** Many VIIRS fires are too small for a 2 km GOES pixel to notice. In the example tiles, many red VIIRS points sit on pixels that look normal. NOAA's own product flagged only 346 pixels in the whole dataset. So:
- Recall measured against VIIRS will never be near 100% for any GOES method. We judge the model against the baselines (NOAA's product, a simple rule), not against perfection.
- Later we may score separately by fire size (VIIRS FRP, i.e. fire power), because finding big fires early matters most.

**Another note.** Fire pixels are rare (0.07%). That's normal for fire detection, and it's why we use precision and recall instead of "accuracy": a model saying "no fire" everywhere would be 99.93% accurate and useless.

**Look at this.** `results/dataset_v1/README.md`, especially `example_tiles.png` (red = VIIRS label, cyan = NOAA product).

**Your call.** Nothing needed. Next: step 1.2 (split by date) and 1.3 (baselines), best in a fresh session.

---

## 2026-12-11: Visual explainer and model-first plan

**What we did.** Built `explainer/index.html` from real data (GOES-19, VIIRS, Sentinel-2) with a toy model trained on 2 fires and tested on a third. Wrote `research/11_model_plan.md` (model first; alerts later). Installed the Python packages (`pyproject.toml`).

**Checks.**
- ✅ The toy model ran end to end on the laptop in seconds.
- ❌ (expected) On the unseen fire it was worse than NOAA's product: F1 0.44 vs 0.50. Two fires are far too few; this is what step 1.1 fixes.
- Lesson: on its own training fires it scored recall 1.00. That's overfitting, and why we only trust test scores.

**Look at this.** `explainer/index.html`, sections 5 and 6.

---

## 2026-12-10 to 12-11: Phase 1 research

**What we did.** 8 research reports (`research/01`–`08`), reviewed by separate judge agents over 2 rounds, plus a summary and plan.

**Checks.** ✅ Average judge score 4.48/5, every file ≥ 4 on every criterion (`research/judge/round_2.md`).

**Start here:** `research/00_executive_summary.md`.
