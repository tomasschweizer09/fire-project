# Model v1: the first real fire model (stage 1.4)

Made in stage 1.4 of `research/11_model_plan.md`, following `prompts/stage1_4_model_prompt.md` (rules, judge loop).
Code: `src/fires/modeling.py`, `pipeline/s1_4_experiments.py`, `pipeline/s1_4_test.py`.

## The result in one paragraph

The final model is a **hybrid**. By day it uses NOAA's own fire alarms unchanged. At night it raises an alarm
where NOAA does **or** where a random forest trained on our data does. On the test months (February and
October 2026, never used for any choice) it scores **F1 0.30 vs NOAA's 0.17**. The difference is +0.12, with a
95% interval of +0.04 to +0.28: better beyond chance on this test (threshold held fixed; only 24 overpasses in
2 months, and the night gain rests on the 12 night overpasses, mostly February). All of the gain is at night: NOAA found **none**
of the 215 VIIRS night-fire pixels in the test, and the hybrid found 30% of them, with 59% of its night alarms
correct.

## What the final model is

| Part | What |
|---|---|
| Day | NOAA FDC alarms (codes 10, 11, 30, 31), unchanged |
| Night (sun angle > 90°) | NOAA alarm **or** forest fire score > 0.2475 |
| Forest | scikit-learn random forest, 300 trees, ≥ 5 pixels per leaf, seed 0 |
| Forest inputs | `t7`, `t14`, `d`, `t7_anom`, `d_anom`, `t7_sd`, `sza` (`vza` left out: see below) |
| Trained on | all kept tiles of Jan, Aug and Sep 2026: every VIIRS fire pixel, every pixel next to a fire or flagged by NOAA, and 10% of the other pixels |
| Threshold | chosen in cross-validation (best F1 on out-of-fold scores), then frozen before the test |

## Test results (opened once; `test_openings.md`, plan in `test_plan.md`)

| | Hybrid | NOAA |
|---|---|---|
| Precision | 0.62 | 0.65 |
| Recall | 0.19 | 0.10 |
| **F1** | **0.30** | **0.17** |
| Night: alarms / precision / recall / F1 | 130 / 0.59 / 0.30 / 0.39 | 4 / 0.00 / 0.00 / 0.00 |
| Day F1 | 0.24 | 0.24 (the same alarms) |
| Recall on large fires (≥ 50 MW) | 0.69 | 0.62 |
| F1 February / October | 0.38 / 0.12 | 0.24 / 0.05 |
| F1 if alarms on random fire-free tiles counted 10× | 0.28 | 0.17 |

Hybrid − NOAA, bootstrap over the 24 test overpasses (2,000 resamples, threshold fixed): all **+0.12 [+0.04,
+0.28]**; night **+0.39 [+0.23, +0.56]**; day 0 (identical by design).

Success criteria written before opening (`test_plan.md`): 4 of 4 passed ✅.

## How it was chosen (cross-validation on the training months only)

Full table: `experiments.md`. Judge reports: `judge/round_1.md`, `judge/round_2.md`.

1. **Round 1, four model types.** Random forest looked best (F1 0.42 vs NOAA 0.27). The judge then found that
   number was too rosy: the threshold had been chosen on the same scores it was graded on, folds weren't purged
   by whole fires, and the uncertainty wasn't measured.
2. **Protocol v2.** Each month's threshold is now chosen on the other two months, and folds are purged by whole
   fire events. The bootstrap vs NOAA and the 10× weighting of fire-free tiles were added. Under these rules, no
   all-day model beat NOAA beyond chance. The random forest dropped to 0.32, and to 0.25 with another seed,
   probably because a threshold learned on August–September floods January (summer, likely hot ground) with false
   alarms by day (not checked pixel by pixel).
3. **Round 2, one change at a time.** Every tree model clearly beat NOAA **at night** (+0.18 to +0.36, intervals
   above 0) and never by day. Leaving out `vza` (view angle, which mostly says *where* a pixel is) didn't hurt,
   so the model doesn't seem to rely on location (a hint, not proof). Separate day/night models, more fire-free examples and "fire within
   1 pixel" as the target all did worse.
4. **Round 3, the hybrid.** Use each method where it's strong: NOAA by day, NOAA or forest at night. CV F1 0.39
   vs 0.27, +0.12 [+0.06, +0.21], the same with three seeds (0.39 / 0.39 / 0.39), positive in every month.
   CatBoost in the same role did slightly worse (0.35).
5. **Judge round 2 recomputed everything independently** (exact match), estimated the optimism from running
   ~19 experiments at 0.01–0.03 F1, and said GO for one test opening.

## What the forest looks at (feature importance, share of the forest's decisions)

Note: the forest was trained on day and night pixels but is only used at night, so this mixes both.

`d_anom` 0.21 · `t7_anom` 0.19 · `t7_sd` 0.14 · `sza` 0.13 · `t7` 0.11 · `t14` 0.11 · `d` 0.10.
The top three compare a pixel with its neighbours, as in the classic contextual fire algorithms
(`research/03_methods_classical.md`).

## Honest limits

- **Small test.** 24 overpasses, 683 fire pixels; that's why the interval is wide (+0.04 to +0.28).
- **The gain is at night only.** By day the model is NOAA. Daytime fire detection needs more inputs (Stage 2).
- **October is hard for everyone** (F1 0.12 vs 0.05). Its VIIRS fires are smaller (median ~4 MW vs ~9 MW in
  February).
- **Large-fire recall rests on few fires** (55 fire pixels ≥ 50 MW in the test): 0.69 vs 0.62 is not a proven difference.
- **Recall is low for any GOES method**: most VIIRS fires are tiny (median ~7 MW), invisible to a 2 km pixel.
  On large fires the hybrid finds 69%.
- **Tile sampling.** The dataset is tiles around fires plus a few fire-free tiles, not whole images. Precision
  over a whole image would be lower. The 10×-weighted F1 (0.28) is a rough guess at that; the true number needs
  whole-image scoring (Stage 2).
- **Labels are VIIRS, not ground truth.** Some "false alarms" may be fires VIIRS missed (step 1.3).
- **Threshold details.** The frozen threshold comes from out-of-fold scores of 2-month models but is applied to
  a 3-month model. The "honest" CV threshold isn't fully nested (the other months' scores come from models that
  saw the held-out month). Both are minor (judge round 2) and the same for every experiment.
- **Precision and recall see slightly different pixels** at tile edges (`src/fires/scoring.py`); the same for
  every method.

## What to try in Stage 2

1. **Score whole images**, not tiles, to get a realistic false-alarm rate (alarms per image per day).
2. **More dates** (2025–2026 seasons) so Patagonia and summer are well covered in both training and test.
3. **More inputs for the day:** ABI band 6 (2.2 µm), band 15 (12.3 µm), cloud mask, and the same pixel 10–20
   minutes earlier (a new hot spot is a much stronger signal than a hot pixel).
4. **Check NOAA's night behaviour:** why did FDC raise almost no night alarms in Feb/Oct 2026 (4 alarms, 0
   correct), when on the training months its night F1 was 0.15?
5. **Not yet tried:** keeping whole NOAA-only tiles as hard negatives (`hard_tiles`), and checking how the
   night-score distribution shifts between months.
