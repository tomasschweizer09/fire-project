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
| 1.2 | Train/test split | Split by date; no fire in both sides | ⬜ |
| 1.3 | Baselines (NOAA product, simple rule) | Precision, recall and F1 on the test set | ⬜ |
| 1.4 | Random forest, then CatBoost | Beats the simple rule on the test set | ⬜ |
| 2 | Better data (more dates, more inputs, Colab) | to be set at the start of Stage 2 | ⬜ |
| 3 | Combine sources | to be set | ⬜ |
| 4 | Deep learning | to be set | ⬜ |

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
