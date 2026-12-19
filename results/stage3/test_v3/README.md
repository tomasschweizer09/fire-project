# Stage 3.6: locked test, opening 2 (model v3 = V09)

Run on Kaggle (2026-12-19), commit `556a4ec`, frozen model SHA-256 `0d64c997…0f81` (`results/stage3/v3_frozen.json`).
10 locked blocks, 30 scored days (2025-08 to 2026-11), every 10-minute image, 257 VIIRS overpasses. No block missing.
v3 uses its frozen setup (raw 2.0, 2 of 3 images); E13 its frozen one (raw 1.5903, first image). Argentina.

| Target | Minimum | v3 | E13 | NOAA strict |
|---|---|---|---|---|
| D1 fires ≥100 MW | ≥90% | 88.9% ❌ (54 fires) | 96.3% ✅ | 74.1% |
| D2 50–100 MW | ≥75% | 81.4% ✅ | 93.0% ✅ | 56.6% |
| D3 10–50 MW | ≥40% | 58.9% ✅ | 68.4% ✅ | 20.6% |
| D4 5–10 MW | ≥15% | 29.7% ✅ | 37.7% ✅ | 2.3% |
| D5 any size | ≥30% | 30.6% ✅ | 35.6% ✅ | 6.6% |
| D6 beats NOAA in every size | yes | ✅ | ✅ | |
| F1 alerts that are real | ≥50% | 59.7% / 54.1% ✅ | 35.4% / 28.3% ❌ | 79.2% / 66.0% |
| F2 worst hour | ≥30% | 15.2% / 13.5% ❌ | 12.1% / 9.5% ❌ | |
| F3 new false alerts a day (fire season) | ≤10 | 37 / 47 ❌ | 121 / 172 ❌ | 7 / 14 |
| F4 pixel precision ≥ NOAA − 0.05 | ≥0.867 | 0.860 ❌ (just) | 0.839 ✅ (its own rule) | 0.917 |
| F5 ≤3× NOAA false alerts | ≤3× | 5.6× ❌ | 20× ❌ | |
| S1 flagged before VIIRS | ≥40% | 69.6% ✅ | 69.2% ✅ | |
| S2 median lead over FIRMS | ≥60 min | 220 min ✅ | 220 min ✅ | |
| S3 earlier than or tied with NOAA | ≥60% | 78.1% ✅ | 95.5% ✅ | |

Two numbers per cell = doubtful events left out / counted as false. Not measured: S4, S5, D7 (see test_openings.md).

**Finding (read after the opening, nothing changed because of it): v3 is blind at the hours of its "no fire" images.**
v3 raised no alert at all from 17 to 20 h and almost none from 4 to 8 h, the exact hours of the 890 unlabelled-hour
training images (`OFF_HOURS` in `pipeline/s3_4_select.py`), which were all labelled "no fire". The model learned
"no fire at these hours" from the sun-position and hour inputs. NOAA strict found 95 real fires at 17–20 h on these
days; v3 found 0. Part of v3's drop in false alarms is this blindness, not better judgement. E13 has no such gap.
Fix for the next model: do not label whole images at unlabelled hours as "no fire" (keep only pixels far from any
fire seen by any satellite within ±24 h, or take positives at those hours from persistent NOAA/VIIRS fires), and check
alerts by hour before choosing.
