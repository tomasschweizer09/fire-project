# 13. Benchmarks: how good is "good" for a GOES fire detector?

Written 2026-12-15. This is a literature and industry review. It sets our model (E13, `results/model_v2/MODEL_CARD.md`)
against published numbers, so the owner can pick targets for the three real-life questions in `CLAUDE.md`:

1. **Detection:** what share of real fires do we catch, by fire size?
2. **False alarms:** how many false alarms per day, at *all* hours, and what share of alarms are real?
3. **Speed:** how many minutes ahead of VIIRS / FIRMS, or of the first official report, is a fire flagged?

Every number has a source in the list at the end (`[n]`). Where I only saw an abstract or a secondary source, I say
so. Numbers I worked out myself are marked **(own calculation)**. Company figures are **claims**, not measurements.

---

## 0. Words used in this file (short glossary)

| Term | Plain meaning |
|---|---|
| **FDC** | NOAA's operational GOES fire product (Fire Detection and Characterization). Descends from WF-ABBA, used since the 1990s [1]. "Strict" = high-confidence codes 10/11/30/31; "all codes" = every fire code. |
| **FRP-PIXEL / FTA** | The European fire product for Meteosat (SEVIRI), later also run on GOES and Himawari. Built by King's College London and partners [3][10]. |
| **Commission error** | Share of *alarms* that are not real fires. It equals 1 − precision. "False alarm rate" in most papers means this. |
| **Omission error** | Share of *real fires* that were missed. It equals 1 − recall (detection rate). |
| **FRP** | Fire radiative power, in megawatts (MW): how much heat a fire gives off. Small grass or crop fires are a few MW; a large wildfire front is hundreds or thousands. |
| **VZA** | View zenith angle: how slanted the satellite's view of a place is. 0° is straight down. Pixels grow and get blurrier as VZA rises. |
| **Landsat / ASTER reference** | 30 m images that see fires of a few m². Used as "truth" in validation, but only at ~10:00–10:30 local time. |
| **Per-pixel vs per-fire vs per-event** | Pixel scores count 2 km squares. Per-fire scores ask "was this fire found at all?". Per-event (alert) scores ask "was this *alert* a real new fire?". The three can give very different numbers (§2.1). |
| **Persistence** | Requiring a hot spot to show up in more than one image before raising an alert. Cuts false alarms but costs time. |

---

## 1. Detection: what share of real fires is caught, by size?

### 1.1 What the literature reports

| # | Source | What was measured | Number | Conditions | Link |
|---|---|---|---|---|---|
| D1 | Hall et al. 2019 [2] | FDC (GOES-16) and FRP-PIXEL (SEVIRI) fire pixels vs Landsat-8 active fires | FDC omission **84%**, commission **88%**. SEVIRI FRP-PIXEL omission **98%**, commission **8%** | 2017–2018, full disks; FDC version before the 2019 fixes. Abstract only | [2] |
| D2 | Hall et al. 2023 [3] | Same method, newer FDC, plus GOES FRP-PIXEL and Himawari | High-confidence false alarms **4–7%** (FDC), **2–6%** (FRP-PIXEL). FDC false alarms fell from **48%** (summer 2018) to **4%** (summer 2020). Detection rate shown only as curves vs fire fraction | Jan–Mar and Jul–Sep 2020, 52,338 Landsat scenes, 290,589 FDC pixels, VZA < 65° | [3] |
| D3 | Hall et al. 2023 [3] | Which FDC codes are unreliable | Code 15 (low probability): **95%** false in 2018, **68%** false in summer 2020 (GOES-16) | As D2 | [3] |
| D4 | Hall et al. 2023 [3] | Detection beyond VZA 65° | "very low" detection and "very high" false alarms (numbers in supplement only) | Disk edge | [3] |
| D5 | Li et al. 2020 [4] | FDC vs Landsat-8, VIIRS 375 m and ground burn records | **>95%** detection for an ABI pixel holding **>11 VIIRS 375 m detections** (or >114 Landsat pixels). Struggles below **~34.5 MW**. Within ±8 h, ABI found **29% more fires** than 375 m VIIRS | Southeastern US, 2018 fire season | [4] |
| D6 | Li et al. 2020 [4] | FDC vs ground prescribed-burn records | ABI found **6–22%** (Georgia) and **31–42%** (Florida) more recorded burns than VIIRS | Same | [4] |
| D7 | Xu et al. 2021 [5] | GOES-16 FRP-PIXEL vs MODIS | Omission **68%**, commission **~12%**. Most fires with FRP well below **~30 MW** go undetected | The Americas. Abstract seen via search index only | [5][11] |
| D8 | Schroeder et al. 2008 (abstract) [6] | Old GOES WF-ABBA vs ASTER/ETM+ | Single image: **~95%** of sampled fires missed. Using the 30-minute image series: omission **38%**. Non-fire commission **3%**; up to **~35%** commission over deforestation | US and Brazilian Amazon, ~400 scenes, old 4 km GOES | [6] |
| D9 | Vanunu et al. 2026a [7] | FDC strict vs VIIRS, incl. **Patagonia** | Precision **0.74–0.79** (no tolerance), **0.85–0.95** with a 3×3 window. Detection probability for a pixel with ≥1 VIIRS point, Patagonia: **0.13** (1×1), **0.28** (5×5) | 2022, GOES-16 for Patagonia and Amazonas; 9,984 VIIRS points in Patagonia | [7] |
| D10 | Vanunu et al. 2026a [7] | Location mismatch FDC vs VIIRS | About **12%** of fire events misaligned by several km | Western US, Amazonas, Patagonia | [7] |
| D11 | Vanunu et al. 2026b (preprint) [8] | CatBoost (gradient boosting, like our LightGBM) on GOES ABI vs FDC, VIIRS labels | F1 **0.16–0.38 higher** than FDC in all 5 regions. Precision **0.87** (Texas), **0.88** (Calif.–Oregon), **0.81** (Arizona–Utah). Detection probability, Calif.–Oregon: FDC **0.28** vs CatBoost **0.46** (≥1 VIIRS point per pixel); **0.48** vs **0.78** (≥5 points) | US/Canada, CONUS 5-min scans, trained 2022–23, tested 2024 | [8] |
| D12 | Vanunu et al. 2026b [8] | FDC at night | FDC night recall **~0** (exactly 0 in Georgia and Texas). Night F1: CatBoost **0.17–0.69**, FDC **0.01–0.10** | As D11 | [8] |
| D13 | Roberts et al. 2015 [9] | SEVIRI FRP-PIXEL vs MODIS | Commission **9–13%**, omission **65–77%**. High omission in South America blamed on SEVIRI's larger pixels there | Africa (main), Europe, S. America | [9] |
| D14 | Wooster et al. 2015 [10] | SEVIRI detection limit | Detects fires covering down to **10⁻⁴ of a pixel** | Meteosat | [10] |
| D15 | Xu et al. 2017, via [11] | Himawari-8 FRP-PIXEL vs MODIS | Omission **66%**, commission **8%** | East Asia and Australia, June 2015 (secondary source) | [11] |
| D16 | Engel et al. 2021, via [11] | Himawari BRIGHT_AHI vs MODIS | Omission **54%**, commission **5%** | Australia, Apr 2019–Mar 2020 (secondary source) | [11] |
| D17 | Kang et al. 2023, via [8] | Deep learning on Himawari | F1 **0.66** and **0.50** at in-situ sites in Asia; **0.68** in Australia | Secondary source; original not checked | [8] |
| D18 | Zhao & Ban 2022 [12] | Deep GRU network on GOES-R time series | F1 **0.71, 0.63, 0.18** on the Creek, Camp and Doctor Creek fires (as reported in [8]) | North and South America, 36–38 fires | [12][8] |
| D19 | Pletsch et al. 2022 [13] | XGBoost on GOES-16 band 7 time series | Recall **72.8%**, precision **87.2%** on test pixels. Detection by burned area under the pixel: **77%** (0.01–0.1 km²), **71%** (0.1–1 km²), **68%** (>1 km²) | MATOPIBA, Brazil, Aug 2019; labels from Sentinel-2 burn scars + MODIS/VIIRS | [13] |
| D20 | Koltunov et al. 2016 [15] | GOES-EFD (early-fire prototype) per incident | Eventually detected **15 of 25** wildfires (>2 ha). WF-ABBA: **11 of 25** | Central California, 40 days, 2006, old GOES | [15] |

### 1.2 What this means for us

- **Our model is already in the upper range of published GOES detectors.** E13: recall 47%, precision 85%, F1 0.60
  on the locked test; per fire 37% of all VIIRS clusters and 90% of clusters ≥ 50 MW (`MODEL_CARD.md`).
  The closest peer study (D11, CatBoost on GOES vs VIIRS) beats FDC by 0.16–0.38 F1. We beat FDC strict by ~0.37 F1
  (0.60 vs 0.23). Different regions and scan modes, so this is context, not a head-to-head.
- **Our NOAA numbers match the literature.** FDC strict precision 0.92 in our test vs 0.85–0.95 with a 3×3 window in
  D9. FDC's very weak night recall (our night F1 0.16 / 0.09) matches D12. This is a good sign our scoring is sound.
- **Fire size is the main driver.** Every study agrees GOES misses most fires below ~30 MW (D5, D7). Our 55% at
  10–50 MW and 28% at 5–10 MW are therefore strong. Above ~50–100 MW, studies report 80–95%+ (D5, D11), and so do we
  (84% at 50–100 MW, 96% at ≥100 MW).
- **Looking at several images helps a lot.** D8 is the clearest example: 95% missed in a single image, 38% missed over
  the 30-minute series. D5 shows the same over ±8 h. Our per-fire score uses one image only, so it understates what an
  all-hours system would catch over a fire's life.
- **Patagonia is hard for everyone.** FDC strict caught 13% of VIIRS fire pixels there (D9), similar to our test
  (NOAA strict 13% overall). Pixels are larger there (§4).
- **Beware comparing omission numbers across studies.** Landsat sees fires of ~1 m² [3], so omission vs Landsat
  (84%, D1) looks far worse than omission vs VIIRS or MODIS, for the same product.

---

## 2. False alarms: how many per day, and what share of alarms are real?

### 2.1 The key lesson: pixel precision is not alert precision

Koltunov et al. (2012, as reported in [15]) checked WF-ABBA in California: **more than 75% of fire pixels were real,
but only 17–40% of "new fire starts" were real incidents.** True fires produce pixels in clusters that repeat over
hours; false hot spots pop up at random. So one false hot spot creates one false *alert*, while one real fire creates
dozens of correct *pixels*. A pixel precision of 0.85 (ours) says little about how many alerts a user would wrongly
receive. Question 2 must be measured on **alert events**, not pixels.

### 2.2 What the literature reports

| # | Source | What was measured | Number | Conditions | Link |
|---|---|---|---|---|---|
| F1 | Koltunov et al. 2016 [15] | False *new* fire events, GOES-EFD vs WF-ABBA | EFD: **38–61** false new events in the 40-day test. WF-ABBA (30-min steps): **39–55**. Ranges run from "confirmed false" (no burn scar on Landsat) to "unmatched to any record" | ~700,000 km² of central California and western Nevada, Aug–Oct 2006, old GOES, low-confidence detections ignored | [15] |
| F1b | Same, **own calculation** | Per day and per area | ~**1.0–1.5 false events/day** over ~700,000 km², i.e. ~**0.014–0.022 per 10,000 km² per day**. Scaled to Argentina's ~2.79 million km² [29]: **~4–6 per day** | Rough; different satellite, region, algorithm | [15][29] |
| F2 | Koltunov et al. 2012, via [15] | Share of WF-ABBA "new fire starts" that were real | **17–40%** | California 2006 | [15] |
| F3 | Hall et al. 2023 [3] | Pixel false alarms, FDC high confidence | **4–7%**; all FDC classes **1.8–2.7×** the FRP-PIXEL rate | Landsat overpasses only (mid-morning) | [3] |
| F4 | Hall et al. 2023 [3] | Known false-alarm sources | Hot urban areas, bare ground, solar farms, water-mask errors, bright desert soil (desert commission ~100% in 2018, 30% in 2020) | Visual review of validation scenes | [3] |
| F5 | Hall et al. 2023 [3] | Does a morning check cover the day? | Authors warn mid-morning Landsat samples "did not capture all the possible viewing scenarios" (sun angle, land/water heating), so class filtering "won't necessarily remove all the false alarms" | — | [3] |
| F6 | Schroeder et al. 2008 [6] | Non-fire false alarms (old GOES) | **3%**; **>80%** of commission errors sat on fresh burn scars | US and Amazon | [6] |
| F7 | Pletsch et al. 2022 [13] | Effect of persistence on precision | Naive model precision **56%** in a field check; requiring **125 consecutive** 10-min detections (~20 h) raised it to **73%** but cut recall from 94% to 82% | MATOPIBA, Brazil, 113 check sites | [13] |
| F8 | Vanunu et al. 2026a [7] | Why some "false" alarms are not false | ~12% of fire events are offset by several km between GOES and VIIRS; a 3×3 window lifts FDC precision from ~0.77 to ~0.90 | As D9 | [7] |
| F9 | EPRI 2022 (Pano AI pilot) [27] | Camera-based system, human-checked alerts | "Alerting accuracy rate was above 90%" across **50+** alerts. "False positive rate" fell from **~1.6%** to **0.37%** (denominator not stated) | 23 cameras, western US, 2021; alerts confirmed by Pano staff before sending | [27] |
| F10 | OroraTech 2026 [25] (claim / customer quotes) | What users tolerate | Customers: "We have 60 seconds from the moment we receive an alert until we have to decide whether to send a team in a helicopter"; more than an hour of latency is "barely usable" | Company presentation | [25] |

### 2.3 Our current position

- At VIIRS overpass times only, E13 raises **105 alarm pixels per image**, of which **15.6 have no VIIRS fire nearby**;
  NOAA strict has 14 and 1.1 (`MODEL_CARD.md`, region 15–55°S × 75–44°W). We **do not yet know** how many alert
  *events* per day this becomes over 144 images a day. Pixel counts cannot simply be multiplied by 144: true fires
  repeat in the same place, and random false pixels may or may not.
- No published GOES study reports false alarms per day at all hours over a region with a modern algorithm. F1/F1b
  (2006, old GOES, California) is the only per-day, per-area figure I found.
- I found **no published standard** for "acceptable" false alarms per day for wildfire alerts. The closest evidence
  is indirect: users act within a minute (F10), and alert systems that work in practice (Pano, NGFS, Watch Duty)
  put **a human between the detector and the user** (F9, §3).

---

## 3. Speed: how many minutes before VIIRS / FIRMS or the first report?

### 3.1 What the literature reports

| # | Source | What was measured | Number | Conditions | Link |
|---|---|---|---|---|---|
| S1 | FIRMS FAQ [18] | FIRMS latency | NRT "within 3 hours of a satellite observation (on a best-effort basis)"; RT within **30 min**; URT within **5 min**. RT/URT need a regional direct-readout station. VIIRS NRT email alerts usually within **4 h** | Polar satellites: ~2 overpasses a day | [18] |
| S2 | Vanunu et al. 2026b [8] | First detection, CatBoost vs FDC (strict) | Of 51 fires: CatBoost first (before VIIRS and FDC) in **26**. Of 38 fires both saw before VIIRS: CatBoost first in **22** (mean **20 min** earlier, SD 17), FDC first in **6**, tie in **10**. Adding FDC "high" code: CatBoost first in 19 (mean 18 min), FDC in 9 | US, 2024, 5-min CONUS scans | [8] |
| S3 | Zhao & Ban 2022 [12] | Deep GRU vs VIIRS first detection | **24 of 38** fires (63%) detected earlier than VIIRS; 6 similar; 8 later (mostly Canada). The paper's headline "78.95%" equals (24 + 6) / 38, i.e. earlier *or similar* | North and South America | [12] |
| S4 | Koltunov et al. 2016 [15] | GOES-EFD vs first public report | Of 13 fires with a report hour: **10** within 1 h, **8** within 30 min, **4 (31%) before the public report**; total 142 min saved (11 min average). WF-ABBA: 7, 2 and 2 of 13 | Central California 2006, densely populated, old GOES (~20-min steps) | [15] |
| S5 | Lindley et al. 2020 [17] | One fire: GOES-17 vs ground camera | Hot spot visible in raw GOES-17 images **52 s** after a ground camera saw the glow; operational FDC flagged it **5 min after ignition** (78.5 MW). FDC reaches forecasters with **~3 min** latency | Kincade Fire, California, 2019; 1-min mesoscale and 5-min CONUS scans | [17] |
| S6 | NOAA NESDIS 2026 [19] | NGFS (NOAA's new AI fire system) | Inyo County fire: NGFS detection "10 minutes before the first 911 call" (one example) | US | [19] |
| S7 | NOAA NESDIS 2026 [20] | NGFS | Program manager: GOES lets you detect fires "within 5 to 30 minutes of ignition" (statement, not a study) | US | [20] |
| S8 | CIMSS 2025 [21] | NGFS, Dinosaur Fire | Detected **10 min after** the smoke was first spotted (so after a human) | Colorado, 2024 | [21] |
| S9 | Lindley NWS slides, via search snippet [30] | NWS hot-spot notifications vs 911 | "70–80%" of notifications in Oklahoma and Kansas received before local 911 dispatch. **Unverified:** I could not open the file | Southern Plains | [30] |
| S10 | Pletsch et al. 2022 [13] | Cost of persistence | 15 consecutive detections = **~2.5 h**; 125 = **~20 h** at 10-min cadence | Brazil | [13] |

### 3.2 What this means for us

- **The FIRMS gap is large in Argentina.** FIRMS NRT data can arrive up to ~3 h after the overpass (S1), and VIIRS
  passes only around 13:30 and 01:30 local time. A fire that starts at 10:00 and is flagged by GOES at 10:20 can be
  ~6 h ahead of a FIRMS email. I could not verify whether FIRMS RT/URT covers Argentina; plan with NRT.
- **Against VIIRS overpass time**, peer ML studies flag half to two-thirds of new fires earlier (S2: 26/51; S3: 24/38).
- **Against NOAA FDC**, a boosting model was first in 22 of 38 fires and lost only 6 (S2).
- **Against the first human report**, the only systematic study (S4) found 31% detected first, in a densely
  populated area. Most other figures are single anecdotes (S5–S8). In rural Argentina, the satellite should more
  often be first, but nobody has measured it.
- **Our scan is slower than the US cases.** Over Argentina only the 10-min full disk is routine. The US numbers
  (S2, S5) use 5-min or 1-min scans.
- **Persistence costs time** (S10), and on GOES-19 the FDC's own persistence codes (30–35) are not reliable
  (`research/02_data_sources.md` §2.2). Our alert rule must balance S10 against §2.1.

---

## 4. Minimum detectable fire size over Argentina

| Item | Value | Source |
|---|---|---|
| ABI infrared pixel spacing at the sub-satellite point (0°, 75.2°W) | **2 km** | [28]; slot from `research/12_stage2_plan.md` |
| Initial estimate of the smallest fire the FDC can detect, at 800 K, sub-satellite point, clear sky | **~0.004 km² (4,000 m², 0.4 ha)**; "smaller fires can be detected, depending upon intensity and viewing conditions" | [1] §2.2 |
| How the limit changes with distance | "As pixel size increases the minimum detectable fire increases" | [1] |
| FDC processing limit | VZA ≤ 80°, "best results are found within 65°" | [1] |
| Practical FRP limit | ~30–35 MW for most fires (D5, D7) | [4][5] |
| Vanunu et al.'s rough pixel size | ~2 km over Amazonas, ~4 km over Patagonia and California | [7] |

**Pixel size over Argentina (own calculation).** Spherical Earth, satellite at 75.2°W, pixel scaled to 2.0 km at
nadir; the long side grows as 1/cos(VZA). Real pixels are a little larger (optics blur the edges [3]).

| Place | VZA | Pixel (km) | Area (km²) | Smallest fire if the limit scales with area (rough) |
|---|---|---|---|---|
| Chaco (27°S, 60°W) | 36° | 2.1 × 2.5 | 5.2 | ~0.005 km² (0.5 ha) |
| Córdoba (31°S, 64°W) | 39° | 2.1 × 2.7 | 5.5 | ~0.006 km² |
| Buenos Aires (35°S, 58°W) | 44° | 2.1 × 2.9 | 6.1 | ~0.006 km² |
| Bariloche (41°S, 71°W) | 48° | 2.1 × 3.1 | 6.6 | ~0.007 km² |
| Esquel (43°S, 71°W) | 50° | 2.1 × 3.3 | 6.9 | ~0.007 km² |
| Río Gallegos (52°S, 69°W) | 59° | 2.2 × 4.2 | 9.1 | ~0.009 km² (0.9 ha) |
| Ushuaia (55°S, 68°W) | 63° | 2.2 × 4.8 | 10.4 | ~0.010 km² (1 ha) |

All of Argentina stays inside the 65° zone where Hall et al. found products usable [3]. Tierra del Fuego is near the
edge. The last column multiplies the ATBD's 0.004 km² by (area ÷ 4 km²). That is my assumption, not a published
figure: in practice FRP (heat), not area, decides detection, and day-time sun heating raises the limit.

---

## 5. What companies claim (claims, not measurements)

None of these companies publishes a method, a test set or a false-alarm rate. Read them as marketing.

| Company / service | Claim | Where | Our comment |
|---|---|---|---|
| **Satellites On Fire** (Argentina) | "Alertamos más rápido que NASA"; fires detected "25 minutos antes que cualquier sistema satelital público"; satellite data every 10 min; smoke via tower cameras "en los primeros 5 minutos" | Company site [22] | No method or sample. One testimonial: their alert at 01:40, FIRMS at 9:00, CONAE at 14:00 for a fire in Concarán [22] |
| Satellites On Fire | "en promedio 35 minutos antes que NASA", "hasta tres horas" in some cases; "más de diez satélites" | Co-founder in Infobae, Apr 2026 [23] | 25 vs 35 min: the two figures do not match |
| Satellites On Fire | Trained on "más de 20.000 validaciones en campo"; helped respond to "más de 600 incendios" in 2025; data every 5 min | Agrofy, May 2026 [24] | "Validation" not defined; no accuracy or false-alarm number |
| **OroraTech** (Germany) | Smallest fire **4×4 m²** at 200 m resolution; latency **49 min global median**, "<10 minutes with next-generation satellites"; "77% overlap with VIIRS detections" (validated by ESA); 8-satellite beta since March 2026 (2 afternoon scans/day); 80+ satellites planned from 2027 for ~30-min revisit | Company presentation, May 2026 [25] | The 49-min median is a useful honest figure. 77% "overlap" is not defined as recall or precision |
| **FireSat** (Earth Fire Alliance, Google Research, Muon Space) | Fires as small as **5×5 m**, updates every **20 minutes or less** once the full constellation flies; first 3 operational satellites summer 2026 | Google Research page [26] | Future capability; the full constellation has no date |
| **Pano AI** (cameras, US) | 60% of test fires detected within **4 min** of visible smoke, 85% within **10 min**; alert accuracy >90% (50+ alerts) | EPRI pilot report, 2022 [27] | Utility-sponsored pilot; alerts were human-checked. Cameras, not satellites |
| **NOAA NGFS** (government, US) | Detection "within 5 to 30 minutes of ignition"; one case 10 min before the first 911 call | NOAA [19][20] | Anecdotes; formal evaluations are user-workshop reports, no detection statistics found |
| **CONAE / SNMF** (Argentina) | CONAE runs a MODIS/VIIRS hot-spot viewer (FIRMS-based); SNMF monthly reports count VIIRS hot spots, keeping "nominal" and "high" confidence | Search results only | **No published detection or false-alarm performance found** for any Argentine official product |
| "Fire Watch" | — | — | Could not identify which product was meant; nothing verified |

---

## 6. Proposed targets for this project (proposals; the owner decides)

**Decided 2026-12-16:** the owner adopted the "Minimum" column as the Stage 3 targets (`13_stage3_plan.md` §2).

**Ground rules for all three.** Scored on Argentina (and the full region as a second line), split day / night, with
Patagonia (south of 40°S) reported apart. Scored on the **alert output the live system would really send**, i.e.
after the persistence / cleaning rule, not the raw pixel model. 95% bootstrap intervals over days, as now.
Targets fixed before the measurement, as in Stage 2. "Minimum" = what a credible one-person free-tier project should
reach. "Stretch" = would stand out next to published work. Each has leeway, because the alert rule will cost some
recall.

### 6.1 Detection (question 1)

| Measure | Now (E13, pixel model) | Minimum | Stretch | Why these numbers |
|---|---|---|---|---|
| Fires found, VIIRS cluster FRP ≥ 100 MW | 96% | **≥ 90%** | **≥ 95%** | D5: >95% for big pixels; D11 |
| Fires found, 50–100 MW | 84% | **≥ 75%** | **≥ 90%** | D5, D11 (0.78 at ≥5 VIIRS points) |
| Fires found, 10–50 MW | 55% | **≥ 40%** | **≥ 60%** | D5/D7: most fires < 30 MW are missed |
| Fires found, 5–10 MW | 28% | **≥ 15%** | **≥ 30%** | Same |
| Fires found, any size | 37% | **≥ 30%** | **≥ 40%** | D9: FDC strict 13% (Patagonia); D11 |
| Beats NOAA FDC strict in every FRP bin | yes | **required** | — | Credibility vs the free baseline |
| Fires with burned area ≥ 100 ha found at least once during their life (new) | not measured | **≥ 80%** | **≥ 90%** | D8, D20: multi-image detection is much higher than single-image |

**How to measure with our data.**
- Per-fire at overpasses (rows 1–6): as now. VIIRS 375 m points at each overpass grouped into clusters; a cluster
  counts as found if an *alert* pixel lies within 3×3 GOES pixels of any of its points in the matching 10-min image.
  Bin by the cluster's largest VIIRS FRP. Leave out FIRMS `type` 2 (static industrial sources).
- Life-time detection (last row): take fire scars from a burned-area map (for example MODIS monthly burned area or
  Sentinel-2 scars) for the test months; a scar ≥ 100 ha counts as found if any alert fell on or within 3 pixels of
  it between its first and last VIIRS detection (±1 day). Burned-area products are slow; this is a monthly report,
  not a live check.

### 6.2 False alarms (question 2)

| Measure | Now | Minimum | Stretch | Why these numbers |
|---|---|---|---|---|
| **Alert precision** (share of alert events confirmed real), all hours | not measured | **≥ 50%** | **≥ 80%** | F2: WF-ABBA new starts only 17–40% real; F9: human-checked camera alerts > 90% |
| Alert precision, worst hour-of-day bin (sunrise, sunset, glint) | not measured | **≥ 30%** | **≥ 60%** | F5: daytime sun angles are where false alarms hide |
| **New false alert events per day, Argentina** (fire season average) | not measured | **≤ 10 / day** (≈ 0.036 per 10,000 km²) | **≤ 3 / day** (≈ 0.011 per 10,000 km²) | F1b: GOES-EFD ≈ 4–6/day scaled to Argentina's area, old satellite. Stretch = better than that |
| Pixel precision at overpasses (existing criterion 4) | 0.85 | **≥ NOAA strict − 0.05** (keep) | ≥ NOAA strict | Stage 2 rule; failed by 0.02 on test |
| False events per day vs NOAA FDC strict + same alert rule | not measured | **≤ 3×** NOAA's count | **≤ 1×** | Fair like-for-like comparison |

**How to measure with our data.**
1. **Run on all 144 images a day** for a set of test days (spread over seasons), not only at overpasses. This is new:
   it needs the Stage 2.7 data factory to make whole-day tables on Kaggle.
2. **Group alert pixels into events:** pixels within ~3 GOES pixels and with gaps under ~2 h belong to one event.
   A *new* event is one with no alert within 5 km in the past 24 h.
3. **Confirm or reject each new event**, in three levels, like Koltunov [15]:
   - *Confirmed real:* any VIIRS (S-NPP, NOAA-20, NOAA-21), MODIS or **Sentinel-3 SLSTR** fire point within 5 km in
     the 12 h after the event start (SLSTR passes ~10:00 / ~22:00, filling gaps between VIIRS passes; see
     `research/02_data_sources.md` §3.3), **or** a new burn scar in later Sentinel-2 / Landsat images.
   - *Confirmed false:* none of the above, clear sky at the next polar pass, and no scar.
   - *Unknown:* cloud or no polar look. Report "false" as a range: confirmed false (lower bound) to confirmed false +
     unknown (upper bound).
   - Mask known static hot spots (FIRMS `type` 2, gas flares, industry, persistent anomalies) before scoring, and
     report how many alerts the mask removed.
4. Persistence counts only as a **filter**, never as confirmation: a hot factory chimney also persists.
5. Report per day, per 10,000 km², and by hour of day (24 bins), so sunrise and sunset problems show up.

### 6.3 Speed (question 3)

| Measure | Minimum | Stretch | Why these numbers |
|---|---|---|---|
| New fires flagged **before the VIIRS overpass** (of new VIIRS fires GOES eventually sees) | **≥ 40%** | **≥ 60%** | S2: 26/51 (51%); S3: 24/38 (63%) |
| Median lead over **FIRMS availability** (VIIRS overpass + FIRMS NRT latency), same fires | **≥ 60 min** | **≥ 120 min** | S1: NRT up to ~3 h; claims of 25–35 min ahead of "NASA" (§5) |
| **Earlier than or tied with NOAA FDC** first detection, fires both detect | **≥ 60%** | **≥ 80%** | S2: CatBoost earlier or tied in 32/38 (84%) |
| Flagged **before the first official/public report**, hand-collected Argentine fires | **≥ 20%** (sample ≥ 20 fires) | **≥ 30%** | S4: 31% in densely populated California |
| **Own system delay** (scan start → alert sent), median, in the Stage 5 live trial | **≤ 20 min** | **≤ 10 min** | S5: FDC ~3 min latency in the US; OroraTech 49 min median, <10 min goal [25] |

**How to measure with our data.**
- *New VIIRS fire:* a VIIRS cluster with no VIIRS point within 5 km in the previous 48 h. For each, look back
  through all GOES images up to 12 h before the overpass and find the first alert event within 5 km. Lead = overpass
  time − first alert time (negative if we were later). Fires that GOES never sees are reported apart (they are a
  detection problem, not a speed problem).
- *FIRMS lead:* use FIRMS NRT nominal 3 h as the stated case, and also report the lead against overpass time alone
  (the hardest, fairest version). The archive files we use do not carry the real NRT arrival time.
- *NOAA lead:* same events, first FDC strict detection (and FDC all codes as a second line).
- *First official report:* collect 20–40 Argentine fires from SNMF reports, provincial fire services and dated news
  items with a report time; compare with our first alert. Small sample, so report each case, not just a percentage.
- *System delay:* only measurable live (Stage 5): time from the GOES scan start in the file name to our alert time.
- All leads also by time of day: a fire starting at 10:00 has hours to win before the 13:30 VIIRS pass; one starting
  at 13:00 has minutes.

---

## 7. Gaps: what nobody publishes

1. **False alarms per day at all hours.** No modern GOES study (FDC, FRP-PIXEL or ML) reports false alert events per
   day per region. Landsat validation happens at ~10:00–10:30 only, and the authors themselves say it misses other sun
   angles [3]. The only per-day figure (F1) is from 2006 with the old GOES.
2. **GOES validation in Argentina.** Apart from Vanunu et al.'s Patagonia sample (one year, 9,984 VIIRS points, FDC
   only) [7] and work in the Brazilian Amazon/Cerrado [6][13], I found no South American GOES-R validation. Nothing
   from CONAE or SNMF on detection performance.
3. **Detection vs first report.** One systematic study (13 fires, California 2006) [15]; everything else is anecdote.
   Nothing for Argentina.
4. **Company numbers.** Satellites On Fire, OroraTech, FireSat and Pano publish no test sets, false-alarm rates or
   per-size detection rates. Their "minutes before NASA" figures have no stated method. The 25 vs 35 min mismatch
   for Satellites On Fire shows how loose these claims are.
5. **An "acceptable" false-alarm rate.** No wildfire standard exists that I could find. Operational systems avoid
   the question by putting a human reviewer in the loop (Pano [27], NGFS via forecasters and Watch Duty [20]).
6. **Detection by burned area for GOES-R.** Studies bin by FRP, Landsat pixel counts or VIIRS points, rarely by
   final burned area (Pletsch [13] is an exception at the pixel level).
7. **Minimum fire size off nadir.** The ATBD gives one number at nadir [1]; nobody publishes the limit at 45–60°
   view angle. §4 is my rough estimate.
8. **Not checked:** the NOAA technical memo evaluating NGFS (OAR GSL 79) and the 2024 Fire Weather Testbed reports
   may hold more numbers; I could read only their summaries. JAXA's Himawari wildfire product (WLF): no validation
   numbers found. Hall et al. 2019's full detection curves were not accessible (abstract only).

---

## 8. Five findings that matter most

1. **E13 is already competitive with the best published GOES detectors.** Its 0.37 F1 gain over FDC strict exceeds
   the 0.16–0.38 reported for the closest peer (CatBoost, US) [8], and its 90% catch rate for fires ≥ 50 MW matches
   the >95% that Li et al. found for large ABI fires [4].
2. **Pixel precision is the wrong yardstick for false alarms.** WF-ABBA had >75% correct pixels but only 17–40% of
   its "new fires" were real [15]. Our next false-alarm number must count alert events over all 144 daily images.
3. **Watching over time is the big lever.** Single-image omission of 95% fell to 38% using the 30-min series [6].
   It works for detection, false-alarm filtering [13] and speed [8][15], but persistence costs time [13].
4. **NOAA FDC is weak at night and for small fires, everywhere.** FDC night recall is ~0 in US tests [8], and FDC
   strict finds ~13% of VIIRS fire pixels in Patagonia [7]. That is the gap a free model can fill.
5. **Speed claims in industry are untested; ours can be.** Peer studies flag 51–63% of new fires before VIIRS [8][12]
   and 31% before the public in California [15]. Companies claim 25–35 min "before NASA" without methods [22][23].
   A clear method with honest numbers would itself stand out.

---

## Sources

1. Schmidt, C. C., Hoffman, J., Prins, E., Lindstrom, S. *GOES-R ABI Algorithm Theoretical Basis Document for Fire /
   Hot Spot Characterization*, v2.7, NOAA NESDIS STAR, Oct 2020.
   https://star.nesdis.noaa.gov/atmospheric-composition-training/documents/ABI_FDC_ATBD.pdf
2. Hall, J. V., Zhang, R., Schroeder, W., Huang, C., Giglio, L. (2019). Validation of GOES-16 ABI and MSG SEVIRI
   active fire products. *Int. J. Applied Earth Observation and Geoinformation* 83, 101928.
   https://doi.org/10.1016/j.jag.2019.101928 (abstract read at https://www.frames.gov/catalog/58459)
3. Hall, J. V., Schroeder, W., Rishmawi, K., Wooster, M., Schmidt, C. C., Huang, C., Csiszar, I., Giglio, L. (2023).
   Geostationary active fire products validation: GOES-17 ABI, GOES-16 ABI, and Himawari AHI. *Int. J. Remote Sensing*
   44(10), 3174–3193. https://doi.org/10.1080/01431161.2023.2217983 (open access; full text read)
4. Li, F., Zhang, X., Kondragunta, S., Schmidt, C., Holmes, C. (2020). A preliminary evaluation of GOES-16 active fire
   product using Landsat-8 and VIIRS active fire data, and ground-based prescribed fire records. *Remote Sensing of
   Environment* 237, 111600. https://doi.org/10.1016/j.rse.2019.111600 (abstract read at
   https://espo.nasa.gov/atom/content/A_preliminary_evaluation_of_GOES-16_active_fire_product_using_Landsat-8_T_and_VIIRS_active)
5. Xu, W., Wooster, M. J., He, J., Zhang, T. (2021). Improvements in high-temporal resolution active fire detection and
   FRP retrieval over the Americas using GOES-16 ABI with the geostationary Fire Thermal Anomaly (FTA) algorithm.
   *Science of Remote Sensing*. https://doaj.org/article/824aefb285a546b5841e06c2d8bc1ad7 (abstract via search index;
   page itself blocked; numbers also cited in [11])
6. Schroeder, W., Csiszar, I., Prins, E. M., Schmidt, C. C., Ruminski, M. G. (2008). Validating GOES active fire
   detection product using ASTER and ETM+. AMS 88th Annual Meeting (conference abstract).
   https://studio.m-anage.com/ams/88Annual/webprogram/Paper135948.html. Journal version: Schroeder et al. (2008),
   *Remote Sensing of Environment* 112(5), 2711–2726 (not read).
7. Vanunu, A., Fonseca, R., Galun, M., Nadler, B., Karnieli, A. (2026a). Fire Detection Misalignments Between GOES ABI
   and VIIRS and Their Impact on GOES FDC Evaluation. *Remote Sensing* 18(6), 906. https://www.mdpi.com/2072-4292/18/6/906
8. Vanunu, A., Nadler, B., Karnieli, A. (2026b). Comparing a gradient boosting algorithm to the GOES FDC for wildfire
   detection. arXiv:2610.01994 (preprint, not peer reviewed; full text read). https://arxiv.org/abs/2610.01994
9. Roberts, G., Wooster, M. J., et al. (2015). LSA SAF Meteosat FRP products – Part 2: Evaluation and demonstration
   for use in CAMS. *Atmos. Chem. Phys.* 15, 13241–13267. https://acp.copernicus.org/articles/15/13241/2015/
10. Wooster, M. J., Roberts, G., Freeborn, P. H., et al. (2015). LSA SAF Meteosat FRP products – Part 1: Algorithms,
    product contents, and analysis. *Atmos. Chem. Phys.* 15, 13217–13239. https://acp.copernicus.org/articles/15/13217/2015/
11. Chatzopoulos-Vouzoglanis, K., Reinke, K. J., Soto-Berelov, M., Engel, C., Jones, S. D. (2022). Comparing
    geostationary and polar-orbiting satellite sensor estimates of FRP during the Black Summer fires. *Int. J. Wildland
    Fire* 31(6), 572–585. https://connectsci.au/wf/article/31/6/572/21841/Comparing-geostationary-and-polar-orbiting
    (secondary source for Xu et al. 2017, Xu et al. 2021 and Engel et al. 2021)
12. Zhao, Y., Ban, Y. (2022). GOES-R Time Series for Early Detection of Wildfires with Deep GRU-Network. *Remote
    Sensing* 14(17), 4347. https://www.mdpi.com/2072-4292/14/17/4347
13. Pletsch, M. A. J. S., Körting, T. S., Morita, F. C., Silva-Junior, C. H. L., Anderson, L. O., Aragão, L. E. O. C.
    (2022). Near Real-Time Fire Detection and Monitoring in the MATOPIBA Region, Brazil. *Remote Sensing* 14(13), 3141.
    https://doi.org/10.3390/rs14133141
14. (Kang et al. 2023, Himawari deep learning: cited only as reported in [8]; original not read.)
15. Koltunov, A., Ustin, S. L., Quayle, B., Schwind, B., Ambrosia, V. G., Li, W. (2016). The development and first
    validation of the GOES Early Fire Detection (GOES-EFD) algorithm. *Remote Sensing of Environment* 184, 436–453.
    https://escholarship.org/uc/item/12b4t5qh (full text read; also the source for Koltunov, Ustin & Prins 2012 figures)
16. (Koltunov, Ustin, Prins 2012, *RSE*: cited only as reported in [15].)
17. Lindley, T. T., Zwink, A. B., Gravelle, C. M., Schmidt, C. C., et al. (2020). Ground-based corroboration of GOES-17
    fire detection capabilities during ignition of the Kincade Fire. *J. Operational Meteor.* 8(8), 105–110.
    https://par.nsf.gov/servlets/purl/10292669
18. NASA Earthdata. FIRMS Frequently Asked Questions (read 2026-12-15). https://www.earthdata.nasa.gov/data/tools/firms/faq
19. Pavolonis, M. *The NOAA NESDIS Wildland Fire Program*, CEOS AC-VC-22 presentation, 3 June 2026.
    https://ceos.org/document_management/Virtual_Constellations/AC-VC/Meetings/AC-VC-22/Presentations/AC-VC_5.4_Pavolonis_v1.pdf
20. NOAA NESDIS. "NOAA's wildfire detection system a game changer in Nebraska's record-breaking Morrill Fire", 9 Apr 2026.
    https://www.nesdis.noaa.gov/news/noaas-wildfire-detection-system-game-changer-nebraskas-record-breaking-morrill-fire
21. CIMSS/SSEC. NGFS Research Impact Brief (2025).
    https://www.ssec.wisc.edu/wordpress/wp-content/uploads/2025/04/NGFS_Research_Impact_Brief.pdf
22. Satellites On Fire, company website (read 2026-12-15). https://www.satellitesonfire.com/
23. Infobae, "Tiene 22 años y creó un sistema que detecta incendios forestales antes que la NASA", 13 Apr 2026.
    https://www.infobae.com/tendencias/2026/04/13/tiene-22-anos-y-creo-un-sistema-que-detecta-incendios-forestales-antes-que-la-nasa/
24. Agrofy News, "Made in Argentina, con más de 20.000 validaciones en campo...", 18 May 2026.
    https://news.agrofy.com.ar/noticia/215812/made-argentina-mas-20000-validaciones-campo-sistema-que-detecta-incendios-mas-rapido
25. Rashkovetsky, D. (OroraTech). *A Low-Latency, Multi-Sensor Framework for Global Wildfire Intelligence*, SSEC
    meeting presentation, 20 May 2026.
    https://www.ssec.wisc.edu/meetings/wp-content/uploads/sites/33/2026/06/2.13_Rashkovetsky.pdf
26. Google Research, FireSat page (read 2026-12-15). https://sites.research.google/gr/wildfires/firesat/
27. EPRI. *360-Degree, AI-Based Imaging for Wildfire Situational and Locational Awareness* (Pano AI; Incubatenergy Labs
    2021 pilot), report 3002023034, March 2022. https://restservice.epri.com/publicdownload/000000003002023034/0/Product
28. NOAA. GOES-16 ABI spectral attributes (2 km sub-point spacing for infrared bands).
    https://www.goes.noaa.gov/abispectralattributes.php (via search index)
29. Argentina.gob.ar, national territory figures: 2,791,810 km² continental (via search index).
    https://www.argentina.gob.ar/node/208771
30. Lindley, T. T. NWS slides, CIWRO fire weather workshop (claimed "70–80%" of hot-spot notifications before 911).
    https://ciwro.ou.edu/media/fww/session2/2_lindley.pdf (**could not open; unverified**)

Project files used for context: `results/model_v2/MODEL_CARD.md`, `research/12_stage2_plan.md`,
`research/02_data_sources.md`.
