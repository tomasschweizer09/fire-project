# Model card: the tree model, final (W02)

*Written 2026-12-22, closing Stage 3. A model card is a one-page summary of what a model is, how it was tested and
where it should not be trusted. Numbers come from `results/stage3/`.*

## In one paragraph

W02 looks at every 2 km pixel of every 10-minute GOES-East image over southern South America and gives each a fire
score; it raises an alert when the score passes 2.0 in a pixel that (or whose neighbour) also passed in one of the two
previous images. On 30 development days at all hours over Argentina it found **97% of fires ≥100 MW, 94% of 50–100 MW
and 30% of all fires VIIRS saw**, with **63 false or doubtful new alerts a day** (49 confirmed false). E13, the model
before it, had 147 under the same search; NOAA's official product has 15 but finds only 5% of fires. It sees every
hour of the day, unlike v3 (V09), which learned to never alert from 17 to 20 h.

## What it is

| | |
|---|---|
| Task | New-fire alerts over Argentina from GOES-East ABI Full Disk images (every 10 min), all hours |
| Model | LightGBM, 800 trees, 127 leaves, non-fire rows weighted × 0.1, `max_delta_step` 2 (`pipeline/s3_5_train.py`, `W02`) |
| Inputs | E13's 23 (`src/fires/features2.py`) + "normal for this place, month and hour" (4: `t7_dep`, `d_dep`, `d_norm_anom`, `d_anom_dep`, from 288 maps in `normal/`) + known static hot spots (`masks_s3.npz`) (`src/fires/features3.py`). No sun-position inputs (they taught v3 the hour) |
| Alert rule | raw score > 2.0, confirmed in 2 of 3 consecutive images (`src/fires/alerts.py`, rule `2of3`); no hot-spot mask |
| Model file | `W02.lgb.txt`, SHA-256 `f96ca9d3f27340a4a14a672e47856a62fc9d5c9b6f6ed9bc8e021726a95cd92b`, Kaggle dataset `fires-models-v3`; frozen record `tree_final.json` |
| Sensitive setting | raw 0.5, rule `fast`: 44% of all fires, 204 false or doubtful a day. Meant as the detector of the Stage 4 hybrid, not to be shown alone |

## Data

| Part | Dates | Images | Labels |
|---|---|---|---|
| VIIRS passes | Apr 2019 – Dec 2023 | 1,091 | VIIRS fire points at the overpass |
| Terra MODIS passes | 2019 – 2023 | 393 | MODIS points (confidence ≥ 30) |
| Unlabelled hours (4–9 h, 17–20 h local) | 2019 – 2023 | 890 | No fire, except NOAA strict pixels confirmed by a VIIRS/MODIS point within 12 h (~26,000 fire pixels); other pixels near any polar point within 24 h left out |
| Development days (all choices) | Feb 2024 – Apr 2025 | 30 scored days, every image | Events confirmed by VIIRS/MODIS within 12 h; false = a clear-sky VIIRS look with no point |

## Results (development days, Argentina, all hours)

| Question | Target | W02 | E13 | NOAA strict |
|---|---|---|---|---|
| Fires ≥100 / 50–100 / 10–50 / 5–10 MW | 90 / 75 / 40 / 15% | 97 / 94 / 59 / 30% ✅ | | 73 / 54 / 19 / 2% |
| All fires | ≥30% | 30.1% ✅ | | 5.4% |
| New false or doubtful alerts a day | ≤10 | 63 (49 false) ❌ | 147 | 15 |
| Alerts that are real | ≥50% | 46% ❌ | | 61% |
| Share of NOAA's real fires already flagged, 17–21 h | ≈ E13 (100%) | 63–90% | 100% | |

Speed was measured for E13 and v3 (both ≈ 70% flagged before VIIRS, median 220 min before FIRMS); W02 shares their
inputs and rule and is expected to match, but this was not measured.

## Where not to trust it

- **Not tested on the locked days.** Only v3 (V09) was (opening 2: 37–47 false a day, D1 88.9%). The last opening is kept for Stage 4. The Stage 5 trial on newer images is W02's first independent check.
- **False alarms are ~6 times the target.** About half of all alerts are real. Most false ones last one or two images and start 7–16 h.
- **Evening coverage** is lower than E13's and measured on few fires (5–37 an hour).
- **Small fires** (< 5 MW) are mostly missed (18%): a GOES pixel is 2 km wide.
- **Labels are weak:** polar satellites pass a few times a day and miss fires under cloud or between passes.

## History

E13 (Stage 2) → v3 = V09 (Stage 3.5, 12 experiments; fewer false alarms but blind 17–20 h, found on the locked test)
→ W01–W03 (Stage 3.8, fires added at unlabelled hours) → W02 at 2.0 (owner's choice, 2026-12-22).
Details: `LOG.md`, `research/13_stage3_plan.md`, `results/stage3/test_v3/README.md`.
