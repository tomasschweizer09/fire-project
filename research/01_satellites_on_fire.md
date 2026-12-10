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

  These names are **CONFIRMED** as strings in the company's code. My reading is that "sr" means **super-resolution applied to GOES**, an approach the company described in its 2024 MIT Solve entry [S10]. That reading is **INFERRED**.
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
| Nov 2025 | Franco Rodríguez Viau named to MIT TR Innovators Under 35 LatAm (2025 list). | REPORTED [S26] |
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

**What the bundle shows, and how I read it** (my own check on 2026-12-09):

1. **Codes 10–15 and 30–35 match the GOES fire product.** The app gives GOES hotspots the categories processed, saturated, cloud-contaminated, high, medium and low probability, under codes 10–15 and 30–35. These are the fire-mask codes of the NOAA GOES ABI L2 Fire Detection and Characterization (FDC) product. The same codes appear, with comments, in SoF's own 2021 notebook [S6]. So for the GOES sources **they ingest NOAA's FDC product as-is.** CONFIRMED by their code. For what FDC is and how it works, see [03_methods_classical.md](03_methods_classical.md).
2. **MODIS, "VIIRS 1.0" and Meteosat-12 use a 0–100 confidence scale.** The app splits it into low (0–35), medium (36–65) and high (66–100). This matches the percentage confidence used in MODIS-style active-fire products. VIIRS SNPP/N20/N21, Sentinel-3, Landsat and Himawari use other category codes. INFERRED: they ingest each provider's ready-made fire product and normalise it to three confidence classes.
3. **`sr-goes` and `sr-goes-v2` are their own AI class.** Both map to category 0, "detección-ia", shown in violet.
   - The app draws them with the same footprint as VIIRS: a radius of 187.5 m, which is half of a 375 m pixel. Plain GOES is drawn with a 1,000 m radius, half of its 2 km pixel.
   - The code that sorts sources into groups sends any name containing "sr" (and not plain "goes") to the `viirs_sr` group.
   - **INFERRED (moderate confidence):** "sr-goes" is a super-resolution model that takes GOES ABI imagery and outputs detections on a grid of about 375 m, the size of a VIIRS I-band pixel. This fits two company claims in [S10]: an "AI super-resolution algorithm" that detects "50% more wildfires" than the NOAA GOES algorithm, and algorithms that "quadruple the resolution of satellite images". The "v2" suffix suggests at least two model generations.
   - Caveat: the 187.5 m radius could just be a display choice.
4. **GOES-19 is in the list.** GOES-19 replaced GOES-16 as operational GOES-East on 7 April 2025 [S28], so the source list is current. INFERRED: GOES-East is the main geostationary source over Argentina. See [02_data_sources.md](02_data_sources.md).
5. **"Himawari-9 WLF"** (JAXA's wildfire product) and **Meteosat-12** (the first Meteosat Third Generation imager) suggest coverage outside the Americas, for example Spain for Allianz and Asia-Pacific. INFERRED.

**"Every 5 minutes" vs "every 10 minutes".** GOES ABI scans the full disk, which includes Argentina, every 10 minutes in its normal mode. Smaller sectors are scanned more often, but the 5-minute CONUS/PACUS sectors cover North America. INFERRED: the "5 minutes" figure probably comes from combining several satellites, or describes coverage in North America. Over Argentina, 10 minutes is the realistic geostationary refresh. See [02_data_sources.md](02_data_sources.md) for ABI scan modes.

### 4.2 Their 2021 GOES notebook: what the first version looked like

The archived repo `GOESDetection` ("Live Fire Detection") [S5][S6] was archived on 30 Apr 2025, has 4 commits, and is licensed CC BY-NC-ND 4.0. CONFIRMED. What the notebook does:

1. It reads `ABI-L2-FDCF` (the full-disk FDC product) anonymously from the `noaa-goes16` public AWS bucket with `s3fs` (`anon=True`). The files are GOES-16 and GOES-17 scans from day 068 of 2021.
2. It opens the NetCDF file with `netCDF4` and converts the satellite's x/y scan angles to latitude and longitude using the `goes_imager_projection` constants.
3. It keeps pixels whose `Mask` value is 10–15 or 30–35. These are fire categories, and 30–35 are the "temporally filtered" versions.
4. It plots the detections on a `folium` map. It has no region filter, no confidence threshold and no alerting.

The code has bugs:
- It stores only the first matching pixel per row.
- The latitude and longitude variable names are swapped.

**Why this matters for us (INFERRED):** SoF's first prototype was essentially **"MVP option A"**: read the ready-made GOES fire product from AWS and plot or alert on it. That fits our own Milestone 1 well (see `10_phase2_plan.md` once written). The company layered AI, more satellites and cameras on top over five years.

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
- FIRMS added geostationary detections (GOES, Himawari, Meteosat) in 2024. They are labelled provisional, appear about **30 minutes or less after observation**, and come with a warning of "significant errors of commission and/or omission" [S29].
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

**The probable "sr-goes" model (INFERRED, medium–low confidence).**
- **Inputs:** a short time series of GOES ABI brightness temperatures from the fire-sensitive bands. The main ones are about 3.9 µm (band 7) and about 11.2 µm (band 14), possibly plus 2.2 µm and cloud information.
- **Labels:** VIIRS 375 m detections, which overlap GOES at pass times and so act as "free" high-resolution labels, plus SoF's own field-validated events.
- **Model:** a convolutional network, for example an encoder-decoder (U-Net style) that upsamples to the 375 m VIIRS grid. The company says "AI" and "deep learning" [S12] but never names an architecture.
- The SageMaker fork [S4] suggests training on AWS.
- **None of this is confirmed.** It is the standard way to turn a coarse, frequent sensor into a sharper detector, and it fits their "super-resolution", "50% more fires than GOES algorithm" and VIIRS-sized footprint evidence.
- For published versions of this idea (GOES-to-VIIRS downscaling, early detection on geostationary time series) and whether they can be reproduced, see [04_methods_ml.md](04_methods_ml.md). For the physics of bands 7 and 14 and contextual thresholds, see [03_methods_classical.md](03_methods_classical.md).

---

## 7. What this means for our project

| SoF lesson | Implication for us | Label |
|---|---|---|
| Their v0 (2021) read GOES FDC from the public AWS bucket and mapped it | Milestone 1 can do the same, with Telegram instead of WhatsApp. It is proven to be useful. | INFERRED |
| Their speed advantage mostly comes from using geostationary data directly and not waiting for FIRMS | Reading GOES-East directly gives us a 10-minute refresh over Argentina for free | INFERRED |
| They combine many ready-made products rather than building detectors for each | Add VIIRS/MODIS from FIRMS later for confirmation across sensors (see [07_architecture.md](07_architecture.md)) | INFERRED |
| Even they report 10–15% false alerts [S3] and rely on user voting | Budget for false-positive filtering. Log every alert with an "is it real?" field so we build our own labels. | CONFIRMED (figure); INFERRED (advice) |
| Their own-AI layer (sr-goes) arrived years after the product launched | Do the same: a classical or FDC pipeline first, then ML (a random forest on per-pixel GOES features, then a CNN) | INFERRED |
| Field-validated labels are their moat | Use FIRMS VIIRS as weak labels plus official Argentine records (see [05_datasets.md](05_datasets.md), [08_regional_context.md](08_regional_context.md)) | INFERRED |
| Cameras, lightning and spread simulation are add-ons | Out of scope for the MVP | — |

---

## 8. Gaps and open questions

| Gap | What I tried |
|---|---|
| Model architectures, inputs, training data and hyperparameters of `sr-goes` | Website, app bundle, GitHub, press, Solve, Earthshot. Not public. |
| Independent validation of the 35-minute and 30%-more-fires claims | No third-party study found. All figures trace back to the company. |
| Patents ("modelos … patentados" [S13]) | Google Patents could not be queried (the page needs JavaScript). No patent number appears in any source. Not checked: Argentine INPI. |
| Academic papers by team members | None found under the founders' names. The AI lead is unnamed. |
| Current ML or backend job listings | Only an expired frontend ad [S8]. LinkedIn and Getonbrd were not reachable or indexed. |
| Lightning data provider | Not named. GLM is INFERRED. |
| Newsweek (Nov 2025) article cited by TNW | Not found, so not cited directly. |
| Aon and Watch Duty partnerships | Reported only by the press [S14][S15][S17]. No statement from Aon or Watch Duty was found. |
| Talks, podcasts, YouTube | Not found in searches. |
| Reconciling 600+ vs 2,000+ fires assisted in 2025, and 200M vs 92M hectares | Contradictions in company-sourced figures. Unresolved. |

**Currency notes:**
- The most technical sources are **from 2021–2024**: the GOES notebook [S6], the YOLOv5/DeepSORT forks [S4], and Solve 2024 [S10]. The stack may have changed since.
- The bundle analysis [S3] reflects the app deployed on 10 Nov 2026 and is the most current technical evidence.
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
