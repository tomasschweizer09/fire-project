# Baselines v1: the scores to beat

Made by `pipeline/s1_3_baselines.py`. Stage 1.3 of `research/11_model_plan.md`. Test set = February and
October 2026 (`results/split_v1/README.md`). Scored with a 3×3-pixel tolerance.

## Methods

- **NOAA FDC**: NOAA's own fire product for GOES (codes 10, 11, 30, 31).
- **Threshold rule**: alarm if `d_anom` > 26.8 K by day or > 10.2 K at night. Thresholds picked on the training set only.

## Scores on the test set

| Method | Subset | Alarms | Correct alarms | Precision | VIIRS fire pixels | Found | Recall | F1 |
|---|---|---|---|---|---|---|---|---|
| NOAA FDC | all | 82 | 53 | 0.65 | 683 | 68 | 0.10 | **0.17** |
| NOAA FDC | day | 78 | 53 | 0.68 | 468 | 68 | 0.15 | **0.24** |
| NOAA FDC | night | 4 | 0 | 0.00 | 215 | 0 | 0.00 | **0.00** |
| Threshold rule | all | 87 | 13 | 0.15 | 683 | 26 | 0.04 | **0.06** |
| Threshold rule | day | 28 | 9 | 0.32 | 468 | 20 | 0.04 | **0.08** |
| Threshold rule | night | 59 | 4 | 0.07 | 215 | 6 | 0.03 | **0.04** |

## Recall by fire size (VIIRS fire power, FRP)

| Method | Fire size | VIIRS fire pixels | Recall |
|---|---|---|---|
| NOAA FDC | small (< 10 MW) | 427 | 0.03 |
| NOAA FDC | medium (10-50 MW) | 201 | 0.11 |
| NOAA FDC | large (≥ 50 MW) | 55 | 0.62 |
| Threshold rule | small (< 10 MW) | 427 | 0.01 |
| Threshold rule | medium (10-50 MW) | 201 | 0.03 |
| Threshold rule | large (≥ 50 MW) | 55 | 0.29 |

## Sanity check

- NOAA FDC precision against VIIRS: **0.65** (target ≥ 0.70; literature 0.85–0.95 with 3×3) ❌

## How to read this

- Precision: of the alarms, the share that were real (VIIRS) fires. Recall: of the VIIRS fire pixels, the
  share that got an alarm. F1 combines both.
- The dataset is tiles around fires plus some fire-free tiles, not whole images, so precision here is
  higher than it would be over all of Argentina. Comparing methods on the same tiles is still fair.
- Most VIIRS fires are small (median about 7 MW); a 2 km GOES pixel often can't see them. That's why recall
  is low for every method, and why recall on large fires matters most.
