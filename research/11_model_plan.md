# Model-first plan (replaces the alert-first order of 10_phase2_plan.md)

Decided 2026-12-11: build and test a fire-detection model first; alerts, scheduling and maps come later (if ever).
Background and pictures: `explainer/index.html`. Facts and sources: files 02–05 and 08 in this folder.

Main track: **GOES-19 pixels + VIIRS labels + classic ML (random forest, then CatBoost)**. Deep learning is a later stage, not the start.

## Stage 1: a simple model that is honestly tested (laptop only)

| Step | What | Done when |
|---|---|---|
| 1.1 | **Dataset v1.** ~60 VIIRS overpass moments in 2026 (Jan–Feb Patagonia, Aug–Oct north). For each: GOES-19 bands 7 and 14 + FDC, crops around VIIRS fire clusters **and** random no-fire crops (including cloudy, hot-desert and night scenes). Features as in `explainer/build/s4_figures_and_model.py`. Raw files deleted after cropping. | One Parquet table with a row per pixel, ≥ 50 separate fires, raw downloads < 5 GB at any time |
| 1.2 | **Split.** By date, never by pixel: e.g. train = Jan + Aug + Sep, test = Oct + one held-out fire (Chubut Jan 2026 burns all go to one side). | Split script; no fire event appears in both sides |
| 1.3 | **Baselines.** Score NOAA FDC and a threshold rule on the test set. | Precision / recall / F1 table |
| 1.4 | **Train** random forest, then CatBoost; pick settings on a validation month, score once on test. Scoring allows a 3×3 pixel tolerance (`05_datasets.md` §5.5). | Model beats the threshold rule; results written to `results/` |

## Stage 2: better data (move downloads to Colab)

- More dates (whole 2025–2026 seasons; GOES-19 only from 7 Apr 2025, GOES-16 before that).
- More inputs: other ABI bands (e.g. 6 at 2.2 µm, 15 at 12.3 µm), sun and view angle, land cover, **time history** (the same pixel 10 and 20 minutes earlier).
- Score per fire event, not only per pixel; report by region and day/night.

## Stage 3: combine sources

- Static mask of permanent hot spots (industry, gas flares) to cut false alarms.
- Cleaner labels: check doubtful VIIRS labels with Sentinel-2 / Landsat when available.
- Combine our GOES model with NOAA FDC and later VIIRS passes (a "fusion" step like Satellites On Fire's).

## Stage 4: deep learning (Colab / Kaggle GPU)

- A small neural network on GOES patches over time (it sees the neighbourhood and the change itself).
- Separate learning project: U-Net on Sentinel-2 / Landsat with a ready dataset (`05_datasets.md`).

## Where things live

- Code: this repo (git). Data: outside OneDrive, in `C:\fires-data` (set by `FIRES_DATA_DIR` in `.env`), because OneDrive would try to upload gigabytes of satellite files.
- Push to GitHub only when Colab is needed (Stage 2), with the owner's OK.
