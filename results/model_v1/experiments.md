# Experiments (cross-validation on the training months; test set not used)

Made by `pipeline/s1_4_experiments.py`. F1 etc. at the threshold chosen on the pooled out-of-fold scores.
AP = area under the precision-recall curve (3×3 tolerance). Large = VIIRS FRP ≥ 50 MW.

| id | what changed | AP | precision | recall | F1 | day F1 | night F1 | recall large | F1 Jan / Aug / Sep | seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| R1-00 | NOAA FDC on the training months (reference, nothing trained) |  | 0.78 | 0.16 | **0.27** | 0.32 | 0.15 | 0.77 | 0.37 / 0.23 / 0.25 |  |
| R1-01 | Logistic regression: simplest model, shows how much a straight-line rule gets | 0.10 | 0.38 | 0.15 | **0.21** | 0.23 | 0.16 | 0.77 | 0.34 / 0.15 / 0.18 | 14.2 |
| R1-02 | Random forest (300 trees, min 5 pixels per leaf): the planned first model | 0.30 | 0.60 | 0.33 | **0.42** | 0.39 | 0.49 | 0.91 | 0.44 / 0.45 / 0.39 | 122.6 |
| R1-03 | Gradient boosting (sklearn HistGB): trees built one after another, often stronger than RF | 0.17 | 0.36 | 0.27 | **0.31** | 0.30 | 0.31 | 0.67 | 0.30 / 0.33 / 0.28 | 22.6 |
| R1-04 | CatBoost (500 trees, depth 6): the boosting library used by Vanunu et al. 2026 [S9] | 0.24 | 0.42 | 0.32 | **0.36** | 0.32 | 0.48 | 0.81 | 0.32 / 0.40 / 0.37 | 62.9 |
