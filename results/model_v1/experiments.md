# Experiments (cross-validation on the training months; test set not used)

Made by `pipeline/s1_4_experiments.py` (protocol v2). How to read it:

- **Cross-validation:** train on two of the three training months (Jan, Aug, Sep), predict the third,
  three times. Tiles sharing a fire with the predicted month are removed from training (purging).
- **Threshold:** the model gives each pixel a fire score from 0 to 1; above the threshold = alarm. The
  threshold for each month is chosen on the other two months, so these F1 values are honest.
  'pooled F1' (one threshold chosen on all three months) is optimistic and only shown for reference.
- **F1 w10:** each alarm on a random fire-free tile counts 10 times, because the
  dataset holds only a few such tiles per overpass while a real image has many (judge round 1, C1).
- **vs NOAA:** F1(model) − F1(NOAA) on the same pixels, with a 95% interval from a bootstrap over overpasses.
  If the interval is all above 0, the model is better beyond chance, given this threshold and these 3 months
  (the interval leaves out threshold uncertainty and month-to-month change). Hybrids copy NOAA by day.
- NOAA scores higher on these training months (F1 0.27) than on the test months (0.17). Compare rows here
  with R1-00, not with the step 1.3 numbers.
- AP: area under the precision-recall curve, top 10% of scores only. Large fires: VIIRS FRP ≥ 50 MW.

| id | what changed | F1 | F1 w10 | vs NOAA (all) | vs NOAA (day) | vs NOAA (night) | precision | recall | night F1 | recall large | F1 Jan / Aug / Sep | alarms on random tiles | pooled F1 | AP | s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R1-00 | NOAA FDC on the training months (reference, nothing trained) | **0.27** | 0.27 |  |  |  | 0.78 | 0.16 | 0.15 | 0.77 | 0.37 / 0.23 / 0.25 | 0 |  |  |  |
| R1-01 | Logistic regression: simplest model, shows how much a straight-line rule gets | **0.21** | 0.14 | -0.06 [-0.10, -0.00] | -0.10 [-0.15, -0.03] | +0.05 [-0.04, +0.14] | 0.29 | 0.17 | 0.20 | 0.83 | 0.30 / 0.15 / 0.18 | 157 | 0.21 | 0.10 | 20 |
| R1-02 | Random forest (300 trees, min 5 pixels per leaf): the planned first model | **0.32** | 0.24 | +0.05 [-0.05, +0.17] | -0.05 [-0.16, +0.06] | +0.33 [+0.28, +0.38] | 0.31 | 0.32 | 0.48 | 0.92 | 0.24 / 0.41 / 0.39 | 124 | 0.42 | 0.29 | 96 |
| R1-03 | Gradient boosting (sklearn HistGB): trees built one after another, often stronger than RF | **0.32** | 0.23 | +0.05 [-0.02, +0.13] | -0.00 [-0.08, +0.09] | +0.18 [+0.08, +0.26] | 0.39 | 0.27 | 0.33 | 0.78 | 0.32 / 0.32 / 0.32 | 110 | 0.32 | 0.19 | 23 |
| R1-04 | CatBoost (500 trees, depth 6): the boosting library used by Vanunu et al. 2026 [S9] | **0.34** | 0.19 | +0.07 [-0.03, +0.19] | -0.02 [-0.14, +0.08] | +0.30 [+0.21, +0.39] | 0.37 | 0.31 | 0.45 | 0.82 | 0.28 / 0.38 / 0.36 | 246 | 0.36 | 0.25 | 50 |
| R2-01 | R1-02 with seed 1 (how much is luck?) | **0.33** | 0.22 | +0.06 [-0.02, +0.17] | -0.03 [-0.13, +0.07] | +0.32 [+0.25, +0.38] | 0.33 | 0.33 | 0.47 | 0.93 | 0.26 / 0.42 / 0.38 | 193 | 0.42 | 0.28 | 97 |
| R2-02 | R1-02 with seed 2 (how much is luck?) | **0.25** | 0.19 | -0.02 [-0.13, +0.15] | -0.11 [-0.24, +0.06] | +0.32 [+0.25, +0.38] | 0.21 | 0.33 | 0.47 | 0.94 | 0.16 / 0.45 / 0.36 | 157 | 0.42 | 0.28 | 97 |
| R2-03 | Target = fire within 1 pixel (label_near), matching how alarms are scored | **0.29** | 0.22 | +0.02 [-0.06, +0.13] | -0.07 [-0.15, +0.03] | +0.27 [+0.15, +0.36] | 0.34 | 0.25 | 0.42 | 0.80 | 0.25 / 0.29 / 0.35 | 112 | 0.35 | 0.23 | 106 |
| R2-04 | Without vza (view angle ~ location): does the model learn place instead of fire? | **0.34** | 0.24 | +0.07 [-0.02, +0.19] | -0.03 [-0.14, +0.08] | +0.36 [+0.29, +0.41] | 0.34 | 0.34 | 0.51 | 0.93 | 0.25 / 0.44 / 0.39 | 155 | 0.43 | 0.29 | 103 |
| R2-05 | Without vza and sza (no location, no sun angle) | **0.34** | 0.24 | +0.07 [-0.00, +0.16] | -0.02 [-0.09, +0.06] | +0.28 [+0.20, +0.35] | 0.40 | 0.29 | 0.43 | 0.88 | 0.32 / 0.38 / 0.32 | 119 | 0.38 | 0.25 | 104 |
| R2-06 | Separate day and night models | **0.23** | 0.17 | -0.04 [-0.14, +0.12] | -0.15 [-0.26, +0.00] | +0.28 [+0.20, +0.37] | 0.18 | 0.31 | 0.43 | 0.89 | 0.17 / 0.32 / 0.38 | 201 | 0.40 | 0.26 | 84 |
| R2-07 | Separate day and night alarm thresholds | **0.32** | 0.23 | +0.05 [-0.05, +0.17] | -0.06 [-0.16, +0.06] | +0.33 [+0.27, +0.40] | 0.31 | 0.33 | 0.48 | 0.90 | 0.23 / 0.40 / 0.39 | 158 | 0.43 | 0.29 | 99 |
| R2-08 | 3x more fire-free training pixels (neg_rate 0.3): fewer false alarms on quiet ground? | **0.21** | 0.15 | -0.06 [-0.16, +0.11] | -0.15 [-0.26, -0.00] | +0.29 [+0.22, +0.35] | 0.17 | 0.29 | 0.44 | 0.89 | 0.15 / 0.34 / 0.34 | 237 | 0.35 | 0.23 | 277 |
| R2-09 | HistGB with balanced class weights and early stopping (fairer booster) | **0.28** | 0.17 | +0.01 [-0.08, +0.12] | -0.04 [-0.16, +0.09] | +0.20 [+0.10, +0.27] | 0.26 | 0.30 | 0.35 | 0.89 | 0.18 / 0.43 / 0.33 | 280 | 0.38 | 0.23 | 24 |
| R2-10 | CatBoost depth 8 with balanced class weights (fairer booster) | **0.33** | 0.30 | +0.06 [-0.02, +0.15] | -0.02 [-0.12, +0.06] | +0.25 [+0.14, +0.34] | 0.47 | 0.25 | 0.40 | 0.66 | 0.28 / 0.36 / 0.33 | 25 | 0.35 | 0.21 | 69 |
| R3-01 | Hybrid: NOAA by day; at night NOAA or the R2-04 forest (no vza), one of the best night models in round 2 (within seed noise) | **0.39** | 0.35 | +0.12 [+0.06, +0.21] | = NOAA (by design) | +0.35 [+0.29, +0.41] | 0.65 | 0.28 | 0.50 | 0.81 | 0.47 / 0.35 / 0.36 | 30 | 0.40 | 0.29 | 101 |
| R3-02 | Hybrid with seed 1 (is it stable?) | **0.39** | 0.34 | +0.12 [+0.06, +0.21] | = NOAA (by design) | +0.35 [+0.28, +0.41] | 0.61 | 0.28 | 0.50 | 0.81 | 0.46 / 0.35 / 0.37 | 38 | 0.39 | 0.29 | 99 |
| R3-03 | Hybrid with seed 2 (is it stable?) | **0.39** | 0.36 | +0.12 [+0.06, +0.22] | = NOAA (by design) | +0.36 [+0.30, +0.41] | 0.65 | 0.28 | 0.51 | 0.81 | 0.44 / 0.37 / 0.37 | 20 | 0.39 | 0.28 | 104 |
| R3-04 | Hybrid with CatBoost depth 8 balanced (R2-10) at night instead of the forest | **0.35** | 0.31 | +0.08 [+0.04, +0.16] | = NOAA (by design) | +0.26 [+0.18, +0.33] | 0.60 | 0.25 | 0.41 | 0.78 | 0.42 / 0.32 / 0.33 | 32 | 0.36 | 0.22 | 74 |
