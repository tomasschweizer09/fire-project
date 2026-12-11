# W8: Regional context and training region

Researcher: W8. Date of research: 2026-12-09, revised 2026-12-11 (round 2). Citations in square brackets point to the numbered list in the Sources section at the end.

Related files, linked rather than repeated:
- [01_satellites_on_fire.md](01_satellites_on_fire.md): Satellites On Fire facts.
- [02_data_sources.md](02_data_sources.md): satellite status, pixel size and view angle over Argentina, file sizes.
- [05_datasets.md](05_datasets.md): labelled datasets; matching and label windows in §5.5.

Milestone names follow `plan.md`: M1 = FIRMS alerts, M2 = + GOES `ABI-L2-FDCF`, M3 = own classical detector, M4 = own random forest / CatBoost with VIIRS weak labels. The training-region question matters mainly for **M4**, and later for the optional deep-learning track.

---

## Summary

- **Recommended training region: southern South America under GOES-East, centred on Argentina itself**, plus neighbouring biomes that burn the same way (Brazil's Cerrado, Pantanal and Pampa; the Gran Chaco of Paraguay and Bolivia; Uruguay). The reason is simple. The project's own model (M4) will use GOES-East (GOES-19) images. Its training labels will be "weak labels" taken from VIIRS hotspots, which exist everywhere; MODIS serves only as archive labels. Training on the same satellite and the same viewing angles you will run on removes the biggest source of "domain shift" (Sections 1.7–1.8).
- **The comparison now uses measured numbers.** In 2024, VIIRS S-NPP recorded about 147,000 vegetation-fire detections in Argentina, 1.92 million in Brazil, 0.41 million in the US (about 35,000 in a California box), 0.97 million in Australia, and about 21,000 in Portugal, Spain and Greece combined [46].
- **Fire-season cloud amount** is lowest in California and the Mediterranean (16–27%), and 40–52% across Argentina's fire regions. It is 39% in the Cerrado and 64% in the Amazon (CERES via NASA POWER, 2015–2024) [47].
- **The US/California has the best official records** (MTBS since 1984, CAL FIRE perimeters back to 1878) [37][38], but those are perimeters of large fires, seen by a different satellite (GOES-West), in a different vegetation and season. Treat the US as an optional external test set, not the main training region.
- **Argentina's official fire records are weak as ground truth.** National data are province totals with no geometry, reported by provinces with large gaps. The clearest example is Corrientes in 2022: about 1.04 million ha burned according to INTA's satellite mapping [17], against 88,631 ha in the national dataset [3] and 302 ha that the province had reported to the SNMF by 21 February 2022 [12].
- **Better Argentine ground truth exists, but it is scattered.** The options are CONAE's hotspot and burned-area catalogue (CSV/SHP export) [20], MapBiomas Argentina "Fuego" Collection 1 (annual and monthly Landsat burned-area maps, 1999–2025; see 05 §3) [48], Córdoba's official burned-area polygons served over WMS/WFS [23], and one-off INTA/CONAE burned-area reports [17][19].
- **Fire seasons:** nationally, reported fires peak in **August–September** (the dry winter–spring of the north and centre). A second peak in **January–March** comes from Patagonia's summer and from summer droughts in the north-east [4][1].
- **Institutional context (2024–2026):** the SNMF now sits under the **Agencia Federal de Emergencias (AFE)** of the Ministerio de Seguridad Nacional (Decreto 225/2025) [8][9]. The Fondo Nacional de Manejo del Fuego was dissolved (Decreto 463/2025) and about 25% of the 2025 fire budget went unspent [13]. A proposal to loosen post-fire land-use restrictions was withdrawn in the Senate session of 6–7 August 2026 [14][49].
- **Local players:** Satellites On Fire (see 01), OroraTech with GPTech (Río Negro, February 2026) [27], Córdoba's own tower-camera network [24], CONAE, INPE Queimadas [32], and MapBiomas.

---

## 0. Plain-language primer (terms used below)

| Term | Meaning in this file |
|---|---|
| Geostationary satellite | Sits over one point on the equator and photographs the same half of the Earth every few minutes. GOES-East (GOES-19, at 75.2°W) covers all of the Americas [34]. Fast, but with coarse pixels (kilometres). |
| Polar-orbiting satellite | Flies low and passes over each place about twice a day (MODIS, VIIRS). Finer pixels (375 m–1 km), so better for spotting small fires, but slow to revisit. |
| View zenith angle (VZA) | How far from straight-down the satellite looks at a place. Larger angle means a bigger, more distorted pixel and worse detection of small fires [50]. |
| Hotspot / "foco de calor" | A pixel flagged as abnormally hot by a fire algorithm. It is a point, not a fire outline. |
| Burned area / "área quemada" | A map of where the vegetation burned, usually made after the fire from optical images (Landsat, Sentinel-2). |
| Ground truth | Data you trust enough to grade a model against. |
| Weak labels | Labels that are cheap and mostly right, but noisy. Example: "a VIIRS hotspot fell in this GOES pixel (or its 3×3 neighbourhood) within ±2.5 minutes of the scan time at that pixel". The exact windows are owned by 05 §4.2 and §5.5. |
| Domain shift | When the data a model sees in use differs from its training data (another satellite, angle, vegetation or season), so accuracy drops. |

---

## 1. Choosing the training region

### 1.1 What "training region" means for this project (inference)

For the planned first version (a pipeline that alerts on fires in Argentina from free, near-real-time data), the most likely input is **GOES-East ABI imagery**. ABI, the imager on GOES-East, scans the full disk every 10 minutes and has a 3.9 µm band that is "particularly useful for fire detection" [44]. Pixel sizes are covered in 02_data_sources.md. Labels would be **VIIRS (NOAA-20/21) hotspots** from FIRMS (see 02/05). MODIS is usable only as **archive** labels: Terra ended on 1 Dec 2026 and Aqua is expected to end around Sep 2027 (02 §3.2). It follows that:

1. The **satellite and viewing geometry** of the training region matter more than the quantity of official records. A model trained on GOES-West or Himawari pixels has to cope with a sensor or geometry change when it runs on GOES-East over Argentina.
2. **Official records** (perimeters, agency databases) matter mainly for evaluation and for a later burned-area model, not for training a hotspot-style detector.

### 1.2 Satellite coverage and viewing geometry

The VZA values below were **computed by W8** using standard spherical-Earth geometry (Earth radius 6,371 km, geostationary altitude 35,786 km). The "pixel area factor" approximates how much bigger a pixel is than at the sub-satellite point: (distance/altitude)² ÷ cos(VZA). These are approximations for comparison, not official figures. The table starts at 26°S. Argentina's full range, Salta 31° to Ushuaia 63°, is owned by 02 §2.2. Satellite longitudes come from [34] (GOES-19, 75.2°W) and [35] (Himawari-9 operational since 13 Dec 2022). The GOES-West slot (137.2°W) and Meteosat-12/MTG at 0° are documented in 02_data_sources.md. Meteosat-12 became fully operational on 4 Dec 2024 [36].

| Place (lat, lon) | Satellite that would watch it | Approx. VZA | Pixel area vs nadir |
|---|---|---|---|
| Amazon, Brazil (8°S, 60°W) | GOES-East | ~20° | ~1.1× |
| Chaco, Argentina (26°S, 61°W) | GOES-East | ~34° | ~1.3× |
| Cerrado, Brazil (15°S, 47°W) | GOES-East | ~37° | ~1.3× |
| Córdoba sierras (31.4°S, 64.5°W) | GOES-East | ~38° | ~1.4× |
| Corrientes (28°S, 57°W) | GOES-East | ~38° | ~1.4× |
| SE Australia / NSW (33°S, 150°E) | Himawari-9 (140.7°E) | ~40° | ~1.4× |
| Delta del Paraná (34°S, 58.5°W) | GOES-East | ~43° | ~1.5× |
| California (38°N, 121°W) | GOES-West (137.2°W) | ~47° | ~1.6× |
| Portugal (40°N, 8°W) | Meteosat-12 (0°) | ~47° | ~1.6× |
| Andean Patagonia, Epuyén/Bariloche (42°S, 71.5°W) | GOES-East | ~49° | ~1.7× |
| Greece (38°N, 23°E) | Meteosat-12 (0°) | ~50° | ~1.7× |
| Tierra del Fuego (54°S, 68°W) | GOES-East | ~62° | ~2.5× |
| California seen from GOES-East | GOES-East | ~65° | ~2.8× |

What follows (inference):
- **Argentina spans a wide range of angles under one satellite**: about 31–63° (02 §2.2). Training data has to include the far south, or Patagonian performance will suffer.
  - GOES-specific evidence: a validation of the GOES-8 WF_ABBA fire algorithm found that "as the view angle increases, smaller fires are more difficult to identify and the determination of latitude and longitude is less accurate". It also notes that the western US, at 50–70° view angle, makes smaller fires harder to distinguish [50]. This is an older (c. 2003) conference paper on the previous GOES generation.
  - ML evidence: a conference abstract on Himawari AHI reports that a CNN without environmental inputs performed poorly under "high RH, high SAZ, and transition time between day and night". Adding satellite zenith angle and weather variables as separate inputs reduced that weakness [42]. The study sites are not named in the abstract. A peer-reviewed version is Kang, Sung & Im (2023), *Remote Sensing of Environment* 298:113814 [51]; I could not read its full text.
- **Brazil's Cerrado and Pantanal sit at the same angles as Argentina's centre-north** (about 35–40°) and are seen by the same satellite. California under GOES-West looks like Andean Patagonia geometrically, but through a different satellite with its own calibration and scan schedule.
- **Himawari (Australia) and Meteosat (Europe)** are different instruments run by other operators (see 02). A model moved from them to GOES would face a sensor shift on top of the geometry shift.

### 1.3 Labelled fires and official records (ground truth quality)

| Region | Main official / reference records | What they are | Strengths | Weaknesses for this project |
|---|---|---|---|---|
| **US / California** | MTBS [37]; CAL FIRE FRAP perimeters [38]; NIFC (see 05) | MTBS: burn severity and extent of large fires, 1984–present, ≥1,000 acres in the West and ≥500 acres in the East, 30 m Landsat (+Sentinel-2 since 2015), free download [37]. FRAP: perimeters back to 1878, ≥10 acres timber / 50 brush / 300 grass for CAL FIRE, updated each spring (release firep25_1, April 2026) [38]. | Longest, most curated records. Many formats (Shapefile, GeoJSON, GeoPackage) [38]. | Perimeters of large fires only. FRAP itself warns the data is "still incomplete" and has duplicates [38]. Watched by GOES-West, not GOES-East. |
| **Australia** | Geoscience Australia "Bushfire Historical Extents v3.0" [39] | State and territory burnt-area polygons, 1899–Aug 2024, harmonised to a national schema. CC-BY 4.0, 776 MB geodatabase [39]. | Single national download. | Excludes the Northern Territory. Completeness depends on each agency. "No plans" for major updates [39]. Himawari sensor. |
| **Brazil (Amazon, Cerrado)** | INPE Programa Queimadas / BDQueimadas [32][33]; MapBiomas Fogo [31] | INPE: hotspots for Brazil and other South and Central American countries, historical database since 1998, free [32][33]. MapBiomas Fogo Collection 4: 30 m Landsat burned area, annual and monthly, 1985–2024, deep neural network [31]. | Huge volume. Same satellite (GOES-East) as Argentina. INPE's historical database covers other South American countries [32]; whether its 10-minute feed covers Argentina is unconfirmed (02 §4.6). | MapBiomas is a satellite-derived model output, not agency field records. INPE notes past data problems (for example, VIIRS images mislabelled as Aqua in Sept 2017) that forced reprocessing [32]. |
| **Mediterranean Europe** | EFFIS [40] | Burnt-areas database (Shapefile/SpatiaLite), country totals, severity 2018–2025. Raw perimeters and history only via a data request form [40]. | Harmonised across countries. | Perimeter archive not openly downloadable [40]. Meteosat/MTG sensor. Northern-hemisphere summer season. |
| **Argentina** | Subsecretaría de Ambiente / CIAM datasets on datos.gob.ar [2]–[7]; SNMF reports [1]; CONAE catalogue [20]; MapBiomas Argentina Fuego [48]; provincial (Córdoba IDECOR [23]) | Province-by-year totals 2017–2026 (CSV) [3]; fires per month [4]; satellite hotspot counts per year 2015–2026 [5]; native-forest burned area 1993–2021 [7]. CONAE: hotspots (MODIS/VIIRS) and burned areas, CSV or SHP export [20]. | Target region. Free. Some polygon sources. | National data has no geometry and suffers severe under-reporting (Section 2.2). Little is open per-fire. |

### 1.4 How many fires are there to learn from?

- **Argentina:** 140,000–406,000 satellite hotspots per year in 2015–2025 (sensor not stated in the CSV; peak 405,904 in 2020) [5]. 895–2,750 fires per year were reported to the national system in 2017–2025 [4]. Hotspot volume is therefore ample for weak labels, while confirmed fire records are scarce.
- **Brazil:** 30 million ha burned in 2024 alone. About 206 million ha burned at least once in 1985–2024, 86% of it in the Amazon and Cerrado. 72% of burned area falls in August–October [31].
- **Comparable count for every candidate (computed by W8, 2026-12-11).** I counted rows in the NASA FIRMS yearly country archives for **VIIRS S-NPP, 2024** [46]. "type 0" means FIRMS's "presumed vegetation fire" class; volcanoes, other static sources and offshore points are excluded. The boxes are rough rectangles, not state borders.

| Region (2024, VIIRS S-NPP) | All detections | Vegetation fire (type 0) |
|---|---|---|
| Argentina | 152,971 | 146,762 |
| Brazil | 1,935,740 | 1,916,276 |
| Paraguay / Bolivia | 135,267 / 883,940 | 135,117 / 882,447 |
| United States (whole) | 484,736 | 406,794 |
| California box (32.5–42°N, 124.5–114.1°W) | — | 35,178 |
| Australia (whole) | 979,867 | 968,740 |
| SE Australia box (28–39.2°S, 140.9–153.7°E) | — | 71,590 |
| Portugal + Spain + Greece | 25,089 | 21,336 |

- **Cross-check:** Argentina's 146,762 is close to the official national hotspot count for 2024 (142,484 [5]). That suggests (inference) the official count is also based on VIIRS.
- **One satellite only:** these counts are from S-NPP alone. NOAA-20 and NOAA-21 roughly multiply the number of looks, and S-NPP itself ended in November 2026 (02).
- **Public labelled ML datasets by region** (details and licences in 05 §2): California has the S2 Active-Fire set and CaBuAr. Australia has Sen2Fire. Europe has wildfires-cems and Mesogeos. The global Landsat-8 set by Pereira et al. was built by Brazilian authors. Argentina has **no public labelled ML dataset**; MapBiomas Fuego and IDECOR give burned areas, not training patches.

### 1.5 Cloud cover during the fire season

Facts: the cloudiest regions on Earth (annual cloud frequency ≥80%) include equatorial South America. Seasonal variability is highest in places such as the southern mid-latitudes [41].

**Measured fire-season cloud amount (computed by W8, 2026-12-11).** I used the NASA POWER monthly "Cloud Amount" parameter, which comes from CERES SYN1deg satellite data at about 1° resolution [47]. Values are averaged over 2015–2024 for each point's fire-season months, which are taken from §2.1 and the sources cited there. A 1° cell is coarse, so these are regional indicators, not pixel statistics.

| Point | Fire-season months | Cloud amount in fire season | Annual mean |
|---|---|---|---|
| S California (34°N, 118°W) | Jul–Oct | **16%** | 27% |
| Greece (38°N, 23°E) | Jul–Sep | **18%** | 40% |
| N California (38°N, 121°W) | Jul–Oct | **23%** | 41% |
| Portugal (40°N, 8°W) | Jul–Sep | **27%** | 47% |
| Cerrado, Brazil (15°S, 47°W) | Aug–Oct | **39%** | 51% |
| Andean Patagonia (42°S, 71.5°W) | Jan–Mar | **40%** | 56% |
| Córdoba sierras (31.4°S, 64.5°W) | Aug–Oct | **41%** | 47% |
| La Pampa (37°S, 65°W) | Dec–Feb | **41%** | 48% |
| Chaco (26°S, 61°W) | Aug–Oct | **47%** | 54% |
| Corrientes (28°S, 57°W) | Jan–Feb | **51%** | 51% |
| Delta del Paraná (34°S, 58.5°W) | Jul–Sep | **52%** | 48% |
| SE Australia / NSW (33°S, 150°E) | Dec–Feb | **53%** | 48% |
| Amazon, Brazil (8°S, 60°W) | Aug–Oct | **64%** | 71% |

What this means (inference):
- Mediterranean-climate regions (California, Iberia, Greece) have clearly the clearest fire seasons.
- Argentina's fire regions sit in the middle, at 40–52%. Andean Patagonia's summer is much clearer than its annual mean.
- The Cerrado is similar to Argentina. The Amazon and the SE Australian summer are the cloudiest.
- These figures support the earlier statements that the cloudiest regions include equatorial South America [41] and that "subpixel cumulus" can complicate GOES fire detection in South America [50].
- Smoke is an extra obscurant in the Delta: the SNMF warns of large visibility losses from Delta fires [1].

### 1.6 Similarity of vegetation and fire types to Argentina

Argentina's fire is concentrated in the centre-north "arco de fuego". The source is Cavallero, Peinetti & López (2023), *Ecología Austral* 33(3):773–797 [45]; detailed figures below are taken from an authors' summary reposted on Engormix [29]. Between 2000 and 2019, 32.92 Mha (11.8% of the continental land area) burned at least once, and 47.84 Mha burned counting repeats (MODIS MCD64A1) [29][45]. About 81% of that burned area lay in a 49.1 Mha concentration zone, 47.6% of it Chaco vegetation, 22.5% Monte, 13.5% Pampeana and 12.7% Espinal [29]. Grassland and shrubland ("áreas naturales no boscosas") burned most intensely: 93.7% of that cover burned, some places up to 17 times in 20 years [29].

| Argentine fire type | Where | Closest analogues in candidate regions (inference) |
|---|---|---|
| Chaco dry forest and savanna, grazing and land-clearing fires | Chaco, Formosa, Santiago del Estero, Salta | **Cerrado / Gran Chaco (Paraguay, Bolivia)**: strong match. Australia's savannas are a partial match. California is a poor match. |
| Wetland and island burning (pasture management) | Delta del Paraná; Esteros del Iberá (Corrientes) | **Pantanal (Brazil)**: strong match. Nothing comparable in California or Mediterranean Europe. |
| Grassland and shrubland, very frequent re-burning | Pampas, Espinal, Caldenal (La Pampa, San Luis), Monte | Australian grasslands; Cerrado *campo limpo*; Brazil's Pampa biome. |
| Mountain shrubland and grassland fires near towns (interface) | Córdoba and San Luis sierras | Mediterranean-type shrublands (California chaparral, Mediterranean Europe): partial match. |
| Temperate Andean forest (ciprés, coihue, lenga) crown fires in summer | Neuquén, Río Negro, Chubut | South-central Chile. Pacific Northwest and California conifer forests: partial match. |
| Agricultural stubble and pasture burns (many small hotspots) | Pampas, Santa Fe, Tucumán sugar cane | Cerrado and Amazon agricultural burning (high volume). |

The SNMF notes that June 2025 hotspots were "mainly in zones of the country where agricultural burns are carried out at this time of year" [1]. Any label policy has to decide whether these count as "fires to alert on".

### 1.7 Scoring table

Scores run from 1 (poor) to 5 (best). Weights reflect this project: a GOES-East detector (M4) for Argentina, free data, beginner in charge.

Two rows are now set mechanically from the measured numbers:
- **Volume** (2024 VIIRS type-0 detections, §1.4): <50k = 1, 50–100k = 2, 100–300k = 3, 300k–1M = 4, >1M = 5. The US column uses the California box, because that is the region with the best records.
- **Cloud** (fire-season mean, §1.5): <30% = 5, 30–40% = 4, 40–50% = 3, 50–60% = 2, >60% = 1. Multi-point regions use the mean of their points.

The other rows are W8's judgement based on the facts above.

| Criterion (weight) | US / California | Australia | Brazil (Amazon + Cerrado) | Mediterranean Europe | Argentina | **Southern S. America (Argentina + Cerrado/Pantanal/Chaco)** |
|---|---|---|---|---|---|---|
| Same satellite and geometry as deployment (25%) | 2 (GOES-West) | 1 (Himawari) | 5 | 1 (MTG) | 5 | **5** |
| Volume of weak labels (20%) | 1 (California box 35k; whole US 407k) | 4 (969k) | 5 (1.92M) | 1 (21k) | 3 (147k) | **5 (>3M with BRA/PRY/BOL)** |
| Quality of official ground truth (15%) | 5 | 4 | 3 (MapBiomas, INPE) | 4 | 2 | **3** |
| Cloud during fire season (10%) | 5 (16–23%) | 2 (53%) | 2 (mean of 39% and 64%) | 5 (18–27%) | 3 (40–52%, mean 45%) | **3 (~44%)** |
| Vegetation and fire-type similarity (20%) | 2 | 3 | 3 (Cerrado 4, Amazon 2) | 2 | 5 | **5** |
| Practicality for this project (10%) | 3 | 2 | 4 (Portuguese sources) | 2 | 5 | **5** |
| **Weighted total (out of 5)** | **2.65** | **2.65** | **3.90** | **2.15** | **3.95** | **4.50** |

**Sensitivity checks:**
- **"Same satellite" weighted at 0%** (other weights rescaled): the combined South American option scores 4.33, and the US scores 2.87 with the California box or 3.67 with the whole-US volume (4). The South American option still wins.
- **Using the whole-US volume score (4) in the main table:** the US total rises to 3.25, still below Brazil, Argentina and the combined option.
- The US wins only if official ground-truth quality dominates the weighting.

### 1.8 Recommendation

**Train on GOES-East imagery over southern South America, centred on Argentina.** Add Brazil's Cerrado, Pantanal and Pampa plus the Paraguayan and Bolivian Chaco for volume and for the wetland and savanna fire types.
- **Labels:** use VIIRS hotspots (NOAA-20/21; S-NPP archive up to Nov 2026) as weak labels. MODIS hotspots are archive-only labels: Terra has ended and Aqua is expected to end around 2027 (02 §3.2). Matching windows are in 05 §4.2 and §5.5.
- **Hold-out:** keep Argentine regions and seasons for testing.

**Concrete areas and dates (inference; adjust after a first look at the data):**

| Use | Lat/lon box | Notes |
|---|---|---|
| Training region | **15°S–55°S, 75°W–44°W** | Covers Argentina, Uruguay, Paraguay, the Bolivian and Paraguayan Chaco, Brazil's Pantanal, southern Cerrado and Pampa, plus south-central Chile. Mostly excludes the Amazon (only its southern fringe in Bolivia and Mato Grosso). VZA about 30–63°. |
| Training seasons | Northern and central Jul–Nov; Patagonia and La Pampa Dec–Mar | From the monthly hotspot shares in §2.1 |
| Hold-out: Corrientes 2022 | 27°S–30.8°S, 59.8°W–55.6°W; **15 Jan–28 Feb 2022** | [12][17] |
| Hold-out: Delta 2022 | 32.5°S–34.5°S, 61°W–58°W; **15 Jun–18 Sep 2022** | [19] |
| Hold-out: Córdoba sierras 2024 | 30°S–33°S, 65.5°W–64°W; **1 Aug–31 Oct 2024** | Córdoba total 87,091 ha in 2024 (national CSV) [3]. IDECOR polygons cover 2022 onward [23] |
| Hold-out: Chubut 2026 | 41.5°S–43.5°S, 72.5°W–71°W; **5 Jan–10 Feb 2026** | [15] |
| Hold-out: La Pampa grassland | 35°S–38.5°S, 68.5°W–63.3°W; **1 Dec 2024–31 Jan 2025** | 169,791 ha in 2025 [3]. Window chosen from the Dec–Jan hotspot peak [52]; the exact event dates are not verified |

Do not train on any hold-out box during its hold-out window (05 §5.5, P17).

**Data volume for one hold-out event (inference from 02 §2.2 measurements):**
- ABI full-disk band 7 is about 23 MB per file and band 14 about 26 MB, with 144 files a day each.
- One week of both bands is therefore 2 × 144 × 7 × ~25 MB ≈ **50 GB downloaded**.
- Cropped to an event box (well under 1% of the disk), it is a few hundred MB kept. One band, one frame is ~120 MB in memory as float32, so it fits easily in 8 GB RAM if processed one file at a time and cropped immediately.
- The FIRMS labels for a week are well under 1 MB.
- Use the hold-out windows, and sample days rather than downloading full seasons (02 §6). In short: Argentina itself, extended with the most similar neighbouring biomes. The US is not the training region, but MTBS/FRAP can serve as an **optional external check** later (for example, testing a burned-area model on well-mapped fires).

Why not the US, even though its records are best (inference):
1. Its official records are polygons of large fires. They do not directly label "is this 2 km GOES pixel burning right now?". VIIRS hotspots are needed as labels in the US too, so the US advantage shrinks for a hotspot detector.
2. California is watched by GOES-West from about 47°, or by GOES-East from about 65° (table 1.2). Either way it differs from the GOES-East view of Argentina.
3. Its fuels (chaparral, conifers) match only Córdoba's sierras and Andean Patagonia partially. Its fire season (northern summer) is offset by about six months, which changes background temperatures and sun angles at a given calendar date.

### 1.9 How to transfer the model to Argentina, and what adaptation it needs

Even with the recommended region, some domain shift remains. The adaptation plan (inference, informed by [42][50] and by the data facts above):

| Shift | Why it matters | Mitigation |
|---|---|---|
| **View angle** (31–63° across Argentina, 02 §2.2) | Bigger pixels in the south; small fires are harder to identify [50] | Give VZA (and sun angle) to the model as an input feature, as the Himawari study did [42]. Check that the training set includes Patagonian and Tierra del Fuego samples. Report accuracy per latitude band. |
| **Vegetation and background** | A hot bare surface in the Monte or Patagonian steppe, or sun-heated rock in the sierras, can look like fire | Train per-pixel features that compare a pixel with its neighbours and with its own recent history (see 03/04). Include non-fire hot surfaces as negatives. |
| **Agricultural burns** | Many hotspots are deliberate burns [1] | Decide the label policy early. Optionally tag hotspots on cropland using MapBiomas Argentina land cover [30]. |
| **Seasonal timing** (if any northern-hemisphere data is used) | Northern-hemisphere fire seasons are shifted by ~6 months | Use day-of-year relative to the local fire season, or avoid mixing hemispheres in M4. |
| **Label noise** (VIIRS ±375 m, timing differences) | Weak labels are imperfect; geolocation can shift by hundreds of metres in near-real-time data [32] | Use the 3×3-pixel buffer and time windows in 05 §5.5. Validate on a small hand-checked Argentine set. |
| **Fine-tuning with Argentine weak labels** | Local specifics | After a first model, retrain or fine-tune on Argentine-only seasons (for example, Aug–Oct in the north and centre, Jan–Mar in Patagonia), using CONAE/FIRMS hotspots [20] as labels and IDECOR/MapBiomas burned areas [23][48] as a check. |

**Evidence that cross-region transfer is hard:**
- The Himawari AHI abstract says the operational threshold algorithm "does not account for environmental conditions that affect wildfire detection, resulting in poor generalization performance for large areas" [42].
- Its CNN with environmental and view-angle inputs reached recall 0.86 and precision 0.96 across five unnamed sites. That is a 2023 EGU conference abstract; the journal version is [51].
- The GOES-8 validation concludes that one algorithm across the Americas "must be dynamic to adjust for varying conditions due to cloud coverage, diurnal heating, satellite view angle and ecosystem type" [50].
- I found no study that trains specifically in California and tests in South America; that remains a gap. Paper results are owned by 04 §3.1.

---

## 2. Argentina as the target region

### 2.1 Fire seasons and high-risk regions

The official monthly count of fires reported to the national system [4] peaks clearly in **August and September** in most years. It also shows a secondary rise in **January–March**. For example, 2024 had 340 fires in February and 380 in March, and 2023 had 253 in January.

**Hotspot seasonality by province (computed by W8):** shares of 2015–2025 satellite hotspots by month, from the official CIAM monthly hotspot CSV [52]. Name variants in the CSV, such as "Stgo. del Estero" and "RíoNegro", were merged:

| Province | Peak months (share of all hotspots) |
|---|---|
| Santiago del Estero | Jul–Oct 76% (Aug 27%) |
| Corrientes | Aug 24%, Jul–Sep 45%; Feb 17% |
| Buenos Aires | Spread through the year; Aug 13%, Jan 13% |
| Mendoza | Jan 21%; Aug–Sep 31% |
| La Pampa | Dec–Jan 62% (Jan 44%) |
| Río Negro | Dec–Feb 68% (Dec 34%) |
| Chubut | Dec–Mar 91% (Feb 44%) |
| Neuquén | Spread through the year; Feb 17% |

| Region (SNMF regional) [1] | Provinces | Main fire season (months) | Evidence |
|---|---|---|---|
| NOA | Jujuy, Salta, Tucumán, Catamarca | **Jul–Oct/Nov** (dry winter–spring) | SNMF: NOA in its "estación seca" July–September [1]. The SNMF BUI climatology for Jujuy, Salta and Tucumán peaks around Sept–Nov [1]. Jujuy and Tucumán each reported about 320–475 fires a year in 2021–2025 [6]. |
| Norte (Chaco) | Formosa, Chaco, Santiago del Estero, Santa Fe | **Jul–Oct**, plus summer droughts | SNMF flagged high fine-fuel availability in Santiago del Estero in July 2025 [1]. In early 2025, BUI in Formosa and Chaco was near record highs in January–March [1]. Santa Fe recorded 315,640 ha in 2020 [3], the year of the Delta fires, but the CSV does not split by area. |
| NEA | Misiones, Corrientes, Entre Ríos | **Dec–Mar under drought; also winter** | Corrientes 2022: fires from 15 Jan to late Feb, more than 1 million ha [17][12]. Corrientes reported 778 fires in 2024 [6]. |
| Delta del Paraná (Entre Ríos, Santa Fe, Buenos Aires) | Islands and wetlands | **Autumn to late spring** (dry season, linked to grazing management) [29] |  2020: 328,995 ha in January–September, about 14% of the PIECAS-DP area, 86% of it in Entre Ríos [18]. 2022: at least 170,500 ha from mid-June to mid-September (CONAE, Sentinel-2) [19]. |
| Centro | Córdoba, San Luis, San Juan, La Rioja | **Jul–Oct** | SNMF: centre and west "in their fire season" in July–September [1]. Córdoba 2025: 675 fires, 21,183 ha [23]. San Luis: 120,556 ha in 2022 and 129,186 ha in 2023 [3]. |
| Pampeana | Mendoza, La Pampa, Buenos Aires | **La Pampa: Dec–Jan (summer)**. Mendoza: Jan and Aug–Sep. Buenos Aires: year-round, with peaks in Aug and Jan [52] | Largest burned areas in the national series: La Pampa 552,902 ha (2017), 704,125 ha (2018) and 169,791 ha (2025); Mendoza 419,147 ha (2017) [3]. These are grassland and shrubland (Caldenal/Monte) fires. |
| Patagonia | Neuquén, Río Negro, Chubut, Santa Cruz, Tierra del Fuego | **Dec–Mar** (summer; season counted Oct–Mar) | Greenpeace counts the season from October to March [16]. January 2026: fires from 5 Jan near Puerto Patriada/El Hoyo spread to Epuyén, Cholila and Los Alerces National Park. More than 45,000 ha by 3 Feb according to the provincial government [15]. Chubut: 88,439 ha in 2025 [3]. |

**High-risk areas** (combining frequency and area, inference from [3][6][29]):
1. the Chaco–Espinal–Monte "arc of fire" (Santiago del Estero, Chaco, Formosa, San Luis, La Pampa, Córdoba);
2. NOA mountain fringes (Jujuy, Tucumán, Salta), which have the most fire reports;
3. the Paraná Delta and Corrientes wetlands, which produce very large areas in drought years;
4. Andean-Patagonian forest near towns, with fewer but very damaging fires.

Climate drivers mentioned by the SNMF are drought, frost-cured fine fuels, Zonda wind in the west and El Niño/La Niña phases [1].

### 2.2 Recent major fire years (official national series and other estimates)

Official national series (Subsecretaría de Ambiente, CSV, last updated 11 March 2026) [3]:

| Year | Total ha (official) | Largest provinces (ha) |
|---|---|---|
| 2017 | 1,696,570 | La Pampa 552,902; Mendoza 419,147; Río Negro 347,344 |
| 2018 | 1,110,065 | La Pampa 704,125; Río Negro 94,804; San Luis 100,712 |
| 2019 | 479,896 | La Pampa 154,177; Río Negro 99,601 |
| 2020 | 984,157 | Santa Fe 315,640; Córdoba 153,595; Salta 71,870 |
| 2021 | 322,717 | Córdoba 57,026; San Luis 49,314 |
| 2022 | 797,222 | Salta 125,112; San Luis 120,556; La Pampa 119,718; Corrientes 88,631 |
| 2023 | 501,221 | San Luis 129,186; Mendoza 108,598; La Pampa 64,366 |
| 2024 | 306,456 | Córdoba 87,091; San Luis 70,686; La Rioja 24,336; Corrientes 21,351 |
| 2025 | 466,722 | La Pampa 169,791; Chubut 88,439; Mendoza 49,245 |
| 2026 (partial, to ~March) | 52,989 | Chubut 32,761 |

**Caveats (facts):**
- "s/d" (no data) appears for several provinces and years. Santa Fe and Chaco have no data for 2024 [3].
- Santiago del Estero shows only **42 ha** for 2024 and 375 ha for 2025 [3]. Yet the official hotspot CSV lists 11,597 hotspots there in 2024 and about 187,000 in 2015–2025, the fifth highest of any province [52]. This is likely under-reporting (inference).
- Totals are revised over time. Chequeado, using a freedom-of-information request to the Dirección Nacional de Manejo del Fuego, gives 1,158,129 ha for 2020 and 301,604 ha for 2024 [11], while the CSV shows 984,157 and 306,456 [3].
- **Under-reporting can be extreme.** INTA EEA Corrientes's estimate grew from 785,238 ha (15 Jan–16 Feb 2022) [12] to 1,042,514 ha by 27 Feb 2022 (about 12% of the province; wetlands were the most affected cover) [17]. INTA's own report was not found online; the figures come via the press. By 21 Feb 2022 the province had reported only 302 ha to the SNMF [12]. The current national CSV shows 88,631 ha [3].
- Provincial mappings can differ from the national series. Córdoba runs its own official burned-area mapping (IDECOR, since 2022) [23], whose totals should be compared with the national figure (87,091 ha for 2024 [3]) before use.
- Native-forest burned area (national forest series): 1,281,538 ha in 1993, 548,659 ha in 2017, 142,525 ha in 2020, 56,017 ha in 2021 (last year in the CSV) [7].

### 2.3 Official agencies and what they publish

| Agency | Status (2024–2026) | What it publishes | Downloadable? |
|---|---|---|---|
| **SNMF – Servicio Nacional de Manejo del Fuego** | Under the **Agencia Federal de Emergencias (AFE)**, created by Decreto 225/2025 (published 21 Mar 2025) as a deconcentrated body of the Ministerio de Seguridad Nacional. The AFE's executive director administers the SNMF and must act under Ley 26.815 [8]. The SNMF page now sits under AFE / Ministerio de Seguridad Nacional [9]. The Fondo Nacional de Manejo del Fuego was dissolved by Decreto 463/2025 (July 2025), and about 25% of the 2025 fire budget went unexecuted [13]. | Daily report ("reporte diario"); fire danger maps for +24/48/72 h; technical occurrence reports built from provincial records (start/end dates, location, area, vegetation, cause) feeding a historical database; monthly "Informe Nacional de Peligro" with BUI charts, VIIRS hotspot anomaly maps and per-province counts [9][1]. Georeferenced hotspot and burned-area reports on request [9]. | Reports are PDF. The occurrence-report page listed only one report when checked [10]. The daily-report page returned HTTP 403 to automated access. **No per-fire database is publicly downloadable as far as found.** |
| **Subsecretaría de Ambiente (CIAM)** | Publishes on datos.gob.ar; dataset metadata last modified 22 Nov 2026 [2] | CSVs: burned area by province 2017–2026; fires by month, province and region; hotspots per year, province and month; Delta PIECAS-DP 2020; native forest burned 1993–2021 [2]–[7] | **Yes, CSV, free.** Totals only, no coordinates. |
| **CONAE** (space agency) | Active | Interactive catalogue of hotspots (MODIS Aqua/Terra, VIIRS SNPP/NOAA-20) and burned areas for Argentina, filterable by province, department, dates and confidence, export to **CSV or SHP**. Latest hotspot shown was dated 9 Dec 2026 [20]. Sentinel-2 burned-area estimates and smoke/NO₂ maps delivered to SNMF, Seguridad, Ambiente and Córdoba during emergencies [19]. Emergency imagery for official users via a form [21]. | Catalogue export: yes (a login/registration link exists; whether it is required was unclear) [20]. Emergency products: to institutions. |
| CONAE – SAOCOM | Operational L-band radar | Sees through clouds. I found no CONAE fire product based on SAOCOM in sources read. | Gap. |
| CONAE – SABIA-Mar | Not launched. Planned first half of 2027; ocean and coastal mission, 200 m regional / 800 m global [22] | Not a fire mission [22] | N/A |
| **INTA** | Active | SEPA: 16-day MODIS NDVI anomaly maps used by the SNMF as a fine-fuel indicator [1]. EEA Corrientes burned-area mapping for 2022 [17]. INTA/CONICET research on fire incidence 2000–2019 [29]. | NDVI maps via SEPA (linked in [1]). Burned-area reports are ad hoc PDFs. |
| **SMN** (national weather service) | Active | Supplies meteorological data for the SNMF's BUI and FWI calculations. The SNMF says the FWI system "is being implemented gradually" nationwide [1]. FWI is of Canadian origin, introduced through the Plan Nacional de Manejo del Fuego, and calculated daily from temperature, humidity, wind and 24 h rain [43]. | Not verified. The SMN fire page returned HTTP 402, and the open-data pages (`smn.gob.ar/descarga-de-datos`, `ssl.smn.gob.ar/dpd/`) returned HTTP 403 to automated access on 2026-12-11. Check by hand in a browser. Gap. |
| **Provinces (examples)** | — | **Córdoba:** official burned-area mapping by a "Mesa Técnica de Áreas Quemadas" (IDECOR, INTA, CONAE and others). 2025: 675 fires, 21,183 ha. Polygons on Mapas Córdoba and via **OGC WMS/WFS**, series since 2022 [23]. Córdoba also runs 8 camera towers (30 km radius, optical and thermal) with a 24/7 monitoring centre since 15 Dec 2025, and 7 more towers in tender [24]. **Río Negro:** OroraTech satellite service through control centres in Bariloche and El Bolsón [27]. **Chubut, Neuquén, Río Negro** provincial fire services publish season figures (for example via [16]). | Córdoba: yes (WFS/WMS). Others: mostly press and PDF. |
| APN (National Parks) | Fire brigade collaborates with AFE [8] | Park fire figures (for example Lanín 15,200 ha, Nahuel Huapi 10,233 ha in the 2024–25 season) [16] | Not as a dataset (gap). |

### 2.4 Historical records usable as ground truth

| Source | Content | Span | Format | Use in this project |
|---|---|---|---|---|
| CIAM / datos.gob.ar [2]–[7] | Province × year area; fires per month and province; hotspots per year | 2017–2026 (area, counts); 2015–2026 (hotspots); 1993–2021 (native forest) | CSV | Sanity checks and seasonality only (no geometry) |
| CONAE catalogue [20] | Hotspot points and burned areas for Argentina | Not stated (recent data current to Dec 2026) | CSV, SHP | **Weak labels and spot checks**, with Argentine admin filters |
| MapBiomas Argentina "Fuego" Collection 1 [48] | Annual and monthly (month of burn) burned area, frequency, last year of fire, and a vector layer of 1.01 million fire objects; from Landsat | **1999–2025** | GeoTIFF via GEE; platform downloads; vectors via Google Drive [48] (details in 05 §3) | **Burned-area validation** for detections |
| Córdoba IDECOR [23] | Official burned-area polygons | 2022–2025 | WMS/WFS, several formats | **Best provincial polygon truth found** |
| INTA / CONAE emergency reports [17][19] | Burned-area estimates for specific events (Corrientes 2022, Delta 2022, Córdoba) | Event-based | PDF / press | Case studies for testing |
| Delta PIECAS-DP 2020 report [18] | 328,995 ha Jan–Sep 2020, by province and land type | 2020 | PDF | Case study |
| SNMF monthly reports [1] | Fires per province per month (partial), named large fires | Monthly | PDF | Cross-check of named events |
| INPE BDQueimadas [32][33] | Hotspots for South America | 1998–present | Web export (see 02) | Alternative hotspot labels. Coverage of Argentina by the 10-minute feed is unconfirmed (02 §4.6) |
| MODIS MCD64A1 / FIRMS (see 02, 05) | Global burned area and hotspots | 2000– | HDF/CSV | Used by Argentine studies [29]. MODIS hotspots are archive-only (02 §3.2) |

**Fact vs inference:** there is no single, open, per-fire Argentine database with locations and perimeters. The SNMF says it keeps one internally, fed by provincial reports [9], but I found no public download. **Inference:** for Phase 2, Argentine "truth" should be assembled from CONAE/FIRMS hotspots plus MapBiomas/IDECOR burned area, not from SNMF records.

### 2.5 Legal and budget context (2024–2026)

- **Ley 26.815 (Manejo del Fuego).** Its 2020 reform restricts land-use change after a fire: 60 years for native forest and 30 years for agricultural zones, grasslands and scrubland [13][9].
- **January 2026.** During the Chubut fires, the Consejo de Mayo proposed repealing articles 22 bis/ter/quater and restoring the 2017 wording. Chequeado found that no decree had repealed the law [13].
- **6–7 August 2026.** In a session that ran past midnight, the Senate approved the Ley de Inviolabilidad de la Propiedad Privada in general 37–33. The government withdrew the Manejo del Fuego chapter before the vote, so the 30- and 60-year restrictions remain [14][49]. The bill goes on to Diputados [49]. I found no report of Diputados acting on it by 11 Dec 2026 (gap).
- **Budget.** Decreto 463/2025 dissolved the Fondo Nacional de Manejo del Fuego, and about 25% (about $20,000 million) of the 2025 fire budget went unspent [13].
- **Emergency.** A national decree on 30 Jan 2026 declared a fire emergency in Chubut, Neuquén, Río Negro and La Pampa (Santa Cruz added later) [15].

Relevance (inference): weaker public capacity and patchy official data raise the value of independent satellite monitoring. They also mean official records will remain an unreliable training target.

---

## 3. Local competitors and possible partners

Access status means what a hobbyist can do today: **usable now**, **needs request**, or **institutional only**.

| Actor | What they do | Relation to this project | Access for you |
|---|---|---|---|
| **Satellites On Fire** (Argentina) | Commercial satellite + camera alerts. Signed an agreement with Córdoba (Aug 2025) [25]. Its speed claims differ: 35 min before FIRMS in the press vs 25 min on its website [26]. See 01 §5. | Inspiration and benchmark | Not a data source |
| **OroraTech** (Germany) + **GPTech** (Argentina) | Satellite fire service powering Río Negro's control centres in Bariloche and El Bolsón, covering ~20 million ha (announced 25 Feb 2026) [27] | Commercial competitor in Patagonia | Commercial only |
| **CONAE** | Hotspot and burned-area catalogue, emergency products [19][20] | **Data provider.** Possible contact for validation data | Catalogue CSV/SHP: **usable now**, though the registration requirement is unverified [20]. Emergency imagery: **institutional only** [21] |
| **INPE Programa Queimadas** (Brazil) | Hotspots for Brazil and other South and Central American countries, historical base since 1998, free [32][33] | Alternative hotspot labels. Coverage of Argentina by the 10-minute feed is unconfirmed (02 §4.6) | **Usable now**, free [33] |
| **MapBiomas Argentina / Brasil** | Burned-area maps: Argentina "Fuego" Collection 1, 1999–2025 [48]; Brazil Fogo 1985–2024 at 30 m [31] | **Validation data**. Open initiative | **Usable now** (platform, GEE, Drive) [48] |
| **IDECOR (Córdoba)** | Official burned-area polygons, 2022–2025 [23] | Best provincial polygon truth | **Usable now** (WMS/WFS) [23] |
| **INTA / CONICET researchers** | Fire incidence 2000–2019 (Cavallero, Peinetti, López) [45]; Corrientes 2022 burned-area mapping (EEA Corrientes) [17] | Sources of local knowledge and labelled case studies | Papers usable now; maps **need request** |
| **Córdoba provincial camera network** | 8 towers, thermal and optical, 24/7 monitoring centre [24] | Shows demand. Possible future ground validation | **Institutional only** |
| **Pyronear** (France, non-profit, open source) via **CENIA** (Chile) | Tower-camera smoke detection piloted with CONAF in Maule (from Sept 2024), each tower covering up to 700 km² [28] | Open-source camera approach in the region. None found in Argentina | Not a data source |
| SNMF / AFE | National coordination and reporting [1][8][9] | End user of alerts. Data publisher (PDF) | PDFs usable now. Per-fire database: **needs request** (not public) [9] |

---

## 4. Implications for Phase 2 (inference)

1. **Build the M4 model on GOES-East pixels inside the §1.8 training box**, with VIIRS hotspots as labels. Add view zenith angle as a feature from day one. M1–M3 use no training region.
2. **Use the five hold-out events in §1.8** (boxes and date windows given there). Check detections against CONAE burned areas, MapBiomas Fuego and IDECOR polygons.
3. **Use CIAM CSVs only for seasonality and sanity checks.** Do not use them as labels.
4. **Decide the agricultural-burn policy** before labelling.
5. **Keep US data (MTBS/FRAP) as an optional later benchmark**, not a dependency.

---

## 5. Gaps and uncertainties

- **Cloud cover:** now measured (§1.5), but at about 1° (CERES via NASA POWER). Finer, pixel-level cloud frequency (EarthEnv [41]) was not computed.
- **Fire counts:** from one satellite (S-NPP) and one year (2024). A drought year in one region can shift the ranking.
- **SMN FWI data access:** SMN pages returned HTTP 402/403 to automated access. Format and download unknown.
- **SNMF per-fire database:** described [9] but not found publicly. The daily report page was blocked to automated access.
- **MapBiomas Argentina Fuego:** Collection 1, 1999–2025, Landsat, with download paths confirmed [48]. Pixel size (likely 30 m) is not stated on the page, and accuracy is not checked. See 05 §3.
- **CONAE catalogue:** start date of the archive and whether registration is required are unclear [20]. SAOCOM fire uses are not documented in sources read.
- **Pampeana fire months** now come from hotspot shares [52], not from agency fire records.
- **Cross-region transfer evidence:** no study found that trains in California or Australia and tests in Argentina. The view-angle argument relies on [50] (GOES-8, c. 2003), [42] (Himawari conference abstract) and W8's geometry calculation. The journal version [51] was not readable.
- **Hold-out boxes and data volume** (§1.8) are W8's estimates and should be checked against the first real downloads.
- **Diputados** action on the Ley de Inviolabilidad after the Senate vote was not found.
- **Official figures conflict** between sources and over time (2020: 984,157 vs 1,158,129 ha; Chubut 2026: 32,761 partial vs 45,000+) [3][11][15].
- Documents found but not read (so not cited): CONAE's 1986–2024 burned-area study for the Córdoba sierras, the INTA EEA Corrientes PDF reports, the Greenpeace 2024–25 PDF report and the Delta 2020 full report. PDF text extraction failed in this environment.

---

## Sources

All accessed 2026-12-09.

1. https://www.argentina.gob.ar/sites/default/files/julio_2025.pdf — "Informe Nacional de Peligro de Incendios de Vegetación, Julio 2025" — Servicio Nacional de Manejo del Fuego / Ministerio de Seguridad Nacional / Agencia Federal de Emergencias — July 2025.
2. https://datos.gob.ar/api/3/action/package_search?q=incendios&rows=20 — datos.gob.ar catalogue entry "Incendios forestales" (API listing of resources) — Subsecretaría de Ambiente — metadata modified 2026-11-22.
3. https://ciam.ambiente.gob.ar/dt_csv.php?dt_id=416 — "Superficie afectada por incendios reportados, por jurisdicción" (CSV) — Subsecretaría de Ambiente (CIAM) — updated 2026-03-11.
4. https://ciam.ambiente.gob.ar/dt_csv.php?dt_id=427 — "Cantidad de incendios reportados por mes" (CSV) — Subsecretaría de Ambiente (CIAM) — updated 2026-03-11.
5. https://ciam.ambiente.gob.ar/dt_csv.php?dt_id=429 — "Cantidad de focos de calor registrados por año" (CSV) — Subsecretaría de Ambiente (CIAM) — updated 2026-03-10.
6. https://ciam.ambiente.gob.ar/dt_csv.php?dt_id=398 — "Cantidad de incendios reportados por provincia" (CSV) — Subsecretaría de Ambiente (CIAM) — updated 2026-03-11.
7. https://ciam.ambiente.gob.ar/dt_csv.php?dt_id=382 — "Superficie de bosque nativo afectada por incendios por año" (CSV) — Subsecretaría de Ambiente (CIAM) — updated 2023-01-11.
8. https://www.argentina.gob.ar/normativa/nacional/norma-410808/texto — "Decreto 225/2025" (creation of the Agencia Federal de Emergencias) — Poder Ejecutivo Nacional — 2025-03-20 (BO 2025-03-21).
9. https://www.argentina.gob.ar/ambiente/fuego/servicio-nacional — "Servicio Nacional de Manejo del Fuego" — Ministerio de Seguridad Nacional / AFE — n.d.
10. https://www.argentina.gob.ar/ambiente/fuego/alertatemprana/reporte-ocurrencia — "Reporte técnico de ocurrencia" — SNMF — n.d.
11. https://chequeado.com/el-explicador/radiografia-de-los-incendios-cuanta-superficie-se-quemo-en-2024-y-cuales-fueron-las-provincias-mas-afectadas/ — "Radiografía de los incendios: cuánta superficie se quemó en 2024…" — Lucía Gardel, Chequeado — 2025-02-13.
12. https://chequeado.com/el-explicador/cinco-datos-que-tenes-que-saber-sobre-los-incendios-en-corrientes/ — "Cinco datos que tenés que saber sobre los incendios en Corrientes" — Lucía Gardel, Chequeado — 2022-02-21 (updated 2022-02-27).
13. https://chequeado.com/ultimas-noticias/el-gobierno-de-javier-milei-no-derogo-la-ley-de-manejo-del-fuego-pero-si-quiere-modificarla/ — "El gobierno de Javier Milei no derogó la Ley de Manejo del Fuego, pero sí quiere modificarla" — Eugenia Leis Montero and Lucía Gardel, Chequeado — 2026-01-12 (updated 2026-01-22).
14. https://www.espaciodeopinion.com/2026/08/incendios-y-tierras-el-senado-retiro-el-capitulo-que-permitia-modificar-el-uso-de-terrenos-afectados-por-el-fuego/ — "Incendios y tierras: el Senado retiró el capítulo que permitía modificar el uso de terrenos afectados por el fuego" — Diario Espacio de Opinión (Editor EdeO) — 2026-08.
15. https://www.infobae.com/sociedad/2026/02/05/un-mes-de-los-incendios-en-chubut-la-cronologia-de-la-catastrofe-ambiental-que-ya-arraso-con-mas-de-50-mil-hectareas/ — "Un mes de los incendios en Chubut: la cronología…" — Infobae — 2026-02-05.
16. https://www.greenpeace.org/argentina/story/problemas/bosques/la-patagonia-argentina-sufre-los-peores-incendios-forestales-de-las-ultimas-tres-decadas/ — "La Patagonia argentina sufre los peores incendios forestales de las últimas tres décadas" — Greenpeace Argentina — 2025-02-11.
17. https://www.ellitoral.com/nacionales/corrientes-millon-hectareas-afectadas-incendios_0_MVoda1CLga.amp.html — "Corrientes: más de un millón de hectáreas afectadas por incendios" (INTA Corrientes figures) — El Litoral — 2022-03-08.
18. https://www.argentina.gob.ar/ambiente/ordenamiento-territorial/delta-parana — "Delta del Paraná" (PIECAS-DP burned area 2020) — Ministerio de Ambiente (now Subsecretaría de Ambiente) — n.d.
19. https://www.argentina.gob.ar/noticias/los-incendios-vistos-desde-el-espacio — "Los incendios vistos desde el espacio" — CONAE — 2022-09-20.
20. https://catalogos5.conae.gov.ar/catalogofocos/ — "Consultas Interactivas: Incendios (Focos de calor / Áreas quemadas)" — CONAE — n.d.
21. https://www.argentina.gob.ar/ciencia/conae/aplicaciones-de-la-informacion-satelital/informacion-para-gestion-de-emergencias — "Información para gestión de emergencias" — CONAE — n.d.
22. https://www.argentina.gob.ar/ciencia/conae/misiones-espaciales/sabia-mar — "SABIA-Mar" — CONAE — n.d.
23. https://www.idecor.gob.ar/incendios-forestales-y-rurales-en-2025-los-datos-oficiales-del-mapeo-provincial/ — "Incendios forestales y rurales en 2025, los datos oficiales del mapeo provincial" — IDECOR, Gobierno de Córdoba — 2026-02-11.
24. https://www.lavozdesanjusto.com.ar/faros-y-monitoreo-permanente-asi-funciona-el-sistema-de-alerta-temprana-contra-incendios-en-cordoba — "Faros y monitoreo permanente: así funciona el sistema de alerta temprana contra incendios en Córdoba" — La Voz de San Justo — 2026-01-21.
25. https://www.descubre.vc/noticia/c-rdoba-firma-con-satellites-on-fire-para-detecci-n-temprana-de-incendios-2025-08-17 — "Córdoba firma con Satellites on Fire para detección temprana de incendios" — Descubre.vc — 2025-08-17.
26. https://www.satellitesonfire.com/ — Satellites On Fire home page — Satellites On Fire — n.d.
27. https://ororatech.com/resources/news-blog/ororatech-signs-landmark-deal-to-protect-the-rio-negro-province-of-argentina-home-to-the-patagonia-region — "OroraTech signs landmark deal to protect the Río Negro province of Argentina" — OroraTech — 2026-02-25.
28. https://www.df.cl/df-lab/tecnologia/cenia-implementara-tecnologia-de-vigilancia-con-camaras-e-ia-para-la — "CENIA implementará tecnología de vigilancia con cámaras e IA…" — Diario Financiero (Chile) — 2024-05-29.
29. https://www.engormix.com/agricultura/cultivos-cobertura/incidencia-fuegos-argentina-durante_a54606/ — "Incidencia de fuegos en la Argentina durante las últimas dos décadas…" (Cavallero, Peinetti, López; originally Ecología Austral 33(3):773–797, 2023) — Engormix / CONICET-INTA-UNLPam — 2024-10-04.
30. https://argentina.mapbiomas.org/ — MapBiomas Argentina home page (products incl. "Fuego") — MapBiomas Argentina — n.d.
31. https://portalamazonia.com/meio-ambiente/amazonia-cerrado-86-area-queimada/ — "Amazônia e Cerrado possuem 86% da área queimada nos últimos 40 anos" (MapBiomas Fogo Coleção 4) — Portal Amazônia — 2025-07-06.
32. https://dataserver-coids.inpe.br/queimadas/queimadas/Publicacoes-Impacto/documentos/LanamentodaBase2defocosdequeimadevegetao.pdf — "Lançamento da 'Base 2' de focos de queima de vegetação" — INPE Programa Queimadas — 2018-06-14.
33. https://www.gov.br/pt-br/servicos/obter-dados-de-queimadas — "Obter dados de queimadas" — INPE / Governo do Brasil — n.d.
34. https://www.nesdis.noaa.gov/news/noaas-goes-19-now-operational-goes-east-providing-critical-new-data-forecasters — "NOAA's GOES-19 Now Operational as GOES East…" — NOAA NESDIS — 2025-04-07.
35. https://www.data.jma.go.jp/mscweb/en/oper/switchover.html — "Switchover of the Operational Satellite" (Himawari-9) — Japan Meteorological Agency, MSC — n.d. (switchover 2022-12-13).
36. https://wmo.int/media/news/europes-most-advanced-weather-satellite-now-fully-operational — "Europe's most advanced weather satellite is now fully operational" (Meteosat-12) — World Meteorological Organization — 2024-12-04.
37. https://www.mtbs.gov/project-overview — "MTBS Project Overview" — USGS / USDA Forest Service (MTBS) — n.d.
38. https://catalog.data.gov/dataset/california-fire-perimeters-all — "California Fire Perimeters (all)" — CAL FIRE FRAP via data.gov — last updated 2026-07-28 (release firep25_1, April 2026).
39. https://ecat.ga.gov.au/geonetwork/srv/api/records/eb1209b4-99cf-4265-965c-ad9ca1a702c7 — "Bushfire Historical Extents – Version 3.0" — Geoscience Australia — 2024-11-04.
40. https://forest-fire.emergency.copernicus.eu/applications/data-and-services — "EFFIS – Data and services" — European Commission JRC (EFFIS) — n.d.
41. https://journals.plos.org/plosbiology/article?id=10.1371/journal.pbio.1002415 — "Remotely Sensed High-Resolution Global Cloud Dynamics for Predicting Ecosystem and Biodiversity Distributions" — A. M. Wilson and W. Jetz, PLOS Biology — 2016-03-31.
42. https://meetingorganizer.copernicus.org/EGU23/EGU23-4969.html — "A robust deep learning-based active fire detection model in diverse environments by fusion of satellite and numerical model data" — T. Sung, Y. Kang, J. Im (UNIST), EGU General Assembly 2023 (conference abstract, EGU23-4969; Himawari AHI; study sites not named) — 2023.
43. https://rionegro.gov.ar/articulo/35315/conoce-que-es-el-indice-de-peligros-de-incendios — "Conocé qué es el índice de peligros de incendios" — Gobierno de Río Negro — 2021-01-20.
44. https://www.nesdis.noaa.gov/our-satellites/currently-flying/goes-east-west/advanced-baseline-imager-abi — "Advanced Baseline Imager (ABI)" — NOAA NESDIS — n.d.

Added in round 2 (accessed 2026-12-11):

45. https://ojs.ecologiaaustral.com.ar/index.php/Ecologia_Austral/article/view/2135 — "Incidencia de fuegos en la Argentina durante las últimas dos décadas y su asociación con coberturas y usos del suelo en distintos contextos ambientales" (DOI 10.25260/EA.23.33.3.0.2135) — Laura Cavallero, Raúl Peinetti, Dardo R. López, *Ecología Austral* 33(3):773–797 — 2023-10-10.
46. https://firms.modaps.eosdis.nasa.gov/data/country/viirs-snpp/2024/viirs-snpp_2024_Argentina.csv — FIRMS yearly country archive, VIIRS S-NPP 2024. Same path pattern for Brazil, United_States, Australia, Portugal, Spain, Greece, Paraguay and Bolivia; rows counted by W8 — NASA FIRMS (LANCE) — n.d. (2024 data).
47. https://power.larc.nasa.gov/api/temporal/monthly/point?parameters=CLOUD_AMT&community=AG&longitude=-64.5&latitude=-31.4&start=2015&end=2024&format=JSON — NASA POWER monthly API, "Cloud Amount" (source SYN1DEG). Same query for each point in §1.5; averages computed by W8 — NASA Langley POWER project — n.d. (API v2.10.1).
48. https://argentina.mapbiomas.org/iniciativas-y-productos/fuego/ — "Fuego" (Colección 1, 1999–2025) — MapBiomas Argentina — n.d.
49. https://www.infobae.com/politica/2026/08/07/el-senado-aprobo-la-ley-de-propiedad-privada-e-impactara-en-expropiaciones-y-desalojos-reves-para-cambiar-la-ley-de-fuego/ — "El Senado aprobó la ley de propiedad privada, pero el Gobierno debió ceder en la reforma del Fuego" — Mariano Casal, Infobae — 2026-08-07.
50. https://studio.m-anage.com/ams/pdfpapers/65697.pdf — "Recent validation studies of the GOES Wildfire Automated Biomass Burning Algorithm (WF_ABBA) in North and South America" (AMS conference paper P7.3) — J. M. Feltz, M. Moreau, E. M. Prins, K. McClaid-Cook, I. F. Brown — n.d. (c. 2003).
51. https://api.semanticscholar.org/graph/v1/paper/DOI:10.1016/j.rse.2023.113814?fields=title,authors,year,venue,abstract,externalIds — metadata for "Toward an adaptable deep-learning model for satellite-based wildfire monitoring with consideration of environmental conditions", *Remote Sensing of Environment* 298:113814 (abstract and full text not accessible) — Y. Kang, T. Sung, J. Im — 2023.
52. https://ciam.ambiente.gob.ar/dt_csv.php?dt_id=439 — "Cantidad de focos de calor registrados por jurisdicción y por mes" (CSV); monthly shares computed by W8 — Subsecretaría de Ambiente (CIAM) — n.d. (data 2015–2026).

---

## Revision log (round 2)

Changes made after judge round 1 (2026-12-11):
- **Cloud cover:** added fire-season cloud amounts for 13 points in all candidate regions (§1.5) [47]. The Cloud score is now set by a mechanical rule.
- **Fire counts:** added VIIRS S-NPP 2024 hotspot counts for Argentina, its neighbours, the US, Australia and southern Europe (§1.4) [46]. The Volume score is now set by a mechanical rule. Rescored §1.7 and fixed the sensitivity arithmetic (US with whole-US volume: 3.67).
- **Sung et al.:** fixed the quotes to the abstract's exact wording. It is now described as an EGU 2023 conference abstract on Himawari AHI with unnamed sites [42]. Added the GOES WF_ABBA validation [50] and the journal version's metadata [51].
- **Santiago del Estero:** corrected to 42 ha in 2024 (not "no data"), and contrasted with the hotspot counts [3][52].
- **MapBiomas Argentina Fuego:** corrected to Collection 1, 1999–2025, with access paths [48].
- **INPE:** coverage of Argentina by the 10-minute feed marked unconfirmed (02 §4.6).
- **MODIS:** marked as archive-only throughout. VIIRS NOAA-20/21 are now the labels.
- **§1.8:** added the training box, five hold-out boxes with date windows, and a data-volume estimate.
- **§2.1:** added monthly hotspot shares by province [52]; filled in the Pampeana months.
- **§2.2:** added INTA's earlier 785,238 ha estimate for Corrientes [12].
- **§2.3:** SMN open-data pages returned HTTP 403.
- **§2.5:** added the Senate session details from Infobae [49].
- **§3:** cut the Satellites On Fire row to a link to 01 §5. Added access status for each actor.
- **Other:** used the M1–M4 names. Linked label windows to 05 §5.5 and VZA to 02 §2.2. Cited Cavallero et al. 2023 directly [45]. Updated the gaps in §5.
