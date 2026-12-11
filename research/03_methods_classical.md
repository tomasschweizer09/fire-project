# 03 — Detection methods: physics and classical algorithms (W3)

Researcher: W3. Accessed: 2026-12-09/10. Related files: data sources and products in [02_data_sources.md](02_data_sources.md), ML methods in [04_methods_ml.md](04_methods_ml.md), labels and evaluation in [05_datasets.md](05_datasets.md).

**What this file covers.** How operational satellite fire detectors work, explained from the physics up. It gives the published thresholds in tables so that a simplified version can be rebuilt later, plus the false-alarm filters, fire radiative power (FRP), the smallest detectable fire per sensor, and time-series (temporal) methods for geostationary data. It ends with a minimal detector design for GOES ABI.

**Labels.** Facts carry a citation [n] pointing to the Sources list. My own calculations and design choices are marked **INFERRED** or **recommendation**.

---

## 0. Key takeaways

1. **Almost every operational detector uses the same idea.** A fire much smaller than a pixel raises the pixel's ~4 µm brightness temperature (BT) far more than its ~11 µm BT. Detectors look for a pixel whose 4 µm BT and (4 µm − 11 µm) difference stand out from (a) fixed thresholds and (b) the pixel's own neighbourhood ("contextual" tests) [1][3][4][7].
2. **The MODIS Collection 6 algorithm is the reference design** (Giglio et al. 2016) [1]:
   - an absolute test, T4 > 360 K by day or 320 K at night;
   - five contextual tests, based on the mean and mean absolute deviation (MAD) of a 3×3 to 21×21 background window [1][3];
   - false-alarm rejection tests for sun glint, desert boundaries, coasts and forest clearings.

   VIIRS 375 m [4][5] and GOES ABI FDC [7] are adaptations of it.
3. **Most false alarms happen in daytime.** Their causes are reflected sunlight (glint, bright roofs, solar farms), hot bare ground, cloud edges and coastlines. Each has a specific filter (Section 5). At night, MODIS C6 validation found no commission errors [1].
4. **Persistent industrial sources are removed by persistence.** Static sources (gas flares, steel mills, volcanoes) are flagged by persistence in time, not by spectral tests. Examples:
   - MODIS marks "other static land source" when a hotspot is detected on 16 or more days in a calendar year [2];
   - Landsat uses a co-located repeat-detection test [15];
   - NOAA's experimental NGFS adds a solar-farm database [9].
5. **FRP is computed from the 4 µm radiance excess alone:** FRP = (A_pix·σ/a)·(L4,fire − L4,background). For MODIS, a = 3.0×10⁻⁹ W m⁻² sr⁻¹ µm⁻¹ K⁻⁴ [1]. The approximation is good to ±12% for fires between 665 K and 1365 K [11].
6. **For Argentina the relevant classical baseline is GOES-East ABI** (now GOES-19, operational FDC since 7 April 2025 [8]).
   - **Minimum detectable fire.** The ATBD (§2.2, p. 6) says it "was initially estimated to be approximately 0.004 km²" for an 800 K fire "at the sub-satellite point in clear sky conditions", and that "smaller fires can be detected" in practice [7]. This is a pre-launch design estimate, not a validated limit.
   - **Validated evidence.** In the south-eastern US, GOES-16 ABI "was hard to detect fires smaller than ~34.5 MW" [22].
   - **Argentina-relevant evidence.** In Patagonia and Amazonas, only 13–15% of VIIRS 375 m fire pixels had a same-pixel FDC detection when one VIIRS pixel fell inside the ABI pixel [21] (Section 4.4).
   - **Feasibility.** A simple contextual + temporal detector on ABI bands 7 and 14 is feasible for a beginner (Section 9, milestone **M3**). It will produce more false alarms than FDC unless it adds persistence and static masks.

---

## 1. The physics in plain language

### 1.1 Everything warm glows, and hotter things glow at shorter wavelengths

- **Planck's law** gives how much radiation a perfect emitter (a "blackbody") at temperature T emits at each wavelength λ:

  B(λ,T) = c₁ / (λ⁵ [exp(c₂/(λT)) − 1])

- **Wien's displacement law** says the peak of that curve is at λ_max = b/T, with b = 2.8978×10⁻³ m·K (CODATA 2022) [20]. Plugging in some temperatures:

  | Object | Temperature | Peak wavelength |
  |---|---|---|
  | Ground | ~300 K | ~9.7 µm |
  | Fire | 800 K | ~3.6 µm |
  | Fire | 1000 K | ~2.9 µm |

  (INFERRED, arithmetic from [20].)

- So the **~4 µm "mid-wave infrared" (MWIR) window** sits near a fire's emission peak but far from the peak of normal ground.
  - Schroeder et al. note that VIIRS channel I4 (3.55–3.93 µm) "spans the wavelengths of peak spectral radiance for blackbodies emitting at temperatures between 737 and 817 K" [4].
  - The MODIS fire ATBD assumes flaming at about 1000 ± 200 K and smouldering at about 600 ± 100 K [3].

### 1.2 Why a tiny fire is visible at 4 µm but not at 11 µm

The radiance a sensor records for a pixel is roughly the area-weighted sum of what is inside it:

L_pixel(λ) ≈ p·B(λ, T_fire) + (1 − p)·B(λ, T_background)

Here p is the fraction of the pixel that is burning. The point is how much stronger a fire's emission is than the background's, at each wavelength:

- At 3.9 µm, an 800 K surface emits about **2,200×** more than a 300 K surface.
- At 11.2 µm the ratio is only about **18×**.

(INFERRED, my own Planck calculation.) So the 4 µm signal "lights up" when even 0.01–0.1% of a pixel is burning. The MODIS ATBD states the 4 µm channel "is sensitive to fires as small as 10⁻⁴ of the fire pixel" [3].

### 1.3 Brightness temperature (BT)

- A sensor measures radiance. The **brightness temperature** is the temperature a blackbody would need to produce that radiance. You get it by inverting Planck's law for the band.
- Detectors work in BT (kelvin) because it is intuitive. A mixed pixel's BT is *not* its physical temperature, and its 4 µm and 11 µm BTs differ when the pixel is hot inside.
- Worked example (**INFERRED**: my calculation, monochromatic, no atmosphere, emissivity 1, background 300 K):

| Burning fraction p | Fire T | T4 (3.9 µm) | T11 (11.2 µm) | ΔT = T4 − T11 |
|---|---|---|---|---|
| 0.0001 (0.01%) | 800 K | 304.9 K | 300.1 K | 4.8 K |
| 0.001 (0.1%) | 800 K | 331.3 K | 301.2 K | 30.2 K |
| 0.001 | 1000 K | 354.5 K | 301.8 K | 52.7 K |
| 0.01 (1%) | 800 K | 402.6 K | 311.2 K | 91.4 K |
| 0.001 | 600 K | 309.7 K | 300.6 K | 9.1 K |

How to read the table:

- **A 2 km ABI pixel is 4 km².** 0.1% of it is 0.004 km², which is the ABI ATBD's initial (pre-launch) estimate of the minimum detectable fire at 800 K (§2.2, p. 6 [7]). The table shows that such a fire raises T4 by about 30 K and ΔT by about 30 K, which is clearly detectable.
- **Smouldering (600 K) fires are much harder to see**, which matches [3].
- **Hot fires saturate the sensor.** In the 1% row, T4 is about 403 K, above ABI band 7's saturation (about 400 K by specification, ~412 K in practice [7]).

### 1.4 The 4 µm − 11 µm difference (ΔT)

- The 11 µm band barely reacts to a small fire, so it acts as a reference for "how warm is this ground anyway".
- ΔT = T4 − T11 therefore isolates the sub-pixel hot component. It does this better than T4 alone, which also rises over sun-heated ground.
- All the algorithms below use both T4 and ΔT [1][4][7].

### 1.5 Complications

**Daytime reflected sunlight.** The 4 µm band also measures reflected sunlight.

- For VIIRS I4 (3.74 µm), the reflected solar component is about 3× larger than for the M13 band (4.05 µm) [4].
- This is why daytime thresholds are higher and why glint tests exist (Section 5).

**Atmosphere.** Water vapour and CO₂ absorb part of the 4 µm signal.

- ABI FDC corrects with total precipitable water look-up tables [7].
- SEVIRI's IR3.9 band reaches into the 4.2 µm CO₂ absorption band, which complicates its transmittance [12].

**Saturation.** Every sensor's 4 µm channel has a maximum BT it can record:

| Sensor band | Saturation BT | Source |
|---|---|---|
| MODIS band 22 (low-noise) | 331 K | [3] |
| MODIS band 21 | ~500 K | [3] |
| VIIRS I4 | 367 K | [4] |
| VIIRS M13 (dual gain) | 634 K | [4] |
| ABI band 7 | ~412 K (GOES-16/17) | [7] |
| SLSTR S7 | ~311 K | [13] |
| SLSTR F1 | >450 K | [13] |

Saturated or "folded" pixels (the digital value wraps around to a low number) need special handling [4][15].

---

## 2. The MODIS Collection 6 / 6.1 algorithm (MOD14/MYD14), the reference design

**Sources:** Giglio et al. 2016 [1] (the full C6 description), MODIS fire ATBD [3], C6/C6.1 user guide [2].

**Currency.** Collection 6.1 made **no changes** to the fire algorithm. Only the calibration of bands 1 and 2 changed: 0.1% of fire-class pixels changed class, and FRP is unchanged [2]. The C6 description in [1] is therefore current for C6.1.

**End of life.** MODIS itself is ending. Terra stopped science data collection on 1 Dec 2026, and Aqua is projected to end science around Sep 2027 (status owned by [02 §3.2](02_data_sources.md)). MODIS is described here as the *design reference*. The continuity sensors are VIIRS on NOAA-20 and NOAA-21 (Section 3), and no part of this project's classical baseline should depend on new MOD14 data.

### 2.1 Bands used

| MODIS band | λ (µm) | Purpose [1] |
|---|---|---|
| 1 | 0.65 | Sun glint and coastal false-alarm rejection; cloud masking |
| 2 | 0.86 | Bright surface, glint and coastal rejection; cloud masking |
| 7 | 2.1 | Glint and coastal rejection |
| 21 | 4.0 | High-range fire channel (saturates ~500 K) |
| 22 | 4.0 | Low-range fire channel (saturates 331 K, less noisy; preferred) |
| 31 | 11.0 | Fire detection, cloud masking, forest-clearing rejection |
| 32 | 12.0 | Cloud masking |

T4 comes from band 22, replaced by band 21 when band 22 saturates [3].

### 2.2 Step by step

**Step 1. Land/water/coast mask.** The algorithm uses the MOD03 1 km land/sea mask.

- Coast pixels are not processed.
- Since C6, water pixels *are* processed, to detect offshore gas flares [1][2].

**Step 2. Cloud mask.** "Day" means solar zenith angle < 85°.

- **Day:** a pixel is cloud if any of the following holds [1]:
  - (ρ0.65 + ρ0.86 > 1.2), or
  - T12 < 265 K, or
  - (ρ0.65 + ρ0.86 > 0.7 and T12 < 285 K), or
  - (water pixel and ρ0.86 > 0.25 and T12 < 300 K).
- **Night:** cloud if T12 < 265 K.
- The authors note these tests "consistently miss small clouds and cloud edges" [1].

**Step 3. Potential fire pixels.** A day pixel is a potential fire if T4 > T4*, ΔT > ΔT*, and ρ0.86 < 0.35. The ρ0.86 condition is dropped at night.

- C5 used fixed thresholds: T4* = 310 K (305 K at night), ΔT* = 10 K.
- **C6 sets the thresholds dynamically per scan position** [1]:
  - Average T4 and ΔT over cloud- and glint-free land in a 301-sample × 30-line window. Ignore pixels with T4 > 360 K (320 K at night).
  - T4* = mean(T4) + 5 K, clamped to 300–330 K.
  - ΔT* = mean(ΔT) + 5 K, clamped to 10–35 K.
  - If fewer than 2,000 pixels are available, fall back to the C5 fixed values.
  - Water pixels always use the C5 fixed values [1].

**Step 4. Background characterization (contextual window)** [3]:

- The window starts as a 3×3 ring around the candidate and grows up to 21×21. It stops when at least 25% of window pixels are valid *and* there are at least 8 valid pixels.
- The two along-scan neighbours are excluded, because of MODIS's triangular along-scan response.
- Valid background pixels exclude cloud, water (for a land candidate) and "background fires" (hot neighbours). The thresholds for excluding background fires are in Giglio et al. 2003, which I could not retrieve (gap).
- Statistics computed over the valid background [1]:
  - the mean and MAD of T4, T11 and ΔT;
  - the mean 4 µm radiance L̄4 (used for FRP);
  - the mean and MAD (T4′, δ4′) of the rejected background-fire pixels;
  - counts of water, coast and land pixels.

**Step 5. Detection tests** [1]. Notation: a bar means the background mean, δ means the background MAD.

| # | Test | Meaning |
|---|---|---|
| 1 | T4 > 360 K (day), > 320 K (night) | Absolute: obvious intense fire |
| 2 | ΔT > ΔT̄ + 3.5·δΔT | ΔT is an outlier vs neighbours |
| 3 | ΔT > ΔT̄ + 6 K | …and by at least 6 K |
| 4 | T4 > T̄4 + 3·δ4 | T4 is an outlier |
| 5 | T11 > T̄11 + δ11 − 4 K | 11 µm not much colder than background (rules out cloud-edge cooling) |
| 6 | δ′4 > 5 K | Neighbouring background fires vary a lot (fire cluster) |

**Decision rules** [1]:

- **Day:** fire if (1), or if [(2) and (3) and (4) and ((5) or (6))].
- **Night:** fire if (1), or if [(2) and (3) and (4)].
- If too few valid background pixels exist, only (1) is applied. A pixel that fails it is classed "unknown".

**Step 6. Rejection tests (day land; glint also over water)** [1]:

- **Sun glint.** The glint angle θg is the angle between the surface-to-satellite vector and the direction of mirror reflection [1][4]:

  cos θg = cos θv cos θs − sin θv sin θs cos φ

  (θv = view zenith, θs = solar zenith, φ = relative azimuth.) The pixel is rejected if:
  - θg < 2°; or
  - θg < 10° and ρ0.65 > 0.1 and ρ0.86 > 0.2 and ρ2.1 > 0.12; or
  - θg < 15° and (N_aw + N_w) > 0, where N_aw counts water pixels among the 8 neighbours and N_w counts excluded water pixels in the background window.
- **Desert boundary.** Unchanged since C4. Details are in Giglio et al. 2003 §2.2.7 (not retrieved).
- **Land-pixel coastal rejection.** Uses the ρ0.86, ρ2.1 and NDVI of background pixels (Giglio 2003 §2.2.8).
- **Forest-clearing rejection (new in C6).** Reject if all three hold:
  - T11 > T̄11 + 3.7·δ11, and
  - ρ̄0.86 > 0.28, and
  - T4 < 325 K.

  This was tuned on 65 ASTER scenes in the Amazon.
- **Water-pixel coastal rejection.** Reject a water detection if the background contains land or coast pixels (N_L + N_c > 0) and test (1) failed.

**Step 7. Confidence.** C is the geometric mean of sub-confidences C1–C5, built from the ramp function S(x; α, β): 0 below α, linear between α and β, 1 above β [1].

| Sub-confidence | Formula |
|---|---|
| C1 | S(T4; T4*, 360 K) |
| C2 | S(z4; 3.0, 6) |
| C3 | S(zΔT; 3.5, 6) |
| C4 | 1 − S(N_ac; 0, 4), adjacent clouds |
| C5 | 1 − S(N_aw; 0, 4), adjacent water |

- z4 and zΔT are the standardized T4 and ΔT anomalies (anomaly divided by the background MAD).
- At night, 320 K replaces 360 K in C1, and C4 and C5 are dropped.
- **Classes:** low < 30%, nominal 30–80%, high ≥ 80% [2].
- Users wanting fewer false alarms should keep only the nominal and high classes [2].

### 2.3 Output codes and performance

**Fire mask classes** [2]:

| Class | Meaning |
|---|---|
| 0–2 | Not processed |
| 3 | Water |
| 4 | Cloud |
| 5 | Non-fire land |
| 6 | Unknown |
| 7 | Fire, low confidence |
| 8 | Fire, nominal confidence |
| 9 | Fire, high confidence |

**Hotspot types** in the monthly MCD14ML product [2]:

| Type | Meaning |
|---|---|
| 0 | Presumed vegetation fire |
| 1 | Active volcano |
| 2 | Other static land source. Quote (user guide p. 39): "includes static hot spots that were repeatedly detected for 16 or more days in any calendar year, as well as hot spots that were detected in an any [sic] urban area (identified with the Collection-6 MODIS MCD12Q1 land cover product)" [2] |
| 3 | Offshore |

**Validation** against more than 2,500 ASTER scenes [1]:

- **False alarms (commission).** Daytime global commission error was 1.2% (C5: 2.4%), and no night false alarms were found. Commission is higher in dense tree cover, because clearings mimic fires.
- **Missed fires (omission).** Omission is above 86% if every tiny fire ASTER sees is counted, below 10% for fires covering ≥140 ASTER 30 m pixels, and levels off at about 5% for the largest fires.
- **Regional detection probability** ranges from 7% (Middle East) to 26% (Australia/NZ), driven by fire size.

**VIIRS 750 m (VNP14/VJ114)** is described by NASA as a replica of the MODIS C6 algorithm [6]. Its performance is "more comparable to the 1-km Aqua MODIS fire product" [5].

---

## 3. VIIRS 375 m algorithm (VNP14IMG / VJ114IMG / VJ214IMG)

**Sources:** Schroeder et al. 2014 [4]; Collection 2 user guide v1.2, June 2025 [5].

**Why a different algorithm.** I4 saturates at a low 367 K, and its 3.74 µm band picks up more reflected sunlight. Both prevent direct reuse of the MODIS tests [4].

**Bands** [4]:

| Band | Wavelength | Use |
|---|---|---|
| I4 | 3.55–3.93 µm, BT4 | Primary fire band |
| I5 | 10.5–12.4 µm, BT5 | Reference band; saturates 380 K |
| I1, I2, I3 | 0.64, 0.865, 1.61 µm | Daytime cloud, water and glint tests |
| M13 | 4.05 µm, 750 m | Used for FRP and for a filter over the South Atlantic Magnetic Anomaly |

**Tests and thresholds** [4][5]:

| Step | Day | Night |
|---|---|---|
| Cloud | BT5 < 265 K, OR (ρ1+ρ2 > 0.9 AND BT5 < 295 K), OR (ρ1+ρ2 > 0.7 AND BT5 < 285 K) | BT5 < 265 K AND BT4 < 295 K |
| Water | ρ1 > ρ2 > ρ3 (still processed, for gas flares) | static land-water mask |
| Unambiguous fire | Saturation: BT4 = 367 K with I4 flag = 9, BT5 > 290 K, ρ1+ρ2 < 0.7. Folding: ΔBT45 < 0 and BT5 > 325 K | BT4 > 320 K (nominal quality). Saturation/folding: ΔBT45 < 0 and BT5 > 310 K, or BT4 = 208 K and BT5 > 335 K |
| Background-fire pixels (excluded from background) | BT4 > 335 K AND ΔBT45 > 30 K | BT4 > 300 K AND ΔBT45 > 10 K |
| Bright-surface skip | ρ1+ρ2 > 0.6 AND BT5 < 285 K AND ρ3 > 0.3 AND ρ3 > ρ2 AND ρ2 > 0.25 AND BT4 ≤ 335 K | – |
| Candidate | BT4 > BT4S OR ΔBT45 > 25 K. BT4S = min(330, max(325, median BT4 of a 501×501 window)) | BT4 > 295 K OR ΔBT45 > 10 K |
| Context window | 11×11, grows to 31×31 until ≥25% valid or ≥10 valid pixels | same |
| Contextual tests (all must pass) | ΔBT45 > mean + 2·MAD; ΔBT45 > mean + 10 K; BT4 > mean + 3.5·MAD; (BT5 > mean5 + MAD5 − 4 K OR MAD′4 > 5 K) | ΔBT45 > mean + 3·MAD; ΔBT45 > mean + 9 K; BT4 > mean + 3·MAD |
| Desert-boundary rejection (when background fires are >10% of the window and >4 pixels) | reject if ρ2 > 0.15 AND mean′BT4 < 345 AND MAD′4 < 3 AND BT4 > mean′BT4 + 6·MAD′4 | – |
| Glint | downgrade if (θg < 15° AND ρ1+ρ2 > 0.35) OR (θg < 25° AND ρ1+ρ2 > 0.4) | – |
| Low confidence | Isolated pixel <15 K warmer (I4) than every valid neighbour, when ΔBT45 < 30 K or θg < 15° | SAMA region: downgrade if M13 is <1 K above all 8 neighbours |

**Output classes and other details** [5]:

- **Fire mask classes:** 0 not processed, 1 bow-tie deletion, 2 sun glint, 3 water, 4 cloud, 5 land, 6 unclassified, 7 low, 8 nominal, 9 high confidence.
  - High confidence = saturated or folded pixels.
  - Nominal = no glint and an anomaly >15 K.
- **Water persistence tests (QA bits 20–21):** BT13 − max(BT13 background) < 2.5 K, and fewer than 3 previous co-located detections.
- **FRP** comes from the co-located 750 m M13 radiance and is split among the 375 m fire pixels inside each 750 m pixel [5].

**Performance:**

- 375 m vs 750 m: about 3× more daytime and 25× more nighttime fire pixels (Aug 2013) [4]. For Collection 2 in 2021: about 3× by day and 17× at night [5].
- Daytime nominal-confidence commission error was 0.03% globally and up to 1.2% in industrial eastern China (reflective roofs) [4].

**Currency.**

- Collection 2 is the current NASA collection. It uses the new NASA Level-1B, whose quality flags "virtually eliminate the spurious detections that were common for Collection 1" [5].
- The monthly files (VNP14IMGML, VJ114IMGML, VJ214IMGML = S-NPP, NOAA-20, NOAA-21) are at version 03. A May 2025 fix corrected static sources being mislabelled as vegetation fires (type 0) [5].
- Known issue: at night, at high scan angles, hot plumes of very large fires can be detected and displaced by parallax [5].

---

## 4. GOES-R ABI Fire Detection and Characterization (FDC / FDCA, WFABBA heritage)

**Source:** ABI FDC ATBD v2.7 (C. Schmidt, CIMSS), revised 3 Nov 2020 "for GOES-17 mitigation, examples updated to actual ABI data" [7].

**Heritage.** The algorithm descends from the Wildfire Automated Biomass Burning Algorithm (WFABBA) v6.5, used on GOES-8 to -15, MSG and MTSAT [7]. It is "a dynamic, multi-spectral, thresholding contextual algorithm."

**Bands** [7]:

| ABI band | λ | Resolution | Role |
|---|---|---|---|
| 2 | 0.64 µm | 0.5 km | Daytime cloud/albedo and glint checks (optional) |
| 7 | 3.9 µm | 2 km | Primary fire band (saturation ~412 K on GOES-16/17) |
| 13 | 10.3 µm | 2 km | Used alongside band 14 when the focal-plane temperature is high (the GOES-17 problem) |
| 14 | 11.2 µm | 2 km | Reference band |
| 15 | 12.3 µm | 2 km | Opaque-cloud tests (optional) |

Only bands 7 and 14 are required [7].

### 4.1 Part I: per-pixel screening [7]

**Block-outs.** These pixels are never processed:

- local zenith angle > 80° (best results within 65°);
- solar zenith angle < 10°;
- glint angle < 10°;
- invalid ecosystem codes 150–153 (water, coastline fringe, bright desert, inland water).

**Quick reject.** If T7 − T14 ≤ 2 K and either BT > 273 K, the pixel is non-fire. If either BT ≤ 273 K, the pixel is too cold (code 201).

**Time-of-day thresholds:**

- T3.9min = 285 K at night, or 285 + 15·cos(SZA) K by day.
- T3.9ReflThreshold = 315 K at night, or 315 + 5·cos(SZA) K by day.

**Opaque-cloud tests** (the pixel *may* still be found to contain fire later):

| Mask code | Test |
|---|---|
| 200 | T14 < 270 K |
| 205 | T7 − T14 < −4 K |
| 210 | T7 − T14 > 20 K AND T7 < 285 K |
| 215 | Day, SZA ≤ 70°: albedo > 0.38 |
| 220 | T15 ≤ 265 K |
| 225 | T14 < 270 K AND T14 − T15 < −4 K |
| 230 | T14 < 270 K AND T14 − T15 > 60 K |

**Cloud-edge check.** Compares a "reflectivity product" (Refl: the 3.9 µm radiance minus the 11.2 µm BT converted to 3.9 µm radiance) with the pixels ±3 positions along the scan. The pixel is rejected if Refl₋₃ or Refl₊₃ < 0.2 (codes 240 at night, 245 by day).

**Background window:**

- Grows by 5 lines/elements per side, up to 10 iterations (maximum 111×111), until ≥20% of the window is clear and free of hot spots. If that fails, the code is 170.
- Excluded from the background:
  - warm pixels with T7 > 310 K (+25·cos SZA by day);
  - cold pixels below 270 K;
  - bright pixels.

**Contextual thresholds** use scaled standard deviations, not MAD:

- σ(T7−T14) × 3.0, capped at 4.0.
- σ(T7) × 3.75 plus min(5, passes/3), clamped to 4–10 K.
- Reflectivity σ × 3.0, clamped 0.25–1.0; and σ × 2.5 + 0.5·min(5, n/3), clamped 2.5–10.

A pixel stays a candidate only if:

- T7 − T14 exceeds its background by more than the ΔT threshold, and
- T7 exceeds its background by more than the T7 threshold, and
- it passes the reflectivity and along-scan spike tests, and
- it does not have Refl below its threshold with T7 < 320 K, and
- neither difference is negative.

**Corrections.** Atmospheric (TPW look-up table), emissivity, solar reflectivity and semi-transparent cloud/smoke corrections are applied. Then the Dozier method solves for sub-pixel fire size and temperature. Solutions below 400 K, or in possible glint, get "fail" flags.

### 4.2 Part II: false-alarm filtering, categories and temporal filter [7]

**Eliminations.** The pixel is dropped if:

- T7 − T7bg < 2 K (with weak reflectivity contrast); or
- T7 < 290 + 20·cos(SZA) K AND T7 − T7bg < 10 K AND T7 − T14 < 25 K; or
- (similar cold-background rules).

Pixels at cloud/fog edges (albedo > 0.25 and T7 < 292.5 + 20·cos SZA K) are flagged as fog/cloud-edge cases.

**Categories:**

| Code | Category | How it is assigned |
|---|---|---|
| 10 | Processed fire | Dozier temperature solution > 400 K |
| 11 | Saturated | – |
| 12 | Cloud-contaminated | – |
| 13 | High probability | T7 − T7bg > max(7 K, 5 + window factor + 2σ) and a similar ΔT rule |
| 14 | Medium probability | thresholds 5 K / 3 + … |
| 15 | Low probability | – |

**Temporal filter.** Codes 30–35 are the same categories, but "temporally filtered": a fire was detected within the past **12 hours** within ±1 line/element at that location [7].

### 4.3 Full FDC mask code table [7][8]

| Code | Meaning |
|---|---|
| 10 / 30 | Processed fire (30 = temporally filtered) |
| 11 / 31 | Saturated fire |
| 12 / 32 | Cloud-contaminated fire |
| 13 / 33 | High-probability fire |
| 14 / 34 | Medium-probability fire |
| 15 / 35 | Low-probability fire |
| 40 | Space |
| 50 | Local zenith angle block-out (>80°) |
| 60 | Glint angle or solar zenith block-out (<10°) |
| 100 | Processed, no fire |
| 120–127 | Bad, saturated or unusable input (e.g. 120 = band 7 missing) |
| 150–153 | Invalid ecosystem, sea water, coastline fringe, inland water |
| 160 | Invalid emissivity |
| 170 | No background could be computed |
| 180–186 | Conversion and Dozier solver errors |
| 200–245 | Cloud tests listed above |

The Earth Engine catalogue for GOES-19 advises users with the lowest tolerance for false alarms to keep codes **10, 11, 30, 31**, and warns that "false alarms can still occur" [8].

**Known false alarms and updates** [7]:

- The Topaz Solar Farm (California) caused high-confidence GOES-17 false alarms through reflected sunlight. Strong reflections "can cause false positives for any platform."
- An FDCA update that went live on **25 July 2019** "reduced false positives and overall fire counts tremendously" on GOES-16.

**Currency (GOES-19 and NGFS):**

- GOES-19 FDC operational production began **7 April 2025**; earlier data are provisional [8]. Production status versus validation maturity is defined in [02](02_data_sources.md).
- **ATBD version check (2026-12-11).** The NOAA STAR GOES-R ATBD index still lists **v2.7 (31 Oct 2020, "Enterprise")** as the latest Fire/Hot Spot ATBD, after v2.6 (Oct 2013, "Baseline"). No 2022–2026 revision is listed [23].
- NOAA/CIMSS also run the experimental **Next Generation Fire System (NGFS)**:
  - It is "non-operational and should be considered experimental" [9].
  - It uses "spatial and temporal metrics" [10].
  - It flags detections that are "primarily based on persistence" (quality flag 3) [9].
  - It types detections as persistent emitter, known or suspected solar farm, or likely urban [9].
- **Which satellites run NGFS.** The undated CIMSS page, re-checked 2026-12-11, still says NGFS "is run in real-time using observations from the GOES-16 and GOES-19 satellites" and does not mention GOES-18 [10]. The Feb 2025 README also defines output fields for JPSS VIIRS [9].
  - GOES-16 data distribution ended when GOES-19 became GOES-East, and GOES-16 is now a stored backup ([02 §2.1](02_data_sources.md)). The GOES-16 wording on the CIMSS page is therefore probably out of date (INFERRED).
  - I could not confirm whether NGFS now uses GOES-18.
- NGFS coverage is "the United States and partial coverage of surrounding countries" [10], so it is **not a source for Argentina**.
- Whether FDC development has been formally paused in favour of NGFS remains unconfirmed. The only lead was image-only slides. This does not affect the MVP, which uses the operational FDC product (M2).

### 4.4 FDC performance evidence, including South America

| Study | Region / satellite / period | Reference | Main results |
|---|---|---|---|
| Vanunu et al. 2026 [21] | **Amazonas and Patagonia** (GOES-16) and California–Oregon (GOES-17), all of 2022 | VIIRS 375 m (VNP14IMG C2), ABI scans within ±5 min (median offset 1 min) | See details below |
| Li et al. 2020 [22] | South-eastern US, GOES-16, 2018 season | Landsat-8, VIIRS 375/750 m, prescribed-burn records | See details below |

**Vanunu et al. 2026 [21]:**

- **Codes evaluated.** Commission was evaluated on codes 10, 11, 30, 31.
- **Precision at the same pixel** was about 0.74–0.79 (false alarm rate about 21–26%; the abstract says 26–36%).
- **Precision with a 3×3 buffer** was about 0.85–0.95 (false alarm rate 7–15%).
- **Detection probability** when one VIIRS pixel falls in the ABI pixel, without a window:

  | Region | Without window | With 5×5 window |
  |---|---|---|
  | Patagonia | 0.13 | 0.28 |
  | Amazonas | 0.15 | 0.36 |

- **Misalignment.** About 12% of FDC detections have VIIRS only in the neighbouring pixels.
- **Pixel size.** GOES pixels are about 4 km in Patagonia and about 2 km in Amazonas.
- **Patagonia 2022 FDC counts.** Of 686 fire pixels, 206 were "processed" and 314 "low probability". Patagonia had few fires with more than 7 VIIRS pixels per ABI pixel.
- **Conclusion.** The authors conclude FDC "struggles to detect small fires".

**Li et al. 2020 [22]:**

- ABI "was hard to detect fires smaller than ~34.5 MW".
- Detection probability is above 95% for ABI pixels containing more than 114 Landsat-8 or 11 VIIRS 375 m fire pixels.
- Within ±8 h, ABI detected 19% more fires than Landsat-8 and 29% more than 375 m VIIRS.
- ABI FRP is about 30–50% higher than VIIRS 750 m FRP per event.

**Not found.** I found no study giving FDC detection latency versus VIIRS specifically for South America. Latency measurement and the event-level lead-time comparison (Vanunu et al. CatBoost paper) are owned by [05 §5.5](05_datasets.md) and [04](04_methods_ml.md). The matching parameters (3×3 buffer, ±5 min) are owned by 05 §5.5.

---

## 5. False-alarm sources and how each is filtered

| Source | Why it fools the detector | How operational algorithms filter it |
|---|---|---|
| **Sun glint (water, wet soil, metal roofs, solar panels)** | Reflected sunlight raises the daytime 4 µm signal | Glint-angle tests: MODIS rejects θg < 2°, or θg < 10° with bright visible/SWIR, or θg < 15° near water [1]. VIIRS downgrades θg < 15°/25° with ρ1+ρ2 > 0.35/0.4 [4]. ABI blocks θg < 10° and SZA < 10° (code 60) [7]. SEVIRI FTA codes θg < 5° as glint plus a MIR/visible radiance-ratio test [12]. Solar farms: NGFS keeps a database and spectral signature [9]. |
| **Hot bare ground / desert boundaries** | Sun-heated bright surfaces raise T4; sharp edges distort background statistics | Dynamic potential-fire thresholds [1]. Desert-boundary rejection [1][4]. VIIRS bright-surface skip [4]. ABI time-of-day thresholds and "bright desert" block-out (code 150) [7]. |
| **Small forest clearings** | Warm open patch in cool forest mimics a weak fire (35% commission in the Amazon in C5) | MODIS C6 forest-clearing test: T11 > T̄11 + 3.7δ11, ρ̄0.86 > 0.28, T4 < 325 K [1]. |
| **Industrial sites, gas flares, steel mills, volcanoes, urban** | Real, persistent heat sources | Persistence, not spectra. MODIS type 2 = ≥16 detection days/year or urban; type 1 = volcano [2]. Project default for ABI: [05 §5.5](05_datasets.md) (see Section 9.2 step 6). Landsat "persistent source" class from repeat detections within 176 days [15]. VIIRS persistence bits [5]. NGFS "persistent emitter" and "likely urban" types [9]. |
| **Cloud edges, fog, thin cirrus** | Partly cloudy pixels have low T11 and bright reflection; edges distort background statistics | Test (5) in MODIS (T11 not much below background) [1]. ABI along-scan Refl ±3 test (codes 240/245) and a Part II fog/cloud-edge flag [7]. VIIRS night cloud test uses BT4 as well, so fires under cirrus survive [4]. Adjacent-cloud term in confidence [1]. |
| **Coastlines and water-mask errors** | Unmasked water makes the background cooler; an unmasked island looks warm on water | MODIS coastal rejection for land and water pixels; coast pixels not processed [1]. ABI codes 151–153 [7]. Adjacent-water term in confidence [1]. |
| **Sensor artefacts** | South Atlantic Magnetic Anomaly (SAMA) spikes VIIRS I4 at night by 15–30 K; MODIS calibration-manoeuvre stripes | VIIRS M13 check in the SAMA region [4]. Collection 2 L1B quality flags [5]. Bad-data screening [2]. **The SAMA region covers Argentina** (roughly 110°W–11°E, 7°N–55°S) [4]. |
| **Plumes / parallax** | Hot plume material detected and displaced at high scan angle | No algorithmic fix; prefer near-nadir looks [5]. |

---

## 6. Fire radiative power (FRP)

**What FRP is.** FRP is the rate of radiant energy released by the fire, in watts (usually MW). Integrated over time it gives fire radiative energy (FRE, in J or MJ) [7][11]. Wooster et al. found fires radiate about 14 ± 3% of their total heat, and that biomass burned ≈ **0.368 ± 0.015 kg per MJ** of FRE [11].

**The MIR radiance method** (Wooster et al. 2003, 2005) [11]:

- Over about 600–1600 K, Planck's 4 µm radiance is approximated by a·T⁴. This can be equated with Stefan–Boltzmann (σT⁴) to give:

  FRP_MIR = (A_pix · σ / a) · (L4,fire − L4,background)

  - σ = 5.67×10⁻⁸ W m⁻² K⁻⁴.
  - a depends on the sensor band. For MODIS, a = 3.0×10⁻⁹ W m⁻² sr⁻¹ µm⁻¹ K⁻⁴ [1]. The ABI ATBD quotes the same value [7].
- **Accuracy:** within ±12% of the true FRP for fire temperatures of 665–1365 K. FRP is increasingly underestimated below 665 K (smouldering) [11].
- **Advantage:** it needs no fire temperature and no 11 µm fire signal [11].
- **How each product applies it:**

| Product | FRP method |
|---|---|
| MODIS C6 | Adopted it (replacing Kaufman's empirical T⁸ formula used up to C5). Atmospheric transmittance set to 1 in Level 2. Mean FRP fell by ~16% vs C5 [1][3]. |
| VIIRS 375 m | Uses M13 [5] |
| SEVIRI LSA SAF | Adds a water-vapour-dependent transmittance (~0.69 typical) and per-pixel uncertainty [12] |
| ABI FDC | Reports FRP from its Dozier size/temperature solution and documents the MIR alternative [7] |

### 6.1 Smallest detectable fire per sensor

These figures are not directly comparable: some are 50%-detection curves, some are examples, and some are FRP limits. Use them for orders of magnitude only.

| Sensor / product | Pixel | Smallest detectable fire (as published) | Source |
|---|---|---|---|
| MODIS MOD14 | 1 km | Routinely ~1000 m² (flaming or smouldering); ~100 m² flaming in very good conditions; ~50 m² in pristine conditions. Min FRP ~5–8 MW at nadir, rising to ~44 MW beyond 50° view angle | [2], [13] (citing Freeborn et al.) |
| VIIRS 750 m (VNP14) | 750 m | Performance "comparable to" Aqua MODIS; min FRP only ~doubles from nadir to edge thanks to onboard pixel aggregation | [5], [13] |
| VIIRS 375 m (VNP14IMG) | 375 m | Night: a 1.25 m-radius (~5 m²) bonfire at ~1000 K was detected (+10 K I4 anomaly) at 32.7° scan; 50%-probability curves for 2–250 m² in the paper | [4] |
| GOES ABI FDC | 2 km at nadir | Design estimate: ~0.004 km² (4000 m²) at 800 K at the sub-satellite point, clear sky (ATBD §2.2 p. 6, "initially estimated"); "smaller fires can be detected" in practice. Validated (SE US): hard to detect below ~34.5 MW; >95% detection when ≥11 VIIRS 375 m fire pixels fall in the ABI pixel. Patagonia/Amazonas: same-pixel detection probability 0.13/0.15 for single-VIIRS-pixel fires | [7], [22], [21] |
| Meteosat SEVIRI (FTA) | 3 km at nadir | Detects pixels down to ~10 MW; strong undercount below ~30–40 MW | [12] |
| Sentinel-3 SLSTR | 1 km | Median detected FRP 2 MW (nadir) to 6 MW (edge) with the F1 channel; 4–19 MW with S7. S7 saturates at ~311 K. The operational processor uses S7+F1 over land plus night-time SWIR (S6) detection of gas flares; it has absolute, contextual and cloud/water-edge rejection units | [13], [14] |
| Landsat-8 OLI | 30 m | Day: ~4 m² effective area at 950 K for >50% detection. Night: ~1 m² | [15] |
| Sentinel-2 MSI | 20 m (SWIR) | Theoretically ~1 m² flaming (B12 saturation level); smouldering ~100 m² | [16] |
| ASTER (reference) | 30 m | ~4 m² at 900 K | [1] |

**What this means for Argentina.**

- **Viewing geometry.** GOES-19 sees Argentina at **31–63°** view angle (Salta to Ushuaia), with pixels of about 5 km² in the north and about 10 km² in Tierra del Fuego. These figures are owned by [02 §2.2](02_data_sources.md). Most of Argentina is inside the ATBD's 65° "quantitative" limit [7].
- **Scaled minimum fire (INFERRED).** Scaling the ATBD's 0.1%-of-pixel design estimate by pixel area gives roughly 5,000–10,000 m² for an 800 K fire, before any extra atmospheric loss at slant paths. Treat this as a rough lower bound, not a validated number.
- **Measured evidence (preferred).** The best measured numbers over Argentina are Vanunu et al.'s Patagonia results [21]: about 4 km pixels, and a same-pixel detection probability of 0.13 for fires seen as one VIIRS 375 m pixel (Section 4.4).

---

## 7. Higher-resolution polar sensors (classical tests)

### 7.1 Landsat-8/9 OLI (Schroeder et al. 2016) [15]

These sensors have no 4 µm band. The method uses SWIR reflectance at 2.2 µm (band 7) and 1.6 µm (band 6), which fires brighten strongly. ρi is the reflectance of band i, and R_ij = ρi/ρj.

| Step | Test |
|---|---|
| Unambiguous (day) | R75 > 2.5 AND ρ7 − ρ5 > 0.3 AND ρ7 > 0.5 |
| Folded saturation (day) | ρ6 > 0.8 AND ρ1 < 0.2 AND (ρ5 > 0.4 OR ρ7 < 0.1) |
| Candidate | R75 > 1.8 AND ρ7 − ρ5 > 0.17 |
| Contextual (61×61 window) | R75 > mean + max(3σ, 0.8) AND ρ7 > mean + max(3σ, 0.08) AND R76 > 1.6 |
| Night | L7 > 1 W m⁻² sr⁻¹ µm⁻¹ |
| Persistence | Repeat detection within 176 days → "persistent source" (flares, mills, reflective roofs, solar farms) |

Global daytime commission error was 0.2% [15].

### 7.2 Sentinel-2 MSI (Hu, Ban & Nascetti 2021, "AFD-S2") [16]

- **Primary criterion (C1):** ρB4 ≤ a·ρB12 + b, with a and b set per biome from the lower 3σ prediction band of a regression on 11 million pixels. For example, a = 1.045 for tropical moist forest. I could not confirm the sign of b from my extracted copy; check Table 3 of the paper.
- **For Mediterranean woodland/scrub**, add:
  - ρB12 ≥ 0.355, and
  - ρB11 ≥ 0.475 OR ρB12 ≥ 1.0.
- **For tropical moist forest**, add ρB12/ρB11 ≥ 1, to remove hot soil.
- **Reported errors:** commission ≈ 0.14 and omission ≈ 0.04, from visual-inspection references.
- Hu et al. note that Kumar & Roy (2018) judged the earlier fixed Landsat-style thresholds "either loose or aggressive" [16].

**Recommendation.** Landsat and Sentinel-2 revisit too rarely for alerting in Argentina. Their main use here is building reference labels. See [05_datasets.md](05_datasets.md).

---

## 8. Temporal and change-detection approaches on geostationary time series

A geostationary satellite sees the same pixel every 10–15 minutes (ABI full disk every 10 minutes [8]). Each pixel therefore has its own history, and that history can be used as the "background" instead of, or as well as, the spatial neighbours.

| Approach | Core idea | Key numbers | Source |
|---|---|---|---|
| **Simple persistence filter (ABI FDC)** | Accept or upgrade a detection if a fire was seen at the same ±1 pixel in the last 12 h | 12 h, ±1 line/element | [7] |
| **Diurnal temperature cycle (DTC) model + robust fit + Kalman filter (Roberts & Wooster lineage; Himawari STCM)** | Model each pixel's expected T7 and T14 through the day from basis DTCs learned from clean days. A Kalman filter blends model and observations, with zero gain for contaminated observations. Fire = residual above threshold, plus contextual and temporal checks | Xie et al. 2018 (Himawari-8): training DTCs from the previous month; potential fire if (T7−T14) residual > 8 K (4 K night) or T7 > 320 K (300 K night); absolute fire if T7 > 340 K (320 K night), OR T7 > 320 K with residual difference > 15 K (night: 300 K and > 8 K); Otsu threshold on residuals; background window 5×5 to 11×11; isolated detections removed over 5 slots. Reported lower omission than contextual-only or temporal-only methods, but still ~73% omission for fires under 30 MW | [18] |
| **Data assimilation of the DTC (EnKF / particle filter)** | Treat DTC parameters as a random-walk state; assimilate SEVIRI 3.9 µm BT. Flag fire if residual r > φL + γ·φS, from a 96-sample window of past residuals, at a chosen false-alarm rate | False-alarm rate set to 10^−3.5; EnKF detected 94% of EUMETSAT FIR fires and 79% of MODIS fires; authors note "many false alarms" remain; no cloud screening | [17] |
| **Multitemporal background prediction (GOES-EFD, Koltunov/Ustin)** | Predict the current image from a database of past "basis images" (Dynamic Detection Model), then classify anomalies. An event tracker separates *new* incidents from re-detections | v0.3 (2006 California season, ~20-min images): 10/13 fires detected within 1 h vs 7/13 for WF-ABBA; 4/13 before the official report; 35% fewer false new incidents than v0.2 | [19] |
| **SEVIRI FTA (spatial plus a slot-varying threshold)** | Potential-fire thresholds vary with solar zenith. A high-pass spatial filter is applied with a per-time-slot threshold; contextual window 5×5 to 15×15 with 65% valid | e.g. BT3.9 > 310.5 K and BT3.9−BT10.8 > 1.75 K when θs < 60° (constants vary with θs) | [12] |
| **RST-FIRES (Filizzola et al. 2016)** | Per-pixel, per-time-slot multi-year statistics (a "robust satellite technique" index) | Not verified: I could not open the paper | gap |

**Lessons for this project (INFERRED):**

1. Temporal methods mainly help **early detection** (the GOES-EFD goal was detection within 1–2 h of ignition) and **small fires**, at the cost of more false alarms and much more computation [17][18][19].
2. They need a reliable **cloud mask and clean training days**. Cloudy pixels break both DTC fitting and the background [18].
3. **A cheap approximation of a DTC model** is a per-pixel "same time of day, median of the last N clear days" background, plus an anomaly threshold. This is recommended as **detector version 2** of the beginner detector (Section 9.3).

---

## 9. Simplest classical detector a beginner could implement on GOES ABI data

Everything in this section is a **recommendation / INFERRED design**, built from the published pieces above. It is a description, not code.

### 9.0 Where this detector fits in the project milestones

This follows the project-wide milestone scheme in [plan.md](plan.md):

| Milestone | What it is | Relation to this file |
|---|---|---|
| **M1** | Alerts straight from FIRMS VIIRS NOAA-20/21 points (no own detection) | – |
| **M2** | Add the GOES-19 `ABI-L2-FDCF` product as a faster source | Keep codes **10, 11, 30, 31** (Section 4.3) [8] |
| **M3** | The home-made classical detector described below | This section |
| **M4** | Classic ML ([04_methods_ml.md](04_methods_ml.md)) | Reuses M3's background statistics as features |

- M3 is for learning and for those M4 features. It is not the first alert path.
- M3 should be scored against FDC and VIIRS 375 m using the matching rules in [05 §5.5](05_datasets.md) (Section 9.4).
- Inside M3, "detector version 1" is the single-image design and "detector version 2" adds a temporal background.

### 9.1 Inputs and sizing

**Inputs.**

- **ABI bands** from GOES-East (GOES-19) Full Disk, cropped to an Argentina window:
  - band 7 (3.9 µm) and band 14 (11.2 µm), as brightness temperatures;
  - optionally band 2 (0.64 µm) reflectance by day, and band 15 (12.3 µm).
- **Per-pixel geometry:** solar zenith, view zenith, glint angle (computed from the angles, formula in Section 2.2).
- **A static land/water mask.**

**Sizing (INFERRED arithmetic).** File sizes, the bucket and the crop extent are owned by [02](02_data_sources.md).

| Item | Estimate |
|---|---|
| Argentina window | About 1,000 × 1,250 pixels at 2 km, ≈1.3 M pixels, about 4–5% of the 5,424² full-disk grid |
| One band as float32 | ≈5 MB |
| Bands 7 + 14 + derived ΔT, masks and window statistics | Well under 100 MB |
| Band 2 (0.5 km), if used | 16× more pixels (≈80 MB as float32); simplest to average it to 2 km first |
| **Fits in 8 GB RAM?** | **Yes, comfortably**, even when the full-disk file is read once and then cropped |

### 9.2 Steps (detector version 1, single image)

1. **Block-outs** (from FDC [7]): view zenith > 65° (stricter than FDC's 80°, for quality); glint angle < 10°; solar zenith < 10°; water; coast.
2. **Cloud mask** (from FDC [7]): cloud if any of:
   - T14 < 270 K;
   - T7 − T14 < −4 K;
   - (day) band-2 reflectance > 0.38;
   - (if band 15 is used) T15 ≤ 265 K.

   Also flag pixels next to cloud.
3. **Candidate filter:** T7 > 285 + 15·cos(SZA) K (285 K at night) AND T7 − T14 > 2 K [7]. Tighten if there are too many candidates.
4. **Background window:**
   - Start 5×5, grow to 21×21, until ≥25% of the pixels and ≥8 pixels are valid (MODIS rule [3]; FDC grows larger [7]).
   - Valid means: not cloud, not water, and not "warm" (T7 > 310 + 25·cos SZA K, the FDC warm-pixel rule [7]).
   - Compute the mean and MAD of T7, T14 and ΔT.
5. **Contextual tests:** start from the MODIS night/day forms [1] and treat the constants as tunable:
   - ΔT > mean ΔT + 3.5·MAD, and
   - ΔT > mean ΔT + 6 K, and
   - T7 > mean T7 + 3·MAD, and
   - (day) T14 > mean T14 + MAD − 4 K.

   Plus an absolute test: T7 > 360 K by day / 320 K at night, or band-7 saturation.
6. **Static-source mask:** use the project default owned by [05 §5.5](05_datasets.md). That default is EOG flare sites plus any ABI pixel with alerts on ≥10 separate days in the previous 12 months, buffered 2 km. Add known refineries, steel plants, solar farms and the volcanoes of the Andes.
   - The MODIS rule (≥16 detection days in a calendar year, p. 39 of [2]) is the heritage of this idea.
   - **INFERRED:** that rule was set for 1 km MODIS with about 4 looks a day. ABI looks 144 times a day with ~5–10 km² pixels over Argentina, so a "day" counts differently and one ABI pixel can hold several sources. 05's ≥10-day value is a sensible starting point; tune it with the procedure in Section 9.4.
7. **Persistence (detector version 1 temporal check):** alert only if the pixel (or its ±1 neighbour) was also flagged in ≥2 of the last 3 scans, or within the last 12 h (FDC-style [7]). This trades about 10–20 minutes of latency for fewer false alarms.
8. **Cluster** adjacent fire pixels into one event before alerting. Optionally compute FRP with the MIR formula (Section 6), using a band-7 constant a (to be derived from Planck for ABI band 7).

### 9.3 Detector version 2: temporal upgrade

For each pixel and 10-minute time-of-day slot, keep a rolling median and MAD of T7 and ΔT over the last ~15–30 clear days. Flag a pixel when the current value exceeds median + k·MAD by both measures. Combine this with the contextual test: require either both tests, or a very strong single test. This is a cheap stand-in for the DTC/Kalman methods [17][18].

**Sizing (INFERRED).**

- **Disk.** Storing the cropped T7 and T14 as int16 (0.01 K steps) takes about 5 MB per scan. That is about 0.7 GB per day at 144 scans, or about 22 GB for 30 days, which fits the laptop's ~143 GB free disk.
- **RAM.** Compute each slot's median from the 15–30 stored frames of that slot, loaded on demand. That needs about 150–300 MB of RAM.

### 9.4 Tuning the constants (recommendation)

1. **Collect data.** Take N ≈ 20–30 days of the Argentine fire season (Aug–Oct per [05](05_datasets.md)), at full 10-minute cadence.
2. **Build the reference set.** Use VIIRS 375 m NOAA-20/21 fire pixels, matched to ABI scans with the window, buffer and confidence filters in [05 §5.5](05_datasets.md) (±5 min, 3×3 ABI buffer, low confidence dropped).
3. **Use FDC as a second reference.** Codes 10, 11, 30, 31 (and 13/33 separately) give an FDC reference for every scan, including scans with no VIIRS overpass.
4. **Grid-search the constants.** Search over:
   - the MAD multipliers (2.5–4.5);
   - the ΔT offset (4–10 K);
   - the absolute T7 thresholds (day 340–370 K, night 310–330 K);
   - the candidate ΔT (2–8 K);
   - the persistence rule (1, 2 or 3 of the last 3 scans).
5. **Score each setting.** Record precision and recall against VIIRS, agreement with FDC, and false alarms per day over Argentina (metrics defined in 05).
6. **Choose.** Pick the setting with the best recall subject to a false-alarm budget, for example ≤ a few per day. Use a held-out season to confirm.
7. **Keep day and night apart.** Tune them separately (Section 1.5).

### 9.5 Expected weaknesses

| Weakness | Cause |
|---|---|
| **Misses small fires** | At Argentine view angles (31–63°, [02 §2.2](02_data_sources.md)), pixels are about 5–10 km², so fires smaller than several thousand m² will often be missed. Even FDC detects only ~13% of single-VIIRS-pixel fires in Patagonia [21], and in the US it struggles below ~34.5 MW [22] (Sections 4.4 and 6.1) |
| **Daytime false alarms** | Glint off lakes, reservoirs, greenhouses and solar farms; hot bare soil in Patagonia, the Monte and the Puna; cloud edges. Expect worse performance than FDC at first, because FDC has atmospheric, emissivity and semi-transparent-cloud corrections [7] that the simple version lacks |
| **Thresholds tuned for MODIS** | The MODIS constants were tuned for 1 km MODIS, not 2 km+ ABI. Retuning on labelled Argentine data is required |
| **Clouds and smoke** | Thick cloud hides fires entirely; smoke can be mistaken for cloud (a C5 MODIS problem [1]) |
| **Saturation** | Very intense fires can saturate band 7 (~400–412 K) |
| **Large fires** | Burn scars and neighbouring fire pixels contaminate the background [1] |
| **Static mask needs maintenance** | Any new industry or solar farm will cause false alarms until it is added |
| **Persistence delays the first alert** | Needs at least 2 scans (~10–20 min) |

---

## 10. Gaps and open questions

Items marked **not needed for MVP** should not hold up Phase 2.

- **Giglio et al. 2003** (MODIS background-fire exclusion thresholds and the desert-boundary and coastal test formulas): not retrieved. The mirror copy was unreachable, and the MODIS ATBD [3] only refers to the paper. **Not needed for MVP**: M3 uses the FDC warm-pixel rule instead (Section 9.2 step 4).
- **SLSTR operational ATBD thresholds**: the ESA and EUMETSAT copies were unreachable. Only the performance figures from Xu et al. 2021 [13] are covered. **Not needed for MVP** (SLSTR is not in the alert path).
- **RST-FIRES, Roberts & Wooster 2014 (Kalman/DTC on SEVIRI), Hally et al. (Himawari DTC), and the JAXA Himawari WLF algorithm**: not opened, or documentation unavailable (the JAXA P-Tree site was down). **Not needed for MVP.**
- **Formal status of ABI FDC development vs NGFS**: not confirmed (Section 4.3). **Not needed for MVP.**
- **FDC detection latency versus VIIRS over South America**: no published study found (Section 4.4). Phase 2 can measure it with the 05 §5.5 method.
- **The ABI band-7 FRP constant a**: to be derived in Phase 2 if FRP is needed. Pixel area over Argentina is answered in [02 §2.2](02_data_sources.md).

---

## Sources

[1] https://www.earthdata.nasa.gov/s3fs-public/imported/Giglio2016_C6_Fire.pdf — "The collection 6 MODIS active fire detection algorithm and fire products", Remote Sensing of Environment 178:31–41 — Giglio, Schroeder & Justice — 2016 — accessed 2026-12-09.

[2] https://lpdaac.usgs.gov/documents/1005/MOD14_User_Guide_V61.pdf — "MODIS Collection 6 and Collection 6.1 Active Fire Product User's Guide, Version 1.0" — Giglio, Schroeder, Hall & Justice (UMD/NOAA) — May 2021 — accessed 2026-12-09.

[3] https://lpdaac.usgs.gov/documents/87/MOD14_ATBD.pdf — "MODIS Fire Products ATBD, Version 2.3" — Justice, Giglio, Kaufman, Morisette et al. — 1 Oct 2006 — accessed 2026-12-09.

[4] https://earthdata.nasa.gov/s3fs-public/imported/Schroeder_et_al_2014b_RSE.pdf — "The New VIIRS 375 m active fire detection data product: Algorithm description and initial assessment", RSE 143:85–96 — Schroeder, Oliva, Giglio & Csiszar — 2014 — accessed 2026-12-09.

[5] https://www.earthdata.nasa.gov/s3fs-public/2025-06/VIIRS_C2_AF-375m_User_Guide_1.2.pdf — "Collection 2 VIIRS 375-m Active Fire Product User's Guide, Version 1.2" — Schroeder, Giglio & Hall (NOAA/UMD) — June 2025 — accessed 2026-12-09.

[6] https://viirsland.gsfc.nasa.gov/Products/NASA/FireESDR.html — "NASA Active Fire Product" (VIIRS Land) — NASA GSFC — updated 17 May 2024 — accessed 2026-12-09.

[7] https://star.nesdis.noaa.gov/atmospheric-composition-training/documents/ABI_FDC_ATBD.pdf — "GOES-R ABI Algorithm Theoretical Basis Document for Fire/Hot Spot Characterization, Version 2.7" — C. Schmidt (UW-Madison SSEC/CIMSS), NOAA NESDIS STAR — 3 Nov 2020 — accessed 2026-12-09.

[8] https://developers.google.com/earth-engine/datasets/catalog/NOAA_GOES_19_FDCF — "GOES-19 FDCF Series ABI Level 2 Fire/Hot Spot Characterization Full Disk" — Google Earth Engine / NOAA — n.d. — accessed 2026-12-09.

[9] https://bin.ssec.wisc.edu/pub/volcat/ngfs_docs/NGFS_README_Feb2025.pdf — "The NOAA Next Generation Fire System (NGFS) – Readme" — NOAA / UW-Madison SSEC — Feb 2025 — accessed 2026-12-09.

[10] https://cimss.ssec.wisc.edu/ngfs — "Next Generation Fire System (NGFS) – Experimental" — CIMSS, UW-Madison — n.d. — accessed 2026-12-09, re-checked 2026-12-11.

[11] https://gaftp.epa.gov/Air/aqmg/baker/info/Journal%20of%20Geophysical%20Research%20%20Atmospheres%20-%202005%20-%20Wooster.pdf — "Retrieval of biomass combustion rates and totals from fire radiative power observations: FRP derivation and calibration relationships…", JGR 110, D24311 — Wooster, Roberts, Perry & Kaufman — 2005 — accessed 2026-12-09.

[12] https://acp.copernicus.org/articles/15/13217/2015/acp-15-13217-2015.pdf — "LSA SAF Meteosat FRP products – Part 1: Algorithms, product contents, and analysis", ACP 15:13217–13239 — Wooster et al. — 2015 — accessed 2026-12-09.

[13] https://kclpure.kcl.ac.uk/ws/files/150763111/SLSTR_Fire_Simulation.pdf — "Sentinel-3 Active Fire Detection and FRP Product Performance – Impact of Scan Angle and SLSTR Middle Infrared Channel Selection", RSE (accepted manuscript) — Xu, Wooster, Zhang, Polehampton & Yemelyanova — 2021 — accessed 2026-12-09.

[14] https://s3.pages.eopf.copernicus.eu/SLSTR/s3slstr/main/sdd/frp/design.html — "SLSTR Level-2 FRP software design" — ACRI-ST / Copernicus EOPF — updated 30 Nov 2026 — accessed 2026-12-09.

[15] https://repository.library.noaa.gov/view/noaa/59460/noaa_59460_DS1.pdf — "Active fire detection using Landsat-8/OLI data", RSE 185:210–220 — Schroeder, Oliva, Giglio, Quayle, Lorenz & Morelli — 2016 — accessed 2026-12-09.

[16] https://lirias.kuleuven.be/retrieve/711935 — "Sentinel-2 MSI data for active fire detection in major fire-prone biomes: A multi-criteria approach", IJAEOG 101:102347 — Hu, Ban & Nascetti — 2021 — accessed 2026-12-09.

[17] https://www.mdpi.com/2072-4292/12/10/1661 — "Characterisation of Background Temperature Dynamics of a Multitemporal Satellite Scene through Data Assimilation for Wildfire Detection", Remote Sensing 12(10):1661 — Udahemuka, van Wyk & Hamam — 2020 — accessed 2026-12-09.

[18] https://www.mdpi.com/2072-4292/10/12/1992/htm — "A Spatiotemporal Contextual Model for Forest Fire Detection Using Himawari-8 Satellite Data", Remote Sensing 10(12):1992 — Xie, Song, Ba, Li & Xia — 2018 — accessed 2026-12-09.

[19] https://www.sdr.gov/pdfs/Workgroups/2014_SDR_Wildland_Fire/2014-0617%20-%20Brad%20Quayle%20(USFS)%20-%20GOES-Early%20Fire%20Detection%20Project.pdf — "GOES-Early Fire Detection (EFD) Project Overview" (slides) — Koltunov, Ustin, Ambrosia, Quayle (UC Davis / NASA / USFS) — 17 Jun 2014 — accessed 2026-12-10.

[20] https://physics.nist.gov/cgi-bin/cuu/Value?bwien — "Wien wavelength displacement law constant" (CODATA 2022) — NIST — 2022 — accessed 2026-12-09.

[21] https://www.mdpi.com/2072-4292/18/6/906 — "Fire Detection Misalignments Between GOES ABI and VIIRS and Their Impact on GOES FDC Evaluation", Remote Sensing 18(6):906 — Vanunu, Fonseca, Galun, Nadler & Karnieli — 16 Mar 2026 — accessed 2026-12-11.

[22] https://repository.library.noaa.gov/view/noaa/41607 — "A preliminary evaluation of GOES-16 active fire product using Landsat-8 and VIIRS active fire data, and ground-based prescribed fire records", Remote Sensing of Environment 237:111600 — Li, Zhang, Kondragunta, Schmidt & Holmes — 2020 — accessed 2026-12-11.

[23] https://www.star.nesdis.noaa.gov/goesr/documentation_ATBDs.php — "GOES-R Algorithm Theoretical Basis Documents" (index page) — NOAA NESDIS STAR — n.d. — accessed 2026-12-11.

---

## Revision log (round 2)

Date: 2026-12-11. These are targeted edits made in response to judge round 1; nothing was rewritten.

1. **ABI 0.004 km² minimum fire: confirmed.**
   - I quoted the ATBD v2.7 wording (§2.2 "Instrument Characteristics", p. 6, "initially estimated … at the sub-satellite point in clear sky conditions") and labelled it a pre-launch design estimate in §0, §1.3 and §6.1.
   - I added validated limits: ~34.5 MW in the US [22], and Patagonia/Amazonas detection probabilities [21].
2. **New §4.4 on FDC performance over South America.** It covers Vanunu et al. 2026 (Amazonas and Patagonia, GOES-16, 2022) and Li et al. 2020. Latency versus VIIRS over South America is noted as a gap.
3. **ATBD and NGFS currency.**
   - The STAR index still lists v2.7 as the latest ATBD.
   - The NGFS satellite wording was re-checked. The page still names GOES-16 and GOES-19, and the GOES-16 part is flagged as probably out of date per 02 §2.1.
4. **View angles.** I replaced 44–57° with 31–63°, linked to 02 §2.2, and removed "W2 should give pixel sizes".
5. **§9 alignment.**
   - Aligned with milestones M1–M4 and renamed to "detector version 1/2".
   - The static mask now points to 05 §5.5, with the MODIS p. 39 quote and an INFERRED note on transferring it to ABI.
   - Added RAM and disk sizing, and a tuning procedure (§9.4). Weaknesses moved to §9.5.
6. **Other fixes.**
   - Added the second absolute branch to the Xie 2018 row.
   - Added a MODIS end-of-life note linking 02 §3.2.
   - Marked the remaining gaps "not needed for MVP" where applicable.
