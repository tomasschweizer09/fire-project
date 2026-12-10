# W5: Datasets, labels and evaluation

Researcher W5. Accessed 2026-12-09. Satellite data sources and product access are in [02_data_sources.md](02_data_sources.md). ML papers that use these datasets are in [04_methods_ml.md](04_methods_ml.md). Argentine agencies and the training-region choice are in [08_regional_context.md](08_regional_context.md).

Citations look like [S12] and point to the [Sources](#sources) list at the end. **FACT** means a source says it. **INFERENCE** means it is my own reasoning. **RECOMMENDATION** means a choice I propose for this project.

---

## 0. Key findings

1. **There is no public labeled dataset for active fire from geostationary satellites (GOES ABI) over South America.** The closest public GOES work is in the US: a 2026 CatBoost model trained on GOES ABI pixels labeled with VIIRS. It released the model weights, but the training pixels are only "available on request" [S9][S10]. For a GOES-based MVP you will have to **build your own labels from VIIRS (FIRMS) detections**, and that is feasible.
2. **The best ready-made active-fire datasets are high-resolution (Landsat-8 and Sentinel-2), and their labels come from algorithms, not people.** Pereira et al. (Landsat-8) has more than 150k patches and over 200 GB, with a smaller set of hand-checked masks [S1][S2]. Mitra et al. (Sentinel-2, California, 2026) has 2,148 chips and 0.94 GB [S5][S6]. Both are good for learning, but neither matches the GOES-based near-real-time alert task.
3. **The Suomi NPP satellite stopped delivering data on 2026-11-02 at 15:40 UTC, and this is permanent** [S48]. From now on, VIIRS weak labels come only from NOAA-20 and NOAA-21. Labels from before November 2026 can still use S-NPP from the archive.
4. **All of Argentina lies inside the South Atlantic Magnetic Anomaly (SAMA) area.** In that area, low-confidence nighttime VIIRS 375 m detections are likely to be false. FIRMS removes them from its near-real-time (NRT) data [S44]. When you build labels from the archive, drop low-confidence nighttime pixels.
5. **Argentine official fire records cannot serve as event-level ground truth.** The national open data portal has only counts and areas aggregated by province, month or year [S42]. The SNMF daily reports are visual summaries [S43]. **The new MapBiomas Argentina Fuego Collection 1 (Landsat, 30 m, 1999–2025, monthly and annual burned-area maps, CC BY 4.0)** is the best Argentine reference. It launches publicly on 2026-12-11, and its product page already says it can be downloaded [S38][S39]. Córdoba's IDECOR publishes burned-area polygons with dates, but only in a viewer, with no confirmed download [S40][S41].
6. **For evaluation, a GOES pixel and a VIIRS pixel at "the same" fire are often several km apart.** A 3×3 GOES-pixel buffer is the documented fix. It cuts the measured FDC false-alarm rate from 26–36% to 7–15% [S12]. Section 5.5 proposes a full protocol with numbers.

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
| **Landsat-8 Active Fire** (Pereira et al. 2021) | Landsat-8 OLI, 10 bands, 30 m, 256×256 patches | Global, 11 continental regions; images from Aug–Sep 2020 [S2] | >150,000 patches, >200 GB [S2] | Masks from three published Landsat algorithms (Schroeder et al. 2016, Murphy et al. 2016, Kumar & Roy 2018), combined by intersection or a 2-of-3 vote. Separate manually annotated subset [S1] | CC BY 4.0 [S1] | Google Drive folder (folders `continents`, `manually_annotated` visible) plus `gdown` scripts. The README warns of Drive "too many users" errors [S1] | Medium. Best large public active-fire set, and it includes South America. But Landsat revisits every 16 days and the data is >200 GB (too big for the laptop; use the sample subset or Colab). Good for a learning exercise, not for the GOES alert MVP. |
| **Sen2Fire** (Xu et al. 2024) | Sentinel-2 L2A, 12 bands, plus Sentinel-5P aerosol index (13 bands), resampled to 10 m, 512×512 | 4 bushfire areas in New South Wales, Australia, 2019–20 season [S4] | 2,466 patches, 6.3 GB zip [S3] | Labels from **MODIS MOD14A1 (1 km)** resampled to 10 m [S3][S4]. Very coarse relative to the imagery, so the labels are blocky. | CC BY 4.0 [S3] | zenodo.org/records/10881058 [S3] | Low–medium. Small and easy to download, but the 1 km labels on a 10 m image are noisy. |
| **California Sentinel-2 Active-Fire Segmentation** (Mitra, Narimani, Farajpoor 2026) | Sentinel-2 L2A false-colour 3-channel PNG, 20 m, 512×512 | 25 California wildfires, Jul 2020–Aug 2026 [S5] | 2,148 image–mask pairs, 937 MB. 841 chips contain fire. Fire = 0.0766% of pixels [S5][S6] | Automatic "SWIR-rule" hotspot threshold plus constrained region growing. An analyst reviewed 233 test chips (hand masks included). Split **by fire**: 18/3/4 train/val/test [S5][S6] | CC BY 4.0 [S6] | doi.org/10.5281/zenodo.22713948. Code on GitHub [S5][S6] | Medium. Small enough for the laptop, with a good split by fire. Only 3 channels, so it does not teach thermal physics. A good first "train a U-Net on Colab" exercise. |
| **TS-SatFire** (Zhao, Gerard, Ban 2024) | VIIRS (S-NPP, NOAA-20, NOAA-21) surface reflectance and I/M bands, plus weather, terrain and land cover | Training: contiguous US, Jan 2017–Oct 2021. Active-fire test set: 17 events on several continents, 2018–2022 [S7] | 71 GB, 179 events, 3,552 images [S7] | AF labels from the NASA VIIRS AF product, visually checked against I3–I5/M11. Test AF labels from manually set I4/I5 thresholds. Burned area = union of accumulated AF and NIFC perimeters [S7][S8] | Paper CC BY 4.0. Dataset license not stated [S7][S8] | Kaggle `z789456sx/ts-satfire` (the page did not render for me), GitHub `zhaoyutim/TS-SatFire` [S7][S8] | Medium. The only public time-series dataset at VIIRS scale. Too large for the laptop, but you can take subsets on Kaggle. |
| **GOES ABI CatBoost (Vanunu et al. 2026)** | GOES ABI (MCMI + ACM cloud mask), CONUS scan mode. The repo's example data is GOES-18 [S11] | Training: SE/S-central US + N Mexico, 2022–2023. Test: 5 regions in 2024 [S9] | Training: 65,877 fire / 1,317,540 non-fire pixels after filtering [S9]. Zenodo holds only the **model** (2.2 MB) [S10] | VIIRS VNP14IMG (non-low confidence) within ±2.5 min of the ABI scan, rasterized to the ABI grid, 3×3 buffer. Fire label goes to the max Fire-Index pixel (Section 4.2) [S9] | Zenodo record: no license stated. Repo license not shown [S10][S11] | Model: zenodo 19047285. Code: github.com/asafvanunu/GOES_wildfire_detection. Training data "on reasonable request" [S9][S10][S11] | **High, as a recipe.** This is the closest published match to a "classic ML on GOES pixels" MVP. The data is not public, but the labeling method is fully described. |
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
| **MapBiomas Argentina Fuego, Col. 1** | Burned-area rasters (annual, burn month, cumulative, frequency, last year burned, size class) plus a vector layer of fire objects [S38] | **All of Argentina**, 1999–2025. About 1.01 million fires mapped [S38]. News reports 30 m Landsat and monthly maps [S39] | 30 m (Landsat) | Public launch 2026-12-11 in Bariloche [S39] | CC BY 4.0. Download via plataforma.argentina.mapbiomas.org or GEE script [S38] | **High.** The best Argentine reference for checking past alerts (did a burn scar appear?). Method: per-pixel logistic regression, then SNIC region growing, then BART classification [S38]. Accuracy figures were not on the page I read. |
| **IDECOR Córdoba burned areas** | Polygons with area, date, centroid, locality, affected land cover, fire brigade jurisdiction [S41] | Córdoba province, 2022–2026, quarterly/annual editions [S40][S41] | Polygon | Quarterly (e.g., Apr–Jun 2026 published 2026-07-22) [S41] | Viewer only (mapascordoba.gob.ar). No download format confirmed. License not stated [S40][S41] | Medium. Event-level records **with dates** for one high-fire province. You would need to ask IDECOR for a file export. |
| **MCD64A1 v6.1** | Burned-area raster with burn day-of-year and uncertainty | Global, Nov 2000–Sep 2026 in GEE [S27] | 500 m, monthly | About 2 months [S29] | Open (NASA LP DAAC). GEE `MODIS/061/MCD64A1` [S27] | Medium. Global and consistent, but it misses small fires. |
| **GlobFire (GWIS)** | Fire-event perimeters (daily and final) built from MCD64A1 | Global. GEE has 2001–2021. GWIS shows up to 2023 [S29][S30] | Polygons (500 m base) | Not real time [S29] | CC BY 4.0 (GEE) [S30] | Medium. Ready-made **event IDs with start dates** for Argentina, from MODIS. |
| **Fire_cci FireCCIS311** | Burned-area pixel + grid | Global, 2019–2024 [S28] | 300 m (Sentinel-3 SYN + VIIRS AF) | Yearly releases | Open via CEDA [S28] | Low–medium. FireCCI51 (MODIS 250 m, 2001–2020) is also available [S28]. |
| **MTBS** | Burn perimeters and severity | US, 1984–present. ≥1,000 acres in the West, ≥500 acres in the East [S31] | 30 m (Landsat, Sentinel-2 since 2015) | Release schedule not read | Public. Download moved to burnseverity.cr.usgs.gov [S31] | Training-region reference only (large fires). |
| **CAL FIRE FRAP perimeters** | Perimeters back to 1878. Release firep25_1 (Apr 2026) added 516 fires from 2025 [S32] | California | Polygon | Annual (April) | CC-BY. ArcGIS Hub/FeatureServer [S32] | Training-region reference. The catalog warns of missing fires, duplicates and over-generalized perimeters [S32]. |
| **WFIGS Interagency Perimeters (NIFC)** | Perimeters with `attr_FireDiscoveryDateTime`, containment date, IRWIN ID [S33] | US. Live service, last edited 2026-12-10 UTC [S33] | Polygon | Near-live | Public ArcGIS FeatureServer [S33] | **High for the US training region**: it has a discovery timestamp, which is the reference for measuring latency (used by Vanunu et al. [S9]). |
| **Australia Bushfire Historical Extents v3.0** | Burnt-area polygons (bushfires and prescribed burns) from state agencies | All states except NT, 1899-12-30 to 2024-08-29 [S34] | Polygon, 775.7 MB GDB | Completed. "No plans" for a major update [S34] | CC BY 4.0 [S34] | Reference if Australia is the training region. |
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
| MVP labels for a GOES-based detector (Argentina) | **Build your own from FIRMS VIIRS (NOAA-20/21)**, using the Vanunu et al. recipe [S9][S12] | No public GOES-over-South-America label set exists. |
| First deep-learning exercise (Colab) | California S2 Active-Fire (0.94 GB) [S6], then a Pereira Landsat-8 subset [S1] | Small, CC BY, split by fire. |
| Historical confirmation in Argentina | MapBiomas Fuego Col. 1 [S38], GlobFire / MCD64A1 [S27][S30] | National coverage and a free license. |
| US latency reference (if the US is the training region) | WFIGS perimeters with discovery time [S33] | It has a per-event start timestamp. |

---

## 3. Argentina and South America: what actually exists

| Source | What you can download | Event-level? | Usable as label? |
|---|---|---|---|
| datos.gob.ar "Incendios forestales" (Subsecretaría de Ambiente) | 8 CSVs: hotspot counts per year/province/month, reported fires per month/province/region, area affected by jurisdiction 2020–2024. Resources modified Mar 2026, CC BY 4.0 [S42] | **No.** Aggregated only, no coordinates [S42] | Only for sanity checks (e.g., monthly totals). The older dataset IDs `ambiente-incendios-forestales` and `ambiente_35.0` now return 404 (checked 2026-12-09). |
| SNMF (Servicio Nacional de Manejo del Fuego) | Daily "graphic summary" report, danger maps, technical occurrence reports, on-request hotspot tracking and burned-area reports [S43] | The page describes a historical database of reported fires (dates, location, area, causes) but no public download [S43] | No, unless the data is obtained by request. **Open question for the user.** |
| MapBiomas Argentina Fuego Col. 1 | Annual and monthly burned-area rasters + fire-object vectors, 1999–2025, 30 m [S38][S39] | Yes (fire objects, burn month) | **Yes, as delayed confirmation** (month-level timing). |
| IDECOR Córdoba | Burned-area polygons with date (2022–2026), viewer only [S40][S41] | Yes | Yes, for Córdoba, if an export can be obtained. |
| INPE Queimadas | South America hotspot CSVs: annual "reference satellite" files 2003–2025 (`AMS_sat_ref`), daily `America_Sul`, and **10-minute files with GOES-19 and NOAA-20 detections** (columns `lat,lon,satelite,data`) [S49][S50]. Free, no registration for most uses [S51] | Hotspots (points) | Yes, as **another set of weak labels** with GOES-19 hotspots for South America. The 10-min folder keeps only about 3 days [S50], so you must archive it yourself. |

**INFERENCE:** Argentina has no public, event-level ignition record with times. For latency in Argentina, the practical reference is the **first VIIRS detection** of the fire, not the official ignition time (Section 5.4).

---

## 4. Building your own labels

### 4.1 FIRMS detections as weak labels

**What a FIRMS record is (FACT):** one row per fire pixel centre. Fields include lat/lon, acquisition time, brightness temperatures, FRP, confidence and day/night [S44][S45].

| Product | Pixel | Confidence field | Notes |
|---|---|---|---|
| VIIRS 375 m (VNP14IMG / VJ114IMG / VJ214IMG) | 375 m | 0 = low, 1 = nominal, 2 = high [S44] | Low (day) = likely sun glint, anomaly <15 K. Nominal = no glint, >15 K anomaly. High = saturated pixels. Nighttime low-confidence pixels occur **only in the SAMA area (11°E–110°W, 7°N–55°S)** and are removed from NRT [S44]. |
| MODIS (MCD14) | 1 km | 0–100% [S45] | Its meaning "may vary in different parts of the world" [S45]. |

**Archive access (FACT):** the FIRMS archive tool gives MODIS C6.1 from 2000-11-01, VIIRS S-NPP 2012-01-20 to **2026-11-02**, NOAA-20 from 2018-04-01, NOAA-21 from 2023-03-01. Formats are CSV, SHP and JSON. You log in with Earthdata or an emailed code. NRT data is replaced by "standard science quality" data with about a **5-month lag** [S47]. The area API takes 1–5 days per query, needs a free MAP_KEY, and allows 5,000 transactions per 10 min [S46]. Details are in [02_data_sources.md](02_data_sources.md).

**Pros:** free, global, consistent since 2012, with 375 m footprints that are much finer than GOES's 2 km nominal. It is the same reference used by the main GOES-ML and validation papers [S9][S12][S52].

**Cons and label noise:**

| Problem | Effect on labels | Mitigation (RECOMMENDATION unless cited) |
|---|---|---|
| **Sparse in time:** VIIRS sees a place only around its overpasses (NOAA-20/21 now; S-NPP gone [S48]) | Between overpasses a fire seen by GOES has no label. Treating it as "no fire" creates false negatives in the labels. | Only label GOES frames within ±5 min of a VIIRS overpass [S12] (±2.5 min in [S9]). Pixels with no VIIRS scan are **unlabeled, not negative**. |
| **Omission of small or cloud-covered fires** | Real fires labeled negative | Sample negatives away from any detection: Vanunu et al. take negatives outside a 3×3 window of any VIIRS detection [S9]. Also exclude pixels flagged cloudy by the ABI cloud mask. |
| **Geolocation mismatch GOES vs VIIRS** (parallax, PSF, resampling, no terrain correction) | The VIIRS fire lands in the GOES pixel next to the one that is actually hot. About 12% of FDC detections have VIIRS nearby but not inside [S12] | Use a 3×3 buffer and give the fire label to the **max Fire-Index pixel** inside it [S9][S12]. |
| **Footprint growth and bow-tie duplicates** at the swath edge | Double counting | Scale the VIIRS footprint by 1/cos(VZA) and remove bow-tie duplicates when VZA ≥ 19° [S12]. |
| **SAMA nighttime spurious detections** (all of Argentina is inside the box) [S44] | False positives in night labels | Drop `confidence = low` at night when you build labels from archive (SP) data. NRT already drops them [S44]. |
| **Low-confidence daytime (glint)** | False positives | Drop `confidence = low` (Vanunu et al. exclude low confidence [S9]). |
| **Static hot sources** (gas flares, industry, volcanoes) | Persistent "fires" that are not wildfires | Mask flare sites from the EOG VIIRS Nightfire flare catalogue (27,229 upstream sites, 2012–2025, CC BY-NC 4.0) [S55]. **INFERENCE:** Neuquén/Vaca Muerta flares will matter; check `country_codes.csv` for Argentina. Also apply a FEDS-style persistence filter [S54]. |
| **Agricultural and prescribed burns** | "True" fires that a client may not want alerted | Keep them as fire (physically correct). Tag them later with land cover. |
| **Single-detection fires** | Low reliability | Vanunu et al. require ≥2 VIIRS detections in the 3×3 window, plus Fire Index >0 [S9]. Detection probability rises with VIIRS count (ABI >95% when ≥11 VIIRS pixels per ABI pixel) [S52]. |

### 4.2 Recipe: VIIRS points to GOES-frame labels

This is the published procedure [S9][S12], written as steps for Phase 2:

1. **Pick GOES frames.** For each NOAA-20/21 granule over the area of interest (AOI), take the ABI Full Disk scan whose start time is within ±5 min of the VIIRS acquisition time [S12]. **INFERENCE:** over Argentina, use the Full Disk product (every 10 min), not CONUS. Vanunu et al.'s code assumes CONUS scan mode [S11]. Check this with [02_data_sources.md](02_data_sources.md).
2. **Filter VIIRS.** Drop low confidence (day and night). Drop points within a static-source mask.
3. **Rasterize** VIIRS footprints onto the ABI fixed grid, so each ABI cell gets a count of the VIIRS pixels that intersect it [S12].
4. **Assign fire labels.** For each ABI cell with ≥2 VIIRS detections in its 3×3 neighbourhood, label as fire the cell with the highest Fire Index FI = (BT3.9 − BT11.2)/(BT3.9 + BT11.2), and require FI > 0 [S9].
5. **Assign non-fire labels.** Sample cells more than 1 ABI pixel away (outside the 3×3 window) from any fire label or VIIRS point, and not cloudy. Vanunu et al. take 500 per image and keep 1:20 fire:non-fire [S9].
6. **Everything else is "unknown"** and is not used in training.
7. **Split by time and region, not by pixel.** For example, train on 2023–2024 and test on a later fire season, as Vanunu et al. did with 2022–23 vs 2024 [S9].

**INFERENCE on volume:** Vanunu et al. got 65,877 fire pixels from 4,330 ABI images over two years in the southern US [S9]. An Argentine AOI in Aug–Oct (the peak months, per [S39]) should give thousands of fire pixels per season. That is enough for a random forest or CatBoost.

### 4.3 Other label sources

- **INPE GOES-19 hotspots** [S50]. These are a second weak label and a ready-made **baseline to beat**. They are the operational GOES detections over South America. They have the same GOES geolocation issues, so match them with the same buffer.
- **GOES FDC (the NOAA L2 fire product).** It can serve as a weak label or a baseline (see [03_methods_classical.md](03_methods_classical.md)). Do not use it as ground truth: its nighttime recall was about 0.03 in [S9], and it had 26–36% false alarms without a buffer [S12].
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
| Vanunu, Nadler, Karnieli 2026 (arXiv) [S9] | Labels within ±2.5 min. TP if a VIIRS detection is within 3×3. Event analysis: ABI images from **8 h before to 2 h after** the first VIIRS detection, cropped to a **10 km buffer** around the WFIGS polygon | Reports minutes between first detections |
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
4. Classify each remaining event as **confirmed** (matched to VIIRS), **probable** (matched only to delayed burned area or INPE GOES-19), or **unconfirmed**. FP = unconfirmed.
5. Divide by days. Also report it per day/night and per month (glint and fire season change the rate).

**Caveat (INFERENCE):** if a VIIRS overpass was cloudy, or no overpass happened in the window, an "unconfirmed" alert may still be a real fire. FP/day is therefore an **upper bound**. The delayed burned-area check reduces this bias.

### 5.4 Measuring detection latency

There are two different latencies. Report both.

| Name | Definition | Reference time options |
|---|---|---|
| **System latency** | t(alert sent) − t(satellite scan start) | Scan start time is in the GOES file name. This measures your pipeline plus NOAA's delivery. See [07_architecture.md](07_architecture.md). |
| **Detection latency** | t(first alert for the event) − t(reference start of fire) | (a) **Ignition / discovery time** from records: WFIGS `attr_FireDiscoveryDateTime` in the US [S33]. In Argentina only date-level records exist (IDECOR [S41], MapBiomas month [S38]). (b) **First VIIRS detection** of the event, used by Vanunu et al. [S9]. (c) Ground cameras (Kincade Fire: GOES-17 imagery showed the hotspot 52 s after the camera; FDC flagged it 5 min after ignition [S53]). |

Vanunu et al.'s event-level result shows what latency against VIIRS looks like: of 51 historical fires, CatBoost detected 26 before both VIIRS and FDC, while FDC beat both in only 6 [S9]. Reporting "the share of events detected before the first VIIRS detection" plus the median lead time in minutes is therefore a standard, reproducible measure.

**Pitfall:** latency should only be measured on **new ignitions**. A fire burning for 3 days is "detected" instantly by everything. A reference event counts as a new ignition only if there was no detection within *r* km in the previous 72 h (**RECOMMENDATION**).

### 5.5 Proposed evaluation protocol for the MVP (RECOMMENDATION)

These numbers are my choices, set from the studies above. Tune them after the first run.

| Item | Value | Reason |
|---|---|---|
| Reference detections | FIRMS VIIRS 375 m, NOAA-20 + NOAA-21 (S-NPP only for dates before 2026-11-02), confidence ∈ {nominal, high} | S-NPP has ended [S48]. Low confidence is unreliable, especially in SAMA [S44] |
| Static-source mask | EOG flare sites [S55] + any ABI pixel with alerts on ≥10 separate days in the previous 12 months, buffered 2 km | Gas flares and industry. The FEDS static filter is a similar idea [S54] |
| Pixel-level time window | ABI frame within **±5 min** of VIIRS | [S12] |
| Pixel-level spatial tolerance | **3×3 ABI pixels** (≈6–12 km over Argentina) | [S12]. Larger windows inflate scores |
| Event clustering (alerts and reference) | link if ≤ **5 km** and ≤ **24 h** apart. An event ends after **72 h** with no new detection | FEDS uses 5 km in forest and 5 days [S54]. Shortened for an alert product |
| Event match radius *r* | **5 km** from any event pixel | ≈ 3×3 ABI pixels at mid-latitude [S12] |
| Event match time window | reference detection from **−8 h to +12 h** relative to the alert | [S9] uses −8/+2 h around first VIIRS. Extended to +12 h because VIIRS passes roughly twice a day (**INFERENCE**), so a fire that starts after the afternoon pass is next seen at night |
| Delayed confirmation | MapBiomas Fuego scar ≤ 2 km in the same/next month, or MCD64A1 within ±8 days | Section 4.3 |
| New-ignition rule for latency | no reference detection within 5 km in the previous 72 h | Section 5.4 |
| Latency metrics | median (minutes) of t(first alert) − t(first VIIRS); % of events alerted before first VIIRS; system latency p50/p95 | [S9] |
| Headline metrics | event-level precision, recall, F1; FP/day and FP/day/100k km²; pixel-level PR-AUC | Sections 5.1–5.3 |
| Baselines to report alongside | GOES FDC (categories processed + saturated; and + high), INPE GOES-19 hotspots | FDC categories as in [S9]. INPE [S50] |
| Test set | Held-out **time** (e.g., Aug–Oct 2026 season) and, if training elsewhere, held-out **region = Argentina**. Never split pixels from the same fire across train and test | Splits by fire/time in [S5][S9][S19] |
| Stratify results by | day/night, month, province/ecoregion, fire size (VIIRS pixel count) | FDC night recall ≈ 0.03 in [S9]. Detection probability depends on fire size [S52] |

**Acceptance targets for MVP v1 (RECOMMENDATION, modest on purpose):**
- The pipeline produces the full table above for a 30-day Argentine test window.
- Event-level precision ≥ 0.5 against VIIRS + delayed confirmation (at least half of the alerts are real).
- No worse than GOES FDC on event-level F1 over the same window. Beating FDC is a later milestone, as [S9] shows is possible.
- FP/day is reported. There is no fixed target until the first baseline run shows typical values.

---

## 6. Gaps and open questions

1. **SNMF historical fire database:** the page says it exists (dates, location, area, cause), but I found no download [S43]. **User action:** request it from SNMF or the provinces. This would allow ignition-time latency in Argentina.
2. **MapBiomas Fuego accuracy:** I did not find the accuracy figures for Argentina Col. 1 (separate "Análisis de precisión" page). Re-check after the 2026-12-11 launch [S38][S39].
3. **IDECOR export format:** viewer only, so far [S40].
4. **Hall et al. 2023** (GOES-16/17 and Himawari FDC validation, *IJRS* 44(10)) is a key validation paper. Its PDF did not render, so I cite none of its numbers.
5. **No GOES-over-South-America labeled set exists**, and SmokeViz-style analyst smoke labels do not exist for Argentina (INFERENCE from what I found).
6. Several pages could not be read (earthdata.nasa.gov FIRMS FAQ and the VIIRS user guide gave 403s; NOAA HMS gave a 403). The VIIRS confidence definitions above come from the Google Earth Engine catalog copy [S44].
7. TS-SatFire, Next Day Wildfire Spread (Kaggle) and the Pereira Drive folders could not be fully checked for current file sizes. The Drive folder lists its subfolders [S1].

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
