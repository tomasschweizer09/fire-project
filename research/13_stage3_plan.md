# Stage 3 plan: the model in real life, at every hour of the day

Written 2026-12-16, **before** any Stage 3 run. **Status: approved by the owner on 2026-12-16.** The targets in section 2
were approved by the owner on 2026-12-16 (the "minimum" column of `13_benchmarks.md` §6). Changing one later needs the
owner's decision and a note in `LOG.md`.

## 1. In short

The model we have (E13) has only seen two parts of the day. Stage 3 does three things, in this order:

1. **Measure** E13 as if it were live: all 144 images a day, at every hour.
2. **Improve** it (model v3): teach it the missing hours and cut false alarms, with a fixed, short list of experiments.
3. **Test** the result once on locked days, against the targets below.

### The gap

Hours of the 1,100 passes picked for training (`results/dataset_v2/passes_selected.csv`), in Argentine clock time:

| Hours | Training passes today | Who can give us answers (labels) there |
|---|---|---|
| 0:00–3:59 | 501 | VIIRS |
| 4:00–9:59 | 0 | Nobody, except a few late Terra passes after 9:00 in 2024–2025 |
| 10:00–12:59 | 0 | **Terra MODIS** (new) |
| 13:00–16:59 | 599 | VIIRS |
| 17:00–20:59 | 0 | Nobody, except a few late Aqua passes |
| 21:00–23:59 | 0 | **Terra MODIS** (new), mostly 22:00–23:59 |

**Found while writing this plan:** we can get morning and late-evening labels without any new account. NASA FIRMS has
yearly files for MODIS, an older fire sensor on the Terra satellite, on the same site we already use
(`https://firms.modaps.eosdis.nasa.gov/data/country/modis/`, checked 2026-12-16). For Argentina alone, 2019–2023,
they hold fire points on 1,745 different days, nearly all at 10:00–12:59 and 22:00–0:59. Terra stopped on 1 Dec 2026
(`02_data_sources.md` §3.2), which is fine: we need its past, not its future. Sentinel-3 SLSTR, the earlier idea,
becomes the backup, because it needs an account and a new file format.

Sunrise and sunset still have no direct labels. Section 4, step 3.4 says what we do there.

## 2. Targets (fixed)

Scored on the **alerts a live system would send**, over Argentina (whole region as a second line), with 95% intervals.
"Stretch" goals stay in `13_benchmarks.md` §6; they are a bonus.

| # | Question | Target |
|---|---|---|
| D1 | Fires found, ≥ 100 MW | ≥ 90% |
| D2 | Fires found, 50–100 MW | ≥ 75% |
| D3 | Fires found, 10–50 MW | ≥ 40% |
| D4 | Fires found, 5–10 MW | ≥ 15% |
| D5 | Fires found, any size | ≥ 30% |
| D6 | Beats NOAA strict in every size group | required |
| D7 | Fires that burned ≥ 100 ha, found at least once | ≥ 80% |
| F1 | Alerts that are real, all hours | ≥ 50% |
| F2 | Alerts that are real, worst hour of the day | ≥ 30% |
| F3 | New false alerts per day, Argentina, fire season | ≤ 10 |
| F4 | Pixel precision at VIIRS overpasses | ≥ NOAA strict − 0.05 |
| F5 | False alerts per day, compared with NOAA strict under the same alert rule | ≤ 3× |
| S1 | New fires flagged before the VIIRS overpass | ≥ 40% |
| S2 | Median lead over FIRMS (VIIRS time + 3 h) | ≥ 60 min |
| S3 | First alert earlier than or tied with NOAA's | ≥ 60% |
| S4 | Flagged before the first public report (≥ 20 hand-collected fires) | ≥ 20% |
| S5 | Our own delay, image to alert | ≤ 20 min, measured live in Stage 5 |

E13 fails F4 today (0.852, needed ≥ 0.874). D1–D5 are above target for E13's raw pixels, but the alert rule will
cost some of that.

**Details the benchmark file left open, fixed here:**

- **Fire season** = July to March. April, May and June are left out of F3 but still reported.
- **Pass or fail** is read from the measured value; the interval is always shown next to it.
- **Doubtful alerts** (cloud, or no satellite looked): F1–F3 are computed twice, leaving them out and counting them as
  false. Passing both ways is ✅. Passing only when they are left out is ⚠️, not a pass.
- **Worst hour (F2)** only counts hours with at least 20 alerts. Hours with fewer are reported as "too few".
- **D7** uses scars with at least one VIIRS fire point during the sampled days, and the alert must also fall in those
  days. This is stricter than "at any time in the fire's life", but we don't need to process whole months.

## 3. Rules

- **Choices on development days only** (Jan 2024 – Jun 2025, the validation period). The locked test is not touched
  until step 3.6.
- **The test can be opened 3 times in total.** One is used. Stage 3 uses the second; the third is kept for the deep
  learning model in Stage 4.
- **Everything that counts runs on Kaggle**, from a fixed commit, with the model fingerprint recorded.
- **No open-ended loops.** At most 12 experiments in step 3.5, then stop, whatever the result.
- A failed target is reported as failed.

## 4. Steps

Kaggle times assume the measured 138 images per hour (`results/factory/README.md`). Step 3.2 measures the real speed.

| Step | What | Done when |
|---|---|---|
| **3.1 Labels and days** | Get the MODIS files for our region. Pick the sampled days. Find a burned-area map | See below |
| **3.2 All-day factory** | New mode: process all 144 images of a day | Trial day passes |
| **3.3 E13's scorecard** | First real answers on all three questions | Every target above that can be measured has a number |
| **3.4 New training data** | Missing hours added | Training images at all 24 hours |
| **3.5 Model v3** | Up to 12 experiments, best one frozen | Model, threshold and alert rule committed |
| **3.6 Locked test** | Opening 2 | Every target marked pass or fail |
| **3.7 Report** | Model card, log, and what it means for Stages 4 and 5 | Published in the repo |

### 3.1 Labels and days

- Check Terra against GOES the way we checked VIIRS: its fire pixels should be ≥ 1 K warmer than their neighbours in
  the GOES image of the same moment. If this fails, go to the SLSTR backup.
- Check where the 2026 Terra points come from (the INPE files we already use are the first place to look).
- Pick **10 blocks of 4 days in a row** for development and 10 for the test, at random with a fixed seed, before
  looking at any alert: 8 blocks in July–March and 2 in April–June. The first day of each block is a warm-up, needed
  to know which alerts are new, so each set has 30 scored days.
- Burned areas: compare MCD64A1 (NASA, 500 m) and MapBiomas Argentina (30 m, up to 2025), see `05_datasets.md` §2.3.

### 3.2 All-day factory

- Reuse each image as the "10 and 20 minutes earlier" image of the next ones, instead of downloading it again.
- **Checks on one trial day:** ≥ 95% of the images NOAA has are processed; at the VIIRS overpass times the scores
  are identical to the existing ones; the time fits in Kaggle's 12-hour limit.
- **Cost:** 40 days × 144 images = 5,760 images, about 42 Kaggle hours, split into 5 batches of about 8.5 hours that can
  run at the same time.

### 3.3 E13's scorecard (no training)

- **Alert rule:** pixels become events (pixels within 3 GOES pixels and gaps under 2 hours are the same event). Four
  versions are compared, on development days only: alert at the first detection, or after 2 detections in 3 images;
  each with and without a mask of permanent hot spots (industry, gas flares).
- **Is an alert real?** Yes if VIIRS or MODIS saw fire within 5 km in the next 12 hours, or a new burn scar appears.
  False if a satellite had a clear view and saw nothing, and there is no scar. Otherwise doubtful.
- **Check on the check:** move the alerts to random places and see how many get "confirmed" by luck. If that is above
  10%, the 5 km / 12 h rule is too loose and the owner is told before we go on.
- **Output:** a 24-hour chart of false alerts, the three scorecards, and the five most common kinds of false alarm.
- NOAA's product goes through the same rule, for a fair comparison.

**No stop here** (owner, 2026-12-16): training follows directly, judged against the targets in section 2. The scorecard
may reorder the experiment list in 3.5, using the table in section 4b, but not make it longer.

### 3.4 New training data (2019–2023 only)

- **About 400 Terra passes**, half morning and half evening: about 3 Kaggle hours.
- **About 300 images from hours nobody labels** (4:00–9:59 and 17:00–20:59), about 2 hours. They mostly teach what is
  *not* fire: a place counts as "no fire" only if no satellite saw fire there for 24 hours before and after. Places
  with fire on both sides, or on only one, are left out because we can't be sure.
- Terra misses more small fires than VIIRS, so its "no fire" needs the same 24-hour rule: a place with any satellite
  fire point within about 5 km in the 24 hours before or after is left out. (Changed 2026-12-16, before any training.
  The first version left out every hot spot Terra didn't confirm, but that would have removed exactly the false alarms
  v3 has to learn from.)

### 3.5 Model v3

Same kind of model as E13 (LightGBM). One change at a time, each kept only if it helps on development days:

1. Add the Terra passes.
2. Add the images from unlabelled hours.
3. **Normal for this hour:** how much hotter is the pixel than it usually is at this time of day? Tried on a small
   sample first: it needs images from earlier days, roughly 3× more downloading.
4. Sun position inputs: glint angle, and whether the sun is rising or setting.
5. Land cover, and distance to known hot spots.
6. Different thresholds for different parts of the day.

That leaves about 6 runs for combinations and settings. **How we choose:** fewest false alerts per day among the
versions that still meet D1–D6 on development days. If none does, we stop and report that.

### 3.6 Locked test (opening 2)

- Model, threshold and alert rule are committed first, and the opening is logged.
- Scored on the 10 locked blocks (about 42 Kaggle hours) and on the 497 overpasses of the Stage 2 test. E13 and NOAA
  are scored next to v3.
- S4 needs 20 or more Argentine fires with a known report time, collected by hand from news and official reports
  before the opening. One extra day of images per fire: about 21 Kaggle hours.

### Small leftover: 2.8

Steps 3.4 and 3.5 run on Kaggle without the laptop's data. If they work, 2.8 is done.

### Round 1 result and round 2 (written 2026-12-18, before round 2 runs)

Round 1 (8 experiments, `results/stage3/v3_r1_select/`): V08 wins by the rule, alert after 2 of 3 images at threshold 2.0:
46 false or doubtful new alerts a day against E13's best 147 under the same search, with D1-D6 met (any size 30.5%).
The biggest single drops came from images at unlabelled hours (V01 125 -> V02 88) and the sun inputs (-> 59).

Round 2, the last 4 experiments: V09 = V08 + 596 more unlabelled-hour images; V10 = V09 with non-fire rows weighted x 0.3;
V11 = the "fast" rule (a single image is enough when the score is 2 above the threshold); V12 = thresholds in steps of
0.2 from 1.6 to 2.4 instead of 0.5. Same choice rule over rounds 1 and 2 together. Then v3 is frozen.

### Stage 3.8: fix of v3's blind hours (approved by the owner 2026-12-19, written before running)

The locked test (opening 2) showed v3 raising no alert at 17-20 h: its unlabelled-hour images were "no fire" everywhere,
so it learned the hour. Fix: in those images a pixel is a fire when NOAA strict flags it and a VIIRS or MODIS point fell
within 2 pixels in the 12 h before or after (`pipeline/s3_4_tables.py --off_pos`, folder `tables_s3c`).
Versions: W01 = V09 recipe with these fires; W02 = W01 without the sun-position inputs; W03 = W02 without the
normal-for-this-hour inputs. Thresholds 0.5-2.8, rules 2-of-3 and fast. Development days only.

Choice: the same rule as before (fewest false + doubtful new alerts a day among versions meeting D1-D6), plus a new
hour check **H**: in every local hour where NOAA strict has at least 5 real new events on the development days, the
model has at least as many real new events as NOAA strict. V09 is measured with H too, as the reference.
If no W version meets D1-D6 and H, the result is "none" and v3 stays as it is, with its blind spot documented.
The locked test is not opened again for this: the third and last opening stays for Stage 4.

### Stage 3.8b: the fairer hour check H2 (approved by the owner 2026-12-21, written before running)

Result of 3.8: no W version passed H, but H counts new events by start hour and so punishes early detection.
H2 replaces it: of NOAA strict's real new fires starting at a given local hour, the share the model had already
flagged (alert within 5 km, from 24 h before to 10 minutes after NOAA). Reference: E13 at its frozen setup (no blind
hours). Pass: in every hour with at least 5 such NOAA fires, share >= E13's share - 0.10. Choice: fewest false or
doubtful new alerts a day among settings meeting D1-D6 and H2 (V09, W01-W03; same comparison files, no new training).
If none passes, the tree line stays at v3 with its blind hours documented. This closes the tree model (Stage 3).
`pipeline/s3_8_hours.py`.

## 4b. If the results are bad: what we change

The scorecard says *which* target fails, and each failure points to a different fix:

| What fails | Likely cause | Fix, in order |
|---|---|---|
| False alerts at certain hours | The model never saw those hours | Better data: Terra passes and unlabelled-hour images; then "normal for this hour" |
| False alerts at the same places | Industry, gas flares, hot bare ground | Hot-spot mask, land cover |
| False alerts that last one image | Noise, sun glint, cloud edges | Alert rule (2 of 3 images), glint angle |
| Big or medium fires missed | Cloud, or threshold too strict | Look at the misses; threshold by time of day |
| Small fires missed | A 2 km pixel barely warms up | "Normal for this hour" and longer time history; partly a physical limit |
| Alerts too late | Waiting for a second image, or a strict threshold | Alert at once when the score is very high, wait only when it is doubtful |

More of the *same* data (VIIRS hours) comes last. We measured it: 4× more training passes raised F1 only from 0.742 to
0.746 (`results/model_v2/README.md`, learning curve with E13's recipe). New hours and new inputs are the levers.

## 5. Not in Stage 3

Deep learning (Stage 4), the live trial on new images and the web page (Stage 5).

## 6. Risks

- **The development days flatter E13**, because its threshold was chosen in that period. The locked test is the number
  that counts.
- **Most development days are GOES-16**, the old satellite; the test is all GOES-19.
- **30 days is a small sample** for false alerts per day. The interval will show how sure we are.
- **Sunrise and sunset stay the weakest part.** We can count false alarms there, but hardly measure missed fires.
- **Fixing false alarms can lose small fires.** That is why D1–D6 act as a floor in step 3.5.

## 7. What the owner decides

1. ~~Approve this plan.~~ Approved 2026-12-16.
2. ~~After 3.3: say go for training.~~ Given in advance, 2026-12-16.
3. ~~Before 3.6: say go for opening the test.~~ Given in advance, 2026-12-16: one opening for v3, once the model,
   threshold and alert rule are frozen and committed. No AI judge review was asked for.
