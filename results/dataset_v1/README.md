# Dataset v1: quality report

Made by `pipeline/s1_1_report.py`. Stage 1.1 of `research/11_model_plan.md`.

**Result: 9 of 9 checks passed.**

## What is in it

- **3,543,040 rows**, one per GOES-19 pixel, from **60 VIIRS overpasses** in Jan, Feb, Aug, Sep and Oct 2026.
- **2,343 pixels labelled fire** (0.07% of rows) in about **528 separate fires** (strict count: fire in the same ~100 km cell within 14 days = one fire; a looser 25 km / 3-day rule gives 1335).
- NOAA's own product flagged only **346 pixels** in these tiles (255 of them next to a VIIRS fire). Many VIIRS fires are too small for a 2 km GOES pixel to notice, so no GOES model can find all of them.
- Tiles: 574 with VIIRS fire, 51 where only NOAA's product saw fire (hard cases: false alarm or VIIRS miss), 240 random fire-free tiles.
- File: `C:\fires-data\dataset_v1\dataset_v1.parquet` (0.13 GB, outside the repo).

## Checks

| Check | Result | Target | Pass? | Why it matters |
|---|---|---|---|---|
| Overpasses built without errors | 60 of 60 | at least 50 | ✅ | Enough separate moments in time to learn from and to test on. |
| Separate fires in the data | 528 strict count (1335 loose) | at least 50 | ✅ | 200 pixels of one fire teach about one fire. Variety of fires matters more than pixel count. |
| Day and night both covered | 30 day / 30 night | at least 20 each | ✅ | Fires look different by day (sun-heated ground) and by night (cold background). |
| Regions covered | 17 provinces (main province per overpass) | at least 6 | ✅ | Chaco forest, Patagonian Andes, pampas grassland... the model must see them all. |
| Labels line up with the GOES image | fire pixels are +1.6 K warmer than neighbours vs non-fire | at least +1 K | ✅ | If VIIRS points were put on the wrong GOES pixels, there would be no difference here. |
| Fire-free examples present | 100% of overpasses | at least 80% | ✅ | A model only shown fires would call everything fire. It needs 'no fire' examples, including hard ones. |
| Missing pixels | 0.00% | under 1% | ✅ | Gaps in the satellite data. |
| Fits in laptop memory | 0.44 GB in RAM | under 3 GB (laptop has 8) | ✅ | So training can run locally. |
| Raw downloads cleaned up | 0.00 GB left; dataset file 0.13 GB | under 5 GB | ✅ | Satellite files are deleted after cutting out what we need. |

## Columns the model will learn from

- `t7`: 3.9 µm brightness temperature (K): fires are very bright here
- `t14`: 11.2 µm brightness temperature (K): the 'normal' heat image
- `d`: t7 − t14 (K): the classic fire signal
- `t7_anom`: t7 minus the median of the 7×7 neighbourhood (K): 'hotter than the pixels around it?'
- `d_anom`: d minus the median of the 7×7 neighbourhood (K)
- `t7_sd`: standard deviation of t7 in the 7×7 neighbourhood (K)
- `vza`: satellite view angle (degrees): bigger in the south, pixels get larger
- `sza`: sun angle from vertical (degrees): over 90 = night

Other columns: `label` (1 = VIIRS saw fire in this pixel), `label_near` (fire within 1 pixel), `fdc_fire` (NOAA's product says fire), `lat`, `lon`, `pass_id`, `scan_start`.

## Pictures

![example tiles](example_tiles.png)

![tile map](tile_map.png)

![histograms](feature_histograms.png)

## Known limits (honest list)

- Labels are VIIRS detections, not ground truth: small or cloud-covered fires are missed, and VIIRS points can be a pixel or two off from GOES (no terrain correction yet).
- VIIRS only reports fires, not where it looked. Fire-free tiles are taken within 300 km of that overpass's fires, where VIIRS must have been looking.
- One GOES scan per overpass, matched by time (scan start + 7 min ≈ VIIRS time). VIIRS crosses Argentina over several minutes, so some pixels are a few minutes apart.
- 2026 only (GOES-19 era). Fires in the same place on nearby dates are related: step 1.2 must split by date.
