# W2: Satellite data sources for wildfire detection over Argentina

**Researcher:** W2 · **Status date:** 2026-12-09, revised 2026-12-11 (round 2, see [Revision log](#revision-log-round-2)) · Sources accessed 2026-12-09 unless marked otherwise (numbers in square brackets point to [Sources](#sources)).
**This file owns** (per [plan.md](plan.md) "Shared conventions"): satellite status, slots and retirements; pixel size and view angle over Argentina; the product-ID mapping (§1.1). Milestone names M1–M4 follow plan.md. FDC mask codes and thresholds are owned by [03](03_methods_classical.md); hosting and end-to-end latency by [07](07_architecture.md).
Related files: algorithms, thresholds and minimum detectable fire sizes in [03_methods_classical.md](03_methods_classical.md); ML papers in [04_methods_ml.md](04_methods_ml.md); labeled datasets in [05_datasets.md](05_datasets.md); Python libraries (satpy, goes2go, earthaccess, pystac…) in [06_open_source.md](06_open_source.md); pipeline and push-notification design in [07_architecture.md](07_architecture.md); Argentine agencies (CONAE, SNMF) in [08_regional_context.md](08_regional_context.md).

**Labels:** **[FACT]** stated by the cited source · **[CHECKED]** I verified it myself on 2026-12-09/10 (UTC) with an anonymous HTTP listing of a public bucket or server · **[INFERRED]** my own reasoning or calculation, reasoning given · **[UNVERIFIED]** seen only in a search snippet or on a page I could not open; treat with care.

---

## 0. TL;DR

1. **M1: start the alert MVP with NASA FIRMS (VIIRS on NOAA-20 + NOAA-21, 375 m)**: ready-made fire points as CSV through a free API key; FIRMS states global data are available "within 3 hours of satellite observation" [29] (provider statement, not measured by me). **M2: add the GOES-19 ABI L2 fire product (`ABI-L2-FDCF`) from AWS as the second source**: a fire mask for the whole of Argentina every 10 minutes, on a public bucket ~20 s after each scan ends, no account at all. These are the only two sources that are free, current, simple to parse and cover all of Argentina every day.
2. **Changes in 2025–2026 that older tutorials will get wrong:**
   - **GOES-East is GOES-19** (operational since 7 April 2025). GOES-16 distribution was switched off; the `noaa-goes16` fire data end on 2025-04-07 [CHECKED]. GOES-West is GOES-18.
   - **Suomi-NPP science data delivery ended 2 November 2026 at 15:40 UTC, permanently** [55] (13:00 UTC was the time planned in an earlier notice [19]; a NASA forum notice says 1 November [20]). S-NPP is being lowered for reentry through ~12 December 2026 [55]. The S-NPP fire product on AWS stops on 2026-11-02 [CHECKED]. FIRMS still lists `VIIRS_SNPP_NRT` as a source [31], but no new data should arrive. Use NOAA-20 and NOAA-21.
   - **Terra MODIS stopped collecting science data on 1 December 2026**; Terra is powered off in January 2027 [13]. **Aqua MODIS** still works but is drifting to later overpass times and was projected (December 2025) to end science in **September 2027** [14, 15]. Do not build anything new on MODIS.
   - **Sentinel-3C** launched on 15 September 2026 and will replace Sentinel-3A [38]. **Sentinel-2A**'s extra "extension campaign" runs until 31 December 2026 [41].
3. **Only GOES-East sees Argentina well from geostationary orbit.** From 75.2°W, Argentina is seen at 31–63° viewing angle: ~5 km² pixels in the north, ~10 km² in Tierra del Fuego [INFERRED, §2.2]. Meteosat/MTG (0°), Himawari (140.7°E) and GOES-West (137.2°W) see Argentina at >70° or not at all.
4. **Polar orbiters** (VIIRS, Sentinel-3 SLSTR, Sentinel-2, Landsat) see much smaller fires but only a few times per day (VIIRS, SLSTR) or every few days (Sentinel-2, Landsat). Use them to **confirm** GOES detections and to build **training labels**.
5. Every recommended source is free, needs at most a free account, and its **data license** allows commercial reuse (NOAA/NASA/USGS: no restrictions, attribution requested; Copernicus: free, full and open with a fixed attribution line). This is about the data, not the platforms: **Google Earth Engine's free tier is for noncommercial use**, so a later paid alert service would need to get the same NOAA data from AWS/GCP instead (EE platform terms and quotas: [07](07_architecture.md), [06](06_open_source.md)).

---

## 1. Beginner glossary (read once)

| Term | Plain-language meaning |
|---|---|
| **Band / channel** | A satellite imager takes many grey-scale images at once, each sensitive to a narrow slice of wavelengths. Each slice is a "band", identified by a number (GOES "band 7" = 3.9 µm). |
| **µm (micrometre)** | Wavelength unit. Visible light is 0.4–0.7 µm. Fire detection mainly uses **~3.7–4 µm (mid-wave infrared, MWIR)**, where flames glow extremely brightly, compared with **~11 µm (thermal infrared, TIR)**, where any warm surface glows. **Shortwave infrared (SWIR, 1.6–2.3 µm)** sees very hot flames by day at high resolution (Sentinel-2, Landsat). |
| **Brightness temperature (BT)** | The temperature a perfect emitter would need to produce the infrared signal measured in a pixel. A pixel containing a small fire has a much higher BT at 3.9 µm than at 11 µm; that difference is the core of almost every fire algorithm (details in [03](03_methods_classical.md)). |
| **Pixel size / spatial resolution** | Ground size of one pixel. A fire much smaller than a pixel can still be detected if it is hot enough, because it raises the pixel's average 3.9 µm signal. |
| **Revisit / temporal resolution** | How often the same spot is imaged: every 10 min (geostationary) to every 5–16 days (Sentinel-2, Landsat). |
| **Geostationary vs polar-orbiting** | A geostationary satellite stays ~35,786 km above one point on the equator and images the same hemisphere continuously (fast, coarse). A polar orbiter flies ~700–830 km up and passes over a place at roughly fixed local times (sharp, infrequent). |
| **Viewing (zenith) angle** | How far from straight-down the satellite looks at a place. Larger angle → stretched, larger pixels → small fires harder to see. |
| **Swath** | Width of the strip a polar orbiter images in one pass. |
| **L1b / L2 / L3** | Processing levels. **L1b** = calibrated measurements per band (the "raw images"). **L2** = a derived product per pixel, e.g. a fire mask. **L3** = gridded and/or combined over time. For the MVP use **L2 fire products**; for your own detector later use **L1b**. |
| **Latency** | Time from the satellite seeing the scene to the file being downloadable. |
| **NRT / RT / URT** | NASA terms: near-real-time (≤3 h), real-time (20–30 min), ultra-real-time (<60 s). RT and URT come from US direct-broadcast antennas and **do not cover Argentina** [31, 35]. |
| **NetCDF / HDF4 / HDF5** | Self-describing scientific file formats that hold several arrays (bands, masks, latitude/longitude) plus metadata. GOES and NOAA VIIRS products are NetCDF-4; MODIS is HDF4 [17]; NASA VIIRS fire is HDF-EOS5 [22]. Python reads them with `xarray`/`netCDF4`/`h5py` ([06](06_open_source.md)). |
| **GeoTIFF / COG** | An image file with map coordinates embedded. A Cloud-Optimised GeoTIFF (COG) can be read partially over HTTP, which helps with 8 GB of RAM. |
| **FRP (fire radiative power)** | Power radiated by the fire in megawatts (MW), estimated from the 3.9 µm signal. A proxy for fire intensity. |
| **Operational production vs Provisional/Full maturity** | Two different things. *Operational* = the satellite is NOAA's official GOES-East and its products flow to users routinely (GOES-19: declared 4 Apr 2025 [3], operational data from 7 Apr 2025 [8]). *Maturity* (Beta → Provisional → Full) = how far the product's **validation** has got. GOES-19's fire product reached **Provisional** maturity on 5 Mar 2025 [56]; GOES-18's reached **Full** on 4 Jan 2025 [7]. So GOES-19 fire data are operational but still Provisional. |

### 1.1 Product-ID mapping (the names other files should use)

Different agencies give the same fire data different names. Other files link here instead of repeating this.

**GOES fire product, one name:** use **`ABI-L2-FDCF`** ("GOES FDC, full disk"). Aliases that mean the same product: FDC, FDCA, FHS, "Fire/Hot Spot Characterization" [7], "Fire Detection and Characterization" (title of the GOES-19 ReadMe [56]), "ABI L2 Fire product". Siblings: `ABI-L2-FDCC` (CONUS, US only), `ABI-L2-FDCM` (files `FDCM1`/`FDCM2`, mesoscale boxes) [CHECKED, 4]. Earth Engine: `NOAA/GOES/19/FDCF` [8]. File names: `OR_ABI-L2-FDCF-M6_G19_s…_e…_c….nc` [CHECKED, 4]. INPE labels the same detections `GOES-19` [CHECKED, 60].

**Polar-orbiting fire products, by satellite** (FIRMS = API `SOURCE` name [31]; CSV = FIRMS key-free regional file and its `satellite` column [CHECKED, 59]; NASA = LANCE NRT and science products; NOAA = Enterprise fire EDR on AWS [25, 26]):

| Satellite (other name) | FIRMS API `SOURCE` | FIRMS regional CSV (`satellite` value) | NASA NRT product | NASA science product | NOAA product on AWS | INPE `satelite` value [60] | Status Dec 2026 |
|---|---|---|---|---|---|---|---|
| **NOAA-21** (JPSS-2) | `VIIRS_NOAA21_NRT` | `noaa-21-viirs-c2/csv/J2_VIIRS_C2_<Region>_24h.csv` (`N21`) | `VJ214IMGTDL_NRT` [UNVERIFIED: catalogue snippet] | `VJ214IMG` (375 m), `VJ214` (750 m) [23] | `VIIRS_EFIRE_VIIRSI_EDR` in `noaa-nesdis-n21-pds` | `NOAA-21` | **primary** [55] |
| **NOAA-20** (JPSS-1) | `VIIRS_NOAA20_NRT` | `noaa-20-viirs-c2/csv/J1_VIIRS_C2_<Region>_24h.csv` (`N20`) | `VJ114IMGTDL_NRT` [28] | `VJ114IMG`, `VJ114` [22] | `VIIRS_EFIRE_VIIRSI_EDR` in `noaa-nesdis-n20-pds` | `NOAA-20` | **secondary** [55] |
| Suomi-NPP | `VIIRS_SNPP_NRT`, `VIIRS_SNPP_SP` | — (not checked) | `VNP14IMGTDL_NRT` (name by analogy) | `VNP14IMG`, `VNP14` [22] | same folder in `noaa-nesdis-snpp-pds` (ends 2026-11-02) [CHECKED, 27] | — | **ended 2 Nov 2026**; archive only |
| Aqua (MODIS) | `MODIS_NRT`, `MODIS_SP` | — | `MCD14DL` (NRT text, link on [29]) | `MYD14` [17]; archive `MCD14ML` [17] | — | `AQUA_M-T`, `AQUA_M-M` | until ~Sep 2027 [14] |
| Terra (MODIS) | inside `MODIS_*` | — | — | `MOD14` [17] | — | — | **ended 1 Dec 2026** [13] |

Earth Engine copy of NOAA-20 NRT: `NASA/LANCE/NOAA20_VIIRS/C2` [28]. Names in this table are the ones Phase 2 should use.

---

## 2. Geostationary satellites

### 2.1 Who is where (verified December 2026)

| Slot | Satellite (imager) | Longitude | Status Dec 2026 | Useful for Argentina? |
|---|---|---|---|---|
| GOES-East | **GOES-19** (ABI) | 75.2°W | Operational East [1]; operational data production since 7 Apr 2025 [8] | **Yes (31–63° view angle)** |
| GOES-West | **GOES-18** (ABI) | 137.2°W | Operational West [1] | No (80–85° view angle) [INFERRED, §2.2] |
| Backups | GOES-16, GOES-17 | storage (GOES-16 "will drift to the storage location at 104.7°W" [3]) | On-orbit backups [1]; GOES-16 data distribution turned off after the GOES-19 switch [3] | — |
| 0° | Meteosat-12 (MTG-I1, FCI) + Meteosat SEVIRI | 0° | Meteosat-12 fully operational since 4 Dec 2024 [10] | No (71–86° view angle) [INFERRED] |
| 140.7°E | Himawari-9 (AHI) | 140.7°E | — | No: Argentina is ~146° of longitude away, beyond the visible disk [INFERRED, geometry] |
| South America own GEO imager | none | — | Neither INPE nor CONAE operates a geostationary imager [INFERRED: none found; see [08](08_regional_context.md)] | — |

**Deprecation flags**
- `noaa-goes16` fire data (`ABI-L2-FDCF`) stop at day-of-year 097 of 2025 = **7 April 2025** [CHECKED, 5]. Any tutorial that uses GOES-16 for "live" data is out of date; use `noaa-goes19`.
- The AWS registry text says the switch was planned for **4 April** 2025 [3]; Earth Engine says operational GOES-19 production began **7 April** 2025 [8], which matches the bucket contents [CHECKED]. Use 7 April 2025.
- NOAA's GeoXO series will eventually follow GOES-R; the NESDIS page lists it only as a future programme [1]. No impact for this project.

### 2.2 GOES-19 ABI — the main real-time source for Argentina

**Bands.** ABI has 16 bands [2]. The fire-relevant ones:

| ABI band | Central λ | Type / NOAA nickname | Best resolution | Use for fire |
|---|---|---|---|---|
| 2 | 0.64 µm | Visible "red" | 0.5 km | smoke, daytime cloud test |
| 3 | 0.86 µm | Near-IR "veggie" | 1 km | burn scars (day) |
| 5 | 1.6 µm | SWIR "snow/ice" | 1 km | hot flames (day) |
| 6 | 2.2 µm | SWIR "cloud particle size" | 2 km | very hot fires (day) |
| **7** | **3.9 µm** | **MWIR "shortwave window"** | **2 km** | **core fire band** |
| 13 | 10.3 µm | TIR "clean longwave window" | 2 km | background temperature |
| **14** | **11.2 µm** | **TIR "longwave window"** | **2 km** | **core fire band (BT7 − BT14)** |
| 15 | 12.3 µm | TIR "dirty longwave window" | 2 km | cloud screening |

**Scan schedule (Mode 6).** Full Disk (the whole visible hemisphere, all of Argentina included) every **10 min**; CONUS every 5 min (US only); two 1000 × 1000 km **mesoscale** boxes every 60 s, placed on demand [2]. For Argentina assume **one image every 10 min**; a mesoscale box over Argentina is occasional and cannot be relied on [INFERRED].

**Pixel size over Argentina [INFERRED, my calculation].** Standard geostationary geometry (satellite at 35,786 km over 75.2°W, WGS84 ellipsoid): the 2 km nadir infrared pixel is roughly 2 km × (range factor) in one direction and 2 km × (range factor) / cos(viewing angle) in the other.

| Place | Lat | View angle from GOES-19 | Approx. IR pixel | Area |
|---|---|---|---|---|
| Salta | 24.8°S | 31° | 2.0 × 2.4 km | ~5 km² |
| Córdoba | 31.4°S | 39° | 2.1 × 2.6 km | ~5.5 km² |
| Buenos Aires / La Pampa | 34.6–36.6°S | 44° | 2.1 × 2.9 km | ~6 km² |
| Bariloche | 41.1°S | 48° | 2.1 × 3.1 km | ~6.6 km² |
| Río Gallegos | 51.6°S | 59° | 2.2 × 4.2 km | ~9 km² |
| Ushuaia | 54.8°S | 63° | 2.2 × 4.7 km | ~10 km² |
| *Same sites from Meteosat (0°)* | | *71–86°* | *up to 2.3 × 36 km* | *15–84 km²* |
| *Córdoba / Bariloche from GOES-West* | | *84° / 81°* | *2.3 × 23 / 2.3 × 14 km* | *52 / 32 km²* |

Cross-check: NOAA/CIMSS Next-Generation Fire System alerts for US fires seen by GOES-East at the same longitude list "total pixel area" of 5.3–5.5 km² at 37–38° viewing angle and 6.7 km² at 48° [9], close to my numbers (CIMSS areas at >60° are larger, probably because they can sum several pixels). Consequence: GOES is good for northern and central Argentina and degrades in southern Patagonia, where a fire must radiate roughly twice as much to fill the same fraction of a pixel as in Salta [INFERRED: pixel area ratio ~10/5]. Minimum detectable fire sizes are covered in [03](03_methods_classical.md).

**Access — no account [3, CHECKED].**
- AWS bucket `s3://noaa-goes19/` (region `us-east-1`), anonymous (`--no-sign-request`); plain HTTPS listing works at `https://noaa-goes19.s3.amazonaws.com/`.
- Push notifications: SNS topic `arn:aws:sns:us-east-1:123901341784:NewGOES19Object` (Lambda/SQS subscribers) [3] — relevant to [07](07_architecture.md).
- Key pattern: `ABI-L2-FDCF/<YYYY>/<DOY>/<HH>/OR_ABI-L2-FDCF-M6_G19_s<start>_e<end>_c<created>.nc` (DOY = day of year; times UTC as `YYYYDDDHHMMSSs`) [CHECKED].
- **Google Cloud mirror** `gcp-public-data-goes-19` has the same files and paths (verified: `ABI-L2-FDCF/2026/343/...` listed anonymously) [CHECKED, 6].
- **Earth Engine:** `NOAA/GOES/19/FDCF` (fire, full disk, 2 km, 10 min) [8]; GOES-18/16 equivalents exist. EE ingestion lags: when I looked (~00:00 UTC on 10 Dec) the catalog showed data up to 19:20 UTC on 9 Dec [CHECKED via 8; one observation only].

**License.** "NOAA data … is open to the public and can be used as desired"; attribution requested, no implied NOAA endorsement, modified data must not be presented as original [3]. Earth Engine states NOAA data are not subject to copyright [8]. Personal and commercial use are allowed.

**Latency [CHECKED, 4].** On 2026-12-09 the full-disk fire file for the scan 23:30:20–23:39:51 UTC was created at 23:39:58 and appeared on S3 at 23:40:17 UTC; at 00:05:57 UTC the 23:50 scan's file was already listed. So **≈20 s after scan end, ≈10 min after scan start**. A given Argentine pixel is scanned somewhere inside that 10-min sweep, so **capture-to-file is ≤ ~10 min**, plus your polling interval.

**Products and sizes on `noaa-goes19` [CHECKED, files of 2026-12-08 15:00–16:00 UTC].**

| Prefix | Content | Size per file | Files/day | Download/day |
|---|---|---|---|---|
| `ABI-L2-FDCF` | **Fire/Hot Spot Characterization, Full Disk** | ~1.9 MB | 144 | **~275 MB** |
| `ABI-L2-FDCM` | Fire, mesoscale (`FDCM1`, `FDCM2`) | small | 1440 per box | only if a box is over Argentina |
| `ABI-L2-FDCC` | Fire, CONUS | — | — | US only |
| `ABI-L1b-RadF` C07 | band 7 (3.9 µm) radiances | ~23 MB | 144 | ~3.3 GB |
| `ABI-L1b-RadF` C14 | band 14 (11.2 µm) | ~26 MB | 144 | ~3.8 GB |
| `ABI-L1b-RadF` C06 | band 6 (2.2 µm) | ~19 MB | 144 | ~2.8 GB |
| `ABI-L1b-RadF` C02 | band 2 (0.64 µm, 0.5 km) | ~420 MB | 144 | ~60 GB |

The bucket also holds `ABI-L2-ACMF` (cloud mask), `ABI-L2-LSTF` (land surface temperature), `ABI-L2-ADPF` (aerosol/smoke detection) and `ABI-L2-CMIPF`/`MCMIPF` (ready-made brightness temperatures for all bands) — useful extra features later [CHECKED, top-level listing].

**Argentina crop [INFERRED, my calculation; inputs CHECKED].** Argentina's bounding box (~21.8–55.1°S, 53.6–73.6°W) is a window of about **1,010 columns × 1,255 rows** on the 2 km full-disk grid, i.e. **~4.3% of the 5,424 × 5,424 pixels** (columns ≈ 2,753–3,762, rows ≈ 3,857–5,112, counted from 0 at the top-left). Method: the standard GOES fixed-grid projection, with the constants read from the projection attributes of a real GOES-19 FDCF file (`s20263440400205`): semi-major axis 6,378,137 m, semi-minor axis 6,356,752.31414 m, perspective-point height 35,786,023 m, projection origin −75.0°, x/y scale ±5.6 × 10⁻⁵ rad and offsets ∓0.151844 rad [CHECKED, 4]. The judge's independent calculation gave the same window (round 1, C14). The box also contains parts of Chile, Bolivia, Paraguay, Uruguay and Brazil, so Argentina itself is fewer pixels. Files are whole NetCDF objects, so the simplest route is to download the full disk and crop in memory (partial-read options are for [07](07_architecture.md)):
- **Fire product only:** ~275 MB/day downloaded, a few MB/day kept. Each 1.9 MB file opens easily in 8 GB RAM.
- **Own detector on L1b bands 7 + 14 (+6 by day):** ~7–10 GB/day downloaded (~210–300 GB/month), ~0.3–0.4 GB/day kept after cropping to the ~4.3% window (see §6 Step 3 for why to sample days instead). One full-disk 2 km band is 5424 × 5424 ≈ 29 M pixels (~120 MB as float32): fine one band at a time.

**What is inside the fire file and how to read the mask [7, 8].**
- Variables: **Mask**, **Power** (FRP, MW), **Temp** (fire temperature, K), **Area** (fire area, m²), **DQF** (data quality flag).
- Mask codes: 10 processed fire, 11 saturated, 12 cloud-contaminated, 13 high probability, 14 medium, 15 low. **30–35 = the same classes "temporally filtered"**, i.e. a fire was also seen within ±1 pixel in the last 12 h [7, 56]. Which codes to alert on is owned by [03](03_methods_classical.md) (summary: NOAA recommends **10, 11, 30, 31** for users with low tolerance for false alarms [7]).
- **GOES-19 caveat [56]:** the GOES-19 ReadMe says the temporal filtering "is not functioning as designed and only considers the fire pixels of each scan mode separately", so codes 30–35 "should be treated the same as other fire pixels". In practice, for GOES-19 a code 30/31 does not by itself prove the fire was seen before; keep your own persistence check (rule owned by [07](07_architecture.md) §1.4).
- Known issues that matter for Argentina. The GOES-18 ReadMe [7] lists two **separate** gap problems: (a) blocks are missing because processing takes too long where large areas have band 7 − band 14 differences > 10 K, "most often observed in South America" (its item 6); (b) random rectangular gaps caused by upstream L1b problems (its item 7; also item 1 in the GOES-19 ReadMe [56]). Other issues [7, 56]: false alarms from water clouds, "usually … at higher latitudes" (Patagonia) and at high solar zenith angles; surface heterogeneity (bare ground next to vegetation, power-plant cooling lakes, urban areas, coastlines), recurring in the same places; band 7/14 co-registration errors that make false alarms follow geographic features by day; locations **not terrain-corrected**, so Andean fires appear offset.
- Maturity: GOES-18 fire product reached **Full Validation** on 4 Jan 2025 [7]. **GOES-19 reached Provisional maturity on 5 Mar 2025** (ReadMe dated 6 Mar 2025, the newest GOES-19 fire ReadMe I found) [56]. NOAA's rule is Full maturity after ~2 years of provisional/operational use with no major anomalies [7], so GOES-19 should reach Full around 2027 [INFERRED]. See the glossary for "Provisional" vs "operational".

**Verdict.** Best latency of any free source for Argentina, no account, small files. Weaknesses: coarse pixels (misses small fires), more false alarms than VIIRS, data gaps and offsets over Patagonia and the Andes.

### 2.3 GOES-18 (GOES-West)

Same instrument and products; bucket `noaa-goes18` (FDCF files ~1.2 MB, updating normally on 2026-12-08 [CHECKED]); SNS topic `NewGOES18Object` [3]. Argentina lies at 80–85° viewing angle (pixels 30–50 km²) [INFERRED, §2.2]. **Not useful for Argentina.**

### 2.4 Meteosat Third Generation (EUMETSAT) and LSA SAF FRP

- **Meteosat-12** (formerly MTG-I1), Flexible Combined Imager (FCI), full disk every 10 min, operational since 4 Dec 2024 [10].
- **LSA SAF fire products** (EUMETSAT Satellite Application Facility, Portugal) [11, 12]:
  - `MTFRPPIXEL` [LSA-509], FCI/MTG, 1 km, every 10 min, timeliness up to 45 min (typically ~20 min), status **Demonstration** ("operational availability is not fully guaranteed"), archive from 1 Jan 2025 [11, 12].
  - `FRPPixel` [LSA-502], SEVIRI/MSG, 3 km, 15 min, **Operational**; `FDeM` [LSA-501] **discontinued**; `FRPGrid` [LSA-503] **suspended** [12].
  - Listed coverage "Europe, Africa, South America" [12], but for Argentina this is the far edge of the disk (71–86° viewing angle, pixels 15–80 km² for the 2 km channels) [INFERRED, §2.2]. Fine for eastern Brazil, **not usable for Argentina**.
  - Access requires free LSA SAF registration; license **CC BY 4.0** [12].
- FIRMS also shows Meteosat FRP-PIXEL detections in its provisional geostationary map layer [34].

### 2.5 Himawari-9 (JMA) and others

Himawari's AHI fire products (e.g. JAXA wildfire product, FRP-PIXEL in FIRMS [34]) cover Asia–Oceania. Argentina is not in view [INFERRED, geometry]. The same applies to China's Fengyun-4 and Korea's GK-2A. **Skip.**

---

## 3. Polar-orbiting satellites

### 3.1 VIIRS on NOAA-20 and NOAA-21 (and the end of Suomi-NPP)

**Status.** NOAA tells users to switch to **NOAA-21 (primary) and NOAA-20 (secondary)**. S-NPP delivery ended on **2 Nov 2026 at 15:40 UTC** ("took effect today at 15:40 UTC", NOAA Update #4, issued 18:00 UTC), and the outage is "Permanent"; 13:00 UTC was the time planned in Update #2 and was moved in Updates #3/#4 [55]. The cessation covers VIIRS and direct broadcast [19, 55]. From 1 Dec 2026 S-NPP is lowered in steps until about 12 Dec for reentry over the South Pacific [55]. A NASA/LP DAAC forum notice gives 1 Nov 2026 13:00 UTC and says existing S-NPP collections stay in the LAADS archive for now; NASA notes the three VIIRS units pass within ~50 min of each other, so losing S-NPP "is expected to have little effect on daily coverage" [20]. On AWS the S-NPP fire folder ends at `2026/11/02` while NOAA-21 is current to the hour [CHECKED, 26, 27].

**Bands used for fire [21, 22].**

| VIIRS band | Centre λ | Nadir / edge-of-scan resolution | Role |
|---|---|---|---|
| I1 | 0.64 µm | 0.375 km (table rounds to 0.4) / 0.8 km | daytime reflectance tests |
| I3 | 1.61 µm | 0.375 / 0.8 km | daytime SWIR |
| **I4** | **3.74 µm** (3.55–3.93) | **0.375 / 0.8 km** | **core MWIR fire band** (saturates on big fires) |
| **I5** | **11.45 µm** (10.5–12.4) | **0.375 / 0.8 km** | **core TIR fire band** |
| M11 | 2.25 µm | 0.75 / 1.6 km | daytime SWIR |
| **M13** | **4.05 µm** | 0.75 / 1.6 km | dual-gain MWIR, used for FRP and to fill I4 saturation |
| M15 | 10.76 µm | 0.75 / 1.6 km | TIR |
| M16 | 12.01 µm | 0.75 / 1.6 km | TIR |

NASA's 375 m product uses I1–I5 plus M13; the 750 m product uses M5, M7, M11, M13, M15, M16 [22].

**Coverage of Argentina [INFERRED].** Each satellite flies a sun-synchronous afternoon orbit (~13:30 local crossing) and a night pass (~01:30); with a ~3,000 km swath (NASA's 375 m user guide gives ~3,060 km [UNVERIFIED: guide is on earthdata.nasa.gov, which returned HTTP 403 to my fetches]) each satellite sees all of Argentina about twice per day. NOAA-20 + NOAA-21 together → **~4 looks per day**, clustered around early afternoon and around 1–2 am local, with ~50 min between the two satellites [20]. Pixels grow from 375 m at nadir to ~800 m at the swath edge [21].

**Fire products.**

| Product | Producer | Res. | Granule | Format | Where |
|---|---|---|---|---|---|
| `VJ114IMG` (NOAA-20), `VJ214IMG` (NOAA-21), `VNP14IMG` (S-NPP, ended) | NASA Land SIPS, Collection 2 (`.002`) | 375 m | 6 min | HDF-EOS5 / NetCDF-4 | LAADS DAAC, Earthdata (free Earthdata Login) [22, 23] |
| `VJ114`, `VNP14` | NASA | 750 m | 6 min | same | same [22] |
| `*_NRT` versions (e.g. `VJ114IMGTDL_NRT`; see §1.1) | NASA LANCE | 375/750 m | 6 min | same | LANCE, "within 3 hours" [29] |
| **FIRMS points** `VIIRS_NOAA20_NRT`, `VIIRS_NOAA21_NRT` | NASA FIRMS | 375 m | per detection | **CSV / SHP / KML / JSON** | FIRMS API (§4.1) [31] |
| `EFIRE-VIIRSI` (NOAA Enterprise I-band active fire EDR, v1r3) | NOAA NESDIS | 375 m | ~85 s | NetCDF-4 | AWS `noaa-nesdis-n21-pds/VIIRS_EFIRE_VIIRSI_EDR/YYYY/MM/DD/`, `noaa-nesdis-n20-pds/...` [CHECKED, 25] |
| M-band active fire (NOAA, 750 m, operational in NDE since 15 Mar 2016) | NOAA | 750 m | swath | NetCDF | NOAA CLASS [24] |
| `NASA/LANCE/NOAA20_VIIRS/C2` | Earth Engine (from FIRMS) | 375 m raster | daily | EE image | data 2023-10-08 → 2026-12-08 when checked; bands `Bright_ti4`, `Bright_ti5`, `frp`, `confidence`, `DayNight` [28]. No NOAA-21 collection found. |

**NOAA's own VIIRS fire files on AWS [CHECKED, 25].** Bucket `noaa-nesdis-n21-pds` (and `-n20-`, `-snpp-`), region `us-east-1`, anonymous; SNS topic `arn:aws:sns:us-east-1:709902155096:NewNOAA21Object`. On 2026-12-09 there were ~1,000 fire granules for the day, 0.5–1.4 MB each; the granule observed 23:36:10–23:37:33 UTC was on S3 at 23:53:45 UTC → **~15–20 min latency**, much faster than FIRMS NRT. **Archive retention:** since 14 Sep 2026 "a subset" of JPSS products on AWS has a 90-day rolling retention, but the registry explicitly **exempts the fire product `VIIRS_EFIRE_VIIRSI_EDR`** and the VIIRS I1–I5 SDRs (plus `VIIRS-IMG-GEO-TC`, DNB, ATMS and CrIS SDRs), which are "provided continually"; the registry does not name the products that *are* subject to the 90-day rule, and says the exempt list "may change over time" [25, re-read 2026-12-11]. So the fire EDR and the I-band inputs for your own detector stay available. NOAA STAR labels its fire pages "experimental use only" [24].

**Volumes [INFERRED].** FIRMS CSV for Argentina: from a few KB to ~1 MB per day even in peak season (one ~150-byte row per fire pixel). NOAA EFIRE: ~1 GB/day globally; an Argentina subset is ~15–30 granules/day ≈ 20–40 MB/day. L1b I4+I5 swaths for Argentina would be a few GB/day — only needed for your own detector.

**License.** NOAA (via NODD): open, attribution requested [25]. NASA LANCE/FIRMS: open; follow LANCE citation/disclaimer guidance when redistributing [28].

### 3.2 MODIS on Terra and Aqua (being retired)

- **Terra:** science data collection stopped **1 Dec 2026**; orbit lowered and spacecraft powered off **January 2027**; reasons: aging systems and drifting orbit [13]. Terra stopped inclination manoeuvres in 2020; by fall 2022 its equator crossing had moved from 10:30 to 10:15 [14].
- **Aqua:** still active; MODIS still collecting; free-drifting since its last drag-makeup manoeuvre in December 2021 and moving to **later** crossing times; 2026 Senior Review recommended operations into FY27 [15]. A December 2025 NASA article projected Aqua end-of-science in **September 2027** [14]. LAADS says both are drifting and that NASA plans to stop MODIS science data collection after operations end [16].
- **Product:** `MOD14` (Terra) / `MYD14` (Aqua), Collection 6.1, 1 km, 5-min swath granules of ~2340 × 2030 km, **HDF4**; fire classes 7/8/9 = low/nominal/high confidence; 3.9 µm from band 21 (low gain) or band 22 (high gain), 11 µm from band 31 [17]; the products are "primarily derived from MODIS 4- and 11-micrometer radiances", and Terra + Aqua together gave ~4 observations/day at mid-latitudes while both were alive [18]. MODIS routinely detects fires of ~1000 m², flaming fires ~100 m² under very good conditions [17]. NRT via LANCE/FIRMS (`MODIS_NRT`, `MODIS_SP`) [31]; archive `MCD14ML` monthly text files [17].
- **Recommendation:** use the MODIS archive (2000–2026) only as **historical labels** (see [05](05_datasets.md)). Do not plan an alert pipeline around `MODIS_NRT`: after Terra's end it carries Aqua only, at drifting times, until ~2027.

### 3.3 Sentinel-3 SLSTR (Copernicus / EUMETSAT)

- **Satellites:** Sentinel-3A and 3B; **Sentinel-3C launched 15 Sep 2026** (Vega-C VV30) and will later take Sentinel-3A's place; EUMETSAT operates it once operational [38].
- **Bands [37]:** S7 3.742 µm (1 km), S8 10.854 µm (1 km), S9 12.02 µm (1 km); **F1** (3.742 µm) and **F2** (10.854 µm) are fire channels with extended dynamic range (F1 used where S7 saturates above 311 K); S5/S6 SWIR (1.6/2.25 µm, 500 m).
- **Fire product `SL_2_FRP`:** fire detections and FRP on the 1 km grid, plus a SWIR-based file on the 500 m grid (SWIR detection at night only); global, land and water; **NRT version produced by EUMETSAT, delivered < 3 h after acquisition**; NTC version by ESA; NetCDF files (`FRP_in.nc`, …) [37]. A EUMETSAT notice describes the NRT FRP as "preliminary operational" and mostly a night-time product [UNVERIFIED: notice PDF returned 404].
- **Access:** Copernicus Data Space Ecosystem (free account; free tier 4 concurrent downloads, 20 MB/s, 12 TB per rolling 30 days; Sentinel Hub 10,000 processing units/month) [43]; EUMETSAT Data Store (free account). **License:** free, full and open; credit "Copernicus Sentinel data [Year]" or "Contains modified Copernicus Sentinel data [Year]" [44].
- **Orbit and revisit [57]:** sun-synchronous, 814.5 km, descending equator crossing at **10:00 mean local solar time** (so a ~10:00 day pass and a ~22:00 night pass); SLSTR nadir swath ~1,400 km (oblique ~740 km); revisit at the equator 1.9 days with one satellite and **0.9 days with two** (3A + 3B). At Argentine latitudes swaths overlap more, so expect roughly one look per day from the pair, day or night [INFERRED from [57]].
- **Use here:** a third independent fire source at ~1 km with a mid-morning and late-evening overpass, complementing VIIRS's ~13:30/01:30. Useful for cross-confirmation and labels, not first priority.

### 3.4 Sentinel-2 MSI (Copernicus)

- **Constellation:** Sentinel-2B and 2C are the nominal pair (5-day revisit with two satellites, 10 days each); Sentinel-2A flies an extension campaign until **31 Dec 2026** [39, 41]. Swath 290 km [39].
- **Fire-relevant bands [39]:** B8A 865 nm, **B11 ~1.61 µm**, **B12 ~2.19 µm**, all 20 m. No MWIR/TIR band, so it sees only very hot, flaming fronts in **daytime** — but at 20 m, much smaller fires than any thermal sensor (methods in [03](03_methods_classical.md), [04](04_methods_ml.md)).
- **Products:** L1C/L2A tiles of 110 × 110 km, SAFE format with JPEG2000 images [40].
- **Access:** Copernicus Data Space (free account) [43]; **AWS `sentinel-cogs`** (L2A as COGs, us-west-2, no account, STAC at `https://earth-search.aws.element84.com/v1`, collection `sentinel-2-l2a`; usually added "within few hours" of Copernicus publication) [42]; Earth Engine.
- **Latency:** hours. I found no official committed timeliness figure for 2026 [INFERRED: typically same day].
- **Volume [INFERRED]:** Argentina ≈ 300 tiles; with a 5-day revisit ≈ 60 tiles/day. One 20 m band per tile is 5490 × 5490 pixels (~60 MB uncompressed). Read only B11/B12/B8A windows from COGs.
- **Use here:** not for alerts (5-day revisit, daytime only, cloud). Good for **segmentation training data** and for verifying fires later.

### 3.5 Landsat 8 and 9 (USGS/NASA) and Landsat Next/10

- **Landsat 9** (launched 2021, 705 km, 16-day repeat, ~10:12 crossing) flies 8 days offset from **Landsat 8** → **8-day combined revisit** [45]. Bands: 6 (SWIR1 1.57–1.65 µm, 30 m), 7 (SWIR2 2.11–2.29 µm, 30 m), 10/11 (TIR 10.6–11.19 / 11.5–12.51 µm, 100 m) [45].
- **FIRMS Landsat fire points (`LANDSAT_NRT`) are "US/Canada only"** [31] — not available for Argentina.
- **Latency:** USGS says Level-1 products are available "4 to 6 hours after acquisition" for Landsat 8 and 9 (Real-Time tier; reprocessed into Tier 1/2 after 3–10 days) [58]. Same figure as [07](07_architecture.md).
- **Access:** USGS EarthExplorer (free account; data free, no restrictions, credit requested [46]); AWS `usgs-landsat` is **Requester Pays** (you pay AWS transfer; us-west-2) [46] — avoid on a zero budget; Earth Engine and Microsoft Planetary Computer have free copies (not verified this session; see [06](06_open_source.md)).
- **Future:** "Landsat Next" was restructured; NASA released a **Landsat 10** spacecraft RFP on 14 July 2026 with launch readiness **no later than December 2031** and award expected 30 Dec 2026 [47]. Nothing new before ~2032.
- **Use here:** like Sentinel-2: training labels and validation, not alerts.

### 3.6 New fire-focused constellations (commercial / philanthropic)

| | **FireSat** (Earth Fire Alliance, Google Research, Muon Space) | **OroraTech** (Germany) |
|---|---|---|
| Status Dec 2026 | Protoflight launched 14 Mar 2025; **first 3 operational satellites launched (announced 7 Jul 2026)**, commissioning, ≥2×/day revisit; hourly global revisit targeted by 2029 [48]; full constellation to give updates "every 20 minutes or less" [49] | 8-satellite OTC-P1 operational since Q1 2026 (to Q1 2029) plus older F002 (ends Q4 2026); up to 2×/day revisit in 2026; 100–200 satellites planned by 2030 [51] |
| Sensor | 6-channel multispectral IR; designed to detect fires "as small as 5 × 5 m" [48, 49] | SAFIRE: MWIR 3.4–4.2 µm, LWIR 10.4–12.5 µm, ~200 m GSD, 2 × ~210 km swath per satellite [51] |
| Products / latency | not published | L2 NRT active fire **< 1 h** median; L1C < 9 h; LST [51] |
| Access for an individual in Argentina | **Unknown.** EFA aims to make fire data "globally accessible" [50]; Google says data "will also be available to scientists" [49]. No public terms found. | Commercial subscription; via NASA CSDA only for US-government-linked users under EULA, all requests approved by NASA [51]. Not free for you. |
| Verdict | Watch for an open-data or early-adopter programme in 2027 ([08](08_regional_context.md) for local partners) | Out of budget; relevant as a competitor/benchmark |

---

## 4. Ready-made fire products (the MVP shortcut)

### 4.1 NASA FIRMS

- **What:** fire points (lat, lon, time, brightness temperatures, FRP, confidence, day/night) from MODIS and VIIRS, plus maps [29, 30].
- **Sources in the API (`SOURCE` values)** [31]: `VIIRS_NOAA21_NRT`, `VIIRS_NOAA20_NRT`, `VIIRS_SNPP_NRT` (**no new data after 2 Nov 2026**), `MODIS_NRT` (**Aqua only after 1 Dec 2026**), standard-processing `*_SP` versions for history, and `LANDSAT_NRT` (US/Canada only).
- **Endpoint** [31]: `https://firms.modaps.eosdis.nasa.gov/api/area/csv/[MAP_KEY]/[SOURCE]/[west,south,east,north]/[DAY_RANGE]` with optional `/[YYYY-MM-DD]`; `DAY_RANGE` 1–5. Argentina box ≈ `-73.6,-55.1,-53.6,-21.8` [INFERRED from Argentina's extent]. The `country` and `countries` endpoints were marked "currently unavailable" on 2026-12-09 [30] — use the bounding box.
- **MAP_KEY:** free, by e-mail; **5,000 transactions per 10 minutes**; multi-day requests count as several transactions; higher limits on request [32]. Polling every 5–10 minutes uses a tiny fraction of the limit [INFERRED].
- **Key-free regional files (simplest v0 / M1 test) [CHECKED, 59]:** `https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-21-viirs-c2/csv/J2_VIIRS_C2_South_America_24h.csv` and `.../noaa-20-viirs-c2/csv/J1_VIIRS_C2_South_America_24h.csv` download with no MAP_KEY. On 2026-12-11 05:31 UTC they were ~0.6 MB each (~7,300–7,700 rows for South America), columns `latitude,longitude,bright_ti4,scan,track,acq_date,acq_time,satellite,confidence,version,bright_ti5,frp,daynight`, `version` = `2.0NRT`; ~170 rows per satellite fell inside the Argentina bounding box (December, a low season). HTTP `Last-Modified` was 04:41–04:43 UTC; the rows actually spanned ~40 h (03:04 UTC on 9 Dec to 19:27 UTC on 10 Dec), so "24h" is approximate. **Refresh cadence is not stated** on any page I could open; poll the `Last-Modified` header.
- **Latency for Argentina:** NRT. The FIRMS home page (re-read 2026-12-11) states "Globally these data are available within 3 hours of satellite observation" [29]; the 2022 LANCE one-pager says the same [36]. Label: **provider statement, not measured** (same label as [07](07_architecture.md)). The FIRMS FAQ and LANCE pages on earthdata.nasa.gov still return HTTP 403 to my fetches. Indirect evidence: INPE's 10-min feed publishes NOAA-20/21 points 2.3–3.8 h after observation (§4.6), consistent with a ~3 h NRT chain [INFERRED]. RT (20–30 min) and URT (<60 s) come from US antennas (Wisconsin, Virginia, Puerto Rico, Hawaii, California) and do not cover Argentina [35]; RT/URT records are removed after 6 h or when NRT arrives [31].
- **Geostationary in FIRMS:** a provisional "Filtered Geostationary" map layer (GOES FDC, Meteosat and Himawari FRP-PIXEL), ~30 min latency, high-confidence detections only [34]. Not listed among API sources [31]. Use the AWS GOES files directly instead.
- **Other recent FIRMS additions:** static thermal anomalies layer (Feb 2025) to help separate vegetation fires from industrial heat sources; VIIRS global burned area (Sep 2025) [33] — both useful as filters/labels.
- **Cost / license:** free; NASA open data; follow LANCE citation/disclaimer guidance [28, 32].

### 4.2 GOES ABI L2 Fire/Hot Spot Characterization (FDC/FHS)

Covered in §2.2 (aliases in §1.1): product `ABI-L2-FDCF` on `noaa-goes19` / `gcp-public-data-goes-19` / EE `NOAA/GOES/19/FDCF`; 2 km, 10 min, NetCDF, ~1.9 MB/file; latency ≈ 20 s after scan end; mask codes 10, 11, 30, 31 (owned by [03](03_methods_classical.md); GOES-19 temporal-filter caveat in §2.2) [3, 7, 8, 56, CHECKED].

### 4.3 VIIRS active fire (375 m and 750 m)

Covered in §3.1 (IDs in §1.1). Fastest free VIIRS route for Argentina: **NOAA EFIRE on AWS (~15–20 min, exempt from the 90-day retention)**; simplest: **FIRMS CSV ("within 3 hours" [29])**; archive/research: NASA `VJ114IMG`/`VJ214IMG` on LAADS.

### 4.4 MODIS MOD14/MYD14

Covered in §3.2. Historical use only.

### 4.5 Sentinel-3 SLSTR FRP

Covered in §3.3. NRT < 3 h, 1 km, Copernicus Data Space / EUMETSAT [37, 43].

### 4.6 INPE Programa Queimadas (Brazil)

- **10-minute CSV feed [CHECKED, 52]:** `https://dataserver-coids.inpe.br/queimadas/queimadas/focos/csv/10min/` holds files `focos_10min_YYYYMMDD_HHMM.csv` (columns `lat,lon,satelite,data`), one every 10 min, ~4 KB each, no login. A sample file (2026-12-09 23:40 UTC) contained **GOES-19** and **MSG-03** (Meteosat) detections for South America, observed at 23:15–23:20 UTC and published ~20 min later. Sibling folders `diario/`, `mensal/`, `anual/` hold daily/monthly/yearly files.
- **Argentina coverage: confirmed (gap 3 settled) [CHECKED, 52, 60].** All 144 10-min files of 2026-12-10 (12,523 points) contained 171 points south of 22°S, reaching 40.7°S; 166 of them fall inside the Argentina box. The first sample file simply had no Argentine fires. The daily South America file for the same day (`diario/America_Sul/focos_diario_20261210.csv`, with extra columns `municipio,estado,pais,…,bioma,frp`) lists **157 points with `pais` = Argentina** (GOES-19 72, NOAA-21 48, NOAA-20 34, Aqua 3), from Jujuy (79), Entre Ríos, Chaco, San Juan, Corrientes, Río Negro, Neuquén and others, between 22.8°S and 40.7°S.
- **Satellites in the 10-min feed (2026-12-10):** GOES-19, **NOAA-20 and NOAA-21** (as [05](05_datasets.md) found), Aqua MODIS (`AQUA_M-T`, `AQUA_M-M`), METOP-B/C and MSG-03. Which satellites appear depends on the time of day, which explains why my first sample had only GOES-19 and MSG-03.
- **Delay in the feed [INFERRED: file-name time − observation time, 2026-12-10]:** GOES-19 ~20 min (median); MSG-03 ~25 min; Aqua ~1–1.5 h; METOP ~1.7–2 h; NOAA-21 2.3–3.4 h; NOAA-20 2.9–3.8 h. So INPE is fast for GOES only; for VIIRS it is slower than NOAA EFIRE on AWS (§3.1).
- **Cost/terms:** INPE states all its fire data and services are free to anyone [53]; no explicit dataset license found (the gov.br footer license CC BY-ND 3.0 applies to the website text, not necessarily to the data) [53] — check before commercial reuse.
- INPE's "reference satellite" for long-term statistics was Aqua MODIS; secondary sources say INPE chose Suomi-NPP VIIRS as successor [UNVERIFIED], which itself ended in Nov 2026 — INPE's current reference is an open question for [08](08_regional_context.md).
- **Use here:** a free, pre-filtered second opinion on GOES detections over Argentina (now confirmed down to at least 40.7°S), already tagged with Argentine province names in the daily files; also a South-American-tuned example of how an agency filters GOES fire points. One day checked; how far south INPE's GOES filtering reaches in Patagonia in summer is still untested.

### 4.7 CONAE (Argentina)

CONAE's **"Consultas Interactivas: Incendios"** catalogue [54] serves hotspots (and burned areas) from Aqua/Terra MODIS and NOAA-20/S-NPP VIIRS, filterable by Argentine province/department, date and confidence, exportable as **CSV or Shapefile**; registration link present; the latest hotspot on 2026-12-09 was dated 09/12/2026 [54]. NOAA-21 is not listed as a source, and two of the four listed sources (Terra, S-NPP) have just ended [INFERRED from §3]. A search snippet says CONAE's VIIRS product is based on NASA FIRMS and is NRT within 3 h [UNVERIFIED: user manual PDF could not be parsed]. **Terms:** the catalogue page states no license; registration requires ticking "Acepto los Términos y Condiciones", but the linked PDF (`registro.conae.gov.ar/docs/TERMINOS_Y_CONDICIONES_.pdf`) returned HTTP 404 on 2026-12-11 [61]. License therefore unknown; ask `atencion.usuario@conae.gov.ar` before republishing CONAE data. **Use here:** a local cross-check and a source of province/department-tagged historical labels; see [08](08_regional_context.md).

### 4.8 EUMETSAT LSA SAF FRP-PIXEL

Covered in §2.4. Not usable for Argentina (edge of disk).

---

## 5. Comparison table (December 2026)

Latency = capture → downloadable file. "Looks/day" = how often a given point in central Argentina is observed (clear sky).

| Source | Pixel over Argentina | Looks/day | Key bands | Latency | Ready fire product | Access | Account | Cost / license | Format | Download/day for Argentina | Status flags |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **GOES-19 ABI** | 2–2.2 × 2.4–4.7 km (5–10 km²) | 144 | B7 3.9, B14 11.2, B6 2.2, B5 1.6 µm | **≤10 min** (≈20 s after scan end) [CHECKED] | `ABI-L2-FDCF` (mask, FRP) | AWS `noaa-goes19`, GCP mirror, EE `NOAA/GOES/19/FDCF` | **none** | free; open, attribution requested [3] | NetCDF-4 | ~275 MB (fire) / ~7–10 GB (L1b B6+7+14) | GOES-19 East since 7 Apr 2025; G19 fire product Provisional |
| GOES-18 ABI | 14–50 km² | 144 | same | same | same | `noaa-goes18` | none | free | NetCDF | — | not useful for Argentina |
| Meteosat-12 FCI / SEVIRI (LSA SAF) | 15–80 km² | 96–144 | 3.8, 10.5 µm | ~20–45 min | `MTFRPPIXEL` (demo) | LSA SAF | free registration | CC BY 4.0 | HDF5/NetCDF | — | not useful for Argentina |
| **VIIRS NOAA-20 + NOAA-21** | 0.375 km (≤0.8 km at edge) | ~4 | I4 3.74, I5 11.45, M13 4.05 µm | FIRMS NRT "within 3 h" (stated [29]); NOAA EFIRE on AWS ~15–20 min [CHECKED] | FIRMS CSV; `VJ114IMG`/`VJ214IMG`; NOAA EFIRE | FIRMS API; AWS `noaa-nesdis-n2x-pds`; LAADS; EE (NOAA-20) | MAP_KEY (FIRMS), Earthdata Login (LAADS), none (AWS) | free; open | CSV / NetCDF / HDF5 | <1 MB (FIRMS); ~20–40 MB (EFIRE) | **S-NPP ended 2 Nov 2026**; NOAA-21 primary |
| MODIS Aqua (Terra ended) | 1 km (to ~2×5 km at edge) | ~2 | B21/22 3.9, B31 11 µm | ≤3 h | `MYD14`, FIRMS `MODIS_NRT` | FIRMS, LAADS | MAP_KEY / Earthdata | free | HDF4 / CSV | <1 MB (FIRMS) | **Terra ended 1 Dec 2026; Aqua ~Sep 2027** |
| Sentinel-3 SLSTR | 1 km (500 m SWIR) | ~1 (3A+3B, day or night; 0.9-day revisit at equator [57]) | S7/F1 3.74, S8/F2 10.85, S6 2.25 µm | <3 h (NRT) | `SL_2_FRP` | Copernicus Data Space, EUMETSAT | free account | free, full, open + credit line [44] | NetCDF | small (FRP) | 3C launched Sep 2026, replaces 3A |
| Sentinel-2 MSI | 20 m (SWIR) | 1 per ~5 days (daytime) | B11 1.61, B12 2.19, B8A 0.865 µm | hours | none official | CDSE, AWS `sentinel-cogs`, EE | none (AWS) / free (CDSE) | free, full, open | JP2 / COG | GBs if downloading tiles | 2A extension ends 31 Dec 2026 |
| Landsat 8/9 | 30 m SWIR, 100 m TIR | 1 per ~8 days (daytime) | B6 1.6, B7 2.2, B10/11 TIR | 4–6 h (Level-1) [58] | FIRMS Landsat = US/Canada only | USGS EE; AWS requester-pays | free USGS account | free; no restrictions | COG | GBs | Landsat 10 ≤ Dec 2031 |
| INPE Queimadas 10-min | GOES-19, NOAA-20/21, Aqua, METOP, MSG points | 144 | — | GOES ~20 min; VIIRS ~2.3–3.8 h [CHECKED, 1 day] | CSV points | HTTPS directory | none | free; license unclear | CSV | KBs | **covers Argentina** (to ≥40.7°S, 1 day checked) |
| CONAE catalogue | MODIS/VIIRS points | ~4–6 | — | not stated | CSV/SHP points | web query | registration link | free; terms PDF returned 404 [61] | CSV/SHP | KBs | lists ended sensors |
| FireSat | ~5 m-class fires | ≥2 (2026), hourly by 2029 | 6 IR channels | unknown | unknown | unknown | — | unknown | — | — | commissioning since Jul 2026 |
| OroraTech | ~200 m | up to 2 | 3.4–4.2, 10.4–12.5 µm | active fire <1 h | yes | commercial; NASA CSDA (US users) | contract | paid / EULA | — | — | out of budget |

---

## 6. Recommendation for the Argentina alert MVP

**Given:** 8 GB RAM laptop, zero budget, beginner, "end-to-end first" (see the About-me block in the Phase 1 prompt).

Steps use the milestone names from [plan.md](plan.md): M1 FIRMS, M2 GOES FDC, M3 own classical detector, M4 own classic-ML model.

**Step 1 (M1) — FIRMS VIIRS (NOAA-20 + NOAA-21) via the area API** (or, for a first test with no key, the regional 24 h CSV files in §4.1). Why first:
- one HTTP request returns a small CSV of fire points already filtered by NASA's validated 375 m algorithm; no satellite file formats, no geometry, no cloud masking;
- free MAP_KEY; 5,000 transactions/10 min is far more than needed [32];
- runs comfortably on the laptop or a free scheduler ([07](07_architecture.md));
- cost: latency "within 3 hours" as stated by FIRMS [29] (not measured) and only ~4 looks/day (early afternoon and ~1–2 am) [INFERRED].
- Watch-outs: request `VIIRS_NOAA20_NRT` and `VIIRS_NOAA21_NRT` (not `VIIRS_SNPP_NRT`); filter out low-confidence points; use FIRMS's static-thermal-anomaly layer or your own list to drop industrial hot spots [33].

**Step 2 (M2) — GOES-19 `ABI-L2-FDCF` from `noaa-goes19`.** Why second:
- every 10 min, available ~20 s after each scan, no account, ~1.9 MB per file [CHECKED];
- first detection of most large fires will come from GOES, hours before the next VIIRS pass [INFERRED];
- keep only the mask codes chosen in [03](03_methods_classical.md) (10/11/30/31), crop to Argentina (~1,010 × 1,255-pixel window, §2.2), and apply the persistence rule in [07](07_architecture.md) §1.4 or VIIRS confirmation to cut false alarms. On GOES-19, codes 30/31 are not a reliable persistence signal (§2.2 caveat [56]). Expect more problems south of ~45°S and in the Andes [7].

**Step 3 (M3, then M4) — own detector.** Download GOES-19 L1b bands 7 and 14 (+6 by day) and VIIRS NOAA EFIRE/FIRMS detections as labels; this is where classical thresholding ([03](03_methods_classical.md), M3) and then classic ML ([04](04_methods_ml.md), M4) come in. Sentinel-2/Landsat are for building higher-resolution labels and validating, not for alerts.
- **Data budget [INFERRED from §2.2 sizes]:** bands 6 + 7 + 14 are ~7–10 GB/day to download, i.e. **~210–300 GB/month** — more than the laptop's 143 GB free disk and a lot for a home connection, even though only ~4.3% of each file is kept (≈0.3–0.4 GB/day after cropping). So build training data from **sampled days or scenes** (e.g. GOES scans within a few minutes of VIIRS overpasses on selected fire days; matching rules in [05](05_datasets.md) §5.5), not from a continuous 24/7 download. Crop each file and delete the original straight away.

**Do not start with:** MODIS (retiring), S-NPP (ended), Meteosat/Himawari/GOES-West (cannot see Argentina properly), Landsat via AWS requester-pays (costs money), OroraTech (paid), FireSat (no public access yet).

---

## 7. Open issues and gaps

1. **GOES-19 fire product maturity** — resolved in round 2: Provisional since 5 Mar 2025 [56]. Still open: whether a Full-maturity ReadMe has been issued since (none found at the STAR documents path); whether the temporal-filter bug (§2.2) has been fixed.
2. **Real FIRMS NRT latency over Argentina** — only the provider's "within 3 hours" statement [29]; measure in Phase 2 by comparing `acq_time` with download time.
3. **INPE 10-min feed south of 22°S** — resolved in round 2 (§4.6): Argentine points present, one day checked.
4. **INPE's current reference satellite** after Aqua/S-NPP changes — unknown.
5. **FireSat / EFA data-access terms** for South American users — not published; follow EFA "Data Access" and "Early Adopters" pages.
6. **Earthdata (earthdata.nasa.gov) pages returned HTTP 403** to every fetch, so the FIRMS FAQ, the VIIRS 375 m user guide, the LANCE page and the MODIS→VIIRS Earthdata notices were not read directly; equivalent facts were taken from FIRMS, LAADS, the FIRMS wiki and NASA Science pages.
7. **Sentinel-2 latency** — no official committed 2025–2026 figure found (Landsat resolved: 4–6 h [58]).
8. **Pixel-size table (§2.2)** is my calculation, not a NOAA table; it agrees with CIMSS values at ≤48° viewing angle [9].
9. **FIRMS regional CSV refresh cadence** — not stated on any page I could open.
10. **CONAE data license** — terms PDF returned 404 [61].

---

## Sources

All accessed 2026-12-09 (bucket checks ran 2026-12-09 23:xx–2026-12-10 00:xx UTC).

1. NOAA NESDIS — "Geostationary Satellites" (currently flying). https://www.nesdis.noaa.gov/our-satellites/currently-flying/geostationary-satellites — n.d. (page references items up to 2 Dec 2026).
2. NOAA NESDIS — "ABI Scan Mode Information and Channel Summary". https://www.nesdis.noaa.gov/our-satellites/currently-flying/goes-east-west/abi-scan-mode-information-and-channel-summary — n.d.
3. AWS Open Data Registry / NOAA — "NOAA Geostationary Operational Environmental Satellites (GOES) 16, 17, 18 & 19". https://registry.opendata.aws/noaa-goes/ — n.d.
4. NOAA via AWS — public bucket listing `noaa-goes19` (ABI-L2-FDCF, ABI-L1b-RadF, top-level prefixes). https://noaa-goes19.s3.amazonaws.com/ — checked 2026-12-09/10.
5. NOAA via AWS — public bucket listing `noaa-goes16` and `noaa-goes18` (ABI-L2-FDCF). https://noaa-goes16.s3.amazonaws.com/ ; https://noaa-goes18.s3.amazonaws.com/ — checked 2026-12-09/10.
6. NOAA via Google Cloud — public bucket listing `gcp-public-data-goes-19`. https://storage.googleapis.com/storage/v1/b/gcp-public-data-goes-19/o — checked 2026-12-10.
7. NOAA (T. Schmit et al., AWG FHS team) — "GOES-18 ABI L2+ Fire and Hot Spot Characterization (FHS) Full Data Quality Read-Me for Data Users". https://star.nesdis.noaa.gov/atmospheric-composition-training/documents/G18_ABI_FDC_ReadMe.pdf — 17 Dec 2024.
8. Google Earth Engine Data Catalog — "GOES-19 FDCF Series ABI Level 2 Fire/Hot Spot Characterization Full Disk" (`NOAA/GOES/19/FDCF`). https://developers.google.com/earth-engine/datasets/catalog/NOAA_GOES_19_FDCF — n.d.
9. CIMSS / University of Wisconsin–Madison — NGFS "Wildfire Alert Report" 550003 (GOES-16 ABI detections, viewing angles and pixel areas). https://cimss.ssec.wisc.edu/ngfs/alert/report/550003 — 4 Dec 2024.
10. World Meteorological Organization — "Europe's most advanced weather satellite is now fully operational". https://wmo.int/media/news/europes-most-advanced-weather-satellite-now-fully-operational — 4 Dec 2024.
11. EUMETSAT LSA SAF — "Release of MTG Fire Radiative Power product as demonstration". https://lsa-saf.eumetsat.int/en/news/news/2025/10/01/release-of-mtg-fire-radiative-power-product-as-demonstration/ — 1 Oct 2025 (date from URL).
12. EUMETSAT LSA SAF — "Fire Detection & Emissions" product list. https://lsa-saf.eumetsat.int/data/products/fire-products/ — n.d.
13. NASA Science (K. Ramsayer) — "NASA's Terra Mission to End". https://science.nasa.gov/blogs/science-news/2026/11/17/nasas-terra-mission-to-end/ — 17 Nov 2026.
14. NASA Science / The Earth Observer (S. Kish) — "Terra: The End of an Era". https://science.nasa.gov/science-research/earth-science/terra-the-end-of-an-era/ — 29 Dec 2025 (updated 20 Mar 2026).
15. NASA Science — "Aqua" mission page. https://science.nasa.gov/mission/aqua/ — updated 24 Nov 2026.
16. NASA LAADS DAAC — "MODIS To VIIRS Transition". https://ladsweb.modaps.eosdis.nasa.gov/learn/modis-to-viirs-transition/ — n.d.
17. L. Giglio, W. Schroeder, J. V. Hall, C. O. Justice (UMD/NOAA, via LP DAAC) — "MODIS Collection 6 and Collection 6.1 Active Fire Product User's Guide, Version 1.0". https://LPDAAC.USGS.GOV/documents/1005/MOD14_User_Guide_V61.pdf — May 2021.
18. NASA MODIS Land Team — "Thermal Anomalies/Fire". https://modis-land.gsfc.nasa.gov/fire.html — n.d.
19. NOAA NESDIS OSPO — "Cessation of Suomi National Polar-orbiting Partnership (S-NPP) data to users on/after November 2, 2026". https://www.nesdis.noaa.gov/news/cessation-of-suomi-national-polar-orbiting-partnership-s-npp-data-users-onafter-november-2-2026 — 3 Aug 2026.
20. NASA Earthdata Forum (LP DAAC / LAADS user services) — "Suomi NPP Data Product Delivery To Cease On November 1, 2026". https://forum.earthdata.nasa.gov/viewtopic.php?p=26446 — 11 Aug 2026 (last reply 11 Sep 2026).
21. NOAA STAR JPSS — "VIIRS" (band table). https://www.star.nesdis.noaa.gov/jpss/VIIRS.php — n.d.
22. NASA VIIRS Land (GSFC) — "NASA Active Fire Product". https://viirsland.gsfc.nasa.gov/Products/NASA/FireESDR.html — n.d.
23. NASA LAADS DAAC — "VJ214IMG: VIIRS/JPSS2 Active Fires 6-Min L2 Swath 375m". https://ladsweb.modaps.eosdis.nasa.gov/missions-and-measurements/products/VJ214IMG/ — n.d.
24. NOAA STAR JPSS — "Active Fires". https://star.nesdis.noaa.gov/jpss/fires.php — n.d.
25. AWS Open Data Registry / NOAA — "NOAA Joint Polar Satellite System (JPSS)". https://registry.opendata.aws/noaa-jpss/ — n.d. (notice dated 14 Sep 2026).
26. NOAA via AWS — bucket listing `noaa-nesdis-n21-pds` (`VIIRS_EFIRE_VIIRSI_EDR/2026/12/09/`). https://noaa-nesdis-n21-pds.s3.amazonaws.com/ — checked 2026-12-10.
27. NOAA via AWS — bucket listings `noaa-nesdis-snpp-pds` and `noaa-nesdis-n20-pds`. https://noaa-nesdis-snpp-pds.s3.amazonaws.com/ ; https://noaa-nesdis-n20-pds.s3.amazonaws.com/ — checked 2026-12-10.
28. Google Earth Engine Data Catalog — "VJ114IMGTDL_NRT Daily Raster: VIIRS (NOAA-20) Band 375m Active Fire" (`NASA/LANCE/NOAA20_VIIRS/C2`). https://developers.google.com/earth-engine/datasets/catalog/NASA_LANCE_NOAA20_VIIRS_C2 — n.d.
29. NASA FIRMS — home page. https://firms.modaps.eosdis.nasa.gov/ — n.d.
30. NASA FIRMS — "FIRMS API" index (v4.2.14). https://firms.modaps.eosdis.nasa.gov/api/ — n.d.
31. NASA FIRMS — "Area API". https://firms.modaps.eosdis.nasa.gov/api/area/ — n.d.
32. NASA FIRMS — "MAP_KEY". https://firms.modaps.eosdis.nasa.gov/api/map_key/ — n.d.
33. NASA Earthdata Wiki — "Fire Information for Resource Management System (FIRMS)". https://wiki.earthdata.nasa.gov/spaces/FIRMS/pages/32079892/Fire+Information+for+Resource+Management+System+FIRMS — updated 16 Apr 2026.
34. NASA Earthdata Wiki (FIRMS blog) — "Geostationary Active Fire Detection Data in FIRMS". https://wiki.earthdata.nasa.gov/x/GYWDFg — 25 Jun 2024.
35. NASA Earthdata Wiki (FIRMS blog) — "Wildfire detection in the US and Canada within a minute of satellite observation". https://wiki.earthdata.nasa.gov/spaces/FIRMS/blog/2022/07/14/258343755/Wildfire+detection+in+the+US+and+Canada+within+a+minute+of+satellite+observation — 14 Jul 2022 (updated 14 Apr 2023).
36. NASA — "LANCE – Land, Atmosphere Near real-time Capability for EOS" one-pager. https://firms.modaps.eosdis.nasa.gov/content/posters/LANCE_One_Pager_2022Print.pdf — 2022.
37. ESA / Copernicus SentiWiki — "SLSTR Products". https://sentiwiki.copernicus.eu/web/slstr-products — n.d.
38. ESA — Press Release N° 50–2026 "FLEX and Sentinel-3C launched". https://www.esa.int/Newsroom/Press_Releases/FLEX_and_Sentinel-3C_launched — 15 Sep 2026.
39. ESA / Copernicus SentiWiki — "S2 Mission". https://sentiwiki.copernicus.eu/web/s2-mission — n.d.
40. ESA / Copernicus SentiWiki — "S2 Products". https://sentiwiki.copernicus.eu/web/s2-products — n.d.
41. Copernicus Data Space Ecosystem — "Sentinel-2A Extension Campaign Prolonged Until the End of 2026". https://dataspace.copernicus.eu/node/3911 — 15 May 2026.
42. AWS Open Data Registry / Element 84 — "Sentinel-2 Cloud-Optimized GeoTIFFs". https://registry.opendata.aws/sentinel-2-l2a-cogs/ — n.d.
43. Copernicus Data Space Ecosystem documentation — "Quotas and Limitations". https://documentation.dataspace.copernicus.eu/Quotas.html — n.d.
44. European Commission / Copernicus (hosted by ECMWF ADS) — "Copernicus Sentinel data licence (rev. 1)". https://ads.atmosphere.copernicus.eu/licences/ec-sentinel — n.d.
45. USGS — "Landsat 9". https://www.usgs.gov/landsat-missions/landsat-9 — n.d.
46. AWS Open Data Registry / USGS — "USGS Landsat". https://registry.opendata.aws/usgs-landsat/ — n.d.
47. NASA Science — "NASA Releases Landsat 10 Spacecraft Request for Proposal". https://science.nasa.gov/mission/landsat-10/nasa-releases-landsat-10-spacecraft-request-for-proposal/ — 17 Jul 2026.
48. Muon Space — "Muon Space Deploys First Three Operational FireSat Satellites for Earth Fire Alliance". https://www.muonspace.com/muon-space-deploys-first-three-operational-firesat-satellites-for-earth-fire-alliance/ — 7 Jul 2026.
49. Google Research — "FireSat". https://sites.research.google/gr/wildfires/firesat/ — n.d.
50. Earth Fire Alliance — home page. https://www.earthfirealliance.org/ — n.d. (©2026).
51. NASA CSDA — "Vendor: OroraTech". https://science.nasa.gov/earth-science/csda/vendor-ororatech/ — updated 28 Oct 2026.
52. INPE Programa Queimadas — data server directory `focos/csv/10min/` (and sample file `focos_10min_20261209_2340.csv`). https://dataserver-coids.inpe.br/queimadas/queimadas/focos/csv/10min/ — checked 2026-12-10.
53. Governo do Brasil (gov.br) — "Obter dados de queimadas". https://www.gov.br/pt-br/servicos/obter-dados-de-queimadas — n.d.
54. CONAE — "Consultas Interactivas: Incendios" (catálogo de focos de calor). https://catalogos5.conae.gov.ar/catalogofocos/ — n.d. (latest hotspot 09/12/2026; re-read 2026-12-11 for terms).
55. NOAA NESDIS OSPO — "Update #4: Cessation of Suomi National Polar-orbiting Partnership (S-NPP) Data to Users November 02, 2026 1540 UTC and Decommissioning". https://www.nesdis.noaa.gov/news/update-4-cessation-of-suomi-national-polar-orbiting-partnership-s-npp-data-users-november-02-2026-1540-utc-and-decommissioning-issued-november-2-2026-1800-utc — 2 Nov 2026 (accessed 2026-12-11).
56. NOAA (AWG FHS team) — "GOES-19 ABI Fire Detection and Characterization Release, Provisional Data Quality, Read-Me for Data Users". https://star.nesdis.noaa.gov/atmospheric-composition-training/documents/G19_ABI_FDC_ReadMe.pdf — 6 Mar 2025 (accessed 2026-12-11).
57. ESA / Copernicus SentiWiki — "S3 Mission". https://sentiwiki.copernicus.eu/web/s3-mission — n.d. (accessed 2026-12-11).
58. USGS — "Landsat Collection 2 Level-1 Data". https://www.usgs.gov/landsat-missions/landsat-collection-2-level-1-data — n.d. (accessed 2026-12-11).
59. NASA FIRMS — key-free regional active-fire CSV files, NOAA-21 and NOAA-20 VIIRS C2, South America, last 24 h. https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-21-viirs-c2/csv/J2_VIIRS_C2_South_America_24h.csv ; https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-20-viirs-c2/csv/J1_VIIRS_C2_South_America_24h.csv — checked 2026-12-11 05:31 UTC.
60. INPE Programa Queimadas — daily South America file `diario/America_Sul/focos_diario_20261210.csv` and the 144 files `10min/focos_10min_20261210_*.csv`. https://dataserver-coids.inpe.br/queimadas/queimadas/focos/csv/diario/America_Sul/ — checked 2026-12-11.
61. CONAE — user registration page (link to "Términos y Condiciones" PDF, which returned HTTP 404). https://registro.conae.gov.ar/registracion/view/ — n.d. (accessed 2026-12-11).

Re-read on 2026-12-11 for round 2: [3] (GOES-16 storage longitude), [25] (90-day retention exemptions), [29] (FIRMS latency statement). Source [4] also covers the projection attributes read from file `OR_ABI-L2-FDCF-M6_G19_s20263440400205_e20263440409513_c20263440409580.nc` (checked 2026-12-11).

---

## Revision log (round 2)

Date 2026-12-11. Targeted edits after judge round 1 (`research/judge/round_1.md`); no rewrite.

| # | Judge item | Change | Evidence |
|---|---|---|---|
| 1 | 90-day archive (§3.1) | Now says `VIIRS_EFIRE_VIIRSI_EDR` and VIIRS I1–I5 SDRs are **exempt**; the registry does not name the products subject to the rule | [25] re-read |
| 2 | GOES-16 at 104.7°W (§2.1) | Citation moved to [3] with its exact wording | [3] re-read |
| 3 | FIRMS "≤3 h" (§0, §3.1, §4.1, §5, §6) | Cited to the current FIRMS home page; labelled "provider statement, not measured", in line with 07; INPE feed delays used as indirect evidence | [29], [60] |
| 4 | S-NPP end time (C4) | 15:40 UTC (Update #4); 13:00 UTC noted as the earlier planned time; reentry by ~12 Dec | [55] new |
| 5 | Argentina crop (C14) | "<10%" → ~1,010 × 1,255 px, ~4.3%, with projection constants read from a real file; daily kept-volume corrected | [4] |
| 6 | Product-ID mapping + FDC alias line (Naming) | New §1.1; glossary row on Provisional maturity vs operational production | [7, 8, 17, 22, 23, 25, 28, 29, 31, 55, 56, 59, 60] |
| 7 | INPE coverage, gap 3 (C18) | Settled: Argentine points present (157 on 2026-12-10, to 40.7°S); NOAA-20/21 also in the feed; per-satellite delays added | [60] new |
| 8 | Known issues split (§2.2 #4) | Gap problems split into the timeout case and the L1b case | [7], [56] |
| 9 | G19 maturity (§2.2 #7) | UNVERIFIED snippet replaced by the GOES-19 ReadMe; **new finding:** the G19 temporal filter (codes 30–35) is not working as designed | [56] new |
| 10 | Others | RT = 20–30 min (C19); persistence rule now links to 07 §1.4 (C12); M1–M4 names; Earth Engine platform noncommercial note; S3 orbit/revisit; Landsat 4–6 h; L1b monthly budget; key-free FIRMS CSVs; CONAE terms checked (PDF 404) | [57], [58], [59], [61] |

Not resolved: Sentinel-2 timeliness figure; FIRMS CSV refresh cadence; CONAE license; measured FIRMS latency.
