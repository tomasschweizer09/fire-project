# W1: Satellites On Fire, the company

Researcher: W1. Research date: 2026-12-09. All sources were opened and read on that date. Full references are in [Sources](#sources) at the end.

**Labels used in this file**

| Label | Meaning |
|---|---|
| **CONFIRMED** | The company says it: its website, web app, GitHub, job ads, or its own submissions to MIT Solve, Earthshot and the Argentine Foreign Ministry. "Confirmed" only means *the company claims it*. It does not mean an independent party checked it. |
| **REPORTED** | A third party says it (press, partners, databases). Many press numbers come straight from company interviews, so treat them as company claims passed on by the press. |
| **INFERRED** | My own deduction. The reasoning is given each time. |

---

## 1. Summary (TL;DR)

- **What it is.** Satellites On Fire (SoF) is an Argentine startup, legal name SOFARG S.A.S. [S12]. Three secondary-school students at ORT Buenos Aires founded it in 2020 [S14][S16]. It sells a **software-only wildfire early-warning platform**: satellite hotspot detection, AI smoke cameras, lightning monitoring, deforestation alerts, fire-spread simulation, and alerts sent by WhatsApp, email, push and SMS [S1][S3]. **CONFIRMED.**
- **It runs no satellites of its own.** It aggregates public satellites (NASA, NOAA, ESA and others) and adds its own AI layer on top [S16][S14][S3]. **CONFIRMED.**
- **The key technical finding.** The public JavaScript bundle of its web app lists every satellite source label the app knows about [S3]:
  - GOES-16, 17, 18 and 19
  - VIIRS on Suomi NPP, NOAA-20 and NOAA-21
  - MODIS on Terra and Aqua
  - Sentinel-3 A and B
  - Landsat-8 and 9
  - Himawari-9 "WLF"
  - Meteosat-12
  - Global Forest Watch integrated alerts
  - two in-house sources, **`sr-goes` and `sr-goes-v2`**, which the app shows as **"detección con inteligencia artificial propia"** (detection with our own AI)

  These names are **CONFIRMED** as strings in the company's code. The key excerpts are quoted in §4.1, so the evidence survives a redeploy.
- **What "sr-goes" is.** A December 2025 interview with the CEO says **"sr-goes-v2"** is the company's AI. It takes 2 km GOES imagery and sharpens it to 375 m with **super-resolution**, trained by supervised learning with neural networks [S32]. **REPORTED.** This matches the "AI super-resolution" claim in the company's 2024 MIT Solve entry [S10] and the VIIRS-sized footprint the app draws (§4.1).
- **Headline claims** (all company claims; none independently validated):
  - Alerts on average **35 minutes before NASA FIRMS** [S14][S16][S19]. The website says 25 minutes [S1].
  - **30% more fires** detected than NASA [S11][S19].
  - Cameras detect fires within 3 minutes [S1].
  - About **10–15% of alerts may be false positives** [S3].
- **Status as of late 2026:**
  - $2.7M seed round led by Dalus Capital (April 2026) [S14][S15]. US$3.6M raised in total, counting investment and financing [S18].
  - First commercial member of the **FireSat Early Adopter Program** (September 2026) [S17].
  - Covers all of Spain for **Allianz** since summer 2026 [S19].
  - **Earthshot Prize 2026 finalist**. It **did not win**: the Clean Our Air winner was Mahindra Last Mile Mobility [S18][S23].
  - Claims 70,000+ users, 21 countries and 92 million monitored hectares [S20][S22].
- **What could not be found:**
  - model architectures, training data details, hyperparameters
  - independent accuracy validation
  - any patent filing (the company calls its models "patentados" [S13])
  - academic papers by team members
  - a current ML or backend job listing

---

## 2. Company profile and history

### 2.1 Founders and team

| Person | Role | Technical background | Label / source |
|---|---|---|---|
| Franco Rodríguez Viau | CEO, co-founder | ORT graduate. Studied one year of AI engineering, then left to work on the startup full time. 22 years old in April 2026. Named to MIT Technology Review's Innovators Under 35 Latin America list in 2025, as a "Pioneer". | REPORTED [S16][S14][S26] |
| Ulises López Pacholczak | CTO (2024), co-founder | The company describes him as "#1 Argentinian programmer in the International Olympiads of Informatics". The IOI statistics site lists him with 2 appearances for Argentina, but the page I read does not show years or medals. | CONFIRMED (role, IOI claim) [S10]; REPORTED (IOI listing) [S27] |
| Joaquín Chamo | COO (2024), co-founder | No technical background found. | CONFIRMED [S10] |
| Unnamed AI lead | AI | "Machine Learning consultant for Oxford and researcher for NASA and ESA" | CONFIRMED [S10] |
| Unnamed tech lead | Engineering | "worked as CTO for 5 years" | CONFIRMED [S10] |

- The website says its technology "fue desarrollada por expertos con experiencia en NASA y la ESA" (was developed by experts with NASA and ESA experience) [S1]. **CONFIRMED**, but no names are given.
- A one-pager on the Argentine Foreign Ministry site shows an AI lead, a sales lead, an operations lead and a tech lead [S13].
- The public GitHub organization lists two member accounts [S4]. **CONFIRMED.**

**Team size over time.** These figures come from different sources and may count people differently, for example whether part-timers are included.

| Date | Team size | Source |
|---|---|---|
| Jan 2024 | 9 | [S24] |
| Apr 2024 | 3 full-time, 4 part-time, 4 contractors | [S10] |
| Aug 2024 | 13 | [S25] |
| n.d. (probably 2024–25) | 17 | [S13][S12] |
| Apr 2026 | 24 | [S16] |

### 2.2 Timeline

| Date | Event | Label / source |
|---|---|---|
| 2020 | Founded as a school project at ORT Buenos Aires. The trigger was the Córdoba wildfires, which destroyed homes of family friends. The founders interviewed 80+ firefighters and rebuilt the first version from scratch. | REPORTED [S14][S16] |
| Mar 2021 | First public code: a Colab-style notebook that maps GOES-16/17 **ABI-L2-FDCF** fire-mask pixels with folium (see §4.2). | CONFIRMED [S5][S6] |
| Dec 2022 | Forks of YOLOv5 training on AWS SageMaker and of a YOLOv5 + DeepSORT tracker. These are probably the start of the camera product (INFERRED, §4.4). | CONFIRMED [S4] |
| 2022 | The Foreign Ministry page lists SOFARG S.A.S. as "founded 2022, Córdoba". INFERRED: this is probably the date and place of legal incorporation, not the start of the project. | CONFIRMED [S12] |
| Jan 2024 | Contract with the Consejo Nacional de Bomberos Voluntarios. Raised US$400k at a US$3M valuation from Draper Cygnus and others. Prizes from MIT/ITBA (US$20k) and START Fellowship (US$40k). Selected for Techstars Tel Aviv. | REPORTED [S24]; CONFIRMED [S10] |
| Apr 2024 | MIT Solve Global Climate Challenge entry, which has the most detailed technical description (§4). 19,000 users in 11+ countries. | CONFIRMED [S10] |
| Aug 2024 | 25,000+ users. Firefighter council deployment in 60 localities. Round of US$700k. Valuation US$1M. | REPORTED [S25] |
| Jun 2025 | Second MIT Solve entry: "imagery every 5 minutes", "30% more fires than NASA's system". | CONFIRMED [S11] |
| Aug 2025 | Córdoba's Ministerio de Seguridad signs an agreement with SoF. Reported terms: a free trial over 1 million ha, after which the province asked to extend it to about 16 million ha. A pilot in Despeñaderos detected fires on average 30 minutes before NASA's public system. A 1–2 year tender could follow if the system is confirmed to work. No primary Córdoba government source was found. Both reports point to a La Voz article that I could not open. | REPORTED [S33][S34] |
| Nov 2025 | Franco Rodríguez Viau named to MIT TR Innovators Under 35 LatAm (2025 list). | REPORTED [S26] |
| Dec 2025 | CEO interview names the super-resolution model "sr-goes-v2" (2 km → 375 m) and describes the smoke detector as adapted YOLO-type networks. | REPORTED [S32] |
| Apr 2026 | US$2.7M seed round led by Dalus Capital, with Draper Associates, Draper Cygnus, Savia, Avesta, Zenani, Air Capital and others. 55,000+ users. 600+ fires assisted in 2025. Revenue of "hundreds of thousands of dollars per year", targeting US$1M in 2026. First hire in Montevideo. | REPORTED [S14][S15][S16] |
| Jul 2026 | Allianz Seguros (Spain) launches a nationwide early-detection system built on SoF, covering more than 50 million hectares in an initial summer phase. | REPORTED [S19] |
| Aug 2026 | Public fork of the **Cell2Fire** fire-spread simulator, "for the Satellites on Fire wildfire simulation pipeline". | CONFIRMED [S7] |
| Sep 2026 | First commercial company in FireSat's Early Adopter Program (Earth Fire Alliance, Google.org, Muon Space). | REPORTED [S17] |
| Sep–Nov 2026 | Earthshot Prize finalist in Clean Our Air. Winners were announced 17 Nov 2026 in Mumbai; SoF did not win. | REPORTED [S18][S20][S23] |
| Oct 2026 | Early talks with organizations in Indonesia (peat fires). | REPORTED [S21] |
| 10 Nov 2026 | Last-modified date of the deployed web app, which shows the product is actively maintained. | CONFIRMED (HTTP header observed by W1) [S3] |

**Funding figures conflict across sources.**
- 2024 rounds were reported as US$400k [S24], US$500k [S10], US$700k [S25] and US$900k "in 2023" [S16].
- Valuations were reported as US$3M in January 2024 [S24] and US$1M in August 2024 [S25].
- The 2026 seed is US$2.7M in most sources. Infobae's lede says US$2.6M [S16].
- Total raised is US$3.6M "between investment and financing" [S18].

Treat all of these as approximate.

---

## 3. Product, customers, pricing and regions

### 3.1 What they detect and offer (CONFIRMED [S1][S3])

| Module | What it does | Company claim |
|---|---|---|
| Satellite hotspot detection | Processes "imágenes de múltiples satélites cada 10 minutos". Also watches neighbouring properties. | "Detectamos incendios … 25 minutos antes que cualquier sistema satelital público" [S1] |
| AI cameras | Optical or thermal cameras on towers rotate 360° and look for smoke columns. The cameras can be the client's own or a partner's. | Fire within 3 minutes, smoke within 5 minutes [S1]. 75% of fires within 3 minutes and 90% within 5 minutes [S10]. |
| Lightning | Lightning strikes shown as their own category (code 101, "rayo") | "detecciones cada 20 segundos" [S3] |
| Deforestation | Global Forest Watch integrated alerts | "resolución de 10 metros" [S3] |
| Fire-spread simulation | "inteligencia artificial para estimar la evolución del incendio según condiciones meteorológicas, topografía y vegetación". Users request it by replying to the WhatsApp alert and get back a video or GIF. | [S3] |
| Weather layers | Wind, temperature, humidity and pressure layers (labelled "windy" in the code) | [S3] |
| User reports | Users can report fires manually and vote "Is this a real fire?" on each hotspot. The company says the votes "help calibrate the AI for your territory". | [S3] |
| Risk reports | Burned area over 10 years and hectares that could have been saved | [S1] |

**What SoF does not do:**
- It **does not claim to predict ignitions**: "Nuestro sistema no prevé los incendios, pero puede detectarlos apenas comienzan" (our system doesn't foresee fires, but it can detect them as soon as they start) [S25].
- An earlier article mentions *planned* ignition-risk prediction [S24]. I found no evidence that it shipped.

**Hotspot colour classes in the app (CONFIRMED [S3]):**

| Colour | Meaning |
|---|---|
| Red | High probability |
| Orange | Medium probability |
| Yellow | Low probability |
| Violet | "detección con inteligencia artificial propia" (own AI) |

### 3.2 Customers and partners

| Customer / partner | Type | Label / source |
|---|---|---|
| Consejo Nacional de Bomberos Voluntarios (Argentina) | Firefighters. Reported deployment at 60 localities (2024), later 70 stations. | REPORTED [S24][S25][S20] |
| Pomera Maderas; Provincia de La Pampa (Defensa Civil) | Forestry company; provincial government | CONFIRMED (case studies) [S1] |
| Forestal Argentina, Parques Nacionales | Forestry company; national parks | REPORTED [S16] |
| Genneia + Fundación Patagonia Natural | Energy company and NGO (conservation project) | CONFIRMED [S2] |
| Aon | Insurer. Integrates SoF into its forestry policies in Latin America; a parametric product is planned. | REPORTED [S14][S15] (no Aon statement found) |
| Allianz Seguros (Spain) | Insurer. Nationwide monitoring from summer 2026. | REPORTED [S19] |
| Provincia de Córdoba, Ministerio de Seguridad | Government. Agreement of Aug 2025: free trial over 1M ha, extension to about 16M ha requested. | REPORTED [S33][S34] (no primary government source found) |
| Watch Duty (US) | Partner for the US expansion, and shares FireSat data distribution | REPORTED [S14][S17] (no Watch Duty statement found) |
| Estado de México | Government. Brigade deaths reportedly fell. | REPORTED [S16][S25] |
| Clients in Ghana and the Philippines | Mixed | REPORTED [S16]; CONFIRMED (country list) [S12] |

### 3.3 Pricing and business model

| Date | Pricing | Source |
|---|---|---|
| Apr 2024 | Freemium B2B SaaS. Satellite monitoring **US$0.40 per hectare per year**. Cameras **US$6,500 per camera per year**. 30-day free trial. Discounts for Indigenous communities and firefighters. | CONFIRMED [S10] |
| Apr 2026 | **US$0.02–10 per hectare per year** depending on tier | REPORTED [S14] |
| Apr 2026 | Basic map viewing is free at app.satellitesonfire.com. Alerts are paid. Subscriptions are priced per hectare and per camera. | REPORTED [S16] |
| Late 2026 | Custom quote via a demo form | CONFIRMED [S3] |

### 3.4 Scale and regions (all company figures)

| Metric | 2024 | 2025 | 2026 |
|---|---|---|---|
| Users | 19k (Apr) [S10]; 25k (Aug) [S25] | 42k (one-pager, n.d.) [S13] | 55k (Apr) [S14]; 70k (Sep–Oct) [S1][S20] |
| Countries | 11 [S24][S10] | 19 [S13] | 21 [S14][S20] |
| Hectares monitored | ~200M [S24][S10] | n/a | 92M [S17][S20] |
| Fires assisted | 110 real fires in one month [S25] | "600+ in 2025" [S14][S15] vs. "2,000+ in 2025" [S20][S21] | 95 per month [S1] |

Contradictions to flag:
- **Fires assisted in 2025.** "600+" (April 2026) and "2,000+" (October 2026) describe the same year. The website's "95/month" works out to roughly 1,100 a year.
- **Hectares in 2024.** The Solve 2024 page contradicts itself: "over 200 million hectares" in one place and 190 million in its impact section [S10].
- **Hectares monitored** fell from about 200M to 92M. INFERRED: the definition probably changed, for example from all territory covered to paid zones under active monitoring.
- **Allianz warnings.** Earthshot says 100,000+ warnings were sent in two months [S20]. Forbes says 1.2 million [S18].

**Regions:**
- The core market is Latin America: Argentina, Chile, Colombia, Mexico and Paraguay in 2024 [S10].
- The Foreign Ministry page adds Ecuador, Guatemala, Panama, the Philippines, Ghana and the US [S12].
- Spain since 2026 [S19].
- Expansion targets are the US, Brazil, Canada, South Africa, Uruguay and Indonesia [S12][S15][S21].
- The satellite layer covers "todo América" [S1]. The app also handles Himawari (Asia-Pacific) and Meteosat (Europe and Africa) sources [S3].

---

## 4. Technology: what is known

### 4.1 Satellites and sensors

| Evidence | What it says | Label |
|---|---|---|
| Website [S1] | Satellite data "cada 10 minutos de todo América". The page mentions NASA FIRMS and CONAE as public alternatives. | CONFIRMED |
| MIT Solve 2024 [S10] | "We combine 6 satellites with ground-based cameras". Uses thermal infrared and near infrared. Imagery every 10 minutes, compared with NASA FIRMS "4 times a day". Detects fires as small as 20 m × 20 m. | CONFIRMED |
| Solve 2025 / Foreign Ministry / one-pager [S11][S12][S13] | Satellites "providing imagery every 5 minutes" | CONFIRMED |
| Press, 2026 [S14][S15][S16] | ">8 satellites across NASA, NOAA and ESA" [S14]; ">10 satellites" [S15][S16] | REPORTED |
| Allianz [S19] | "combines data from multiple satellite constellations — both geostationary and polar" | REPORTED |
| **Web app JS bundle [S3]** | Source labels: `noaa-goes16`, `noaa-goes17`, `noaa-goes18`, `noaa-goes19`, `VIIRS Suomi NPP`, `VIIRS NOAA-20`, `VIIRS NOAA-21`, `MODIS Terra`, `MODIS Aqua`, `VIIRS 1.0`, `Sentinel-3 A`, `Sentinel-3 B`, `Landsat-8`, `Landsat-9`, `Himawari-9 WLF`, `Meteosat-12`, `gfw-integrated-alerts`, `sr-goes`, `sr-goes-v2`, `user` | CONFIRMED (strings in the company's code; see the note below) |
| FireSat (2026) [S17] | SoF will integrate FireSat data into its platform. The first 3 operational FireSat satellites reached orbit in July 2026. | REPORTED |

**Verbatim excerpts from the bundle** (`/static/js/main.3e38c89c.js`, deployed 2026-11-10, read 2026-12-09):
- The bundle file name is a content hash, so it will change at the next deploy and these claims can then no longer be re-checked at [S3].
- Long identifiers were cut. Otherwise the text is exactly as served.

(a) Source labels and how they map to categories (function `lse`):
```js
if("sr-goes"===e||"sr-goes-v2"===e)return ase[0];
if("noaa-goes16"===e||"noaa-goes17"===e||"noaa-goes18"===e||"noaa-goes19"===e)return ase[t];
if("VIIRS Suomi NPP"===e||"VIIRS NOAA-20"===e||"VIIRS NOAA-21"===e||"VIIRS N20"===e||"VIIRS N21"===e||"Sentinel-3 A"===e||"Sentinel-3 B"===e||"Landsat-8"===e||"Landsat-9"===e||"Himawari-9 WLF"===e)return ase[t];
if("MODIS Terra"===e||"MODIS Aqua"===e||"VIIRS 1.0"===e||"Meteosat-12"===e){if(t>=0&&t<=35)return ase[15];if(t>35&&t<=65)return ase[14];if(t>65&&t<=100)return ase[13]}
```
(b) Category label map. Code 0 is "own AI", 10–15 and 30–35 are the FDC fire classes, 101 is lightning, -1 is a user report:
```js
const ase={"-1":ei.t("reportado-por-usuario"),0:ei.t("deteccion-ia"),10:ei.t("procesado"),30:ei.t("procesado"),11:ei.t("saturado"),31:ei.t("saturado"),12:ei.t("contaminado-por-nubes"),32:ei.t("contaminado-por-nubes"),13:ei.t("probabilidad-alta"),33:ei.t("probabilidad-alta"),90:ei.t("probabilidad-alta"),14:ei.t("probabilidad-media"),34:ei.t("probabilidad-media"),50:ei.t("probabilidad-media"),15:ei.t("probabilidad-baja"),35:ei.t("probabilidad-baja"),20:ei.t("probabilidad-baja"),101:ei.t("rayo")}
```
Colours: `const cse={"-1":"#007D8C",0:"#996DD7",10:"#771717",…`. The value `#996DD7` is the violet that the in-app FAQ calls "detección con inteligencia artificial propia".

(c) How sources are grouped for drawing:
```js
return t.includes("goes")&&!t.includes("sr")?"goes":t.includes("himawari")?"himawari":t.includes("modis")||t.includes("sentinel")||t.includes("meteosat")?"modis_sentinel_meteosat":t.includes("gfw")?"gfw":t.includes("landsat")?"landsat":t.includes("viirs")||t.includes("sr")?"viirs_sr":"default"
```
(d) Footprint radius (metres) per group:
```js
O4={goes:1e3,himawari:1e3,modis_sentinel_meteosat:500,gfw:15,viirs_sr:187.5,landsat:15,default:187.5}
```

**What the bundle shows, and how I read it** (my own check on 2026-12-09):

1. **Codes 10–15 and 30–35 match the GOES fire product.** The app gives GOES hotspots the categories processed, saturated, cloud-contaminated, high, medium and low probability, under codes 10–15 and 30–35. These are the fire-mask codes of the NOAA GOES ABI L2 Fire Detection and Characterization (FDC) product. The same codes appear, with comments, in SoF's own 2021 notebook [S6]. So for the GOES sources **they ingest NOAA's FDC product as-is.** CONFIRMED by their code. For what FDC is and how it works, see [03_methods_classical.md](03_methods_classical.md).
2. **MODIS, "VIIRS 1.0" and Meteosat-12 use a 0–100 confidence scale.** The app splits it into low (0–35), medium (36–65) and high (66–100). This matches the percentage confidence used in MODIS-style active-fire products. VIIRS SNPP/N20/N21, Sentinel-3, Landsat and Himawari use other category codes. INFERRED: they ingest each provider's ready-made fire product and normalise it to three confidence classes.
3. **`sr-goes` and `sr-goes-v2` are their own AI class.** Both map to category 0, "detección-ia", shown in violet.
   - The app draws them with the same footprint as VIIRS: a radius of 187.5 m, which is half of a 375 m pixel. Plain GOES is drawn with a 1,000 m radius, half of its 2 km pixel.
   - The code that sorts sources into groups sends any name containing "sr" (and not plain "goes") to the `viirs_sr` group.
   - **REPORTED:** the December 2025 CEO interview says "La IA de SoF, llamada sr-goes-v2, se entrena para tomar las imágenes rápidas, pero de baja resolución (2 km)" (SoF's AI, called sr-goes-v2, is trained to take the fast but low-resolution images) and uses "Super Resolution … (2 km a 375 m)" [S32].
   - The 375 m figure matches the 187.5 m drawing radius, and it fits the "AI super-resolution algorithm" claim in [S10] ("50% more wildfires" than the NOAA GOES algorithm). The "v2" suffix points to at least two model generations.
   - Still **not public:** the model's inputs (which bands, how many time steps), its architecture beyond "neural networks", and its training labels.
4. **GOES-19 is in the list.** GOES-19 replaced GOES-16 as operational GOES-East on 7 April 2025 [S28], so the source list is current. INFERRED: GOES-East is the main geostationary source over Argentina. See [02_data_sources.md](02_data_sources.md).
5. **"Himawari-9 WLF"** (JAXA's wildfire product) and **Meteosat-12** (the first Meteosat Third Generation imager) suggest coverage outside the Americas, for example Spain for Allianz and Asia-Pacific. INFERRED.

**"Every 5 minutes" vs "every 10 minutes".** In ABI scan Mode 6, the default since April 2019 [S35]:
- the **full disk** (which includes Argentina) is scanned every 10 minutes
- **CONUS/PACUS** sectors are scanned every 5 minutes
- two **1000 km × 1000 km mesoscale sectors** are scanned every 60 seconds, or one sector every 30 seconds "if scanning the same domain" [S35]

The CONUS/PACUS sectors cover North America. The NOAA page does not say where mesoscale sectors are placed. My understanding (INFERRED) is that NOAA steers them toward events of interest, mostly in North America, and that they cannot be relied on over Argentina.

INFERRED: there are two possible explanations for the "5 minutes" claim:
1. It describes coverage in North America (CONUS sectors), or it comes from combining several satellites.
2. Less often, it reflects a mesoscale sector that happens to sit over South America.

Recent company sources say "every 10 minutes" [S1][S16][S36]. **For our planning, use 10 minutes as the GOES refresh over Argentina.** See [02_data_sources.md](02_data_sources.md), which owns satellite and scan-mode facts.

### 4.2 Their 2021 GOES notebook: what the first version looked like

The archived repo `GOESDetection` ("Live Fire Detection") [S5][S6] was archived on 30 Apr 2025, has 4 commits, and is licensed CC BY-NC-ND 4.0. CONFIRMED. What the notebook does:

1. It reads `ABI-L2-FDCF` (the full-disk FDC product) anonymously from the `noaa-goes16` public AWS bucket with `s3fs` (`anon=True`). The files are GOES-16 and GOES-17 scans from day 068 of 2021.
2. It opens the NetCDF file with `netCDF4` and converts the satellite's x/y scan angles to latitude and longitude using the `goes_imager_projection` constants.
3. It keeps pixels whose `Mask` value is 10–15 or 30–35. These are fire categories, and 30–35 are the "temporally filtered" versions.
4. It plots the detections on a `folium` map. It has no region filter, no confidence threshold and no alerting.

Code quirks:
- **A real bug: it stores only the first matching pixel per row** (`m[0]`), so it misses detections.
- **Misleading names, not a bug:** inside `lat_lon_reproj`, the scan angles are given confusing names: `lat_rad_1d = …['x']` and `lon_rad_1d = …['y']`. The formula still uses them in the right places. The function returns `lon, lat` and the caller unpacks `lon, lat,mask = lat_lon_reproj(dataset)`, so **the plotted coordinates are correct**.

**License:** CC BY-NC-ND 4.0 (no commercial use, no derivatives). Do not copy this notebook into our public repo. Rewrite the same idea from NOAA documentation instead.

**Why this matters for us (INFERRED):** SoF's first prototype was essentially **"use the ready-made product"**: read NOAA's GOES fire product from AWS and plot it. That is our **M2** (see `plan.md` for the M1–M4 milestones). Over five years the company added its own AI, more satellites and cameras on top.

### 4.3 Cloud and software stack

| Component | Evidence | Label |
|---|---|---|
| **AWS**: Lambda, DynamoDB, Cognito, AppSync, S3 | Listed in the 2024 Solve entry [S10] | CONFIRMED |
| Web app served from **Amazon S3 behind CloudFront** | HTTP headers `Server: AmazonS3`, `Via: … CloudFront`, `X-Amz-Cf-Pop: EZE50` (Buenos Aires edge), observed 2026-12-09 [S3] | CONFIRMED (observed) |
| **GraphQL / AppSync, Cognito, Amplify** | Many occurrences of `appsync`, `cognito`, `amplify` and `graphql` in the bundle [S3] | CONFIRMED (observed) |
| Frontend: **React**, Redux, Material UI, Leaflet / Mapbox, AWS Amplify | Frontend job ad [S8]; Solve 2024 [S10]. The bundle contains Mapbox `satellite-v9` and `streets-v11` styles and Leaflet [S3]. | CONFIRMED |
| Progressive web app plus an Android Play Store app. The iOS app is "in development". | [S10][S3] | CONFIRMED |
| **Python** for data and ML | Forks of satpy (2024), YOLOv5 and DeepSORT (2022), Cell2Fire (2026). The 2021 notebook. Python is a "nice to have" in the frontend ad. [S4][S7][S8][S31] | CONFIRMED (repos); INFERRED (Python is the main data/ML language) |
| ML training on **AWS SageMaker** | Fork `YOLOv5-TrainingJob-SageMaker`, Dec 2022 [S4] | CONFIRMED that they forked it; INFERRED that they used it |
| **satpy** (Pytroll) | Fork of `pytroll/satpy`, last updated Mar 2024 [S31] | CONFIRMED (fork exists). INFERRED: they read raw ABI radiances (Level 1b), not only L2 fire products, which a super-resolution model would need. Whether the fork contains their own changes could not be determined. |
| Alerts by WhatsApp, email, push, SMS | [S1][S3]. One occurrence of the string "twilio" in the bundle. | CONFIRMED (channels); INFERRED, low confidence (Twilio as the SMS/WhatsApp provider) |

No public ML or backend job listing was found:
- Searched: Techstars job board, python.org.ar, general web search for Getonbrd / LinkedIn / Computrabajo.
- The Techstars board lists only an expired Frontend Developer role [S8][S9].
- LinkedIn job pages could not be opened without logging in.

### 4.4 Cameras (smoke detection)

- **CONFIRMED** [S1][S10]:
  - AI on RGB (and thermal) camera images.
  - Cameras on towers rotate 360°.
  - The system connects to clients' existing cameras.
  - The product was "in beta" in 2024.
- **REPORTED** [S32]: the smoke model uses "aprendizaje supervisado con redes neuronales" (supervised learning with neural networks), "específicamente versiones adaptadas de algoritmos como YOLO" (specifically adapted versions of algorithms like YOLO). It is trained on many smoke images taken in different light, cloud, distance and camera-quality conditions.
- **INFERRED** from the December 2022 forks of YOLOv5 and DeepSORT [S4]:
  - The first camera detector was probably a **YOLOv5 object detector** trained to find smoke plumes.
  - **DeepSORT tracking** would follow a plume across frames, which helps reject transient false positives such as clouds or dust.
  - Training probably ran on SageMaker.
  - The current model may differ. For smoke-detection literature, see [04_methods_ml.md](04_methods_ml.md).
- Cameras are out of scope for our satellite-only project.

### 4.5 Fire-spread simulation

- **CONFIRMED** [S7]: `cell2fire-sof` is a packaged fork of **Cell2Fire v0.11** (GPL-3.0). Cell2Fire is a cell-based forest-fire growth model by Pais et al., 2021, Frontiers in Forests and Global Change. The fork:
  - is described as "for the Satellites on Fire wildfire simulation pipeline"
  - fixes Canadian **FBP (Fire Behavior Prediction) fuel-type** parsing and the reading of curing data
  - ships a `linux_x86_64` wheel
- **INFERRED:** the "AI spread prediction" is at least partly a **physics and empirical simulator** (Cell2Fire with FBP fuels), not a pure neural network. It is driven by weather, terrain and fuel maps. ML may be used for inputs or calibration, but I found no evidence either way.
- The Linux wheel suggests it runs as a cloud batch job, for example a container on AWS. INFERRED.

### 4.6 Lightning

- **CONFIRMED** [S3]: "detecciones cada 20 segundos".
- No provider is named. The bundle does not contain "GLM", "Vaisala", "Blitzortung" or "Earth Networks".
- **INFERRED (low–moderate confidence):** a 20-second refresh matches exactly the file cadence of the GOES **Geostationary Lightning Mapper (GLM)** Level 2 product. Each GLM L2 file "contains a set of flashes … for a 20 second period" [S30], and GLM is free on the same NOAA buckets as ABI. A commercial ground network is also possible.

### 4.7 Training data and labels

- **CONFIRMED / REPORTED:**
  - "más de 90,000 eventos de 21 países" validated in the field [S1]
  - "more than 20,000 field-validated fire reports … the largest such database in Latin America" [S14]
  - user votes on each hotspot "help calibrate the AI for your territory" [S3]
  - user-reported fires feed the system [S3][S25]
- **INFERRED:** they have built a **proprietary label set** of confirmed true and false fires, tagged with the satellite source. This is likely their main competitive asset, more than any model architecture. With these labels they can:
  - train a classifier that filters false positives from FDC, VIIRS and the other products
  - adjust thresholds per region ("calibrate for your territory")
- How the labels are collected, cleaned or used in training is not public. See [05_datasets.md](05_datasets.md) for public label sources we can use instead.

---

## 5. Performance claims, checked for consistency

| Claim | Where | Notes |
|---|---|---|
| 35 min average before NASA (FIRMS) | [S14][S16][S18][S19][S20][S21] | Most repeated claim. No methodology, sample size or definition of the starting point (ignition, first satellite pass, or FIRMS publication). |
| 25 min before "any public satellite system" | Website [S1] | Differs from the 35 min figure. |
| "hours faster than NASA" / up to 3 h | [S11][S13][S16] | Best cases, not averages. |
| Case: alarm at 01:40, FIRMS 09:00, CONAE 14:00 (Concarán, San Luis) | Website testimonial [S1]; TNW mentions a 1:40 a.m. case "seven hours before NASA" [S14] | A single anecdote. TNW cites Newsweek (Nov 2025), but I could not find or open that Newsweek article. |
| Case: a national park fire detected 17 min after ignition; NASA ~2 h later | [S18][S21] | Single anecdote. |
| 50% more fires than the NOAA GOES algorithm (super-resolution) | Solve 2024 [S10] | Only appears in 2024. |
| 30% more fires than NASA; false negatives −40% in early stages | Solve 2025 [S11]; Allianz [S19] | No baseline defined. |
| Cameras: 75% of fires within 3 min, 90% within 5 min | [S10] | Self-reported. |
| False positives ~10–15% of alerts | In-app FAQ [S3] | **The only false-alarm figure found.** It covers controlled burns, sun reflections and similar. |
| Minimum fire size 20 m × 20 m | [S10] | Plausible only for Landsat/Sentinel-class sensors or for VIIRS on very hot fires. GOES alone cannot reliably see fires that small. INFERRED; see [03_methods_classical.md](03_methods_classical.md). |

**Is "35 min before FIRMS" plausible? (INFERRED)**
- **By June 2024**, FIRMS was serving geostationary detections from GOES, Himawari and Meteosat [S29].
  - They are labelled provisional.
  - They appear about **30 minutes or less after observation**.
  - They come with a warning of "significant errors of commission and/or omission" [S29].
  - The date they were first added is not in [S29]. A search result points to a 2022 FIRMS one-pager saying provisional GOES detections were added in fall 2022, but that PDF needs an Earthdata login and I could not open it.
- FIRMS' default layers are polar orbiters (VIIRS, MODIS), which pass over a given point only a few times a day.
- A pipeline that reads the GOES product or raw imagery directly from NOAA's cloud buckets as soon as it lands can therefore beat FIRMS by tens of minutes on average. Most of that lead comes from *revisit frequency* (10 min vs a few passes a day) and *skipping FIRMS' processing delay*, not necessarily from a smarter detector.
- The large "hours ahead" cases are probably fires that began between polar passes.
- This means **a hobby system reading GOES directly can capture much of the same latency advantage**.

---

## 6. Most likely architecture (INFERRED)

This is my reconstruction. Every box is inferred from the evidence above unless it cites a CONFIRMED source.

```
[Public satellite fire products]                     [Raw imagery]
 GOES-16/18/19 FDC (AWS bucket) [S3][S6]               GOES ABI L1b bands (via satpy?) [S31]
 VIIRS SNPP/N20/N21, MODIS, S3-SLSTR,                          |
 Landsat 8/9, Himawari-9, Meteosat-12 [S3]           Own AI "sr-goes(-v2)": super-resolution /
          |                                           detector, ~375 m output [S3][S10]
          v                                                    |
   Normalise to {high, medium, low, AI} classes <--------------+
          |
   Filter / dedupe / regional calibration using a label DB
   (90k events, user votes) [S1][S3]
          |
   Geofence vs client polygons ("distance_to_poly") [S3]
          |
   Alerts: WhatsApp / email / push / SMS (AWS backend:
   Lambda, DynamoDB, AppSync, Cognito) [S10][S3]
          |
   On request: spread simulation (Cell2Fire + FBP fuels,
   weather, terrain) -> GIF/video by WhatsApp [S7][S3]

 Parallel inputs: tower cameras (YOLO-type smoke detector) [S4][S10],
 lightning every 20 s (GLM?) [S3][S30], weather layers (Windy) [S3],
 GFW deforestation alerts [S3], user reports [S3]
```

**The "sr-goes" model.**

Known (REPORTED [S32]):
- Its name is "sr-goes-v2".
- It does super-resolution from 2 km GOES imagery to 375 m.
- It is trained by supervised learning with neural networks.
- Field staff label each alert as real, false or unconfirmed, and these labels are used to refine the models.

Probable details (INFERRED, medium–low confidence):
- **Inputs:** a short time series of GOES ABI brightness temperatures from the fire-sensitive bands. The main ones are about 3.9 µm (band 7) and about 11.2 µm (band 14), possibly plus 2.2 µm and cloud information.
- **Labels:** VIIRS 375 m detections, which overlap GOES at pass times and so act as "free" high-resolution labels, plus SoF's own field-validated events.
- **Model:** a convolutional network, for example an encoder-decoder (U-Net style) that upsamples to the 375 m VIIRS grid. The company says "AI" and "deep learning" [S12] but never names an architecture.
- The SageMaker fork [S4] suggests training on AWS.
- **The inputs, labels and architecture above are not confirmed.** This is the standard way to turn a coarse, frequent sensor into a sharper detector. It fits the reported 2 km → 375 m mapping (375 m is the VIIRS I-band pixel size) and the "50% more fires than the GOES algorithm" claim.
- For published versions of this idea (GOES-to-VIIRS downscaling, early detection on geostationary time series) and whether they can be reproduced, see [04_methods_ml.md](04_methods_ml.md). For the physics of bands 7 and 14 and contextual thresholds, see [03_methods_classical.md](03_methods_classical.md).

---

## 7. What this means for our project

The project's build order is M1 → M4 (defined in `plan.md`, "Shared conventions"). SoF built in a different order: GOES first in 2021, other sources later. That order is shown here only as history. **It does not change our milestone order.**

| SoF lesson | Implication for us (milestone) | Label |
|---|---|---|
| They combine many ready-made products rather than building a detector for each one | **M1:** start with FIRMS VIIRS NOAA-20/NOAA-21 NRT points for Argentina, sent to Telegram. No own detection yet. Do not plan on MODIS: Terra has ended and Aqua is expected to end around 2027 (see [02_data_sources.md](02_data_sources.md)). | INFERRED |
| Their v0 (2021) read the GOES fire product from the public AWS bucket and mapped it [S6]. Their speed advantage mostly comes from using geostationary data directly instead of waiting for FIRMS (§5). | **M2:** add GOES-19 `ABI-L2-FDCF` from the `noaa-goes19` bucket (anonymous access) as the faster source. Use 10-minute full-disk scans, crop to an Argentina bounding box, keep the mask codes listed in [03_methods_classical.md](03_methods_classical.md) §4.3 (project default 10, 11, 30, 31; SoF's 2021 notebook kept all of 10–15 and 30–35), and send to Telegram. Write our own code: SoF's notebook is CC BY-NC-ND and must not be copied into the public repo. | CONFIRMED (SoF history); INFERRED (advice) |
| Their own AI layer (sr-goes) arrived years after the product launched | **M3:** own classical threshold detector on GOES-19 bands, compared with FDC. **M4:** random forest or CatBoost on GOES pixel and neighbourhood features with VIIRS weak labels. A super-resolution network like sr-goes belongs to the optional deep-learning track, not the alert path. | REPORTED (sr-goes [S32]); INFERRED (advice) |
| Even they report 10–15% false alerts [S3] and rely on user voting | From M1 on, log every alert with an "is it real?" field so we build our own labels | CONFIRMED (figure); INFERRED (advice) |
| Field-validated labels are their moat | For M4, use VIIRS weak labels plus official Argentine records (see [05_datasets.md](05_datasets.md), [08_regional_context.md](08_regional_context.md)) | INFERRED |
| Cameras, lightning and spread simulation are add-ons | Out of scope for M1–M4 | — |

---

## 8. Gaps and open questions

| Gap | What I tried |
|---|---|
| Model architecture, inputs, training data and hyperparameters of `sr-goes` | Website, app bundle, GitHub, press, Solve, Earthshot, interviews. Only the name, the 2 km → 375 m mapping and "supervised neural networks" are public [S32]. |
| Independent validation of the 35-minute and 30%-more-fires claims | No third-party study found. All figures trace back to the company. |
| Patents ("modelos … patentados" [S13]) | No patent found. Queries run on 2026-12-10/11:<br>• Web searches for `"SOFARG" patente OR patent OR "solicitud de patente"` and `patent "Satellites On Fire" OR "SOFARG" OR "Rodriguez Viau"`: no matching filing.<br>• Google Patents: the page needs JavaScript and returned nothing readable. A scripted query was blocked by the tool's permission rules, so it was not run.<br>• INPI portal (portaltramites.inpi.gob.ar): only offers a login (ARCA) and bulletins, with no public patent search on that page.<br>No patent number appears in any source. Still open: a manual INPI or Espacenet search by applicant "SOFARG" or the founders' names. |
| Academic papers by team members | None found under the founders' names. The AI lead is unnamed. |
| Current ML or backend job listings | Only an expired frontend ad [S8]. Queries run: `getonbrd OR workana "Satellites On Fire"`, `"Satellites On Fire" GOES machine learning engineer job`, and a Spanish search for python developer jobs on Getonbrd / LinkedIn / Computrabajo. None found a listing. LinkedIn job pages need a login. |
| Lightning data provider | Not named. GLM is INFERRED. |
| Newsweek (Nov 2025) article cited by TNW | Not found, so not cited directly. |
| Aon and Watch Duty partnerships | Reported only by the press [S14][S15][S17]. No statement from Aon or Watch Duty was found. |
| Talks, podcasts, YouTube | No video or podcast found. Queries run: `youtube "Satellites On Fire" charla OR entrevista OR TEDx` and `Franco Rodríguez Viau entrevista podcast Satellites On Fire inteligencia artificial modelo`. Two written interviews were found and read: [S32] (technical; added in round 2) and [S36] (no model details). A separate search on "Ulises López Pacholczak" found only his LinkedIn profile and nothing technical. |
| Córdoba agreement terms | Only aggregator reports [S33][S34], which cite La Voz. The La Voz article and a Córdoba government press release were not found. |
| Reconciling 600+ vs 2,000+ fires assisted in 2025, and 200M (or 190M) vs 92M hectares | Contradictions in company-sourced figures. Unresolved. |

**Currency notes:**
- The most technical sources are **from 2021–2024**: the GOES notebook [S6], the YOLOv5/DeepSORT forks [S4], and Solve 2024 [S10]. The stack may have changed since.
- The bundle analysis [S3] reflects the app deployed on 10 Nov 2026 and is the most current technical evidence. Its key strings are quoted in §4.1 because the hashed file will disappear at the next deploy.
- The December 2025 interview [S32] is the most explicit statement about the models.
- Press articles from 2026 [S14]–[S23] are current, but they mostly repeat company talking points.

---

## Sources

All accessed 2026-12-09.

- [S1] Satellites On Fire, *Satellites On Fire – home page* (Spanish). https://www.satellitesonfire.com/ — Satellites On Fire. n.d. (content includes images dated 2025–2026).
- [S2] Satellites On Fire, *Impacto*. https://www.satellitesonfire.com/impacto — Satellites On Fire. n.d. (© 2026).
- [S3] Satellites On Fire, *web app* (HTML, HTTP headers and public JS bundle `/static/js/main.3e38c89c.js`, including the in-app FAQ). https://app.satellitesonfire.com/ — Satellites On Fire. Last-Modified 2026-11-10. Inspected with HTTP requests by W1 (keyword counts and context only; no private endpoints accessed).
- [S4] *Satellites On Fire – GitHub organization*. https://github.com/satellitesonfire — Satellites On Fire. n.d. (repos updated 2021–2026).
- [S5] *GOESDetection* repository ("Live Fire Detection"). https://github.com/satellitesonfire/GOESDetection — Satellites On Fire. 2021; archived 2025-04-30.
- [S6] *GOESDetection.ipynb* (raw notebook). https://raw.githubusercontent.com/satellitesonfire/GOESDetection/main/GOESDetection.ipynb — Satellites On Fire. 2021.
- [S7] *cell2fire-sof* repository. https://github.com/satellitesonfire/cell2fire-sof — Satellites On Fire. Last updated 2026-08-11.
- [S8] *Frontend Developer – Satellites On Fire* (job listing). https://jobs.techstars.com/companies/satellites-on-fire/jobs/35371217-frontend-developer — Techstars job board / Satellites On Fire. n.d. ("posted 6+ months ago"; closed).
- [S9] *Satellites On Fire – company page*. https://jobs.techstars.com/companies/satellites-on-fire — Techstars. n.d.
- [S10] *Wildfire early alert system* (MIT Solve 2024 Global Climate Challenge). https://solve.mit.edu/solutions/83552 — MIT Solve / Satellites On Fire. Last updated 2024-04-23.
- [S11] *Satellites On Fire* (MIT Solve 2025 Global Climate Challenge). https://solve.mit.edu/solutions/102011 — MIT Solve / Satellites On Fire. Last updated 2025-06-26.
- [S12] *Satellites on Fire* (Next from Argentina). https://cancilleria.gob.ar/es/nuevas-tecnologias/next-from-argentina/satellites-fire — Ministerio de Relaciones Exteriores (Cancillería), Argentina. n.d.
- [S13] *Satellites on Fire – one pager (español)*. https://cancilleria.gob.ar/userfiles/ut/satellites_on_fire_one_pager_espanol_1.pdf — Satellites On Fire via Cancillería. n.d. (probably 2024–2025, judging by its figures).
- [S14] Cristian Dina, *Argentine wildfire AI startup raises $2.7M after building a detection system that beats NASA's alerts by 35 minutes*. https://thenextweb.com/news/satellites-on-fire-wildfire-ai-raises-2-7m — The Next Web. 2026-04-06.
- [S15] Mathías Buela, *A los 16 años crearon una empresa para combatir incendios con satélites: ahora levantaron US$2,7 millones…*. https://www.forbesargentina.com/innovacion/a-16-anos-crearon-una-empresa-combatir-incendios-satelites-ahora-levantaron-us-27-millones-capital-buscan-radicarse-uruguay-n88762 — Forbes Argentina. 2026-04-06.
- [S16] Brisa Bujakiewicz, *Tiene 22 años y creó un sistema que detecta incendios forestales antes que la NASA*. https://www.infobae.com/tendencias/2026/04/13/tiene-22-anos-y-creo-un-sistema-que-detecta-incendios-forestales-antes-que-la-nasa/ — Infobae. 2026-04-13.
- [S17] Ignacio Alegre Irrazábal, *Esta startup argentina se suma al programa de Google y Bezos para combatir los incendios*. https://www.forbesargentina.com/innovacion/esta-startup-argentina-suma-programa-google-bezos-combatir-incendios-n97596 — Forbes Argentina. 2026-09-10.
- [S18] Ignacio Alegre Irrazábal, *La startup argentina que detecta incendios mejor que la NASA competirá por "el Oscar del medio ambiente"*. https://www.forbesargentina.com/innovacion/la-startup-argentina-detecta-incendios-mejor-nasa-competira-el-oscar-medio-ambiente-n98178 — Forbes Argentina. 2026-09-18.
- [S19] *Allianz launches in Spain an early wildfire detection system using artificial intelligence and satellite technology*. https://www.allianz.com/en/mediacenter/news/articles/260720-early-wildfire-detection-system-launch-in-spain.html — Allianz SE. 2026-07-20.
- [S20] *Satellites on Fire – 2026 Finalist, Clean our Air*. https://earthshotprize.org/winners-finalists/satellites-on-fire/ — The Earthshot Prize. 2026 (n.d.).
- [S21] Rhick Lars Albay, *AI wildfire platform Satellites on Fire seeks Indonesia partnerships as regional haze worsens*. https://www.eco-business.com/news/ai-wildfire-platform-satellites-on-fire-seeks-indonesia-partnerships-as-regional-haze-worsens/ — Eco-Business. 2026-10-19.
- [S22] Sage Helene, *AI-Powered Technology Detects Wildfires Faster To Better Protect Communities From Deadly Blazes*. https://mymodernmet.com/earthshot-prize-finalist-satellites-on-fire/ — My Modern Met. 2026-10-25.
- [S23] Ruth Wright, *Earthshot Prize 2026: 5 soluciones ganadoras contra la crisis climática en Mumbai*. https://es.euronews.com/2026/11/17/earthshot-prize-2026-5-soluciones-ganadoras-contra-la-crisis-climatica-en-mumbai — Euronews. 2026-11-17.
- [S24] Agustín Jamele, *Incendios forestales: tienen 19 años, usan IA para prevenirlos y su sistema ya superó a la NASA*. https://www.forbesargentina.com/innovacion/incendios-forestales-tienen-19-anos-usan-ia-prevenirlos-su-sistema-ya-supero-nasa-n47415 — Forbes Argentina. 2024-01-31.
- [S25] *Del liceo a valer más de US$ 1 millón: cómo un emprendimiento tecnológico previene incendios en América Latina*. https://www.elobservador.com.uy/ciencia-y-tecnologia/del-liceo-valer-mas-us-1-millon-como-un-emprendimiento-tecnologico-previene-incendios-america-latina-n5956272 — El Observador (Uruguay). 2024-08-16.
- [S26] *Innovators Under 35 2025* (Latin America list). https://opinno.com/en/story/innovators-under-35-2025 — Opinno / MIT Technology Review en español. 2025-11-26.
- [S27] *IOI Statistics – Argentina, people*. https://stats.ioinformatics.org/people/ARG — International Olympiad in Informatics. n.d.
- [S28] *NOAA's GOES-19 Now Operational as GOES East, Providing Critical New Data to Forecasters*. https://www.nesdis.noaa.gov/news/noaas-goes-19-now-operational-goes-east-providing-critical-new-data-forecasters — NOAA NESDIS. 2025-04-07.
- [S29] Diane Davies, *Geostationary Active Fire Detection Data in FIRMS* (FIRMS blog, June 2024). https://wiki.earthdata.nasa.gov/spaces/FIRMS/blog/2024/6 — NASA Earthdata / FIRMS. 2024-06-25.
- [S30] *NOAA GOES-R Series Geostationary Lightning Mapper (GLM) Level 2 Lightning Detection: Events, Groups, and Flashes*. https://catalog.data.gov/dataset/noaa-goes-r-series-geostationary-lightning-mapper-glm-level-2-lightning-detection-events-g — NOAA NCEI (via data.gov). 2018-01-19.
- [S31] *satellitesonfire/satpy* (fork of pytroll/satpy). https://github.com/satellitesonfire/satpy — Satellites On Fire. Last updated 2024-03-26.

Added in round 2 (accessed 2026-12-10/11):

- [S32] Ignacio Alegre, *"Lo que me llevó a iniciar todo este camino fue el horror de ver mi comunidad arder": Satellites on Fire, la startup que detecta incendios en minutos* (interview with Franco Rodríguez Viau). https://www.innovaciondigital360.com/entrevistas/satellites-on-fire-prevencion-incendios/ — InnovaciónDigital360. 2025-12-25.
- [S33] *Córdoba firma con Satellites on Fire para detección temprana de incendios*. https://www.descubre.vc/noticia/c-rdoba-firma-con-satellites-on-fire-para-detecci-n-temprana-de-incendios-2025-08-17 — Descubre.vc (no author given; cites La Voz). 2025-08-17.
- [S34] *Córdoba impulsa innovación con startup para detectar incendios forestales*. https://ecosistemastartup.com/?p=42476 — Equipo Ecosistema Startup (cites La Voz). 2025-08-17.
- [S35] *Advanced Baseline Imager Scan Mode Information*. https://www.nesdis.noaa.gov/advanced-baseline-imager-scan-mode-information (redirected from goes-r.gov/users/abiScanModeInfo.html) — NOAA NESDIS. n.d. (describes Mode 6 from 2 Apr 2019).
- [S36] Agustín Jamele, *Franco Rodríguez Viau: "Hay más de 100 inversores que nos dijeron que no antes de levantar US$ 2,7 millones"*. https://www.forbesargentina.com/innovacion/franco-rodriguez-viau-hay-mas-100-inversores-nos-dijeron-antes-levantar-us-27-millones-n92724 — Forbes Argentina. 2026-06-20.

---

## Revision log (round 2)

Changes made on 2026-12-11 in response to `judge/round_1.md`:

1. **Bundle evidence.** §4.1 now quotes the key JS-bundle strings verbatim: source labels, the category map, the grouping logic, the radius constants and the violet colour. It also notes that the hashed file cannot be re-checked after a redeploy.
2. **sr-goes.** A December 2025 CEO interview [S32] names "sr-goes-v2" and the 2 km → 375 m super-resolution, and describes the smoke model as adapted YOLO-type networks. The labels in §1, §4.1, §4.4 and §6 were updated from INFERRED to REPORTED where this applies.
3. **FIRMS date.** §5 no longer says geostationary data were added "in 2024". It now says FIRMS served them "by June 2024" [S29] and notes that the unopened 2022 one-pager may give an earlier date.
4. **Notebook.** §4.2 now says the lat/lon naming is misleading but the output coordinates are correct. It also adds the CC BY-NC-ND warning against copying the notebook.
5. **Scan modes.** §4.1 adds ABI Mode 6 cadences, including mesoscale 60 s / 30 s [S35], and sets 10 minutes as the planning figure for Argentina.
6. **Córdoba.** Added the August 2025 Córdoba Ministerio de Seguridad agreement [S33][S34] to §2.2, §3.2 and §8. No primary government source was found.
7. **Hectares.** Added the Solve 2024 190M vs 200M ha inconsistency to §3.4.
8. **Milestones.** Rewrote §7 to follow the project's M1–M4 order. SoF's GOES-first order is presented as history only. MODIS was dropped as a future source, and the mask codes now defer to 03 §4.3.
9. **Gaps.** §8 now lists the exact queries run for patents (INPI, Google Patents, web), video and podcast talks, and Getonbrd/Workana.

