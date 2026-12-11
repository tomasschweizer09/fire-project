# Executive summary: detecting wildfires in Argentina from satellites

Phase 1 output, 2026-12-11. Two pages. Details and citations are in the linked files; the build plan is [`10_phase2_plan.md`](10_phase2_plan.md), your to-do list is [`09_setup_checklist.md`](09_setup_checklist.md), and open decisions are in [`open_questions.md`](open_questions.md).

## 1. How Satellites On Fire most likely works ([01](01_satellites_on_fire.md))

- **No satellites of their own (CONFIRMED).** Satellites On Fire is software: it combines free public fire products with its own AI layer, plus tower smoke cameras, lightning, deforestation alerts, fire-spread simulation, and alerts by WhatsApp, SMS and e-mail.
- **Inputs (CONFIRMED from strings in their web app's code).** GOES-16/17/18/19, VIIRS (S-NPP, NOAA-20, NOAA-21), MODIS, Sentinel-3, Landsat 8/9, Himawari-9, Meteosat-12, Global Forest Watch alerts, and two in-house sources, `sr-goes` and `sr-goes-v2`.
- **`sr-goes-v2` (REPORTED, CEO interview, Dec 2025).** A neural network trained by supervised learning that sharpens 2 km GOES imagery to 375 m (VIIRS size). The architecture and training data are not public. The most likely setup (INFERRED) is GOES bands 7 and 14 as input and VIIRS detections as labels. (Field staff checking alerts as real or false is reported for their camera alerts, not for this model.)
- **Their first version (2021) did what our M2 does:** it read NOAA's ready-made GOES fire product from the public AWS bucket and mapped it.
- **Claims, none independently checked.** Alerts arrive 25–35 min before NASA FIRMS, and they find 30% more fires. Their own app says 10–15% of alerts may be false.
- **Status.** $2.7M seed round (April 2026), FireSat early adopter, Allianz Spain contract, Earthshot 2026 finalist.

## 2. What the data landscape looks like in December 2026 ([02](02_data_sources.md))

- **GOES-19 is GOES-East** (since April 2025) and the only satellite that watches all of Argentina continuously: a full image every 10 minutes, 2 km pixels growing to ~10 km² in Tierra del Fuego. NOAA's ready-made fire product (`ABI-L2-FDCF`) lands on a free public AWS bucket ~20 s after each scan, with no account needed. Its GOES-19 version is still "Provisional", and its time-based filtering has a known problem.
- **VIIRS (375 m) on NOAA-20 and NOAA-21** sees much smaller fires, but only ~4 times a day. Via NASA FIRMS it arrives "within 3 hours" for Argentina. NOAA's own files on AWS are faster (median ~32–33 min, one day measured). The faster FIRMS feeds cover only the US and Canada.
- **Recent retirements break old tutorials:**
  - GOES-16 data stopped in April 2025.
  - Suomi-NPP ended on 2 Nov 2026.
  - Terra MODIS ended on 1 Dec 2026.
  - Aqua MODIS is expected to end ~Sep 2027.
- Sentinel-2 and Landsat are sharp but pass every few days and arrive hours later. They are useful for labels and checking, not for alerts.

## 3. State of the art ([03](03_methods_classical.md), [04](04_methods_ml.md))

- **Classical detection** is physics plus thresholds. A fire much smaller than a pixel raises the 3.9 µm brightness temperature far more than the 11 µm one. Operational algorithms (MODIS, VIIRS, GOES FDC) test that difference against fixed thresholds and the pixel's neighbourhood, then remove sun glint, hot soil, cloud edges and industrial sites.
- **The weak spot for Argentina.** At Argentina's viewing angles, GOES pixels are large. FDC detected only 13% (Patagonia) and 15% (Amazon) of fires that VIIRS saw as a single pixel (GOES-16, 2022).
- **Machine learning.** On sharp imagery (Landsat, Sentinel-2), U-Net networks match or slightly beat the hand-made rules. On geostationary data, trained models beat the operational products on recall and speed. The most relevant result is a 2026 preprint (not peer reviewed): a **CatBoost model on GOES pixels, labelled with VIIRS detections, beat NOAA's FDC by 0.16–0.38 F1 in North America**, including at night. Two caveats: it was scored against the same VIIRS data it learned from, and some test regions were also training regions.
- **Labels are the bottleneck.** Almost all models learn from another algorithm's output (VIIRS points), not from confirmed fires. No public labelled GOES dataset covers South America, and no ML fire study has been trained or validated in Argentina.

## 4. What is realistic for you

- **Very realistic.** A first Telegram alert in 1–2 short sessions (M1a, FIRMS VIIRS points), a scheduled, de-duplicated service in 1–2 more (M1b), then minute-level alerts from GOES-19 within a few more sessions. This runs on your laptop or GitHub Actions at $0.
- **Realistic, with effort.** Your own threshold detector on GOES bands (learning value; expect it to be worse than NOAA's at first). Then a random forest or CatBoost model on GOES pixels with VIIRS labels, which trains on your laptop's CPU (target under 1 hour) and has a published recipe that beat NOAA's product in the US. This is where you could genuinely improve on the free products for Argentina.
- **Not realistic now:** matching Satellites On Fire's field-validated labels and super-resolution network, beating VIIRS's sensitivity with 2 km GOES pixels, or training deep networks on your laptop.
- **Classic ML is a good stepping stone ([04 §7](04_methods_ml.md)).** On 2 km geostationary data, gradient boosting came close to deep networks in a published comparison. It uses what you already know and needs no GPU.
- **Training region ([08](08_regional_context.md)).** Train on GOES-East imagery of southern South America centred on Argentina (15°S–55°S, 75°W–44°W): Argentina plus the Chaco, Pantanal, southern Cerrado and Pampa. Same orbital slot (75.2°W) and viewing angles as in use, so little "domain shift". Hold-out events before April 2025 were imaged by GOES-16, whose instrument is nearly identical to GOES-19's. VIIRS supplies the labels everywhere. California has the best official records, but it is seen by a different satellite from a different angle, with other vegetation and an opposite season. Use it only as an optional external test. Hold out five Argentine events for testing: Corrientes 2022, Delta 2022, Córdoba 2024, Chubut 2026 and La Pampa 2024–25.
- **Argentine ground truth is weak.** National statistics are province totals without locations. In Corrientes 2022, INTA mapped 1.04 M ha burned, but the national data shows 88,631 ha. The best checks are MapBiomas Argentina Fuego (30 m burned area, 1999–2025) and Córdoba's IDECOR burned-area polygons.

## 5. Recommended approach

Build one pipeline and improve it in place. Each step keeps the previous one working:

| Milestone | What you add | Result |
|---|---|---|
| **M1** | FIRMS VIIRS NOAA-20/21 points → Argentina filter → Telegram, then scheduling, dedup, daily digest, heartbeat | Working free alert service, ≤3 h latency |
| **M2** | GOES-19 `ABI-L2-FDCF` (codes 10/11/30/31) with your own persistence rule, VIIRS confirmation tiers, evaluation report, web map | Alerts ~minutes after a scan; measured precision |
| **M3** | Your own threshold detector on GOES bands 7/14 | Understanding, plus features for M4 |
| **M4** | Random forest / CatBoost on GOES pixels with VIIRS weak labels, trained on the laptop | A detector meant to beat FDC over Argentina |
| Optional | Deep learning on Colab/Kaggle | Learning track |

Python is the right language: R has no GOES or fire-detection packages ([06 §6](06_open_source.md)). Install uv with Python 3.13 on native Windows; you don't need WSL2, Docker or a GPU. All data is free and openly licensed. The only optional cost is a ~€5.50/month server if GitHub Actions proves too unreliable.
