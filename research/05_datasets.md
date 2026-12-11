# W5: Datasets, labels and evaluation

Researcher W5. Accessed 2026-12-09. Satellite data sources and product access are in [02_data_sources.md](02_data_sources.md). ML papers that use these datasets are in [04_methods_ml.md](04_methods_ml.md). Argentine agencies and the training-region choice are in [08_regional_context.md](08_regional_context.md).

Citations look like [S12] and point to the [Sources](#sources) list at the end. **FACT** means a source says it. **INFERENCE** means it is my own reasoning. **RECOMMENDATION** means a choice I propose for this project.

---

## 0. Key findings

1. **There is no public labeled dataset for active fire from geostationary satellites (GOES ABI) over South America.** The closest public GOES work is in the US: a 2026 CatBoost model trained on GOES ABI pixels labeled with VIIRS. Its data statement says the "primary data" are "openly available in Zenodo", with additional data on request [S9]. But the Zenodo record it points to holds only the trained model, a feature-importance CSV and one PNG (2.2 MB, no license stated), and no training pixels [S10]. The GitHub repo holds only example GOES-18 images and an AOI shapefile [S11]. For a GOES-based MVP you will have to **build your own labels from VIIRS (FIRMS) detections**, and that is feasible.
2. **The best ready-made active-fire datasets are high-resolution (Landsat-8 and Sentinel-2), and their labels come from algorithms, not people.** Pereira et al. (Landsat-8) has 146,214 patches and about 192 GB (paper body; the abstract rounds this to ">150,000 / >200 GB"), plus a hand-annotated set of 9,044 patches (12 GB) [S2]. Mitra et al. (Sentinel-2, California, 2026) has 2,148 chips and 0.94 GB [S5][S6]. Both are good for learning, but neither matches the GOES-based near-real-time alert task.
3. **The Suomi NPP satellite stopped delivering data on 2026-11-02 at 15:40 UTC, and this is permanent** [S48]. From now on, VIIRS weak labels come only from NOAA-20 and NOAA-21. Labels from before November 2026 can still use S-NPP from the archive.
4. **All of Argentina lies inside the South Atlantic Magnetic Anomaly (SAMA) area.** In that area, low-confidence nighttime VIIRS 375 m detections are likely to be false. FIRMS removes them from its near-real-time (NRT) data [S44]. When you build labels from the archive, drop low-confidence nighttime pixels.
5. **Argentine official fire records cannot serve as event-level ground truth.** The national open data portal has only counts and areas aggregated by province, month or year [S42]. The SNMF daily reports are visual summaries [S43]. **The new MapBiomas Argentina Fuego Collection 1 (Landsat, 30 m, 1999–2025, monthly and annual burned-area maps, CC BY 4.0)** is the best Argentine reference. It launches publicly on 2026-12-11, and its product page already says it can be downloaded [S38][S39]. Córdoba's IDECOR publishes official burned-area polygons with dates (2022–2025 annual editions, plus 2026 quarterly updates). They are served through OGC WFS and WMS and can be downloaded "en diversos formatos" [S57][S41].
6. **For evaluation, a GOES pixel and a VIIRS pixel at "the same" fire are often several km apart.** A 3×3 GOES-pixel buffer is the documented fix. It cuts the measured FDC false-alarm rate from 26–36% to 7–15% (abstract figures; the paper's Section 3.2 gives about 21–26% without a buffer and precision 0.85–0.95 with 3×3) [S12]. **Section 5.5 is the single source for every matching, clustering, time-window and static-mask parameter used in this project.** Other files link to it.

---

## 1. Plain-language primer

- **Label (ground truth):** the "correct answer" a model learns from and is graded against. For fire, a label is a fire mask (which pixels are burning), a point (a hotspot at a lat/lon and time), or a polygon (the outline of what burned).
- **Weak label:** a label made automatically by another algorithm, for example NASA's VIIRS hotspots, not checked by a person. It is cheap and plentiful but has errors.
- **Active fire vs burned area:** active fire means the ground is burning *now*. A thermal sensor sees it as a hot spot within minutes to hours. Burned area is the scar left *afterwards*. Products that map it arrive weeks to months later (MCD64A1 takes about 2 months [S29]). Burned area therefore works as **delayed confirmation**, not as a real-time label.
- **Pixel-level vs object/event-level:** pixel-level scoring asks "is each pixel right?" Event-level scoring groups pixels into fires and asks "did we catch this fire, and did we raise alarms where there was no fire?" An alert system is judged mostly at the event level.

---

## 2. Public labeled datasets

### 2.1 Active fire (segmentation / detection)

| Dataset | Sensor and resolution | Region and time | Size | How labels were made | License | Download (checked 2026-12-09) | Fit for this project |
|---|---|---|---|---|---|---|---|
| **Landsat-8 Active Fire** (Pereira et al. 2021) | Landsat-8 OLI, 10 bands, 30 m, 256×256 patches | Global, 11 continental regions. Main set: 8,194 scenes from Aug 2020. Manual set: 13 scenes from Sep 2020 [S2] | **146,214 patches, ~192 GB** (masks ~22 GB). Manual set: **9,044 patches, 12 GB** (paper Sec. 1, 2.4, 2.5; the abstract rounds to ">150,000 / >200 GB") [S2]. Per-region zip sizes are not stated [S1] | Masks from three published Landsat algorithms (Schroeder et al. 2016, Murphy et al. 2016, Kumar & Roy 2018), combined by intersection or a 2-of-3 vote. Separate manually annotated subset [S1] | CC BY 4.0 [S1] | Google Drive folder (folders `continents`, `manually_annotated` visible) plus `gdown` scripts. The README warns of Drive "too many users" errors [S1] | Medium. Best large public active-fire set, and it includes South America. But Landsat revisits every 16 days, and the main set is too big for the laptop. The 12 GB manual set (or one region zip) fits on disk; process it in chunks or on Colab. Good for the optional deep-learning track, not for the GOES alert path. 04 cites the same paper; use these figures. |
| **Sen2Fire** (Xu et al. 2024) | Sentinel-2 L2A, 12 bands, plus Sentinel-5P aerosol index (13 bands), resampled to 10 m, 512×512 | 4 bushfire areas in New South Wales, Australia, 2019–20 season [S4] | 2,466 patches, 6.3 GB zip [S3] | Labels from **MODIS MOD14A1 (1 km)** resampled to 10 m [S3][S4]. Very coarse relative to the imagery, so the labels are blocky. | CC BY 4.0 [S3] | zenodo.org/records/10881058 [S3] | Low–medium. Small and easy to download, but the 1 km labels on a 10 m image are noisy. |
| **California Sentinel-2 Active-Fire Segmentation** (Mitra, Narimani, Farajpoor 2026) | Sentinel-2 L2A false-colour 3-channel PNG, 20 m, 512×512 | 25 California wildfires, Jul 2020–Aug 2026 [S5] | 2,148 image–mask pairs, 937 MB. 841 chips contain fire. Fire = 0.0766% of pixels [S5][S6] | Automatic "SWIR-rule" hotspot threshold plus constrained region growing. An analyst reviewed 233 test chips (hand masks included). Split **by fire**: 18/3/4 train/val/test [S5][S6] | CC BY 4.0 [S6] | doi.org/10.5281/zenodo.22713948. Code on GitHub [S5][S6] | Medium. Small enough for the laptop, with a good split by fire. Only 3 channels, so it does not teach thermal physics. A good first "train a U-Net on Colab" exercise. |
| **TS-SatFire** (Zhao, Gerard, Ban 2024) | VIIRS (S-NPP, NOAA-20, NOAA-21) surface reflectance and I/M bands, plus weather, terrain and land cover | Training: contiguous US, Jan 2017–Oct 2021. Active-fire test set: 17 events on several continents, 2018–2022 [S7] | 71 GB, 179 events, 3,552 images [S7] | AF labels from the NASA VIIRS AF product, visually checked against I3–I5/M11. Test AF labels from manually set I4/I5 thresholds. Burned area = union of accumulated AF and NIFC perimeters [S7][S8] | Paper CC BY 4.0. Dataset license not stated [S7][S8] | Kaggle `z789456sx/ts-satfire` (the page did not render for me), GitHub `zhaoyutim/TS-SatFire` [S7][S8] | Medium. The only public time-series dataset at VIIRS scale. Too large for the laptop, but you can take subsets on Kaggle. |
| **GOES ABI CatBoost (Vanunu et al. 2026)** | GOES ABI (MCMI + ACM cloud mask), CONUS scan mode. The repo's example data is GOES-18 [S11] | Training: SE/S-central US + N Mexico, 2022–2023. Test: 5 regions in 2024. GOES-16 CONUS and GOES-18 PACUS sectors; "not tested on full-disk imagery" [S9] | Training: 65,877 fire / 1,317,540 non-fire pixels after filtering [S9]. Zenodo holds only the **model** (2.2 MB) [S10] | VIIRS VNP14IMG (non-low confidence) within ±2.5 min of the ABI image, rasterized to the ABI grid, 3×3 buffer. The fire label goes to the max Fire-Index pixel (FI defined in [04_methods_ml.md](04_methods_ml.md); recipe in Section 4.2) [S9] | Zenodo record: no license stated, so reusing the `.pkl` model is legally unclear. Repo license not shown [S10][S11] | Model: zenodo 19047285. Code: github.com/asafvanunu/GOES_wildfire_detection (its `data/` folder holds only example GOES-18 images and an AOI shapefile). The paper says primary data are "openly available in Zenodo", but the record holds no training pixels. Additional data on request [S9][S10][S11] | **High, as a recipe.** This is the closest published match to the M4 "classic ML on GOES pixels" step. The training data is not actually public, but the labeling method is fully described. |
| **Fire-D** (Chen et al.) | NASA airborne (AVIRIS-C, eMAS), GOES, GK2A, others, as GeoTIFF | A few US fire cases (2019, Jan 2025 LA fires) and South Korea (2022) [S14] | v1: 12 GB. v4: 25.8 GB [S13][S14] | Fire and smoke masks from the SIT-FUSE package (self-supervised segmentation), not human labels [S14] | CC BY 4.0 [S13][S14] | Zenodo 11479478 / 15428290 [S13][S14] | Low. Only a few events, and mostly airborne data. |

**Not verified:** a Sentinel-2 benchmark of about 12.5k hand-annotated patches by Fusioka et al. (IEEE JSTARS 2024) appeared in search results. I could not open the paper or find a data release, so I give no figures for it.

### 2.2 Smoke

| Dataset | Sensor | Region and time | Size | Labels | License | Download | Fit |
|---|---|---|---|---|---|---|---|
| **SmokeViz** (Koki et al., NeurIPS 2025 D&B) | GEO satellite imagery (GOES, per the NOAA bucket and authors; the sensor is not stated on the poster page) | Bucket folders for 2018–2023 [S16] | >160,000 annotations [S15] | Polygons drawn by NOAA smoke analysts, re-timed to the best-matching single frame with "pseudo-label dimension reduction" [S15] | Not stated on the poster page [S15] | Public S3 bucket `noaa-gsl-experimental-pds/SmokeViz/` (`data/`, `truth/`) [S16] | Medium for a later smoke module. The labels come from analysts covering North America. **INFERENCE:** none over Argentina. |
| **USTC_SmokeRS** (Ba et al. 2019) | MODIS true-colour, 1 km, 256×256 | Global scenes | 6,225 images, 6 classes (smoke, cloud, dust, haze, land, seaside), 1.12 GB [S17] | Scene-level class (whole image), not pixel masks | "Research/education" only [S17] | Hugging Face mirror `jonathan-roberts1/USTC_SmokeRS` [S17] | Low. Polar-orbiter scene classification. Not usable commercially. |
| **FIgLib** (HPWREN) | Fixed mountaintop cameras (ground) | Southern California. Paper version: 315 sequences, Jun 2016–Jul 2021 [S19] | Archive now >500 sequences, >100 GB (Nov 2026) [S18] | Binary per image: an expert marks the first frame with visible smoke. Sequences run 40 min before to 40 min after ignition. A few fires have bounding boxes [S18][S19] | HPWREN data-use terms, attribution required [S18] | cdn.hpwren.ucsd.edu/HPWREN-FIgLib-Data/ [S18] | Out of scope (ground cameras). Useful as a **model for measuring latency** (Section 5.4). |
| **Pyro-SDIS** (Pyronear) | Ground cameras, France | 2023–2025 | v2.0 (2026): 12,378 images, 1.32 GB [S20] | YOLO bounding boxes for smoke | Apache-2.0 [S20] | Hugging Face `pyronear/pyro-sdis` [S20] | Out of scope (ground cameras). |
| **PYRONEAR-2025** | Ground cameras (web-scraped + in-house), France, Spain, **Chile**, USA | 640 fires | ~50,000 images/videos, ~150,000 manual annotations [S21] | Manual boxes | Paper CC BY 4.0. Dataset license not stated [S21] | Code/data link github.com/joseg20/wildfires2025 [S21] | Out of scope. Only notable because it includes Chile. |

### 2.3 Burned area and fire perimeters (reference and delayed confirmation)

| Dataset | Type | Coverage | Resolution / unit | Latency or last release | License / access | Fit |
|---|---|---|---|---|---|---|
| **MapBiomas Argentina Fuego, Col. 1** | Burned-area rasters (annual, burn month, cumulative, frequency, last year burned, size class) plus a vector layer of fire objects [S38] | **All of Argentina**, 1999–2025. About 1.01 million fires mapped [S38]. News reports 30 m Landsat and monthly maps [S39] | 30 m (Landsat) | Public launch 2026-12-11 in Bariloche [S39] | CC BY 4.0. Download via plataforma.argentina.mapbiomas.org or GEE script [S38] | **High.** The best Argentine reference for checking past alerts (did a burn scar appear?). Method: per-pixel logistic regression, then SNIC region growing, then BART classification [S38]. A fire ATBD ("ATBD Fuego Col. 1", uploaded Oct 2026) is listed [S61], but its PDF did not render for me, so "30 m" and "monthly" still rest on the news article [S39]. Accuracy figures were not on the page I read. |
| **IDECOR Córdoba burned areas** | Official polygons with area, fire date, centroid, locality, fire brigade jurisdiction, watershed, National Fire Plan grid cell [S57][S41] | Córdoba province. Annual editions 2022–2025 (2025: 675 fires, 21,183 ha), plus 2026 quarterly updates [S57][S40][S41] | Polygon | Quarterly (e.g., Apr–Jun 2026 published 2026-07-22) [S41] | **OGC WFS and WMS geoservices, plus downloads "en diversos formatos"**. Viewer: mapascordoba.gob.ar/viewer/mapa/571 (2025) and /640 (2026). The page gives no endpoint URLs or license [S57][S41] | **High for Córdoba.** Event-level records **with dates** for one high-fire province. Use it to check M1–M4 alerts in the Aug–Oct season. Agency context in [08_regional_context.md](08_regional_context.md). |
| **MCD64A1 v6.1** | Burned-area raster with burn day-of-year and uncertainty | Global, Nov 2000–Sep 2026 in GEE [S27] | 500 m, monthly | About 2 months [S29] | Open (NASA LP DAAC). GEE `MODIS/061/MCD64A1` [S27] | Medium. Global and consistent, but it misses small fires. |
| **GlobFire (GWIS)** | Fire-event perimeters (daily and final) built from MCD64A1 | Global. GEE has 2001–2021. GWIS shows up to 2023 [S29][S30] | Polygons (500 m base) | Not real time [S29] | CC BY 4.0 (GEE) [S30] | Medium. Ready-made **event IDs with start dates** for Argentina, from MODIS. |
| **Fire_cci FireCCIS311** | Burned-area pixel + grid | Global, 2019–2024 [S28] | 300 m (Sentinel-3 SYN + VIIRS AF) | Yearly releases | Open via CEDA [S28] | Low–medium. FireCCI51 (MODIS 250 m, 2001–2020) is also available [S28]. |
| **MTBS** | Burn perimeters and severity | US, 1984–present. ≥1,000 acres in the West, ≥500 acres in the East [S31] | 30 m (Landsat, Sentinel-2 since 2015) | Release schedule not read | Public. Download moved to burnseverity.cr.usgs.gov [S31] | Only for the optional US external test set (large fires). |
| **CAL FIRE FRAP perimeters** | Perimeters back to 1878. Release firep25_1 (Apr 2026) added 516 fires from 2025 [S32] | California | Polygon | Annual (April) | CC-BY. ArcGIS Hub/FeatureServer [S32] | Only for the optional US external test set. The catalog warns of missing fires, duplicates and over-generalized perimeters [S32]. |
| **WFIGS Interagency Perimeters (NIFC)** | Perimeters with `attr_FireDiscoveryDateTime`, containment date, IRWIN ID [S33] | US. Live service, last edited 2026-12-10 UTC [S33] | Polygon | Near-live | Public ArcGIS FeatureServer [S33] | **Optional US external test set.** The training region is southern South America under GOES-East ([08_regional_context.md](08_regional_context.md) §1.8). WFIGS is still the best public source of a per-event **discovery timestamp** for measuring latency (used by Vanunu et al. [S9]). |
| **Australia Bushfire Historical Extents v3.0** | Burnt-area polygons (bushfires and prescribed burns) from state agencies | All states except NT, 1899-12-30 to 2024-08-29 [S34] | Polygon, 775.7 MB GDB | Completed. "No plans" for a major update [S34] | CC BY 4.0 [S34] | Not needed (Australia is not the training region, per 08 §1.8). |
| **MapBiomas Fogo (Brazil), Col. 5** | Annual fire-scar maps plus new burn-severity and fire-interval products | Brazil, 1985–2025. Launched 2026-07-21. 2025: 12.7 Mha burned [S60] | 30 m (Landsat + machine learning) [S60] | Annual collections | Free maps and data on the MapBiomas platform [S60]. License and GEE asset IDs for Col. 5 not verified (the product pages returned 404 or unreadable PDFs) | Medium. Delayed confirmation for any Brazilian part of the GOES-19 training area. The news article mentions only annual data, so monthly maps for Col. 5 are unconfirmed. |
| **EFFIS burnt areas** | Real-time burnt-area database (Shapefile/SpatiaLite) and yearly country totals. Historic perimeters by request form [S35] | Europe/MENA | Polygon | Real-time updates | EFFIS data license [S35] | Low for Argentina. |
| **wildfires-cems** (LINKS) | Sentinel-2 L2A (12 bands) + burned-area/severity masks rasterized from Copernicus EMS | Mostly Europe | 18.4 GB [S36] | — | CC BY 4.0 [S36] | Low. Burned-area segmentation practice. |
| **CaBuAr** | Sentinel-2 pre/post-fire images, masks from CAL FIRE | California | 104 GB total [S37] | — | CDLA-permissive-2.0 [S37] | Low. Burned area, and large. |

### 2.4 Spread and risk datasets (context only; not detection)

| Dataset | Content | Size | Fire labels | License / link |
|---|---|---|---|---|
| Next Day Wildfire Spread | 18,545 samples, 64×64 km at 1 km, US 2012–2020, 12 drivers [S23] | not stated | MODIS MOD14A1 daily fire mask [S23] | Kaggle `fantineh/next-day-wildfire-spread` [S22] |
| WildfireSpreadTS | 607 US fires, 13,607 daily images, 2018–2021 [S24] | 48.4 GB [S24] | VIIRS active fire (daily) | CC BY 4.0, Zenodo 8006177 [S24] |
| SeasFire Cube v0.4 | 54 variables, global 0.25°, 8-day, 2001–2021 [S25] | 43.9 GB [S25] | FireCCI/GFED/GWIS burned area [S25] | CC BY 4.0, Zenodo 13834057 [S25] |
| Mesogeos | Mediterranean, 1 km, daily, 2006–2022 [S26] | not stated | EFFIS burned areas and ignitions [S26] | CC BY 4.0, Google Drive [S26] |

These are for predicting fire risk and spread, not for detecting fires. They are listed here so Phase 2 does not spend time on them.

### 2.5 Ranking for this project

| Use | Best choice | Why |
|---|---|---|
| M4 labels for the own GOES-19 model (southern South America) | **Build your own from FIRMS VIIRS (NOAA-20/21)**, using the Vanunu et al. recipe adapted to Full Disk (Section 4.2) [S9][S12] | No public GOES-over-South-America label set exists, and the Vanunu training data is not actually public. |
| Optional deep-learning track (Colab) | California S2 Active-Fire (0.94 GB) [S6], then the Pereira manual set (12 GB) [S2] | Small, CC BY, split by fire. |
| Historical confirmation in Argentina | MapBiomas Fuego Col. 1 [S38], IDECOR for Córdoba [S57], GlobFire / MCD64A1 [S27][S30] | National and provincial coverage, free. |
| Optional US external test set (not the training region; 08 §1.8) | WFIGS perimeters with discovery time [S33] | The only public per-event start timestamp, so it is useful for checking latency once. |

---

## 3. Argentina and South America: what actually exists

| Source | What you can download | Event-level? | Usable as label? |
|---|---|---|---|
| datos.gob.ar "Incendios forestales" (Subsecretaría de Ambiente) | 8 CSVs: hotspot counts per year/province/month, reported fires per month/province/region, area affected by jurisdiction 2020–2024. Resources modified Mar 2026, CC BY 4.0 [S42] | **No.** Aggregated only, no coordinates [S42] | Only for sanity checks (e.g., monthly totals). The older dataset IDs `ambiente-incendios-forestales` and `ambiente_35.0` now return 404 (checked 2026-12-09). |
| SNMF (Servicio Nacional de Manejo del Fuego) | Daily "graphic summary" report, danger maps, technical occurrence reports, on-request hotspot tracking and burned-area reports [S43] | The page describes a historical database of reported fires (dates, location, area, causes) but no public download [S43] | No, unless the data is obtained by request. **Open question for the user.** |
| MapBiomas Argentina Fuego Col. 1 | Annual and monthly burned-area rasters + fire-object vectors, 1999–2025, 30 m [S38][S39] | Yes (fire objects, burn month) | **Yes, as delayed confirmation** (month-level timing). |
| IDECOR Córdoba | Burned-area polygons with date (2022–2025 annual, 2026 quarterly), via WFS/WMS and file downloads [S57][S41] | Yes | **Yes, for Córdoba** (date-level timing). |
| INPE Queimadas | South America hotspot CSVs: annual "reference satellite" files 2003–2025 (`AMS_sat_ref`), daily `America_Sul`, and **10-minute files** (columns `lat,lon,satelite,data`). The one file I sampled had GOES-19 and NOAA-20 rows [S49][S50]. 02 saw GOES-19 and MSG-03 in its sample ([02_data_sources.md](02_data_sources.md) §4.6). Free, no registration for most uses [S51] | Hotspots (points) | Possibly, as **another set of weak labels**. **Whether the 10-min feed has points over Argentina (south of ~22°S) is unconfirmed** until 02's gap 3 is checked. The folder keeps only about 3 days [S50], so you must archive it yourself. |

**INFERENCE:** Argentina has no public, event-level ignition record with times. For latency in Argentina, the practical reference is the **first VIIRS detection** of the fire, not the official ignition time (Section 5.4).

---

## 4. Building your own labels

### 4.1 FIRMS detections as weak labels

**What a FIRMS record is (FACT):** one row per fire pixel centre. Fields include lat/lon, acquisition time, brightness temperatures, FRP, confidence and day/night [S44][S45].

| Product | Pixel | Confidence field | Notes |
|---|---|---|---|
| VIIRS 375 m (VNP14IMG / VJ114IMG / VJ214IMG) | 375 m | 0 = low, 1 = nominal, 2 = high [S44] | Low (day) = likely sun glint, anomaly <15 K. Nominal = no glint, >15 K anomaly. High = saturated pixels. Nighttime low-confidence pixels occur **only in the SAMA area (11°E–110°W, 7°N–55°S)** and are removed from NRT. The S-NPP [S44] and NOAA-20 [S59] catalog pages say the same thing word for word. **INFERENCE:** NOAA-21 uses the same algorithm, so the same rule applies (not checked on a NOAA-21 page). The VIIRS user guide and the Schroeder et al. 2014 paper could not be opened (earthdata.nasa.gov returns 403), so these definitions come from the Earth Engine copies. |
| MODIS (MCD14) | 1 km | 0–100% [S45] | Its meaning "may vary in different parts of the world" [S45]. |

**Archive access (FACT):** the FIRMS archive tool gives MODIS C6.1 from 2000-11-01, VIIRS S-NPP 2012-01-20 to **2026-11-02**, NOAA-20 from 2018-04-01, NOAA-21 from 2023-03-01. Formats are CSV, SHP and JSON. You log in with Earthdata or an emailed code. NRT data is replaced by "standard science quality" data with about a **5-month lag**. The archive tool serves only data **older than the last 7 days** [S47], so a test window can be scored from the archive once it is 7 days old. Before that, use the NRT API. The area API takes 1–5 days per query, needs a free MAP_KEY, and allows 5,000 transactions per 10 min [S46]. Details are in [02_data_sources.md](02_data_sources.md).

**Pros:** free, global, consistent since 2012, with 375 m footprints that are much finer than GOES's 2 km nominal. It is the same reference used by the main GOES-ML and validation papers [S9][S12][S52].

**Cons and label noise:**

| Problem | Effect on labels | Mitigation (RECOMMENDATION unless cited) |
|---|---|---|
| **Sparse in time:** VIIRS sees a place only around its overpasses (NOAA-20/21 now; S-NPP gone [S48]) | Between overpasses a fire seen by GOES has no label. Treating it as "no fire" creates false negatives in the labels. | Only label GOES frames whose **estimated scan time at the pixel** is within ±2.5 min of the VIIRS acquisition (Section 4.2 step 1; window owned by §5.5). Pixels with no VIIRS scan are **unlabeled, not negative**. |
| **Omission of small or cloud-covered fires** | Real fires labeled negative | Sample negatives away from any detection: Vanunu et al. take negatives outside a 3×3 window of any VIIRS detection [S9]. Also exclude pixels flagged cloudy by the ABI cloud mask. |
| **Geolocation mismatch GOES vs VIIRS** (parallax, PSF, resampling, no terrain correction) | The VIIRS fire lands in the GOES pixel next to the one that is actually hot. About 12% of FDC detections have VIIRS nearby but not inside [S12] | Use a 3×3 buffer and give the fire label to the **max Fire-Index pixel** inside it [S9][S12]. |
| **Footprint growth and bow-tie duplicates** at the swath edge | Double counting | Scale the VIIRS footprint by 1/cos(VZA) and remove bow-tie duplicates when VZA ≥ 19° [S12]. |
| **SAMA nighttime spurious detections** (all of Argentina is inside the box) [S44] | False positives in night labels | Drop `confidence = low` at night when you build labels from archive (SP) data. NRT already drops them [S44]. |
| **Low-confidence daytime (glint)** | False positives | Drop `confidence = low` (Vanunu et al. exclude low confidence [S9]). |
| **Static hot sources** (gas flares, industry, volcanoes) | Persistent "fires" that are not wildfires | Mask flare sites from the EOG VIIRS Nightfire flare catalogue (27,229 upstream sites, 2012–2025, CC BY-NC 4.0) [S55]. **INFERENCE:** Neuquén/Vaca Muerta flares will matter; check `country_codes.csv` for Argentina. Also apply the persistence rule in §5.5 (≥16 days/year, as in 03) [S54]. |
| **Agricultural and prescribed burns** | "True" fires that a client may not want alerted | Keep them as fire (physically correct). Tag them later with land cover. |
| **Single-detection fires** | Low reliability | Vanunu et al. require ≥2 VIIRS detections in the 3×3 window, plus Fire Index >0 [S9]. Detection probability rises with VIIRS count (ABI >95% when ≥11 VIIRS pixels per ABI pixel) [S52]. |

### 4.2 Recipe: VIIRS points to GOES-frame labels

This is the published procedure [S9][S12], written as steps for Phase 2:

1. **Pick GOES frames using the time the scan actually reaches the pixel, not the file start time.** Over Argentina only the Full Disk sector exists: one frame every 10 min ([02_data_sources.md](02_data_sources.md) §2.2). Vanunu et al. used the CONUS/PACUS sectors (a 5-min cadence, and the US lies in the northern part of the disk) and did not say which timestamp they used [S9]. Their ±2.5 min therefore cannot be copied as "file start ± 2.5 min".
   - **FACT:** the Full Disk is scanned in 22 swaths, each west to east, stepped **north to south**. Swaths near the equator take longer than polar ones [S58]. One measured GOES-19 Full Disk scan ran 23:30:20–23:39:51 UTC, about 9.5 min ([02_data_sources.md](02_data_sources.md) §2.2).
   - **INFERENCE (geometry, not measured):** if scan time grows with the disk area already scanned, Argentina is reached late in each scan:

     | Latitude | Fraction of the scan done | ≈ minutes after file start |
     |---|---|---|
     | 22°S (Salta / Chaco) | 0.77 | 7.3 |
     | 35°S (Buenos Aires / La Pampa) | 0.88 | 8.4 |
     | 50°S (Santa Cruz) | 0.96 | 9.1 |
     | 55°S (Tierra del Fuego) | 0.98 | 9.3 |

     The error of this approximation is not known. It ignores interleaved CONUS and mesoscale scans and per-swath overheads. Treat it as about ±1 min until it is checked. **Phase 2 check:** look in an ABI L1b file for a per-swath or per-line time variable. If one exists, use it instead of the table.
   - **Rule (owned by §5.5):** estimated pixel time = file start + f(lat) × (file end − file start), with f interpolated from the table. Keep a frame for **labels** only if |pixel time − VIIRS pixel time| ≤ **2.5 min**. This is the Vanunu CatBoost window [S9], applied to the corrected time. Using "file start ± 5 min" instead would be wrong by 7–9 min over Argentina, more than a whole window.
   - **Why ±2.5 for labels but ±5 for evaluation (§5.5):** a narrower window means the fire has changed less between the two looks, so labels are cleaner. With frames 10 min apart, ±2.5 min keeps about half of the VIIRS pixels; the rest are "unknown". For **scoring a detector**, ±5 min always finds exactly one frame, so no VIIRS pixel is dropped. This matches the ±5 min used in the FDC evaluation paper (median offset 1 min) [S12].
2. **Filter VIIRS.** Drop low confidence (day and night). Drop points within a static-source mask.
3. **Rasterize** VIIRS footprints onto the ABI fixed grid, so each ABI cell gets a count of the VIIRS pixels that intersect it [S12].
4. **Assign fire labels.** For each ABI cell with ≥2 VIIRS detections in its 3×3 neighbourhood, label as fire the cell with the highest Fire Index FI = (BT3.9 − BT11.2)/(BT3.9 + BT11.2), and require FI > 0 [S9].
5. **Assign non-fire labels.** Sample cells more than 1 ABI pixel away (outside the 3×3 window) from any fire label or VIIRS point, and not cloudy. Vanunu et al. take 500 per image and keep 1:20 fire:non-fire [S9].
6. **Everything else is "unknown"** and is not used in training.
7. **Split by time and region, not by pixel.** For example, train on 2023–2024 and test on a later fire season, as Vanunu et al. did with 2022–23 vs 2024 [S9].

**INFERENCE on label count:** Vanunu et al. got 65,877 fire pixels from 4,330 ABI images over two years in the southern US [S9]. An Argentine AOI in Aug–Oct (the peak months, per [S39]) should give thousands of fire pixels per season. That is enough for a random forest or CatBoost.

**INFERENCE on data volume and laptop feasibility (M4):**
- 02 measured about **7 GB/day** for GOES-19 L1b bands 7 and 14 over all 144 Full Disk frames, so **≈ 49 MB per frame** for both bands ([02_data_sources.md](02_data_sources.md) §6). Add the clear-sky mask (ACMF), whose size I did not check.
- NOAA-20 and NOAA-21 each cross Argentina about twice a day (early afternoon and around 01:30 local; sun-synchronous orbits, not checked here). A north–south crossing of Argentina takes several minutes, so each crossing matches **1–2 Full Disk frames**. That gives about **4–8 frames/day ≈ 0.2–0.4 GB/day** downloaded.
- A 92-day season (Aug–Oct) is then about **20–40 GB downloaded**. After cropping to Argentina (~4–5% of the 5,424² grid; see 02) and keeping only bands 7 and 14 plus the mask, about **1–2 GB is stored**.
- RAM: one full-disk band at 2 km is 5,424 × 5,424 values, about 59 MB as 16-bit or 118 MB as float32.
- **So the label build fits the laptop (8 GB RAM, 143 GB disk) if each file is downloaded, cropped and deleted one at a time.** Colab is optional, not needed.

### 4.3 Other label sources

- **INPE GOES-19 hotspots** [S50]. A possible second weak label and **baseline to beat**, but **only if** the 10-min feed is confirmed to contain points over Argentina (see Section 3). They have the same GOES geolocation issues, so match them with the same buffer.
- **GOES FDC (`ABI-L2-FDCF`, the M2 source).** It can serve as a weak label or a baseline (codes in [03_methods_classical.md](03_methods_classical.md)). Do not use it as ground truth. At night its recall was "0 in Georgia and Texas, and almost 0 in the other regions" (Sec. 4.2; the abstract rounds this to ≈0.03) [S9]. Its false-alarm rate without a buffer is 26–36% in the abstract and about 21–26% in the body (Sec. 3.2) of [S12].
- **Burned-area products as delayed confirmation.** An alert counts as **confirmed** if a MapBiomas Fuego scar (burn month = alert month or the next month) or an MCD64A1 pixel (burn date within ±8 days) lies within 2 km. **RECOMMENDATION**, with these reasons: MCD64A1 date uncertainty is per pixel [S27], and GWIS warns that start/end dates can be off by a few days [S29]. This catches fires that VIIRS missed (clouds at overpass), but it misses short grass fires whose scars are below 30 m–500 m detectability or that green up quickly.

---

## 5. Evaluation

### 5.1 Metrics

| Metric | Formula / meaning | When to use |
|---|---|---|
| Precision | TP / (TP + FP): share of alerts that were real fires | Alert quality. The user's trust depends on it. |
| Recall (detection probability) | TP / (TP + FN): share of real fires caught | Coverage |
| F1 | 2PR / (P + R) | Single summary. Used by [S9][S12][S3] |
| IoU | \|A∩B\| / \|A∪B\| | Masks and perimeters (Landsat/S2 segmentation, burned area). FEDS vs FRAP: IoU 0.794, F1 0.884 regionally [S54] |
| PR-AUC (average precision) | Area under the precision-recall curve over all thresholds | Comparing models before picking a threshold. Better than ROC-AUC for very imbalanced data [S56]. Fire is about 0.08% of pixels in [S5]. |
| False alarms per day | Section 5.3 | Operations |
| Detection latency | Section 5.4 | The whole point of using GEO satellites |

**Pixel-level vs event-level:**
- *Pixel-level* scores are computed on the labeled pixels from Section 4.2, summed over all images [S9]. This tells you whether the **classifier** works. Do not use accuracy: with 1:20 or worse imbalance, "always no fire" scores at least 95%.
- *Event-level* scores (alerts vs fire events) tell you whether the **alert system** works. One fire can light up dozens of pixels over hours. Counted per pixel, a big fire dominates and many small false alarms are hidden.

### 5.2 Matching detections to ground truth in space and time

What published studies use:

| Study | Matching rule | Notes |
|---|---|---|
| Vanunu et al. 2026, *Remote Sens.* [S12] | ABI scans within **±5 min** of VIIRS. FDC pixel = TP if VIIRS falls in its **3×3** buffer | 3×3 ≈ 6×6 km in Amazonas, **≈12×12 km in Patagonia**. 7×7 scores higher but can match unrelated fires (~28×28 km), so the authors recommend a smaller window [S12] |
| Vanunu, Nadler, Karnieli 2026 (arXiv) [S9] | Labels within ±2.5 min (the timestamp convention is not stated; GOES-16 CONUS and GOES-18 PACUS). TP if a VIIRS detection is within 3×3. Event analysis: ABI images from **8 h before to 2 h after** the first VIIRS detection, cropped to a **10 km buffer** around the WFIGS polygon | Reports minutes between first detections. Not tested on Full Disk [S9] |
| Li et al. 2020, *RSE* [S52] | ABI vs Landsat-8/VIIRS with a **±8 h** window | Wider windows cut omission by up to 33% [S52] |
| FEDS (Chen et al. 2022) [S54] | Cluster VIIRS pixels into fire objects: join if within **5 km (forest) / 1 km (other)** of an active fire. A fire stays active for **5 days** without new pixels | Table 1 lists other thresholds: 2.5 km/4 d (Loboda & Csiszar), 1,875 m/4 d (Lizundia-Loiola), 2,315 m/11 d (FIRED) [S54] |
| SmokeyNet (FIgLib) [S19] | Per sequence: first frame predicted positive after the true smoke start | Ground camera, but it shows a clean time-to-detection definition |

**Cluster-to-event matching (how to turn pixels into fires):**
1. Group your alert pixels into **alert events**: two detections belong to the same event if they are within *d* km and *Δt* hours of each other (single-linkage, as in FEDS [S54]).
2. Group the reference (VIIRS) detections into **reference events** the same way.
3. An alert event is a **TP** if any reference detection lies within *r* km of any of its pixels and within the time window. Otherwise it is an **FP**. A reference event with no alert in its window is an **FN**.
4. One alert event matched to several reference events counts as one TP. Report splits and merges separately if they matter.

### 5.3 False positives per day

**Definition (RECOMMENDATION):** FP/day = (number of alert events in the AOI that match no reference event and no delayed confirmation) ÷ (number of days evaluated). Fix the AOI area and report it, because FP/day grows with area. Also report **FP per day per 100,000 km²** so different AOIs can be compared.

How to compute:
1. Run the detector on every frame of the test period (for example all 144 Full Disk frames per day over the AOI).
2. Cluster alerts into events (Section 5.2), so a single false hot spot that flickers for 3 hours counts once.
3. Remove events inside the static-source mask before scoring, and also report how many were removed.
4. Classify each remaining event as **confirmed** (matched to VIIRS), **probable** (matched only to delayed burned area per §5.5 P12, or to INPE hotspots if their Argentine coverage is confirmed), or **unconfirmed**. FP = unconfirmed.
5. Divide by days. Also report it per day/night and per month (glint and fire season change the rate).

**Caveat (INFERENCE):** if a VIIRS overpass was cloudy, or no overpass happened in the window, an "unconfirmed" alert may still be a real fire. FP/day is therefore an **upper bound**. The delayed burned-area check reduces this bias.

### 5.4 Measuring detection latency

There are two different latencies. Report both.

| Name | Definition | Reference time options |
|---|---|---|
| **System latency** | t(alert sent) − t(satellite scan start) | Scan start time is in the GOES file name. This measures your pipeline plus NOAA's delivery. See [07_architecture.md](07_architecture.md). |
| **Detection latency** | t(first alert for the event) − t(reference start of fire) | (a) **Ignition / discovery time** from records: WFIGS `attr_FireDiscoveryDateTime` in the US [S33]. In Argentina only date-level records exist (IDECOR [S41], MapBiomas month [S38]). (b) **First VIIRS detection** of the event, used by Vanunu et al. [S9]. (c) Ground cameras (Kincade Fire: GOES-17 imagery showed the hotspot 52 s after the camera; FDC flagged it 5 min after ignition [S53]). |

Vanunu et al.'s event-level result shows what latency against VIIRS looks like: of 51 historical fires, CatBoost detected 26 before both VIIRS and FDC, while FDC was first in only 6. That comparison uses FDC "processed + saturated" only. Adding the FDC "high" category makes it **23 vs 9**. In both cases 10 fires were simultaneous and 9 were first seen by VIIRS [S9]. The paper's Figure 10 text gives 22 and 19 instead of 26 and 23, so it is internally inconsistent [S9]. Reporting "the share of events detected before the first VIIRS detection" plus the median lead time in minutes is therefore a standard, reproducible measure.

**Pitfall:** latency should only be measured on **new ignitions**. A fire burning for 3 days is "detected" instantly by everything. A reference event counts as a new ignition only if there was no detection within *r* km in the previous 72 h (**RECOMMENDATION**).

### 5.5 Project parameters: matching, clustering, time windows, static mask (RECOMMENDATION; single owner)

**This section is the single source for these parameters across the project** (see `research/plan.md`, "Shared conventions"). Other files (03, 04, 07, 10) should link here instead of restating values. Where an alerting component (e.g. incident grouping in [07_architecture.md](07_architecture.md)) uses different values for speed, it must say so and link here. These numbers are my choices, set from the studies above. Tune them after the first full run and record any change here.

**Notation.** Every GOES detection gets an **estimated pixel time** *t*ₚ = file start + f(lat) × (file end − file start), using f from Section 4.2 step 1. Use *t*ₚ, never the file start time, for every match and every latency. Every GOES detection is placed at its ABI pixel centre. *L*(lat) is the local ABI north–south pixel length over Argentina, from the table in [02_data_sources.md](02_data_sources.md) §2.2: 2.4 km at Salta (24.8°S), 2.6 km at Córdoba, 2.9 km at 35–37°S, 3.1 km at Bariloche, 4.2 km at Río Gallegos, 4.7 km at Ushuaia. Vanunu et al. also give ~4 km pixels for Patagonia [S12].

**A. Reference data and masks**

| ID | Item | Value | Reason |
|---|---|---|---|
| P1 | Reference detections | FIRMS VIIRS 375 m, NOAA-20 + NOAA-21 (S-NPP only for dates before 2026-11-02 15:40 UTC). Confidence ∈ {nominal, high}, day and night | S-NPP has ended [S48]. Low confidence is unreliable, especially at night in SAMA [S44][S59]. Archive data only once it is ≥7 days old [S47] |
| P2 | **Static hot-spot mask (default)** | (a) Any ABI pixel with a fire detection (FDC codes per 03, or the own detector) on **≥16 distinct days in a calendar year** (the MODIS "static land source" rule used in [03_methods_classical.md](03_methods_classical.md) §9.2 step 6). Rebuild yearly from the previous 12 months. (b) EOG VIIRS Nightfire flare sites [S55]. (c) The fixed list in 03 (refineries, steel plants, solar farms, Andean volcanoes). Mask = union of (a)–(c), **buffered by 2 km** | The same rule as 03 removes a cross-file contradiction. **Tuning option:** ≥10 days if flares still leak through. Report how many alerts the mask removes |
| P3 | Cloud handling for labels | Exclude ABI pixels that the ACMF clear-sky mask flags as cloudy from **negative** labels | A fire under cloud is unknown, not "no fire" |

**B. Pixel-level matching (M4 label building, and pixel scores for M3/M4)**

| ID | Item | Value | Reason |
|---|---|---|---|
| P4 | **Label time window** (training labels for M4) | \|*t*ₚ − *t*VIIRS\| ≤ **2.5 min** | Vanunu CatBoost window [S9], applied to the corrected pixel time (Section 4.2 step 1) |
| P5 | Pixel-scoring time window (evaluating M2/M3/M4 against VIIRS) | \|*t*ₚ − *t*VIIRS\| ≤ **5 min**, i.e. the nearest Full Disk frame | [S12] (median offset 1 min). Always yields one frame, so no reference pixel is dropped |
| P6 | Pixel spatial tolerance | **3×3 ABI pixels** centred on the detection (in grid units; ≈6×7 km in the north to ≈7×14 km in Tierra del Fuego) | [S12]. 7×7 scores higher but matches unrelated fires [S12] |
| P7 | Fire label rule | ≥2 VIIRS pixels in the 3×3 window; label the max-FI pixel; FI > 0 | [S9] |
| P8 | Negative label rule | Outside the 3×3 window of any fire label or VIIRS point; clear sky (P3); 500 per frame; keep 1:20 fire:non-fire | [S9] |

**C. Event-level matching (alerts vs fires; all milestones M1–M4)**

| ID | Item | Value | Reason |
|---|---|---|---|
| P9 | **Spatial radius *r*(lat)** (used for clustering, matching and the new-ignition rule) | ***r* = max(5 km, 1.5 × *L*(lat))**. That gives 5 km from the north down to about 45°S, ≈6.3 km at Río Gallegos and ≈7 km at Ushuaia | 1.5 pixels is the centre-to-edge distance of the 3×3 window in P6, so pixel and event rules agree. The 5 km floor is the FEDS forest buffer [S54] and covers the several-km GOES–VIIRS misalignment [S12]. A fixed 5 km would be smaller than the 3×3 window in Patagonia (pixels ≈4 km [S12]) |
| P10 | Event clustering (alerts and reference separately) | Single-linkage: two detections join if ≤ *r*(lat) apart and ≤ **24 h** apart. An event is closed after **72 h** with no new detection | FEDS: 5 km / 5 days [S54], shortened for an alert product |
| P11 | Event match time window | Alert event = TP if any reference detection (P1) is within *r*(lat) of any of its pixels and within **−8 h to +12 h** of the event's first alert | [S9] uses −8/+2 h around first VIIRS. Extended to +12 h because each VIIRS satellite passes roughly twice a day (INFERENCE), so a fire that starts after the afternoon pass is next seen at night |
| P12 | Delayed confirmation (turns "unconfirmed" into "probable") | MapBiomas Fuego scar ≤ 2 km, burn month = alert month or next [S38]. Or IDECOR polygon ≤ 2 km, same date ±1 day (Córdoba) [S57]. Or MCD64A1 burn date ±8 days, ≤ 2 km [S27] | Section 4.3 |
| P13 | New-ignition rule (for latency) | No reference detection within *r*(lat) in the previous **72 h** | Section 5.4 |

**D. Metrics, baselines and test design**

| ID | Item | Value | Reason |
|---|---|---|---|
| P14 | Latency metrics | Detection latency: median (min) of *t*ₚ(first alert) − *t*(first VIIRS) on new ignitions; % of events alerted before first VIIRS. System latency: t(alert sent) − *t*ₚ, p50/p95 | [S9]. 07 owns how system latency is measured end to end |
| P15 | Headline metrics | Event-level precision, recall, F1; FP/day and FP/day/100,000 km² (Section 5.3); pixel-level PR-AUC (M4) | Sections 5.1–5.3 |
| P16 | Baselines reported alongside | M1 (FIRMS points); M2 FDC with codes 10, 11, 30, 31 (03's set), also scored with the "high" codes added; INPE 10-min hotspots only if Argentina coverage is confirmed | FDC category comparison as in [S9] (26 vs 6 → 23 vs 9) |
| P17 | Test set | Held-out **time** (e.g. a full Aug–Oct season not used in training), inside the training region of 08 §1.8 (GOES-East over southern South America). Never put pixels from the same fire in both train and test. Optional: a **US external test set** (WFIGS discovery times [S33]) for one latency check | Splits by fire/time in [S5][S9][S19] |
| P18 | Stratify results by | Day/night, month, province/ecoregion, latitude band (north of 30°S / 30–45°S / south of 45°S), fire size (VIIRS pixel count) | FDC night recall ≈ 0 [S9]. Detection depends on fire size [S52]. Pixel size grows to the south (02 §2.2) |

**How this applies per milestone:**
- **M1 (FIRMS passthrough):** the alerts *are* VIIRS points, so score them only with P12 (delayed confirmation), P15 (FP/day) and system latency (P14).
- **M2 (FDC) and M3 (own classical detector):** full protocol P1–P2 and P5–P18.
- **M4 (own RF/CatBoost):** P1–P8 for labels, the full protocol for evaluation, compared with M2 and M3 on the same window.

**Acceptance targets (RECOMMENDATION, modest on purpose), for M2 and later:**
- The pipeline produces the full P14–P18 tables for a 30-day Argentine test window.
- Event-level precision ≥ 0.5 against VIIRS + delayed confirmation (at least half of the alerts are real).
- M3 and M4 are no worse than M2 (FDC) on event-level F1 over the same window. Beating FDC is the M4 goal, which [S9] shows is possible in the US.
- FP/day is reported. There is no fixed target until the first M2 run shows typical values.

---

## 6. Gaps and open questions

1. **SNMF historical fire database:** the page says it exists (dates, location, area, cause), but I found no download [S43]. **User action:** request it from SNMF or the provinces. This would allow ignition-time latency in Argentina.
2. **MapBiomas Fuego accuracy and resolution:** I did not find the accuracy figures for Argentina Col. 1 (separate "Análisis de precisión" page). The fire ATBD PDF [S61] did not render, so "30 m, monthly" rests on [S39]. Re-check after the 2026-12-11 launch [S38][S39].
3. **Full Disk pixel time over Argentina:** the minutes-after-start table in Section 4.2 is a geometric estimate. Phase 2 should confirm it from an L1b file's time variables, or from NOAA's Mode 6 timeline, before building M4 labels.
4. **Hall et al. 2023** (GOES-16/17 and Himawari FDC validation, *IJRS* 44(10)) is a key validation paper. Its PDF did not render, so I cite none of its numbers.
5. **No GOES-over-South-America labeled set exists**, and SmokeViz-style analyst smoke labels do not exist for Argentina (INFERENCE from what I found).
6. Several pages could not be read (earthdata.nasa.gov FIRMS FAQ and the VIIRS user guide gave 403s; NOAA HMS gave a 403). The VIIRS confidence definitions above come from the Google Earth Engine catalog copy [S44].
7. TS-SatFire (license), Next Day Wildfire Spread (size and license; Kaggle pages do not render without a browser), SmokeViz (license), Mesogeos (size) and Pereira per-region zip sizes are still unknown. The Drive folder lists its subfolders [S1].
8. **Fusioka et al. (IEEE JSTARS 2024, Sentinel-2 benchmark):** still not verified; excluded.
9. **Brazil:** MapBiomas Fogo Col. 5 GEE asset IDs, license and monthly maps were not verified. INPE burned-area products (AQ1km/AQ30m) were not checked.
10. **INPE 10-min feed over Argentina:** unconfirmed (see Section 3; 02 gap 3).

---

## Revision log (round 2)

Date 2026-12-11. Targeted edits after judge round 1 and the shared conventions in `research/plan.md`.

- **§5.5 rewritten as the single owner** of matching, clustering, time-window and static-mask parameters, with IDs P1–P18 and how they apply to M1–M4.
- **Label time window:** added the Full Disk scan timing (north-to-south swaths [S58]; Argentina is reached ≈7–9 min after file start; geometric INFERENCE) and an estimated per-pixel time. Labels now use ±2.5 min on that time; evaluation uses ±5 min. The reasons are in §4.2 step 1.
- **Spatial radius:** replaced the fixed 5 km with *r* = max(5 km, 1.5 × local ABI N–S pixel), so it matches the 3×3 window in Patagonia.
- **Static mask default:** ≥16 days/year (same as 03), with ≥10 days as a tuning option.
- **Vanunu data:** the paper says the data are on Zenodo; the record holds only the model (no license); the repo holds only examples. Added 23 vs 9 with "high" included, night recall "0 / almost 0", and FDC no-buffer false alarms of 26–36% (abstract) vs 21–26% (body). Noted that the model was not tested on Full Disk.
- **IDECOR:** now WFS/WMS plus downloads; fit "High for Córdoba" [S57].
- **US:** now an optional external test set, not the training region (08 §1.8). Same for the Australia row.
- **Pereira:** one count, 146,214 patches / ~192 GB, plus a manual set of 9,044 patches / 12 GB (paper body).
- **Other additions:** INPE Argentina coverage marked unconfirmed; FIRMS archive 7-day rule; NOAA-20 SAMA rule confirmed [S59]; MapBiomas Fogo Brazil row [S60]; MapBiomas Argentina ATBD listing [S61]; label-build data volume and laptop feasibility (§4.2).
- New sources S57–S61.

---

## Sources

All accessed 2026-12-09.

- [S1] https://github.com/pereira-gha/activefire — "Active fire detection in Landsat-8 imagery" (repo + dataset links) — Pereira, G.H.A. et al. — n.d. (paper 2021)
- [S2] https://arxiv.org/abs/2101.03409 — "Active Fire Detection in Landsat-8 Imagery: a Large-Scale Dataset and a Deep-Learning Study" — Pereira, Fusioka, Nassu, Minetto — 2021
- [S3] https://zenodo.org/records/10881058 — "Sen2Fire: A Challenging Benchmark Dataset for Wildfire Detection using Sentinel Data" (dataset) — Xu, Berg, Haglund — 2024-03-26
- [S4] https://ar5iv.labs.arxiv.org/html/2403.17884 — "Sen2Fire" (paper) — Xu, Berg, Haglund — 2024-03
- [S5] https://arxiv.org/abs/2609.16199 — "A Sentinel-2 benchmark dataset for deep-learning active-fire segmentation across 25 California wildfires, July 2020–August 2026" — Mitra, Narimani, Farajpoor — 2026-09-14 (v2 2026-10-24)
- [S6] https://zenodo.org/doi/10.5281/zenodo.22713948 — "California Sentinel-2 Active-Fire Segmentation Dataset" v1.0.0 — Mitra, Narimani, Farajpoor — 2026-09-11
- [S7] https://arxiv.org/html/2412.11555v1 — "TS-SatFire: A Multi-Task Satellite Image Time-Series Dataset for Wildfire Detection and Prediction" — Zhao, Gerard, Ban — 2024-12-16
- [S8] https://github.com/zhaoyutim/TS-SatFire — TS-SatFire code repository — Zhao, Y. — n.d.
- [S9] https://arxiv.org/html/2610.01994 — "Comparing a gradient boosting algorithm to the GOES FDC for wildfire detection" — Vanunu, Nadler, Karnieli — 2026-10-01
- [S10] https://zenodo.org/doi/10.5281/zenodo.19047285 — "GOES ABI CatBoost model for fire detection" — Vanunu, A. — 2026-03-16
- [S11] https://github.com/asafvanunu/GOES_wildfire_detection — GOES_wildfire_detection repository — Vanunu, A. — n.d.
- [S12] https://www.mdpi.com/2072-4292/18/6/906 — "Fire Detection Misalignments Between GOES ABI and VIIRS and Their Impact on GOES FDC Evaluation" — Vanunu, Fonseca, Galun, Nadler, Karnieli — 2026-03-16
- [S13] https://zenodo.org/records/11479478 — "Fire-D: Analysis and ML-Ready NASA-Centric Remote Sensing of Wildfire and Smoke" v1.0 — Chen et al. — 2024-06-05
- [S14] https://zenodo.org/records/15428290 — "Fire-D" v4 — Chen et al. — 2025-05-15
- [S15] https://neurips.cc/virtual/2025/poster/121682 — "SmokeViz: A Large-Scale Satellite Dataset for Wildfire Smoke Detection and Segmentation" — Koki et al. — 2025
- [S16] https://noaa-gsl-experimental-pds.s3.amazonaws.com/?prefix=SmokeViz/data/&delimiter=/ — SmokeViz S3 bucket listing — NOAA GSL — n.d.
- [S17] https://huggingface.co/datasets/jonathan-roberts1/USTC_SmokeRS — USTC_SmokeRS (Hugging Face mirror) — Ba et al. (data); J. Roberts (mirror) — n.d.
- [S18] https://www.hpwren.ucsd.edu/FIgLib/ — "HPWREN Fire Ignition images Library (FIgLib)" — HPWREN, UC San Diego — n.d. (archive stated as of Nov 2026)
- [S19] https://ar5iv.labs.arxiv.org/html/2112.08598 — "FIgLib & SmokeyNet: Dataset and Deep Learning Model for Real-Time Wildland Fire Smoke Detection" — Dewangan et al. — 2021-12 (Remote Sensing 2022)
- [S20] https://huggingface.co/datasets/pyronear/pyro-sdis — "Pyro-SDIS" dataset card — Pyronear — 2026 (v2.0)
- [S21] https://arxiv.org/abs/2402.05349 — "Constructing a Real-World Benchmark for Early Wildfire Detection with the New PYRONEAR-2025 Dataset" — Lostanlen et al. — 2025-10-14 (v3)
- [S22] https://github.com/google-research/google-research/tree/master/simulation_research/next_day_wildfire_spread — Next Day Wildfire Spread code — Google Research — n.d.
- [S23] https://ar5iv.labs.arxiv.org/html/2112.02447 — "Next Day Wildfire Spread: A Machine Learning Data Set to Predict Wildfire Spreading from Remote-Sensing Data" — Huot et al. — 2021-12-04
- [S24] https://zenodo.org/records/8006177 — "WildfireSpreadTS" — Gerard, Zhao, Sullivan — 2023-10-25
- [S25] https://zenodo.org/records/13834057 — "SeasFire Cube: A Global Dataset for Seasonal Fire Modeling in the Earth System" v0.4 — Alonso et al. — 2024-09-26
- [S26] https://github.com/Orion-AI-Lab/mesogeos — "Mesogeos" repository — Orion AI Lab — n.d.
- [S27] https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MCD64A1 — "MCD64A1.061 MODIS Burned Area Monthly Global 500m" — NASA LP DAAC / Google Earth Engine — n.d.
- [S28] https://climate.esa.int/en/projects/fire/data — "Fire_cci Burned Area Products" — ESA Climate Change Initiative — n.d.
- [S29] https://gwis.jrc.ec.europa.eu/about-gwis/technical-background/burnt-areas — "GWIS Burnt Areas" — European Commission JRC — n.d.
- [S30] https://developers.google.com/earth-engine/datasets/catalog/JRC_GWIS_GlobFire_v2_DailyPerimeters — "GlobFire Daily Fire Event Detection Based on MCD64A1" — JRC / Google Earth Engine — n.d.
- [S31] https://www.mtbs.gov/project-overview — "MTBS Project Overview" — USGS / USDA Forest Service — n.d.
- [S32] https://catalog.data.gov/dataset/california-historical-fire-perimeters — "California Historical Fire Perimeters" — CAL FIRE — 2026-09-24 (metadata update)
- [S33] https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/WFIGS_Interagency_Perimeters/FeatureServer/0?f=pjson — "WFIGS Interagency Perimeters" layer metadata — NIFC / WFIGS — n.d. (last edit 2026-12-10 UTC)
- [S34] https://ecat.ga.gov.au/geonetwork/srv/api/records/eb1209b4-99cf-4265-965c-ad9ca1a702c7 — "Bushfire Historical Extents – Version 3.0" — Geoscience Australia — 2024-11-04
- [S35] https://forest-fire.emergency.copernicus.eu/applications/data-and-services — "EFFIS Data and Services" — JRC / Copernicus EMS — n.d.
- [S36] https://huggingface.co/datasets/links-ads/wildfires-cems — "wildfires-cems" dataset card — LINKS Foundation — n.d.
- [S37] https://huggingface.co/datasets/DarthReca/california_burned_areas — "CaBuAr: California Burned Areas" dataset card — Cambrin et al. — n.d.
- [S38] https://argentina.mapbiomas.org/iniciativas-y-productos/fuego/ — "Fuego" (Colección 1) — MapBiomas Argentina — n.d.
- [S39] https://noticiasambientales.com/medio-ambiente/mapbiomas-argentina-presenta-el-primer-mapeo-de-areas-quemadas-del-pais-desde-1999-se-quemo-el-doble-de-la-superficie-de-rio-negro/ — "MapBiomas Argentina presenta el primer mapeo de áreas quemadas del país" — Noticias Ambientales — 2026-12-06
- [S40] https://www.idecor.gob.ar/mapas-de-areas-quemadas/ — "Mapas de áreas quemadas" — IDECOR, Gobierno de Córdoba — n.d.
- [S41] https://www.idecor.gob.ar/mapeo-de-areas-quemadas-en-cordoba-los-datos-del-segundo-trimestre/ — "Mapeo de áreas quemadas en Córdoba: los datos del segundo trimestre" — IDECOR — 2026-07-22
- [S42] https://datos.gob.ar/dataset/incendios-forestales — "Incendios forestales" — Subsecretaría de Ambiente (datos.gob.ar) — 2023-03-03 (resources modified 2026-03)
- [S43] https://www.argentina.gob.ar/interior/ambiente/fuego/servicio-nacional — "Servicio Nacional de Manejo del Fuego" — Gobierno de Argentina — n.d.
- [S44] https://developers.google.com/earth-engine/datasets/catalog/NASA_LANCE_SNPP_VIIRS_C2 — "VNP14IMGTDL_NRT Daily Raster: VIIRS (S-NPP) Band 375m Active Fire" — NASA LANCE / Google Earth Engine — n.d.
- [S45] https://developers.google.com/earth-engine/datasets/catalog/FIRMS — "FIRMS: Fire Information for Resource Management System" — NASA LANCE / Google Earth Engine — n.d.
- [S46] https://firms.modaps.eosdis.nasa.gov/api/area/ — "FIRMS Area API" — NASA FIRMS — n.d.
- [S47] https://firms.modaps.eosdis.nasa.gov/download/ — "FIRMS Archive Download" — NASA FIRMS — n.d.
- [S48] https://www.nesdis.noaa.gov/news/update-4-cessation-of-suomi-national-polar-orbiting-partnership-s-npp-data-users-november-02-2026-1540-utc-and-decommissioning-issued-november-2-2026-1800-utc — "Update #4: Cessation of S-NPP Data to Users" — NOAA NESDIS — 2026-11-02
- [S49] https://dataserver-coids.inpe.br/queimadas/queimadas/focos/csv/anual/AMS_sat_ref/ — Queimadas annual South America reference-satellite CSVs — INPE — n.d.
- [S50] https://dataserver-coids.inpe.br/queimadas/queimadas/focos/csv/10min/ — Queimadas 10-minute hotspot CSVs — INPE — n.d.
- [S51] https://www.gov.br/pt-br/servicos/obter-dados-de-queimadas — "Obter dados de queimadas" — Governo do Brasil / INPE — n.d.
- [S52] https://repository.library.noaa.gov/view/noaa/41607 — "A preliminary evaluation of GOES-16 active fire product using Landsat-8 and VIIRS active fire data, and ground-based prescribed fire records" — Li, Zhang, Kondragunta, Schmidt, Holmes — 2020
- [S53] https://repository.library.noaa.gov/view/noaa/29502 — "Ground-Based Corroboration of GOES-17 Fire Detection Capabilities During Ignition of the Kincade Fire" — Lindley et al. — 2020-07-01
- [S54] https://pmc.ncbi.nlm.nih.gov/articles/PMC9151742/ — "California wildfire spread derived using VIIRS satellite observations and an object-based tracking system" — Chen et al. — 2022
- [S55] https://eogdata.mines.edu/products/vnf/global_gas_flare.html — "Global Gas Flaring (VIIRS Nightfire)" — Earth Observation Group, Colorado School of Mines — n.d.
- [S56] https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432 — "The Precision-Recall Plot Is More Informative than the ROC Plot When Evaluating Binary Classifiers on Imbalanced Datasets" — Saito, Rehmsmeier — 2015-03-04
- [S57] https://www.idecor.gob.ar/incendios-forestales-y-rurales-en-2025-los-datos-oficiales-del-mapeo-provincial/ — "Incendios forestales y rurales en 2025, los datos oficiales del mapeo provincial" — IDECOR, Gobierno de Córdoba — 2026-02-11 (accessed 2026-12-11)
- [S58] https://mdpi.com/2072-4292/10/2/177/htm — "From Photons to Pixels: Processing Data from the Advanced Baseline Imager" — Kalluri et al. — 2018 (accessed 2026-12-11)
- [S59] https://developers.google.com/earth-engine/datasets/catalog/NASA_LANCE_NOAA20_VIIRS_C2 — "VJ114IMGTDL_NRT Daily Raster: VIIRS (NOAA-20) Band 375m Active Fire" — NASA LANCE / Google Earth Engine — n.d. (accessed 2026-12-11)
- [S60] https://portalamazonia.com/meio-ambiente/relatorio-area-queimada-amazonia/ — "Relatório da OTCA registra menor área queimada na Amazônia brasileira em 41 anos" (MapBiomas Fogo Col. 5) — Portal Amazônia — 2026-08-04 (accessed 2026-12-11)
- [S61] https://argentina.mapbiomas.org/descargas/documentos-metodologicos-atbd/ — "Documentos metodológicos (ATBD)" (lists "ATBD Fuego Col. 1") — MapBiomas Argentina — n.d. (accessed 2026-12-11)
