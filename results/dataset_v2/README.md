# Dataset v2 (Stage 2.1–2.3)

Plan and targets: `research/12_stage2_plan.md`. Code: `pipeline/s2_1_catalogue.py`, `s2_2_trial.py`,
`s2_2_cubes.py`, `s2_3_select.py`, `s2_4_tables.py`; shared code in `src/fires/` (`firms.py`, `orbit.py`,
`goes2.py`, `cube.py`, `labels2.py`, `features2.py`, `scoring2.py`).

## 2.1 Labels and overpass catalogue: 4 of 4 checks ✅ (`results/catalogue_v2/checks.json`)

- 13.5 million VIIRS fire points (S-NPP + NOAA-20) in 15–55°S, 75–44°W, Apr 2019 – Nov 2026:
  NASA FIRMS yearly archive (2019–2025) and INPE monthly files (2026). 98% are FIRMS type 0 (vegetation fire).
- Grouped into **25,600 overpasses**. For each, a simple orbit model (`src/fires/orbit.py`) says which ground
  VIIRS saw and when. Needed because the files list fires only: "no fire point" means "no fire" only where
  VIIRS looked.

| Check (target set before running) | Result | Target |
|---|---|---|
| ✅ T1 passes per year and satellite | min 1,297 | ≥ 1,000 |
| ✅ T2 fire points inside the modelled swath | 99.5% | ≥ 99% |
| ✅ T3 fire points within ±90 s of modelled time | 99.6% | ≥ 99% |
| ✅ T4 FIRMS vs INPE agree (2025, same point ±1 km, ±2 min) | NOAA-20: 97.5% / 99.9%; S-NPP 97.3% / 99.8% | ≥ 90% |

Notes:
- The orbit's local time (LTAN) came out at 13:24–13:27 for 2019–2025 (official value about 13:25). 2026
  (INPE times) fits best at 13:31–13:36, slightly off; still 99.0–99.8% of points inside the swath.
- First calibration attempt failed (up to 11% of points outside the swath): it used VIIRS pixel size as a
  distance ruler, but VIIRS merges pixels in zones, so size goes up and down across the swath. Replaced by
  "all points must be inside the swath".

## 2.2 Downloader and 10-pass trial: 6 of 6 checks ✅ (`results/dataset_v2_trial/`)

Each pass becomes a "cube": bands 6, 7, 14, 15 at the matching GOES scan, bands 7 and 14 ten and twenty minutes
earlier, and NOAA's fire product, read only for our region (partial reads), stored compactly with sea masked.

| Check | Result | Target |
|---|---|---|
| ✅ C1 VIIRS fire pixels warmer than neighbours (band 7) | +5.6 K | ≥ +1 K |
| ✅ C2 time history found | 10 of 10 | ≥ 95% |
| C3 cost | 20 s and 15.5 MB per pass (4 in parallel) → 2,000 passes ≈ 11 h, 31 GB | measured |
| ✅ C4 fire points on land the mask drops | 0 | ≤ 0.5% |
| ✅ C5 fire points on "observed" pixels (median per pass) | 93% | ≥ 50% |
| ✅ C6 time inputs react to fire (median dd_10_anom, fire vs not) | +0.03 K vs 0.00 | fire > not |

C6 passes only barely: most VIIRS fires have been burning for a while, so they don't jump within 10 minutes.
Whether the time inputs help is decided in step 2.5. One night pass (2025-02-09) had only 17% of its points
observed: VIIRS and GOES times were more than 5 minutes apart over much of the region.

Bugs the trial run caught: wrong grid-origin check (the GOES-East grid is defined at 75.0°W; the satellite sits
at 75.2°W), a 2.5-min scan search window for 10-min scans, and a pass marked finished before its files were
complete. All fixed before the full run.

## 2.3 Pass selection and split (`passes_selected.csv`)

Only passes where VIIRS saw ≥ 30% of Argentina. 14-day gaps between sides.

| Split | Dates | Passes | How chosen |
|---|---|---|---|
| train | 2019-04-02 .. 2023-12-31 (GOES-16) | 1,100 | half random, half weighted to fire-rich passes |
| validation | 2024-01-15 .. 2025-06-30 (GOES-16, GOES-19 from 7 Apr 2025) | 400 | random |
| test (locked) | 2025-07-15 .. 2026-11-30 (GOES-19) | 500 | random |
| named fire | Corrientes, Jan–Feb 2022 (scored inside its box only) | 24 | random among passes with ≥ 5 points there |

Full download started 2026-12-13 as detached processes (cubes, then pixel tables), about 11–14 h.
