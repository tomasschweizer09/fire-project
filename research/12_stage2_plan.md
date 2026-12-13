# Stage 2 plan: more data, more inputs, honest full-scene scoring

Written 2026-12-13, **before** any Stage 2 data was downloaded. The targets below are fixed now; if one is changed
later, `LOG.md` must say so and why.

Owner's goal (2026-12-13): a model that is *actually good* by industry practice, not a toy. More data, time and
tokens are fine. Owner chose to include older years with GOES-16 (option "b").

## What Stage 1 taught us (the starting point)

- Model v1 (NOAA by day, random forest at night) beat NOAA on the test: F1 0.30 vs 0.17 (`results/model_v1/README.md`).
- **All the gain was at night.** By day our 8 inputs never beat NOAA.
- The test was small (24 overpasses in 2 months, few Patagonia fires) and scored on **tiles**, not whole images,
  so false alarms in the rest of the country were only estimated.

## What Stage 2 changes, and why

| Change | Why |
|---|---|
| **Years 2019–2026** (GOES-16 from Apr 2019 to 6 Apr 2025, GOES-19 after) | ~25× more fire seasons. GOES-16 and GOES-19 sit in the same slot (75.2°W) with a nearly identical instrument (`00_executive_summary.md`). We start in April 2019 because the 10-minute scan (Mode 6) became the default then (`01_satellites_on_fire.md` [S35]). |
| **Region: 15°S–55°S, 75°W–44°W** (Argentina + Chaco, Pantanal, south Cerrado, Pampa, Chile, Uruguay) for **training**; scoring reported for Argentina and for the whole region | Recommended in `08_regional_context.md` §1.8: more fires, same viewing angles |
| **Labels: NASA FIRMS yearly archive files** (VIIRS S-NPP + NOAA-20, quality-controlled "standard" processing) for 2019–2025; INPE monthly files (NOAA-20/21) for 2026, until FIRMS publishes 2026 | Free, no account: `https://firms.modaps.eosdis.nasa.gov/data/country/` (checked 2026-12-13). INPE monthly files only go back to Jan 2023. FIRMS has a `type` column: type 2 = "other static land source" (industry, gas flares; `03_methods_classical.md`), which we keep apart instead of calling it a wildfire. |
| **New inputs:** bands 6 (2.2 µm) and 15 (12.3 µm); band 7 and 14 **10 and 20 minutes earlier** (time history); neighbourhood stats at two sizes; later land cover | Aimed at the day-time weakness: a fire that just started shows up as a *jump* over time, which one image can't show; band 6 sees very hot fires by day; 14−15 flags thin cloud |
| **Whole-image scoring:** every pixel of the region in each test overpass, not just tiles | The honest false-alarm rate, which an operational system cares most about |
| **Per-fire scoring** (was the fire found at least once in this overpass?) and by region, day/night and fire power | What a user feels: "did it catch my fire?" |
| **Gradient boosting** (LightGBM / CatBoost) next to the random forest | The standard strong method for this kind of table data |
| **Partial reads** of GOES files (only our region's chunks, not the whole Earth disk) | Measured 2026-12-13: 8 MB read instead of 25 MB per band image, about 3× less download |

## Infrastructure: cloud-first (owner decision, 2026-12-13)

Goal: everything heavy runs in the cloud; the laptop only **controls** (edits code, starts runs, reads results).
Plain-language picture: `docs/how_it_works.html` §4b. Commands: `kaggle/README.md`.

Design, refined 2026-12-13:
- **No image storage of our own.** NOAA keeps every GOES file permanently, for free, on Amazon (`noaa-goes16`,
  `noaa-goes19`). That is our image archive. Cubes are a temporary step, deleted once their table is built.
- **Data factory** = download and turn into pixel tables in one job, in the cloud (internet + CPU; no GPU needed).
- **Tables live where training happens** (Kaggle dataset or notebook output, read like a local disk).

| Job | Where | Notes |
|---|---|---|
| Image archive | NOAA on Amazon (public) | nothing to pay or maintain |
| Data factory: NOAA → cubes → tables | Kaggle notebooks `fires-factory-<n>`, one batch of passes each | ≤ 12 h and ~20 GB disk per run → batches of ~300 passes; cube deleted after its table |
| Table storage | Private Kaggle dataset `fires-tables-v2` (laptop build) + outputs of factory notebooks | ~3 GB; Kaggle keeps versions; ~100 GB private quota |
| Training and scoring | Kaggle notebook `fires-model-v2-runner` (CPU, 16–30 GB RAM; GPU 30 h/week for Stage 4) | attaches the dataset / factory outputs; clones code from GitHub |
| Code and settings | GitHub | `kaggle/job.json` says what a run does |
| Control | Laptop: Claude Code + `git` + `kaggle` command-line tool | token in `%USERPROFILE%\.kaggle`, never in git |

Kaggle limits from Kaggle's own pages and guides (they change; the first cloud run logs the real CPU count, RAM
and disk): 12 h per run, ~20 GB `/kaggle/working`, 4 CPU cores, 16–30 GB RAM, 30 GPU h/week.

Alternatives considered:
- **AWS** (computer in us-east-1, next to NOAA's buckets; tables in S3): the industry-standard and fastest option,
  but paid (a few US$ per full build). Our plan B if Kaggle's limits get in the way.
- **Google Colab + Drive**: no way to start runs from the laptop, less RAM, 15 GB Drive.
- **GitHub Actions**: free for public repos and parallel, but meant for testing code; heavy data jobs are a grey
  area in its terms. Not used.
- **Hugging Face** datasets: good table storage, but compute isn't free. Not needed while Kaggle stores the tables.

Steps added to Stage 2:

| Step | What | Done when |
|---|---|---|
| 2.3b | Upload the laptop-built tables to the Kaggle dataset | New dataset version with every built table; file count matches the laptop |
| 2.5 (changed) | Model experiments and final training **on Kaggle** (laptop only for quick checks while Kaggle blocks the new account) | `experiments.csv` from Kaggle runs; one experiment re-run on the laptop gives the same numbers |
| 2.7 | **Cloud data factory**: notebook that builds tables for a batch of passes straight from NOAA (no cube kept), output attached to the training notebook | 20 passes rebuilt on Kaggle give the same tables as the laptop (same rows; features equal within float rounding); measured passes/hour; then all new data is built this way |
| 2.8 | Laptop holds no needed data | Training on Kaggle works with `C:\fires-data` unplugged (local cubes may be deleted) |

Status 2026-12-13: dataset upload works (first 248 tables). Kaggle refuses notebooks on the new account ("too
new"), even after phone verification; retry next session.

## Train / validation / test split (by time, with buffers)

- **Train:** Apr 2019 – Dec 2023 (GOES-16).
- **Validation** (for every choice: features, settings, threshold): Jan 2024 – Jun 2025.
- **Test (locked, opened at most 3 times, every opening logged):** Jul 2025 – Dec 2026 (GOES-19, the satellite in
  use today), **plus** the Corrientes fire of Jan–Feb 2022 as a named hold-out event (cut out of training with a
  14-day / 50 km buffer, as in Stage 1).
- Fires crossing a boundary go to one side only (`src/fires/events.py` rule). 14-day gap between sides.
- Note: Feb and Oct 2026 were the Stage 1 test and were looked at once. They stay in the Stage 2 test; this is
  noted in the final report.

## Steps

| Step | What | Done when (targets fixed now) |
|---|---|---|
| 2.1 | **Labels and overpass catalogue.** Load FIRMS (2019–2025) + INPE (2026) for the region; list every VIIRS overpass; check the two sources agree on 2025 | Catalogue of all overpasses 2019–2026; FIRMS vs INPE NOAA-20 points for 2025 agree ≥ 90% (same pixel ± 1 km, same overpass) |
| 2.2 | **Downloader v2 + trial.** Partial reads, 9 images per overpass (bands 6, 7, 14, 15 now; 7 and 14 at −10 and −20 min; FDC). Save each overpass as a compact cube on disk, so features can be redone without downloading again. Trial on 10 overpasses (both satellites, day and night) | Labels line up (fire pixels ≥ +1 K warmer than neighbours, as in 1.1); time-history images exist for ≥ 95%; measured MB and minutes per overpass → full-run estimate |
| 2.3 | **Dataset v2, full run** in resumable batches (laptop in background; Kaggle only if the trial estimate is > 24 h) | ≥ 1,500 overpasses; ≥ 3,000 separate fires; ≥ 200 test overpasses; ≥ 100 test fires south of 37°S; both satellites in val; data on disk ≤ 60 GB; a manifest listing every file used |
| 2.4 | **Split v2 + baselines v2 on whole images:** NOAA FDC, threshold rule, and model v1's recipe retrained on the new train set | No fire in two sides; scores on validation (test untouched) |
| 2.5 | **Model v2.** Rules-first prompt and fresh judge per round, as in 1.4. Feature groups added one at a time (time history, bands 6/15, multi-scale context), RF vs LightGBM/CatBoost, separate day/night thresholds | Judge says GO; test criteria (below) committed before the test is opened |
| 2.6 | **Test and report.** Model card: data, what it's good and bad at, by region / day-night / fire size / satellite | All below scored and written to `results/model_v2/` |

## Success criteria for model v2 on the test (fixed now)

Scored on **whole images**, 3×3 pixel tolerance as in Stage 1, 95% intervals by bootstrap over overpass-days.
Each one must pass, or the report says plainly that it failed.

1. **Beats NOAA overall:** F1 difference (model − NOAA), interval above 0.
2. **Beats NOAA by day** (what v1 couldn't do): day F1 difference, interval above 0.
3. **Night:** recall ≥ 0.30 with precision ≥ 0.50.
4. **Few false alarms:** precision ≥ NOAA's precision − 0.05 on whole images.
5. **Large fires (≥ 50 MW):** per-fire detection ≥ NOAA's.
6. **Works on the satellite in use:** model v2 trained mostly on GOES-16 still beats NOAA on GOES-19 (criterion 1
   holds on the GOES-19 part alone).
7. **Beats model v1's recipe** retrained on the same data: F1 difference, interval above 0 (proves the new inputs help,
   not just the extra data).

Stretch (reported, not required): per-fire detection of large fires ≥ 80%; median delay of first detection vs
VIIRS for fires GOES can see.

## Good practice we keep (Stage 1 rules, plus a few)

- Targets written before results; locked test; every test opening logged; fresh judge agents per round.
- Choices only on validation. Bootstrap intervals for every "better than" claim.
- Reproducible: fixed seeds, package versions in `uv.lock`, a data manifest (which files, which dates).
- Raw satellite files never kept; compact cubes in `C:\fires-data\stage2`.
- Code and results pushed to GitHub (public repo, approved by owner 2026-12-13) after each step.

## Risks we already see

- **Different label sources** for 2019–2025 (FIRMS) and 2026 (INPE). Step 2.1 measures how much they differ.
- **GOES-16 → GOES-19 shift.** Nearly identical instruments, but small calibration differences are possible.
  Criterion 6 tests it directly; if it fails, we add some GOES-19 months (Apr–Jun 2025) to training.
- **Download time** on a laptop at 1–6 MB/s. Step 2.2 measures it; Kaggle is the fallback.
- **Disk.** ~143 GB free; Stage 2 budget is 60 GB.
- **Small fires stay invisible** to 2 km GOES pixels; recall against VIIRS will stay well below 1 for any method.
