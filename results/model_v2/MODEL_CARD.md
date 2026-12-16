# Model card: fire model v2 (E13)

*Written 2026-12-15 after the locked test (opening 1). A model card is a one-page summary of what a model is, how
it was tested and where it should not be trusted. All numbers come from files in this folder.*

## In one paragraph

E13 looks at every 2 km pixel of a GOES-East satellite image of southern South America and says "fire" or "no
fire". It is a LightGBM model (400 small decision trees, each correcting the ones before) trained on 7 years of
images, with NASA/NOAA VIIRS fire detections as the right answers. On images it had never seen (Jul 2025 – Nov
2026), it found **90% of big fires and 37% of all fires that VIIRS saw**, against 54% and 9% for NOAA's official
GOES fire product (high-confidence alarms), while **85% of its alarms were real** (NOAA: 92%). It passed 6 of the 7
test criteria fixed before training; it failed the one on false alarms.

## What it is

| | |
|---|---|
| Task | Per-pixel active-fire detection on GOES-East ABI Full Disk images (every 10 min), region 15–55°S, 75–44°W |
| Model | LightGBM, 400 trees, learning rate 0.05, 63 leaves, ≥ 200 rows per leaf, non-fire rows weighted × 0.1, `max_delta_step` 2, seed 0 |
| Inputs (23 per pixel) | **Base** (7): band 7 (3.9 µm) and band 14 (11 µm) temperatures, their difference, how much hotter than the neighbours, local variation, sun angle. **Bands** (5): band 6 (2.2 µm) reflectance, band 15 (12.3 µm), split window. **Time** (7): change in the last 10 and 20 minutes. **Context** (4): wider neighbourhood, nearby cold cloud. Code: `src/fires/features2.py` |
| Alarm rule | raw score (log-odds) > 1.5903 (probability 0.83), frozen before the test (`frozen_threshold.json`) |
| Model file | `E13.lgb.txt` (2.9 MB), SHA-256 `f7ef2254b70d6256fc05b9592a9f2bbcccfe7af3123f9fd721f8255019c09953`; Kaggle run r3, code commit `237a0c7` |

## Data

| Part | Dates | Satellite | Passes | Used for |
|---|---|---|---|---|
| Training | Apr 2019 – Dec 2023 | GOES-16 | 1,091 | Learning (Corrientes fire window masked, 50 km buffer) |
| Validation | Jan 2024 – Jun 2025 | GOES-16 (332) + GOES-19 (61) | 393 | All choices: inputs, settings, threshold (~40 experiments) |
| Test | Jul 2025 – Nov 2026 | GOES-19 | 497 scored | Opened once, 2026-12-15 |
| Corrientes 2022 | Jan – Feb 2022 | GOES-16 | 22 scored | Named hold-out fire event, scored inside its box |

**Labels**: VIIRS 375 m fire points (S-NPP, NOAA-20, NOAA-21) at the moment of each overpass, from NASA FIRMS up to
2025 and INPE in 2026 (`research/12_stage2_plan.md`). A GOES pixel is "fire" if a VIIRS fire point falls in it.
Scoring allows one pixel of tolerance (3×3).

## How it was tested

- Split by date, so no fire appears in two parts. The test was locked: 7 criteria and the threshold were committed
  before it was opened, and the opening was logged (`test_plan.md`, `test_openings.md`).
- Scored on **every observed pixel** of every image, not a sample.
- 95% intervals from 2,000 bootstrap re-draws of overpass days.
- Compared with NOAA's GOES Fire Detection and Characterization product (FDC): "strict" = high-confidence codes,
  "all codes" = every fire code. Also with model v1's recipe retrained on the same data (B04).
- Reviewed by 3 independent AI judge rounds before the test (`judge/`).

## Results on the test (497 test + 22 Corrientes images)

| | E13 | NOAA strict | NOAA all codes | Model v1 recipe |
|---|---|---|---|---|
| F1 (pixels) | **0.60** | 0.23 | 0.25 | 0.34 |
| VIIRS fire pixels found (recall) | **47%** | 13% | 18% | 21% |
| Alarms that are real (precision) | 85% | **92%** | 42% | 87% |
| Fires found (any size) | **37%** | 9% | 13% | 15% |
| Big fires found (≥ 50 MW) | **90%** | 54% | 74% | 59% |
| Day F1 / night F1 | 0.56 / 0.70 | 0.25 / 0.16 | 0.32 / 0.09 | 0.25 / 0.55 |

Validation F1 was 0.75; the drop to 0.60 was expected (selection on validation, all-GOES-19 test) and is inside
the range written in `test_plan.md` before the opening.

**The 7 criteria:** 1 beats NOAA overall ✅, 2 by day ✅, 3 night ✅, **4 false alarms ❌** (precision 0.852, needed ≥
0.874), 5 big fires ✅, 6 on GOES-19 ✅, 7 beats model v1 recipe ✅. Details: `test_openings.md`, `whole_test_v2.json`.

### Fires found, by fire power (VIIRS FRP)

FRP (fire radiative power) is how strongly a fire burns, in megawatts. Small fires are far more common.

| Fire power | Fires in test | E13 | NOAA strict | NOAA all codes | Model v1 recipe |
|---|---|---|---|---|---|
| 0–5 MW | 17,932 | **14%** | 0.1% | 0.2% | 4% |
| 5–10 MW | 9,796 | **28%** | 0.6% | 1% | 8% |
| 10–50 MW | 13,186 | **55%** | 9% | 15% | 18% |
| 50–100 MW | 2,547 | **84%** | 40% | 62% | 46% |
| ≥ 100 MW | 2,576 | **96%** | 68% | 87% | 71% |

### Argentina (bounding box, 498 images)

F1 0.59, precision 0.85, recall 0.46, big fires 92% (NOAA strict: F1 0.22, precision 0.95, big fires 53%). Close to
the whole region. The box also covers parts of neighbouring countries.

### Alarms per image (at VIIRS overpass times only)

| | Alarm pixels per image | With no VIIRS fire nearby |
|---|---|---|
| E13 | 105 | 15.6 |
| NOAA strict | 14 | 1.1 |
| NOAA all codes | 48 | 27.8 |

"No VIIRS fire nearby" is not the same as false: VIIRS can miss fires (cloud, edge of its swath, a fire that started
after it passed). Region: about 15–55°S × 75–44°W.

Source for the last three tables: `model_card_breakdowns.json` (`pipeline/s2_6_model_card.py`).

## Where not to trust it (known limits)

1. **Only checked at about 13:30 and 01:30 local time.** VIIRS labels exist only at its overpasses. Behaviour at
   sunrise, sunset and mid-morning (sun glint, fast heating) is **unknown**. A 10-minute live system would run 144
   times a day.
2. **"Real" means "VIIRS agrees".** No check against fires on the ground yet. Some of the 15% "false" alarms may be
   real fires VIIRS missed; some VIIRS points are industry or gas flares (especially with 2026 INPE labels).
3. **More false alarms than NOAA's careful product**: about 7 times as many alarm pixels, 15 unconfirmed per image
   against 1. Fine for a "look here" tool, not yet for automatic dispatch.
4. **Small fires**: under 10 MW it finds 1 in 5. A 2 km pixel can't see much smaller fires.
5. **Trained on GOES-16, tested on GOES-19.** It worked (criterion 6), but satellite changes need re-checking.
6. **Region and season**: trained on southern South America only.

## How to reproduce

Exact commands in `test_plan.md` ("How it is scored"). Ran on the laptop (scoring needs the whole-image cubes in
`C:\fires-data`). To be reproduced on Kaggle once the data factory (step 2.7) exists, so the result doesn't depend
on one machine.

## What's next

The project now judges models by three real-life questions (`CLAUDE.md` "Goals"): share of fires caught by size,
false alarms per day **at all hours**, and minutes ahead of VIIRS / FIRMS. Limits 1–3 above are what the next
stage measures first.
