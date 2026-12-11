# Judge round 2

Date: 2026-12-11. Produced by 5 fresh judge subagents that wrote none of the research (same setup as round 1; see `research/plan.md`). Their parts are combined verbatim below; originals are in `research/judge/round_2_parts/`.

## Score summary

| File | Coverage | Depth | Evidence | Accuracy | Actionability | Honesty | Avg | Round 1 avg |
|---|---|---|---|---|---|---|---|---|
| 01_satellites_on_fire | 4 | 4 | 4 | 4 | 4 | 5 | 4.17 | 4.17 |
| 02_data_sources | 5 | 5 | 4 | 4 | 5 | 5 | 4.67 | 4.50 |
| 03_methods_classical | 5 | 5 | 4 | 4 | 4 | 5 | 4.50 | 4.33 |
| 04_methods_ml | 4 | 5 | 4 | 4 | 5 | 5 | 4.50 | 4.17 |
| 05_datasets | 4 | 4 | 4 | 4 | 4 | 5 | 4.17 | 4.17 |
| 06_open_source | 4 | 4 | 5 | 5 | 5 | 5 | 4.67 | 3.83 |
| 07_architecture | 5 | 5 | 5 | 4 | 5 | 5 | 4.83 | 4.00 |
| 08_regional_context | 5 | 4 | 4 | 4 | 4 | 5 | 4.33 | 4.17 |

**Overall average: 4.48** (round 1: 4.17). **Every file scores ≥4 on every criterion, so the judge loop stops here** (stop rule in the Phase 1 prompt; the user had also asked to skip round 3).

Cross-file check: of the 23 round 1 contradictions, 19 resolved, 3 partly, 1 not; 12 new ones (N1–N12) came from the round 2 edits. They were not sent back for revision. The orchestrator resolved each one in favour of the owner file in the errata table of `research/10_phase2_plan.md` §0, and the remaining per-file instructions are listed in `research/open_questions.md`.

---
# Judge round 2: 01 and 08

Judge: fresh subagent, wrote none of the research. Date: 2026-12-11. Sources opened on 2026-12-11.

## 01_satellites_on_fire.md

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | Every W1 question is answered, and the round 2 additions (sr-goes-v2 interview, Córdoba deal, scan modes, the exact queries run) fill most round 1 holes. Patent search is still incomplete: no Espacenet or manual INPI query was run. |
| Technical depth | 4 | The verbatim bundle excerpts (§4.1 a–d) are a real improvement: the FDC code map, grouping logic and 187.5 m / 1,000 m radii can now be re-checked by reading the file. Bundle codes 20, 50 and 90 appear in the category map but are not explained. |
| Evidence | 4 | Mostly primary or near-primary: the company's site, bundle, GitHub, Solve and a CEO interview [S32]. The Córdoba deal still rests on two aggregators, and one of them [S34] does not contain the terms it is cited for. |
| Accuracy | 4 | 7 sources opened (plus one unreachable): 4 OK, 3 PARTIAL, 0 FAIL. The most significant PARTIAL is in §6: the field-staff labelling quote is attributed to the sr-goes satellite model, but [S32] says it about smoke-camera alerts. Not a core claim, so not a material FAIL. |
| Actionability | 4 | §7 now maps each lesson onto M1–M4 with concrete steps (bucket, product, mask codes owned by 03, licence warning). §5 correctly tells the user that most of SoF's speed lead comes from revisit time, not from a smarter model. |
| Honesty | 5 | CONFIRMED/REPORTED/INFERRED labels are consistent. The labels were upgraded to REPORTED only where [S32] supports it. Unopened sources (La Voz, Newsweek, the FIRMS 2022 one-pager) are named as unopened, and §8 lists the exact queries. |
| **Average** | **4.17** | |

### Source checks

| # | Claim in file | Source | Verdict |
|---|---|---|---|
| 1 | §1, §4.1, §6: CEO interview (Dec 2025) names "sr-goes-v2", trained to take fast low-res 2 km GOES imagery up to 375 m via super-resolution; smoke model = supervised neural networks, "versiones adaptadas de algoritmos como YOLO"; company says "every 10 minutes" | [S32] InnovaciónDigital360, Ignacio Alegre, 25 Dec 2025 | OK for all of these (exact quotes match; date and author match; "cada 10 minutos" appears three times, "cada 5 minutos" never) |
| 2 | §6 "The sr-goes model… Known (REPORTED [S32])": "Field staff label each alert as real, false or unconfirmed, and these labels are used to refine the models." | [S32] | **PARTIAL.** The interview says this about **smoke alerts**: "Cuando el sistema emite una alerta de humo, el personal de campo debe indicar si fue un incendio real, una falsa alarma o si no se pudo confirmar." It is not stated for the satellite / sr-goes model. Listing it under the sr-goes "Known" facts is a misattribution. |
| 3 | §2.2 / §3.2: Aug 2025 agreement with Córdoba's Ministerio de Seguridad; free trial over 1M ha; extension to ~16M ha requested; Despeñaderos pilot ~30 min before NASA; 1–2 year tender possible; cites La Voz | [S33] Descubre.vc, 17 Aug 2025 | OK. Every detail matches. |
| 4 | Same Córdoba terms, cited as [S33][S34] | [S34] Ecosistema Startup, 17 Aug 2025 | **PARTIAL.** The page confirms the Ministerio de Seguridad agreement and links La Voz, but contains **none** of the terms (1M ha, 16M ha, Despeñaderos, 30 min, tender). It supports only the existence of the deal. |
| 5 | La Voz original (primary for Córdoba terms) | lavoz.com.ar/ciudadanos/cordoba-usa-el-desarrollo-de-una-startup-para-la-deteccion-temprana-de-incendios/ | UNREACHABLE (fetch tool blocked for this domain). The URL is given in [S34], so the file could cite it as "not opened" with the exact URL. |
| 6 | §4.1: ABI Mode 6, "the default since April 2019": full disk every 10 min, CONUS/PACUS every 5 min, two 1000 × 1000 km mesoscale sectors every 60 s or one every 30 s "if scanning the same domain"; page does not say where meso sectors go | [S35] NOAA NESDIS scan-mode page | OK on all cadences, sizes and the quote; correctly notes that placement is not stated. Small nuance: the page says the ABIs "will begin operating" in Mode 6 "on or about April 2, 2019". It does not itself say "default since". |
| 7 | §8 / §4.1: recent company sources say "every 10 minutes" [S36] | [S36] Forbes Argentina, Agustín Jamele, 20 Jun 2026 | OK: "procesar más de diez satélites con modelos propios de inteligencia artificial cada diez minutos". **Missed:** the same interview says "Hoy estamos protegiendo 41 millones de hectáreas", which conflicts with the 92M ha (Sep 2026) in §3.4 and is not listed among the contradictions. |
| 8 | §4.1 / §5: Solve 2025 says satellites "providing imagery every 5 minutes", "30% more fires than NASA's system", "hours faster"; last updated 2025-06-26 | [S11] MIT Solve 2025 | PARTIAL. The quotes and date are correct. But §5's row "30% more fires than NASA; false negatives −40% in early stages — Solve 2025 [S11]; Allianz [S19]" mixes the two: −40% is **not** on the Solve 2025 page (round 1 found it in Allianz [S19]). Solve 2025 also says "in most cases several hours faster", which is stronger than the "best cases, not averages" reading in §5's "hours faster" row; worth noting as a company claim. |

Not re-checked (verified in round 1): S10, S14, S17, S19, S20, S23, S29, S6.

**Outdated claims (Dec 2026):** none found. §7's MODIS note (Terra ended, Aqua ~2027) matches the project convention owned by 02.

### Round 1 instructions: addressed?

| # | Round 1 instruction | Addressed? | Comment |
|---|---|---|---|
| 1 | Quote the bundle strings verbatim; note re-verification limit | yes | §4.1 (a)–(d) plus a redeploy warning. Good. |
| 2 | Fix the "in 2024" FIRMS geostationary date | yes | Now "by June 2024", with the unopened 2022 one-pager noted. |
| 3 | Reword the lat/lon "swap" bug | yes | §4.2 is now accurate. |
| 4 | Add mesoscale sectors and link 02 | yes | Cadences correct [S35]. Placement is labelled INFERRED. |
| 5 | Patent (INPI / Google Patents), YouTube/podcast, Getonbrd/Workana searches | partly | Queries are listed. Google Patents was not actually run (tool blocked), and the INPI search was not done. Espacenet (worldwide.espacenet.com, applicant "SOFARG") was not tried. |
| 6 | Add Solve 2024 190M vs 200M ha to contradictions | yes | §3.4. |
| 7 | §7 link to concrete M-steps; CC BY-NC-ND warning | yes | §7 M2 row. |
| 8 | Add the Córdoba Aug 2025 agreement, ideally from a primary source | partly | Added. No primary source, and [S34] does not carry the terms (check 4). |
| C-1 | Follow the project milestone order; SoF's order as history only | yes | §7 intro. |
| C-2 | Drop MODIS as a future confirmation source | yes | §7 M1 row. |

### Remaining revision instructions (prioritized)

1. **§6, "The sr-goes model", Known (REPORTED [S32]), bullet 4.** Move "Field staff label each alert as real, false or unconfirmed…" out of the sr-goes list and into §4.4 (cameras). [S32] says it about smoke alerts ("Cuando el sistema emite una alerta de humo…"). If you keep a link to the satellite model, mark it INFERRED.
2. **§2.2 Aug 2025 row and §3.2 Córdoba row.** Cite the terms (1M ha, ~16M ha, Despeñaderos, 30 min, tender) to [S33] only. Cite [S34] only for "agreement signed with the Ministerio de Seguridad". Add the La Voz URL given in [S34] (`https://www.lavoz.com.ar/ciudadanos/cordoba-usa-el-desarrollo-de-una-startup-para-la-deteccion-temprana-de-incendios/`) to §8 as "found, not opened".
3. **§5 table, row "30% more fires than NASA; false negatives −40%".** Split the sources: 30% → [S11][S19]; −40% false negatives → [S19] only. Add the Solve 2025 wording "in most cases several hours faster" [S11] to the "hours faster" row, as a company claim that contradicts the 35-min average.
4. **§3.4 hectares row and "Contradictions to flag".** Add the June 2026 figure "41 millones de hectáreas" [S36]. Note that it conflicts with 92M ha three months later [S17][S20] and with ~200M in 2024.
5. **§4.1 (b) category map.** Say what codes 20, 50 and 90 are (they map to low/medium/high but are not FDC codes). Most likely they are the low/nominal/high VIIRS confidence classes or another provider's scheme. Mark it INFERRED, or say "not identified".
6. **§4.1 "In ABI scan Mode 6, the default since April 2019 [S35]".** Reword to "NOAA announced Mode 6 from about 2 April 2019 [S35]", or cite 02 for its current operational status.
7. **§8 patents row.** Run one Espacenet query (applicant "SOFARG", or inventor "Rodriguez Viau") and record the result, or state that it was not run.

## 08_regional_context.md

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 5 | All five comparison axes are now quantified for every candidate region (cloud §1.5, label volume §1.4). Seasons, agencies, records, competitors and the transfer plan are all covered. The remaining open items are access details, not missing topics. |
| Technical depth | 4 | Training box, five hold-out boxes with dates, a mechanical scoring rule and the RAM estimate are all buildable. But the Volume score for the recommended region is computed from whole countries, not from the box it recommends, and the disk-volume estimate does not scale to the hold-out windows it defines (instructions 1–2). |
| Evidence | 4 | Strong primary data: FIRMS archives, NASA POWER, CIAM CSVs, MapBiomas, Infobae for the Senate, the WF_ABBA paper. Remaining weak points: the detailed Cavallero figures still come only from the Engormix repost, INTA Corrientes figures come only via the press, and the journal version of Sung/Kang [51] is metadata-only. |
| Accuracy | 4 | 8 checks, including three recomputed from the raw data: 7 OK, 1 PARTIAL (Santiago del Estero hotspot total), 0 FAIL. FIRMS counts match to the row. I re-derived the scoring arithmetic and sensitivity numbers and they are correct. One logic issue (Volume of the combined region) is listed under depth and instructions, not as a source FAIL. |
| Actionability | 4 | §1.8 and §4 tell the user exactly where and when to train and test. However, a beginner following §1.8 literally (hold-out windows of 37–95 days at ~50 GB per week) would need about 270–680 GB per event, which exceeds the 143 GB disk. "Sample days" needs a concrete rule. CONAE export access is still unknown. |
| Honesty | 5 | Measured values, computed values and judgement are clearly separated. Unread documents are listed and not cited. The journal version is flagged as unread. Remaining gaps (SMN, Diputados, CONAE registration) are stated. |
| **Average** | **4.33** | |

### Source checks

| # | Claim in file | Source | Verdict |
|---|---|---|---|
| 1 | §1.4: Argentina 2024 VIIRS S-NPP = 152,971 detections, 146,762 type 0 | [46] FIRMS yearly country CSV, downloaded and counted by the judge | **OK, exact.** Rows 152,971; type 0 = 146,762; type 2 = 5,914; type 3 = 295. |
| 2 | §1.5: Córdoba sierras (31.4°S, 64.5°W) fire-season (Aug–Oct) cloud 41%, annual 47%, 2015–2024 | [47] NASA POWER monthly API (CLOUD_AMT), queried and averaged by the judge | OK. Aug–Oct mean 40.9% (n = 30 months); annual mean 46.5%. |
| 3 | §2.2: Santiago del Estero 42 ha (2024) and 375 ha (2025); Santa Fe and Chaco s/d for 2024 | [3] CIAM CSV dt_id=416, downloaded | OK. All four values match. |
| 4 | §2.2: Santiago del Estero 11,597 hotspots in 2024; "about 187,000 in 2015–2025, the fifth highest of any province" | [52] CIAM CSV dt_id=439, summed by the judge, with "Stgo. del Estero" and "Santiago del Estero" merged | **PARTIAL.** 2024 = 11,597 is correct, and it is the 5th highest (after Santa Fe, Formosa, Corrientes, Chaco). But the 2015–2025 sum is **180,502**, not ~187,000 (still 180,502 + 500 = 181,002 if 2026 is included). Also §2.1 La Pampa: I get Dec–Jan 63% (Jan 45%, Dec 18%) vs the file's 62% (Jan 44%). Within rounding; not a FAIL. |
| 5 | §2.5: Senate session 6–7 Aug 2026; approved in general 37–33; government withdrew the Manejo del Fuego chapter before the vote; 30/60-year restrictions remain; bill goes to Diputados | [49] Infobae, Mariano Casal, 7 Aug 2026 | OK. Every element matches ("al bajar -antes de la votación en general- el capítulo…", "se mantendrán vigentes los bloqueos de tierras por 30 y 60 años", "la definición queda ahora en manos de Diputados"). |
| 6 | Summary, §2.4, §3: MapBiomas Argentina Fuego Collection 1, 1999–2025, Landsat; annual/monthly/frequency/last-year rasters; vector layer of 1.01M fire objects; platform, GEE and Drive downloads; pixel size not stated | [48] MapBiomas Argentina Fuego page | OK. All match, including "1,01 millones de incendios mapeados entre 1999 y 2025" and the Drive vector link. The page does not state a pixel size, as the file says. |
| 7 | §1.2 / §1.9: WF_ABBA validation quotes: "as the view angle increases, smaller fires are more difficult to identify and the determination of latitude and longitude is less accurate"; western US at 50–70°; "must be dynamic to adjust for varying conditions due to cloud coverage, diurnal heating, satellite view angle and ecosystem type"; "subpixel cumulus" in South America | [50] Feltz et al., AMS P7.3 (PDF read in full) | OK. All quotes are verbatim; the "subpixel cumulus in the west" sentence is in §3. GOES-8 and the 2002 season are correctly described. |
| 8 | §1.6: Cavallero, Peinetti & López (2023), *Ecología Austral* 33(3):773–797, DOI 10.25260/EA.23.33.3.0.2135; 47.84 Mha burned 2000–2019; 32.92 Mha / 11.8%; 49.1 Mha zone, 81%; vegetation shares; MCD64A1 | [45] journal page (and [29]) | OK on citation details and 47.84 Mha. The 32.92 Mha, 11.8%, 49.1 Mha, 81%, the vegetation shares and the "MCD64A1" name are **not on the journal page** (abstract only). The file does say the detailed figures come from [29], but the sentence "…47.84 Mha… (MODIS MCD64A1) [29][45]" attaches [45] to figures it does not show. A minor attribution issue. |

Also recomputed (not counted as source checks): the §1.7 weighted totals (2.65 / 2.65 / 3.90 / 2.15 / 3.95 / 4.50), the sensitivity values (4.33, 2.87, 3.67, 3.25), the Argentine cloud mean (45%) and the float32 frame size (5,424² × 4 B ≈ 118 MB). All correct.

**Outdated claims (Dec 2026):** none found. S-NPP end, MODIS archive-only status and the Senate/Diputados status are current.

### Round 1 instructions: addressed?

| # | Round 1 instruction | Addressed? | Comment |
|---|---|---|---|
| 1 | Quantify fire-season cloud per region and rescore | yes | 13 points from NASA POWER/CERES with a mechanical rule. EarthEnv was not used, which is acknowledged. |
| 2 | Comparable label volume per region and public ML datasets | yes | FIRMS counts verified (check 1). Datasets listed with a link to 05. |
| 3 | Santiago del Estero 42 ha | yes | Fixed, and set against the hotspot counts (with a small numeric error, check 4). |
| 4 | Sung et al. exact wording; say it is an abstract; peer-reviewed version; GOES-specific source | yes | Quotes fixed, [51] found (not read), and [50] added with verified quotes. |
| 5 | Bounding boxes, event windows, data volume | yes | Boxes and windows given. The volume estimate covers one week only and does not match the windows (instruction 2). |
| 6 | Cite Cavallero et al. directly; INTA's own report; Chequeado 785,238 ha | partly | Journal and Chequeado figure added. INTA's own report not found (stated). Detailed figures still rest on Engormix (check 8). |
| 7 | SMN open data; CONAE registration and archive depth; MapBiomas details | partly | MapBiomas done. SMN: only an HTTP 403 recorded. **CONAE registration and archive start are still "unclear"** (§2.3, §3, §5). |
| 8 | Pampeana months | yes | From the monthly hotspot CSV [52]. |
| 9 | National source for the Senate vote; Diputados status | yes | Infobae [49] verified. Diputados status is recorded as a gap. |
| 10 | Access status for partners | yes | §3 "Access for you" column. |
| C-1 | MapBiomas 1999–2025 | yes | |
| C-2 | INPE 10-min feed coverage of Argentina qualified | yes | |
| C-3 | MODIS archive-only | yes | |
| C-4 | Primer weak-label window per 05 §4.2 | yes | ±2.5 min matches 05 §4.2 / P4. |
| C-5 | Say the VZA table starts at 26°S; full range per 02 | yes | |
| C-6 | SoF row cut to one line plus a link to 01 | yes | Both 35 and 25 min are given. |

### Remaining revision instructions (prioritized)

1. **§1.7 Volume row, "Southern S. America" column ("5 (>3M with BRA/PRY/BOL)").** The >3M figure counts all of Brazil and Bolivia, but the §1.8 training box (15°S–55°S, 75°W–44°W) excludes most of the Amazon. Filter the FIRMS 2024 country CSVs you already used (ARG, BRA, PRY, BOL, URY, CHL) to that box and type 0. Report the in-box count in §1.4, and rescore Volume with the same rule. If the count falls in 300k–1M, the score becomes 4 and the total 4.30, which still wins, but the table must match the box being recommended.
2. **§1.8 "Data volume for one hold-out event".** The hold-out windows are 45 days (Corrientes), 96 (Delta), 92 (Córdoba), 37 (Chubut) and 62 (La Pampa). At ~50 GB per week, that is about 270–690 GB per event, more than the 143 GB free disk. Replace "sample days rather than downloading full seasons" with a concrete rule and its resulting size. For example: download only the Full Disk frames within ±10 min of each NOAA-20/21 overpass of the box (about 2–3 frames per overpass, about 4 overpasses a day), or N named peak days per event. Give the GB per event under that rule.
3. **§2.2 caveats, Santiago del Estero.** Change "about 187,000 in 2015–2025" to **180,502** (CIAM dt_id=439, "Stgo. del Estero" 2015–2020 + "Santiago del Estero" 2021–2025). "Fifth highest" is correct.
4. **§1.6 first paragraph.** Split the citation. "47.84 Mha burned counting repeats" → [45] (in the journal abstract). "32.92 Mha (11.8%)", the 49.1 Mha zone, 81%, the vegetation shares, and "MODIS MCD64A1" → [29] only (not in the [45] abstract). Alternatively, open the full-text PDF on the Ecología Austral page and cite page numbers.
5. **§2.3 CONAE row, §3 CONAE row, §5 CONAE gap.** Open `https://catalogos5.conae.gov.ar/catalogofocos/` and try one CSV export for one province and one week without logging in. Record whether it works and the earliest date the date filter accepts. Then change "usable now, though the registration requirement is unverified" to a definite status. If automated access fails, say that it must be checked by hand, and add it to the user's manual checks.
6. **§2.3 SMN row.** State plainly that SMN data access is unverified and needs a manual browser check by the user (with the two URLs), so the synthesis can move it to the setup checklist. Also say whether the project needs SMN at all for M1–M4. Most likely it doesn't (weather is not an input until later), so it is low priority.
7. **§2.1 La Pampa row (minor).** Recheck the Dec–Jan share against [52]. I get 63% (Jan 45%, Dec 18%) for 2015–2025. Either use those values or state the year range used.


---

# Judge round 2: W2 and W7

Judge date: 2026-12-11. Judge wrote none of the reviewed work.

## 02_data_sources.md

Round 2 fixed almost everything round 1 asked for, and the new primary sources check out: the GOES-19 FDC ReadMe, NOAA Update #4, SentiWiki S3 and the INPE daily file. I reproduced the INPE Argentina count exactly. One new problem: the NOAA EFIRE latency figure (~15–20 min) comes from a single granule. A full-day listing shows a median of ~33 min. 07 already reports the full-day figure, so the two files now disagree on a number that 07 owns.

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 5 | Every W2 source and ready-made product is covered, plus a new product-ID mapping, S3 orbit and revisit, Landsat latency and an L1b data budget. The remaining gaps (Sentinel-2 timeliness, FIRMS CSV refresh cadence) don't affect the alert path. |
| Technical depth | 5 | Projection constants read from a real file, an exact crop window, bucket key patterns, per-satellite IDs across FIRMS, NASA, NOAA and INPE, file sizes and monthly volumes. Enough to build from. |
| Evidence | 4 | Primary and current throughout (NOAA ReadMe, NESDIS notices, AWS registry, SentiWiki, USGS, its own bucket and file checks). Weak spots: the EFIRE latency rests on one granule, and a few items still rest on snippets (VIIRS swath, `VJ214IMGTDL_NRT`, CONAE's NRT basis). |
| Accuracy | 4 | 10 checks: 8 OK, 1 PARTIAL, 1 FAIL. The FAIL (EFIRE "~15–20 min") is a numeric error that doesn't change any decision: EFIRE is still faster than FIRMS, and FIRMS is still M1. Fix it first. |
| Actionability | 5 | A clear M1→M4 path with key-free CSVs for a first test, exact codes, bbox and crop window, and a data-budget warning that fits 143 GB of disk. |
| Honesty | 5 | FACT, CHECKED, INFERRED and UNVERIFIED labels are kept. The revision log says plainly what was not resolved, and the CONAE 404 and the "24h ≈ 40 h" oddity are reported rather than glossed over. |
| **Average** | **4.67** | |

### Source checks (fetched 2026-12-11)

| # | Claim in file | Source | Verdict | Note |
|---|---|---|---|---|
| 1 | GOES-19 fire product reached Provisional maturity on 5 Mar 2025 (ReadMe dated 6 Mar 2025). Temporal filtering "is not functioning as designed and only considers the fire pixels of each scan mode separately", so codes 30–35 "should be treated the same as other fire pixels". Item 1 is random rectangular L1b gaps. | [56] G19 FDC ReadMe (PDF text extracted locally) | OK (quotes) / PARTIAL (reading) | Dates and quotes are exact. But 02's gloss "a code 30/31 does not by itself prove the fire was seen before" goes further than the ReadMe. The bug is that the filter looks only *within* one scan mode. For full-disk-only coverage of Argentina, a 30/31 most likely still means an earlier full-disk detection. The practical advice (keep your own persistence check) is fine. The ReadMe also asks for a "GOES-19 Preliminary, Non-Operational Data" disclaimer, but only for data shared before the product was declared operational, so it doesn't apply now. |
| 2 | JPSS 90-day retention since 14 Sep 2026 covers "a subset". `VIIRS_EFIRE_VIIRSI_EDR`, I1–I5 SDR, IMG-GEO-TC, DNB, ATMS and CrIS are exempt. The list "may change over time". The registry doesn't name the products that *are* subject to the rule. SNS `NewNOAA21Object`. | [25] AWS JPSS registry | OK | The exempt list matches exactly. Round 1 instruction 1 is fixed. |
| 3 | S-NPP ended at 15:40 UTC on 2 Nov 2026 and the outage is "Permanent". 13:00 UTC was the time in Update #2. VIIRS and direct broadcast are both covered. Lowered from 1 Dec through ~12 Dec for reentry over the South Pacific. NOAA-21 primary, NOAA-20 secondary. | [55] NESDIS Update #4 | OK | All points confirmed. |
| 4 | "GOES-16 will drift to the storage location at 104.7°W". Switch on 4 Apr 2025 at 1500 UTC. GOES-16 distribution turned off. License wording. | [3] AWS GOES registry | OK | Exact quote. Round 1 instruction 2 is fixed. |
| 5 | FIRMS: "Globally these data are available within 3 hours of satellite observation". | [29] FIRMS home page | OK | The page adds that US and Canada data are real-time. It names Aqua MODIS and NOAA-20/21 VIIRS only, with no S-NPP or Terra, which supports 02's status column. |
| 6 | S3: 814.5 km, descending node at 10:00 MLST, SLSTR swath ~1,400 km nadir and ~740 km oblique, revisit 1.9 d (one satellite) and 0.9 d (two) at the equator. | [57] SentiWiki S3 Mission | OK | The page itself says 1.9 d in the text and "< 1.8 d" in its table. Trivial. |
| 7 | Landsat 8/9 Level-1 available "4 to 6 hours after acquisition". RT tier reprocessed to T1/T2 after 3–10 days. | [58] USGS C2 L1 | OK | |
| 8 | INPE daily file of 2026-12-10: 157 points with `pais` = Argentina (GOES-19 72, NOAA-21 48, NOAA-20 34, Aqua 3), 22.8°S–40.7°S. | [60] INPE `diario/America_Sul/focos_diario_20261210.csv` (downloaded and recounted) | OK | Reproduced exactly: 157 points, the same split by satellite, latitude −22.85 to −40.73. Gap 3 is genuinely settled. |
| 9 | Key-free regional CSVs `J2_VIIRS_C2_South_America_24h.csv` etc. need no key. Columns as listed, `satellite` = `N21`, `version` = `2.0NRT`. "24h" spans more than 24 h. | [59] FIRMS CSV | OK | HTTP 200, the same 13 columns. At 13:46 UTC on 11 Dec the 24h file started at 03:23 UTC on 10 Dec (~34 h), which confirms "24h is approximate". |
| 10 | NOAA EFIRE on AWS has "~15–20 min latency" (§3.1, §4.3, §5 table). Granules 0.5–1.4 MB. | [25][26] `noaa-nesdis-n21-pds` listing, all granules of 2026-12-10 | **FAIL** | I listed all 1,013 NOAA-21 granules for 2026-12-10 and compared granule end time (`_e`) with S3 LastModified: min 12.1, p10 18.1, **median 32.6**, p90 48.7, max 60.2 min. 15–20 min is about the fastest 10%, not the typical latency. Most of the delay is before upload (creation time `_c` is already ~35 min after `_e` on the first granule). Sizes were 0.37–3.0 MB. This agrees with 07's [S67] measurement. |

Outdated as of Dec 2026: nothing new found.

### Round 1 instructions: addressed?

| Round 1 instruction | Addressed? | Note |
|---|---|---|
| 1. 90-day archive exemption | yes | Correct, and it says the subject list isn't published. |
| 2. GOES-16 104.7°W source | yes | Now cited to [3] with the exact wording. |
| 3. "≤3 h" NRT latency, align with 07 | yes | FIRMS home page; labelled "provider statement, not measured" in both files. |
| 4. Split the gap problems | yes | §2.2 (a)/(b). |
| 5. S3 overpass and looks/day | yes | [57]; looks/day labelled INFERRED. |
| 6. Landsat and Sentinel-2 latency | partly | Landsat done [58]. Sentinel-2 still has no figure, and 02 doesn't mention the 2018 "6–7 h" notice that 07 uses ([S21] there). |
| 7. G19 FDC ReadMe | yes | Found, and it gave a useful new finding (the temporal-filter bug). |
| 8. L1b monthly data budget | yes | §2.2 and §6 Step 3. |
| 9. Key-free FIRMS CSVs | yes | Refresh cadence not stated (open issue 9); `Last-Modified` polling suggested. |
| 10. INPE Argentina coverage | yes | Verified and reproduced. |
| 11. CONAE terms | partly | Checked, but the PDF returns 404. Honestly reported, and an e-mail contact is given. |
| C4 S-NPP time 15:40 UTC | yes | |
| C19 RT 20–30 min | yes | |
| C14 crop ~4–5% | yes | 4.3%, 1,010 × 1,255, with the method shown. |
| C12 persistence link to 07 §1.4 | yes | |
| C18 INPE NOAA-20 points + gap 3 | yes | |
| Naming: product-ID table + FDC alias + maturity definition | yes | §1.1 and the glossary. |
| Naming: EE platform noncommercial | yes | §0 item 5. |

### Remaining revision instructions (priority order)

1. **EFIRE latency (§3.1, §4.3, §5 VIIRS row, §0 if mentioned).** Replace "~15–20 min" with the full-day distribution: median ~32–33 min, p10 ~18, p90 ~49, range ~12–60 min (all 1,013 NOAA-21 granules of 2026-12-10, end time vs S3 LastModified; same result as 07 [S67]). Say that 07 §3 owns the end-to-end figure. Change "0.5–1.4 MB" to "~0.4–3 MB".
2. **§2.2 GOES-19 caveat wording.** Change "a code 30/31 does not by itself prove the fire was seen before" to match the ReadMe: the filter looks only within a single scan mode (full disk, CONUS or meso), so NOAA says to treat 30–35 like the matching 10–15 codes. Over Argentina, where only the full disk applies, a 30/31 probably still means an earlier full-disk detection, but NOAA doesn't guarantee it. Mark that sentence INFERRED.
3. **§3.4 Sentinel-2 latency.** Add 07's historical figure (nominal publication 6–7 h after generation, ESA notice of 20 Jul 2018, may be out of date) next to "hours", so 02 and 07 §3 give the same picture.
4. **§1.1 NOAA-21 NRT product name.** `VJ214IMGTDL_NRT` is still UNVERIFIED. Confirm it on a non-earthdata page (e.g. the LAADS product page or the FIRMS area-API "VIIRS_NOAA21_NRT" description), or keep the label and add "name by analogy".


## 07_architecture.md

Round 2 fixed both design errors from round 1: S-NPP and Terra are no longer live inputs, and the default FDC codes are now 10/11/30/31. It also replaced several guesses with its own measurements (EFIRE latency, GOES-19 object volume, alert counts), and I could reproduce two of those. Every free-tier fact I checked was correct. What is left is small. The EFIRE "90-day archive" caveat contradicts the file's own source. The SNS push cost is described as "not free" but never given in dollars. Peak-season alert volume is still an extrapolation.

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 5 | Every W7 stage, 12 hosting options with monthly cost, a per-source latency table, e-mail alerting, an alert-volume estimate and Colab/Kaggle quotas. Peak-season volume and EUMETSAT push are still open but don't block the design. |
| Technical depth | 5 | Detector contract, measured SNS message volume (8,348 objects/h), EFIRE latency percentiles, alert counts per day, throttling rule with a cap, cron strings and the re-enable command. |
| Evidence | 5 | Primary vendor and agency docs plus its own reproducible measurements, with access dates. The Kaggle quota comes from a secondary source but is labelled as such, and the 2018 Sentinel-2 notice is flagged as possibly out of date. |
| Accuracy | 4 | 12 checks: 11 OK, 1 UNREACHABLE (Kaggle docs), no source FAIL. One internal error: §1.1 and §3 conclusion 2 present the 90-day rolling archive as an EFIRE caveat, but [S66] exempts `VIIRS_EFIRE_VIIRSI_EDR`. It doesn't change any decision. |
| Actionability | 5 | A clear M1→M4 hosting path with $0 options, a user action list, secrets handling, healthchecks, and a digest fallback sized to the measured volume. |
| Honesty | 5 | FACT, MEASURED, INFERRED and RECOMMENDATION labels are kept. The round-1 scan-position claim is withdrawn rather than defended. Grey areas (Actions ToS, the 60-day "activity" definition, Kaggle confidence) are stated openly. |
| **Average** | **4.83** | |

### Source checks (fetched 2026-12-11)

| # | Claim in file | Source | Verdict | Note |
|---|---|---|---|---|
| 1 | EFIRE on AWS: anonymous; new data "as soon as it becomes available"; SNS `arn:aws:sns:us-east-1:709902155096:NewNOAA20Object` / `NewNOAA21Object`, Lambda/SQS only; 90-day rolling retention for "some JPSS products" since 14 Sep 2026 | [S66] AWS JPSS registry | OK (facts) / PARTIAL (use) | ARNs, protocols and wording confirmed. But the same page lists `VIIRS_EFIRE_VIIRSI_EDR` as **exempt**, so naming the 90-day rule as an EFIRE caveat (§1.1 EFIRE row, §3 conclusion 2) is misleading. |
| 2 | EFIRE latency for 2026-12-10, ~1,013 granules per satellite: min ~10, p10 ~18, median ~31–33, p90 ~48, max ~60 min | [S67] `noaa-nesdis-n21-pds` listing (re-measured) | OK | My own listing of NOAA-21: 1,013 granules, min 12.1, p10 18.1, median 32.6, p90 48.7, max 60.2 min. Granule sizes are 0.37–3.0 MB, not "0.5–1 MB" (minor). |
| 3 | Alert volume, Argentina bbox, nominal/high confidence, NOAA-20 + NOAA-21: 137–599 detections/day, 63–193 ~10 km cells/day | [S69] FIRMS 7d CSVs (recounted) | OK | My recount for 4–10 Dec: 131–504 detections/day and 57–162 cells/day (cells approximated as 0.09° × 0.11°). Same order of magnitude, and the window overlaps with the file's. |
| 4 | Cloud Scheduler: 3 free jobs per billing account, paused jobs count, then USD 0.10 per job per 31 days, executions not billed | [S72] GCP pricing (es-419; the English page also failed for me) | OK | Exact. The page's own table ("0–93 count free") is confusingly worded, but the text says 3 jobs. |
| 5 | SNS: no per-message charge for SQS or Lambda delivery; data transfer billed at internet rates; attribute filtering free; payload filtering billed per data scanned with a 1 KB minimum per message; no per-GB rate shown | [S41] AWS SNS pricing | OK | All confirmed, including that the per-GB rate isn't on the page. |
| 6 | Oracle: over-limit A1 instances "are disabled and then deleted after 30 days, unless you upgrade"; keep ≤2 OCPU / 12 GB; phone and card needed, card not charged | [S33] Oracle Free Tier | OK | Verbatim. Round 1 instruction 4 is fixed. |
| 7 | Public repo schedules auto-disabled after 60 days without "repository activity", which is not defined; re-enable with the UI button or `gh workflow enable` | [S71] GitHub Docs | OK | Confirmed that the term isn't defined. |
| 8 | Gmail limit triggered by >500 e-mails per day or >500 recipients per e-mail | [S74] Gmail Help | OK | The page says nothing specific about SMTP. |
| 9 | Colab: "not guaranteed and not unlimited"; ≤12 h; idle time-outs; interactive users get priority; remote control and web-UI-only use disallowed on free runtimes | [S48] Colab FAQ | OK | |
| 10 | Kaggle: quota not published, "floats", ~30 h/week "commonly reported", T4/P100 class, 12 h CPU/GPU and 9 h TPU sessions | [S75] GPUPerHour, 21 Sep 2026 | OK | The article says exactly this and labels the 30 h as user reports. |
| 11 | Kaggle official docs (alternate route for #10) | kaggle.com/docs/notebooks | UNREACHABLE | The page renders only its title, so it can't be fetched. Same as the researcher found. |
| 12 | Telegram: ~1 msg/s per chat, 20 msg/min per group, ~30 msg/s bulk | [S24] Bots FAQ | OK | |

Not re-checked (verified in round 1): GitHub schedule limits [S26], Neon [S54], GEE tiers [S17], Hetzner [S46], HF Spaces [S47]. The FIRMS "within 3 hours" [S70] and the S-NPP/Terra notices were verified in the 02 checks above.

### Round 1 instructions: addressed?

| Round 1 instruction | Addressed? | Note |
|---|---|---|
| 1. Remove S-NPP and Terra as live inputs | yes | §0, §1.1, §3, diagram node F. |
| 2. `fdc_passthrough` codes 10/11/30/31 | yes | NOAA quote added; 13/33 are `possible` only. |
| 3. Reconcile the crop method with 02 | yes | Download, then crop. Window owned by 02. |
| 4. Oracle over-limit behaviour | yes | [S33] verbatim plus InfoQ points. |
| 5. Alert volume (peak-season days) | partly | Measured for 3–10 Dec only (low season). Peak extrapolated from yearly totals. A throttling rule and digest fallback were added. |
| 6. SNS push cost | partly | Volume measured, and the comparison with the free tier is right. No dollar figure, so "not free" could mean $1 or $100. |
| 7. Actions 60-day "activity" | yes | Docs don't define it. Mitigation and re-enable steps given. |
| 8. Cloud Scheduler free jobs | yes | |
| 9. E-mail route | yes | Gmail app password, 500/day. |
| 10. GOES scan-order inference | yes | Withdrawn; conservative bound used. |
| C6 FDC codes | yes | |
| C3 M4 training on laptop CPU | yes | |
| C5 S-NPP dead | yes | |
| C17 Add NOAA EFIRE on AWS | yes | Measured over a full day. Better than 02's single granule. |
| C11 Matching parameters → 05 §5.5 | yes | |
| C10 Static mask → 05 §5.5 | yes | |
| C20 MODIS until Aqua ends | yes | |
| C2 Milestone names | yes | |
| Naming: Colab/Kaggle quotas owned here | yes | §2.1 K. |

### Remaining revision instructions (priority order)

1. **EFIRE 90-day caveat (§1.1 EFIRE row, §3 conclusion 2).** Rewrite to say [S66] lists `VIIRS_EFIRE_VIIRSI_EDR` (and VIIRS I1–I5 SDR) as **exempt** from the 90-day rolling retention, and that NOAA says the list "may change over time". Remove it from the list of reasons to prefer FIRMS. Change the EFIRE granule size to "~0.4–3 MB".
2. **SNS push cost in dollars (§1.1 "Cost implication", §2.2 AWS row).** Turn the volume into a monthly bill. Lambda: ~6 M invocations minus 1 M free at the published per-million rate, plus GB-s (likely inside the 400,000 free). SQS: receive + delete with 10-message batching ≈ 1.2 M requests, plus whether SNS→SQS sends count as SQS requests (check the SQS pricing FAQ). Data transfer: ~6 GB/month against the AWS free data-transfer allowance. State the total (likely a few USD/month, not tens), so the user can weigh it against "saves ~1 minute".
3. **Peak-season alert volume (§1.5, gap 6).** Use INPE's key-free monthly file (`dataserver-coids.inpe.br/queimadas/queimadas/focos/csv/mensal/America_Sul/`, which has a `pais` column; see 02 §4.6) for August and September 2026. Count `pais = Argentina` points per day for NOAA-20 and NOAA-21, then report the peak-day detections and ~10 km cells. This replaces the "several times higher" extrapolation, and no MAP_KEY is needed.
4. **GOES-19 temporal-filter caveat (§1.3 item 2, §1.4 persistence row).** Add one line linking 02 §2.2: on GOES-19, NOAA says codes 30–35 should be treated like 10–15 because the temporal filter is not working as designed [02's 56]. That is why the own "≥2 of last 3 scans" persistence check is required for `probable`, not optional. The current text cites only the GOES-18 ReadMe.
5. **§1.2 crop window.** Replace "~4–5% (≈1,000 × 1,250 px), computed by the round-1 judge" with 02's figure ("~4.3%, ~1,010 × 1,255 px; 02 §2.2"), so the numbers come from the owner file.



---

# Judge round 2: W3 (03_methods_classical.md) and W4 (04_methods_ml.md)

Judge date: 2026-12-11. I judged both files as they stand now and also checked whether each round 1 instruction was addressed. Most fetches targeted claims that are new or changed in round 2.

## 03_methods_classical.md

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 5 | Every W3 bullet is answered. The round 1 gaps are now covered: South American FDC evidence (§4.4), measured detection over Patagonia, the ATBD revision check, sizing and tuning. The remaining gaps (Giglio 2003, SLSTR ATBD, RST-FIRES) are explicitly marked "not needed for MVP". |
| Technical depth | 5 | Band numbers, thresholds, mask codes, window rules, RAM and disk sizing (§9.1, §9.3) and a concrete grid-search range (§9.4) are all specific enough to code from. |
| Evidence | 4 | Sources are primary and current (ATBD index checked 2026-12-11, 2026 MDPI paper, NOAA repository). Two weak points remain. First, every ABI-specific constant (0.004 km² design estimate, band-7 saturation ~412 K, block-outs, 12 h filter) rests on one ATBD PDF that neither judge could open, with no second source. Second, the South American evidence is one study on GOES-16 (2022), not GOES-19. |
| Accuracy | 4 | All 7 sources opened gave OK verdicts (one PARTIAL wording issue, two UNREACHABLE). No material FAIL against sources. One cross-file misstatement, though: §9.2 step 6 says the 05 §5.5 static-mask default is "≥10 separate days", but 05 P2 sets ≥16 days per calendar year and lists ≥10 only as a tuning option. See instruction 1. |
| Actionability | 4 | §9.0–9.5 is now a clear M3 recipe tied to M1–M4, with sizing that confirms the 8 GB RAM fit and a tuning procedure. It is held back by the static-mask contradiction with 05, which leaves a builder with two different defaults for the same component. |
| Honesty | 5 | Design estimates and validated numbers are kept apart ("pre-launch design estimate, not a validated limit"). INFERRED arithmetic is labelled, the NGFS uncertainty is admitted, and the gaps are triaged. |
| **Average** | **4.50** | |

### Source checks

| # | Claim in file | Source | Verdict | Note |
|---|---|---|---|---|
| 1 | §4.4 / §0 / §6.1: Vanunu et al. 2026 covers Amazonas and Patagonia (GOES-16) and CA–OR (GOES-17) in 2022. ±5 min matching, median offset 1 min. Commission on codes 10, 11, 30, 31. Same-pixel precision 0.74–0.79 (abstract FAR 26–36%). 3×3 precision 0.85–0.95 (FAR 7–15%). k = 1 detection probability: Patagonia 0.13 → 0.28 (5×5), Amazonas 0.15 → 0.36. ~12% misaligned. Pixels ~4 km Patagonia / ~2 km Amazonas. Patagonia 686 / 206 processed / 314 low. "struggles to detect small fires" | [21] MDPI Remote Sens. 18(6):906 | OK | Every number matches. The paper itself is inconsistent: its abstract gives FAR 26–36% but §3.2 gives 21–26%, and the Discussion gives buffered precision 0.85–0.93 against 0.85–0.95 elsewhere. The 12% share is "FDC detections" in §3.1 but "fire events" in the abstract. The file already flags the FAR discrepancy. |
| 2 | §0 item 6 bullet 3: "only 13–15% of VIIRS 375 m fire pixels had a same-pixel FDC detection when one VIIRS pixel fell inside the ABI pixel" | [21] | PARTIAL (wording) | The metric is detection probability for **ABI pixels containing exactly one VIIRS detection (k = 1)**, not a share of all VIIRS fire pixels. The trailing qualifier saves the sentence, but it is easy to misread. |
| 3 | §4.4 / §6.1: GOES-16 "hard to detect fires smaller than ~34.5 MW"; >95% detection with >114 Landsat-8 or 11 VIIRS 375 m pixels; within ±8 h, 19% more fires than Landsat-8 and 29% more than VIIRS; ABI FRP ~30–50% higher than VIIRS 750 m per event | [22] Li et al. 2020 (NOAA repository) | OK | All match. The abstract adds that FRP was "overall similar at a regional scale", which the file leaves out (minor). |
| 4 | §4.3: STAR ATBD index lists v2.7 (31 Oct 2020, Enterprise) after v2.6 (Oct 2013, Baseline), with no newer revision | [23] STAR ATBD index | OK | Exact match. |
| 5 | §4.3: NGFS page "is run in real-time using observations from the GOES-16 and GOES-19 satellites", with no mention of GOES-18; coverage "the United States and partial coverage of surrounding countries"; experimental | [10] CIMSS NGFS | OK | Exact match. Flagging the GOES-16 wording as probably stale is a reasonable INFERRED note. |
| 6 | §8 Xie 2018 row: potential fire residual > 8 K (4 K night) or T7 > 320 K (300 K); absolute T7 > 340 K (320 K) OR T7 > 320 K with residual > 15 K (night 300 K / 8 K); ~73% omission < 30 MW | [18] MDPI | OK | The second absolute branch (the round 1 fix) is now exact (Eqs. 26–27). |
| 7 | §0 / §1.3 / §6.1: ATBD §2.2 p. 6 says the minimum fire "was initially estimated to be approximately 0.004 km²" at 800 K "at the sub-satellite point in clear sky conditions", and "smaller fires can be detected" | [7] ABI FDC ATBD v2.7 | UNREACHABLE | The PDF came back as compressed binary again. The alternate route (a search for the quoted phrase, plus the goes-r.gov product page, which now redirects) did not surface the sentence. The researcher now gives a page and a verbatim quote, and the framing as a pre-launch estimate is appropriate. It still has not been independently verified. |
| 8 | §2.3 / §9.2: MCD14ML type 2 quote, user guide p. 39 ("16 or more days in any calendar year … an any [sic] urban area") | [2] MOD14 C6.1 user guide | UNREACHABLE | The PDF was not parseable, and a search for the phrase found nothing. |

Outdated as of Dec 2026: nothing new found. MODIS end of life is now stated (§2).

### Round 1 instructions: addressed?

| # | Round 1 instruction (short) | Addressed? | Comment |
|---|---|---|---|
| 1 | Re-verify the ABI 0.004 km² at 800 K with an exact ATBD quote | yes | Quoted with section and page, and reframed as a pre-launch estimate. The judge could not open the PDF to confirm (check 7). |
| 2 | Sourced minimum detectable fire / FRP for GOES-East over Argentina | yes | Measured Patagonia detection probability [21], the 34.5 MW US limit [22], and a scaled INFERRED estimate. No published minimum FRP for Argentina exists, and the file says so implicitly. |
| 3 | FDC performance evidence in South America | yes | New §4.4. The missing latency-vs-VIIRS study is stated as a gap. |
| 4 | ATBD v2.7 still latest? FDC vs NGFS status | partly | ATBD check done (OK). FDC vs NGFS status is still unconfirmed, but it is marked "not needed for MVP". |
| 5 | MCD14ML ≥16-day quote + ABI-specific starting value | partly | Quote and INFERRED transfer note added. The ABI starting value is attributed to 05, but with the wrong number (see instruction 1). |
| 6 | Xie 2018 second absolute branch | yes | Verified (check 6). |
| 7 | MODIS end-of-life note | yes | §2, linking 02 §3.2. |
| 8 | Sizing of the Argentina crop and RAM; tuning procedure | yes | §9.1, §9.3 and §9.4. The arithmetic re-checks: 1.3 M px × 4 B ≈ 5 MB; int16 two bands × 144 × 30 days ≈ 22 GB. |
| 9 | Fill or close the gaps | yes | §10 triages each gap. |
| C1 | §9.0: follow the FIRMS → FDC order | yes | §9.0 table uses M1–M4. |
| C2 | Rename v1/v2 | yes | "detector version 1/2" throughout. |
| C13 | 31–63°, link 02 §2.2, delete "W2 should give pixel sizes" | yes | |
| C10 | Agree the static-mask default with 05 and 07 | **no (new contradiction)** | 05 P2 settled on ≥16 days/calendar year (≥10 as a tuning option), but 03 §9.2 step 6 says the 05 default is ≥10 days. |
| C21 | NGFS satellites | yes | Re-checked, and the stale GOES-16 wording is flagged (check 5). |

### Remaining revision instructions (priority order)

1. **§9.2 step 6 (both bullets) and the §5 "Industrial sites" row: fix the static-mask default.** 05 §5.5 **P2** sets the default as the union of three parts, buffered 2 km: (a) ABI pixels with detections on **≥16 distinct days in a calendar year**, rebuilt yearly from the previous 12 months; (b) EOG VIIRS Nightfire flare sites; (c) 03's fixed list (refineries, steel plants, solar farms, Andean volcanoes). 05 gives **≥10 days only as a tuning option**. Delete "≥10 separate days in the previous 12 months" and "05's ≥10-day value is a sensible starting point". Replace them with a link to "05 §5.5 P2" and no restated numbers, so the two files cannot drift apart again. The INFERRED note on how ABI's 144 looks a day change what a "day" means can stay, but it should point at the P2 tuning option.
2. **§0 item 6 bullet 3: correct the detection-probability wording.** Write: "FDC detection probability was 0.13 (Patagonia) and 0.15 (Amazonas) for ABI pixels containing exactly one VIIRS 375 m detection, rising to 0.28/0.36 with a 5×5 window [21]." Add "(GOES-16, 2022, before GOES-19 took the East slot)" to §0 and to the §4.4 table, so the reader knows the evidence predates the satellite the project will use.
3. **§4.4 "Pixel size" bullet and §6.1 "Viewing geometry": reconcile the two pixel-size statements.** §4.4 quotes Vanunu's "~4 km" (a linear dimension), while §6.1 gives 02's "~5–10 km²" (an area). Add a half-sentence saying one is a linear size and the other an area, so a beginner does not read them as conflicting.
4. **§4.4 Vanunu bullets: note the paper's own inconsistencies.** Besides the FAR discrepancy the file already notes, the paper gives buffered precision as 0.85–0.93 in its Discussion against 0.85–0.95 in §3.2, and calls the 12% share "FDC detections" in §3.1 but "fire events" in the abstract. One line is enough.
5. **§4.4 Li et al. bullet 4: complete the FRP sentence.** Add the abstract's second half: ABI FRP is ~30–50% larger per event "but was overall similar at a regional scale" [22].
6. **ABI constants (§1.5 saturation table, §4 bands, §4.1 block-outs): add one independent corroboration for at least the 80° zenith limit and the band-7 saturation.** For example, the CIMSS "QuickGuide_GOESR_FireHotSpot_v2" PDF or the 2013 v2.6 ATBD. Today all ABI constants depend on one PDF that two judges could not open.

## 04_methods_ml.md

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | All W4 topics are covered. New in round 2: §3.3 (ML as a false-alarm filter), §3.2b (domain transfer), G10 (Sung) and G11 (Dong). The two newest peer-reviewed geostationary DL papers (Zhang et al., JAG 2025 and RSE 2026) are located but still unread, and that section is the most relevant to the project. |
| Technical depth | 5 | The G1 recipe is now complete enough to build from: ±2.5 min matching, 500 negatives per image at 1:20, 500 iterations, depth 8, L2 leaf regularisation 1, bagging temperature 5, the learning rate honestly given as "not stated". It also names the product IDs (MCMIPF, ACMF) and gives RAM and row estimates that re-check arithmetically. |
| Evidence | 4 | Sources are primary and opened, and the new entries were read in full (MDPI, ar5iv, EGU). The top recommendation still rests on Sep–Oct 2026 preprints, and several geostationary rows (G4 Kang, G10 Sung, G9) are abstract only. That is flagged, but it is still a real limit. |
| Accuracy | 4 | 10 sources opened, 9 OK and 1 PARTIAL. The only error is minor: G11 says compute is "not stated", but the paper reports an RTX 4090. No material FAIL. |
| Actionability | 5 | §8.3 gives, for each candidate, the time cost, whether it needs CPU or GPU, and links to 07 for quotas. Candidate 1 says exactly what to change for Argentina. §3.3 adds a cheap ML step between M2 and M4. Milestone names follow plan.md. |
| Honesty | 5 | Circularity, the train/test region overlap, preprint status, abstract-only rows, dead repository links and unread papers are all stated plainly. |
| **Average** | **4.50** | |

### Source checks

| # | Claim in file | Source | Verdict | Note |
|---|---|---|---|---|
| 1 | §3.3 Urbanelli: >9.5 M MODIS+VIIRS hotspots, Mediterranean 2012–22, ~3% positive; label = inside an EFFIS polygon (≥30 ha); features include previous-hotspot counts at 12/24/36 h; XGBoost depth 12, positive weight 10; best F1 XGBoost 80.5 vs ResNet-18 76.5; hotspot-only XGBoost 46.9; ResNet ~20 h on an A100, baselines on CPU | [S48] ar5iv 2308.02508 (the abstract page has none of these numbers) | OK | All match. The source table is garbled, as the file notes in §9. |
| 2 | §3.3: repository `links-ads/hotspot-disambiguation` returns 404 | GitHub | OK | 404 confirmed on 2026-12-11. |
| 3 | §3.3 Liu 2023: SW China, Himawari-8; labels from pixels flagged by both WLF and VIIRS (medium/high); RF → contextual → glint, desert, clearing; F1 0.47 vs WLF 0.43 vs RF alone 0.42; commission 0.23 vs 0.47 (RF alone) | [S49] MDPI Forests 14(5):919 | OK | Exact match. Worth adding: WLF commission was 0.24, so the final method beats WLF mainly on F1, not on false alarms. |
| 4 | G10 Sung: AHI MIR 3.85 vs TIR 9.63/11.2; SOZ, SAZ, ERA5-Land skin temperature and RH; 2-way CNN; MODIS/VIIRS labels with 4 filter tests; 5 sites; R 0.86 / P 0.96 vs control R 0.82 / P 0.97; control poor at high SAZ, high RH and day–night transitions; beat AHI, MODIS, VIIRS and AMI products | [S47] EGU23-4969 | OK | Exact match. "GK2A AMI" is a correct gloss of "Advanced Meteorological Imager". |
| 5 | G11 Dong 2025: Yunnan, Himawari-8/9, T = 24 × 8 features; Transformer AE → semi-supervised XGBoost; power-utility field points + MCD14ML >70%; 4 cases Nov 2024–Feb 2025; macro F1 0.888; WLF P 0.877 / R 0.294; data on request, no code; compute "Not stated" | [S50] MDPI Fire 8(10):376 | PARTIAL (minor FAIL) | All numbers match except compute. The paper reports an RTX 4090 24 GB, a Xeon 8358P and 120 GB RAM, at about 5–7 min per tile. Also, the WLF P 0.877 average is hard to reconcile with the paper's own Table 3 (case values 0.20 and 0.62), so it deserves a caution. |
| 6 | G1 / §8.3: ±2.5 min matching; 500 non-fire px per image at 1:20, 1:10 and 1:30 tested, no class weights; 500 iterations, depth 8, L2 1, bagging temperature 5; learning rate only "such as 0.01"; TX and GA in both train and test; per-region F1 only in a figure; no view-angle feature; not tested on full disk, Amazon or Patagonia; compute not reported | [S11] arXiv 2610.01994v1 | OK | Every item matches, including the quote "not tested on full-disk imagery or regions such as the Amazon or Patagonia". |
| 7 | §0 / G1 / §8.2: Zenodo 19047285 holds only the model, 2.2 MB, `.pkl` + `accuracy.png` + `feature_importances.csv`, no licence, no training data, published 16 Mar 2026 | [S52] Zenodo | OK | Exact match. The record also links the GitHub repo. |
| 8 | §3.2b / G-table: Vanunu misalignment paper, FAR 26–36% → 7–15% with 3×3, ~12% misaligned, Patagonia included | [S51] MDPI 18(6):906 | OK | Matches the abstract. The paper's §3.2 gives 21–26% for the unbuffered rate; 05 records both. |
| 9 | G6 / §3.3 Jang 2019: RF removed ~96% of false-alarm pixels; POD 93%, POFD 0.07%; 13/14 fires vs 6–8 for products; median 20 min; 26 of 191 features; 64 fires, 2,165 / 18,085 px | [S18] MDPI 11(3):271 | OK | All match. |
| 10 | §3.2b: TS-SatFire AF test set of 17 events worldwide, US-trained, F1 0.81 | [S8] arXiv 2412.11555 (PMC [S9] returned a bot check) | OK | 17 events 2018–22 "across multiple continents"; UNETR-3D F1 0.811 / IoU 0.706. The paper has no per-region breakdown, so it is weak evidence on transfer. The file's wording is fair. |

Not separately checked this round: the Papers with Code redirect [S53]. It is plausible and was noted in round 1.

### Round 1 instructions: addressed?

| # | Round 1 instruction (short) | Addressed? | Comment |
|---|---|---|---|
| 1 | Qualify the "F1 +0.16–0.38" headline (circularity; TX/GA overlap; out-of-region gain separately) | yes | Both caveats are in §0, G1, §7.1, §7.2 and §8.3. The out-of-region gain is only in a figure, which the judge confirmed and the file states. |
| 2 | Section on ML as a false-alarm filter | yes | New §3.3 with three studies, labels, features and gains (checks 1–3, 9). |
| 3 | Make candidate 1 concrete for Argentina (product, time window, LR/weighting, size) | yes | §8.3 #1 (a)–(e) plus the size estimate. |
| 4 | Fix the G2 details | yes | SE-ResNet, k = 1, FIR vs FRP-PIXEL lead times, FI CatBoost-only. |
| 5 | Recover the two 2025–26 geostationary DL papers | partly | Located [S54], text not extracted, no claims made. |
| 6 | Kang 2022: verify, or remove from the "beats operational products" sentence | partly | Now marked "from the abstracts" in §0. But §3.2 "Facts" still cites [S16] (and [S15], which compares with the Jang method, not an operational product) for "consistently beat the operational threshold products". |
| 7 | Domain-transfer paragraph | yes | §3.2b (check 10). |
| 8 | Time cost and CPU/GPU per candidate | yes | §8.3. |
| 9 | Minor fixes (805 scenes, A4 region growing, Papers with Code) | yes | |
| C8 | Zenodo is model only | yes | Check 7. |
| C9 | Name the 08 §1.8 training region | yes | §3.2b, §7.2(b), §8.3(e). |
| Quotas | Link to the one owner of GPU quotas | partly | §8.2 and §8.3 link 07 §2, but the header "Related files" (line 9) still says 06 covers "free compute tiers". |
| C22 | Reconcile the Pereira counts | yes | A1 and §8.2. |
| Sung | Add Sung et al. | yes | G10 (check 4). |
| W8 link | Replace "W8 should address this" | yes | |

### Remaining revision instructions (priority order)

1. **§8.3 #1 (b) and the size estimate: add the negative-sampling constraint from 05.** Non-fire rows may only come from pixels the VIIRS swath covered at the matched time. Pixels with no VIIRS view are "unlabeled, not negative" (05 §4.2, §5.5 P3/P8). With 10-min full-disk frames, 05 also notes that ±2.5 min keeps only about half the VIIRS pixels. Restate the row estimate to match (likely still well under 1 GB), so the recipe does not silently create false negatives.
2. **§3.2 "Facts", bullet 2: fix the citation list for "Trained models consistently beat the operational threshold products".** Mark [S16] and [S47] as abstract-only claims. Remove [S15], which compares with Jang 2019's method, not an operational product, or reword its contribution. Keep [S11], [S13] and [S18], which have the comparison in the text.
3. **G11 (Dong 2025) row: correct the compute cell.** It should read "RTX 4090 24 GB, Xeon 8358P, 120 GB RAM; ~5–7 min per regional tile". Add "WLF P 0.877 is an average that the paper's Table 3 case values do not obviously support".
4. **Header "Related files" (line 9): fix the quota owner.** Change "06 … covers … free compute tiers" to "07 §2 owns Colab/Kaggle free-tier quotas; 06 covers libraries".
5. **§3.3 Liu row: add WLF's commission (0.24) next to the final method's 0.23.** The gain over the operational product is in F1, not in false alarms. As written, "commission 0.23 vs 0.47" reads as if it were relative to the product.
6. **§3.1 note and §9 on the Zhang JAG 2025 / RSE 2026 papers: try one more route or close the gap.** Try an arXiv or ResearchGate full text, or the publisher abstract via doi.org. If that fails, mark them "not needed for MVP (DL is an optional track)" so Phase 2 does not wait on them.


---

# Judge round 2: W5 (05_datasets.md) and W6 (06_open_source.md)

Judge date: 2026-12-11. Judged the files as they stand after the round 2 revision. Status: complete.

## 05_datasets.md

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | Every W5 question is answered, and Brazil (MapBiomas Fogo Col. 5) is now covered. Still missing: INPE burned-area products (AQ1km/AQ30m), whether Brazil labels transfer better than US ones, and four license/size cells (TS-SatFire license, SmokeViz license, Next Day Wildfire Spread size, Mesogeos size). |
| Technical depth | 4 | §5.5 is now a full parameter table (P1–P18) with per-milestone use. It has a latitude-dependent radius, a geometric scan-time model that I re-derived and it checks out (0.77 at 22°S, 0.88 at 35°S), and label-build volumes. One gap is material: the VIIRS timestamp used in the ±2.5 min label window (*t*VIIRS) is never defined. FIRMS gives only one HHMM time per granule (see check 9). |
| Evidence | 4 | Mostly primary sources (arXiv/MDPI papers, Zenodo, the GEE catalog, the IDECOR page, FIRMS). Weak spots: MapBiomas Argentina "30 m / monthly" still rests on a news article [S39], although the ATBD PDF has a direct URL. Brazil Col. 5 rests on a news article [S60]. The VIIRS user guide was never read. |
| Accuracy | 4 | 9 checks: 7 OK, 1 PARTIAL, 1 UNREACHABLE, 0 FAIL. The PARTIAL is an over-strong "internally inconsistent" judgement on the Vanunu Fig. 10 numbers. |
| Actionability | 4 | §4.2 and §5.5 can be coded almost directly, the laptop-feasibility estimate answers the 8 GB / 143 GB question, and the acceptance targets are modest and concrete. Missing: the IDECOR WFS/WMS endpoint URL (the user cannot use "WFS" without it), and the *t*VIIRS definition above. |
| Honesty | 5 | FACT / INFERENCE / RECOMMENDATION labels are used consistently. The scan-time table is clearly marked as a geometric estimate with a ±1 min error and a Phase 2 check. Unread PDFs, unverified datasets and unresolved INPE coverage are all stated. |
| **Average** | **4.17** | |

### Source checks

| # | Claim in file | Source | Verdict | Note |
|---|---|---|---|---|
| 1 | Full Disk is 22 swaths, each scanned west to east and stepped north to south. Swaths near the equator take longer than polar ones (§4.2 step 1) | [S58] Kalluri et al. 2018, MDPI | OK | "A full disk image of the Earth has 22 swaths, where each swath is of a different duration"; "scanned west-to-east and stepped north-to-south"; "swath duration ... increases from the poles to the Equator." The paper says nothing about per-line time stamps in L1b files, so the Phase 2 check the file proposes is still needed. Judge's own calculation of the circle-area fraction gives 0.767 at 22°S and 0.88 at 35°S, matching the table. |
| 2 | Vanunu (arXiv): ±2.5 min window, timestamp convention not stated, "not tested on full-disk imagery", data statement says primary data are on Zenodo | [S9] arXiv HTML 2610.01994 | OK | "acquired within a ±2.5 min interval", with no start/mid/end convention given. "The model was not tested on full-disk imagery" (Sect. 5). The data statement matches. |
| 3 | 26 vs 6 → 23 vs 9 with "high"; 10 simultaneous; 9 first seen by VIIRS. Night recall "0 in Georgia and Texas, almost 0 elsewhere" (abstract ≈0.03). "Figure 10 text gives 22 and 19 ... so it is internally inconsistent" | [S9] | PARTIAL | All counts and the night-recall wording match. But the 22/19 figures are exactly 4 lower than 26/23, which matches the four CatBoost-only fires in Table 3. The likely reading is that the Fig. 10 analysis excludes fires that FDC never detected, not that the paper is inconsistent. The file should say this instead of "internally inconsistent". |
| 4 | Vanunu repo: `data/` holds only example GOES-18 MCMI/ACM images and an AOI shapefile; repo license not shown | [S11] GitHub | OK | README: "Example GOES-18 MCMI, ACM images and AOI shapefile." The README names a LICENSE file, but none is in the listing. |
| 5 | IDECOR 2025: 675 fires, 21,183 ha; polygons with date, centroid, brigade jurisdiction, watershed, National Fire Plan grid; OGC WFS/WMS plus downloads "en diversos formatos"; viewer /mapa/571; no endpoint or license on the page | [S57] IDECOR, 2026-02-11 | OK | All match. The page also links an annual PDF report and a Looker Studio dashboard (not in file, but useful). |
| 6 | Pereira: 146,214 patches, ~192 GB, masks ~22 GB; manual set 9,044 patches, 12 GB; 8,194 scenes; 13 manual scenes; abstract rounds to ">150,000 / >200 GB" | [S2] arXiv abs + ar5iv body | OK | Sect. 2.4: "146,214 image patches ... in a total of 192 GB"; masks "approximately 22 GB". Sect. 2.5: "9,044 image patches ... in a total of 12 GB", from 13 images. Sect. 2: 8,194 images. This settles C22. |
| 7 | MapBiomas Fogo Brazil Col. 5: 1985–2025, launched 2026-07-21, 2025 burned area 12.7 Mha, 30 m Landsat | [S60] Portal Amazônia, 2026-08-04 | OK | All match ("Coleção 5", 1985–2025, launched 21 July, 12.7 Mha, 30 m Landsat, new severity and fire-interval products). This is still a news source, not MapBiomas itself. |
| 8 | VIIRS confidence classes and the SAMA nighttime rule (11°E–110°W, 7°N–55°S, removed from NRT), "word for word" on the NOAA-20 page | [S59] GEE NOAA-20 catalog | OK | The text is identical to the S-NPP page. Note: the box ends at 55°S, so "all of Argentina" is true for the mainland and Tierra del Fuego (≤ ~55.1°S). |
| 9 | FEDS clustering: 5 km (forest) / 1 km (other), 5 days; Table 1 thresholds; IoU 0.794, F1 0.884 | [S54] PMC9151742 | UNREACHABLE | PMC served a reCAPTCHA page, and the Europe PMC route returned HTTP 500. Not checked. |
| 10 | (Direct data check, supporting §4.2 and P4) NOAA-20/21 cross Argentina about twice a day; each crossing matches 1–2 Full Disk frames | FIRMS `J2_VIIRS_C2_South_America_24h.csv`, downloaded 2026-12-11 | OK, with a new issue | Points in an Argentina box (lat < −22°, −74° to −53°): overpasses at 05:10–05:14 and 17:34–17:38 UTC (≈02:10 and 14:35 local), plus a few at 19:17, 04:50–04:55 and 06:31. That supports "twice a day, early afternoon and ~01:30–02:30 local". **But `acq_time` takes only a few discrete HHMM values per overpass, 2–3 min apart (0510, 0512, 0514).** So it is a granule time, not a per-pixel time. With a ±2.5 min label window, that quantization is as large as the window itself. |

### Round 1 instructions: addressed?

| # | Round 1 instruction (short) | Addressed? | Comment |
|---|---|---|---|
| J1 | Fix the Vanunu training-data statement; repo data link; Zenodo license | yes | §0 item 1, §2.1 row and §2.5 now state all three facts correctly. |
| J2 | Full Disk scan timing over Argentina; Vanunu's timestamp | yes | §4.2 step 1 adds the swath order [S58], the latitude-fraction table and the adjusted pixel time. Vanunu's timestamp is reported as "not stated" (correct). The *t*VIIRS side of the window is not defined (new issue, below). |
| J3 | Spatial tolerance vs 5 km radius; ABI pixel size by latitude | yes | P9 *r* = max(5 km, 1.5 × *L*), with *L* taken from 02 §2.2. Consistent. |
| J4 | Brazil reference data (MapBiomas Fogo, INPE AQ1km/AQ30m) and transfer vs US | partly | MapBiomas Fogo Col. 5 row added. INPE AQ products not checked (gap 9). The Brazil vs US transfer question is not answered. |
| J5 | Label-building data volumes and laptop feasibility | yes | §4.2 gives about 49 MB/frame, 4–8 frames/day, 20–40 GB downloaded and 1–2 GB stored per season, and the RAM per band. Consistent with 02 §2.2. ACMF size not checked. |
| J6 | Qualify abstract-only numbers; 26/6 vs 23/9 | yes | Both figures are given everywhere they are used. |
| J7 | Fill missing license/size cells; Pereira subset size | partly | Pereira done (12 GB manual set). TS-SatFire license, SmokeViz license, Next Day Wildfire Spread size and Mesogeos size are still unknown (gap 7). |
| J8 | MapBiomas 30 m / monthly from a primary source; accuracy page | partly | The ATBD listing [S61] is cited, but the PDF was not read, so "30 m / monthly" still rests on [S39]. No accuracy figures. |
| J9 | Cite the VIIRS user guide or Schroeder 2014 for confidence classes | partly | A second GEE catalog page (NOAA-20) was added. The primary document is still unread. |
| J10 | FIRMS archive "older than 7 days" rule | yes | §4.1 and P1. |
| J11 | Verify or drop Fusioka et al. | yes | Dropped (no figures; marked "not verified; excluded"). |
| J12 | SAMA rule for NOAA-20/21 | yes | NOAA-20 confirmed [S59]. NOAA-21 is marked INFERENCE. |
| C16 | IDECOR: WFS/WMS and downloads, "High for Córdoba", remove gap | yes | Done; gap 3 now covers a different topic. |
| C9 | US as an optional external test set, not the training region | yes | WFIGS, MTBS, FRAP and Australia rows, §2.5 and P17. |
| C10 | One static-mask default | yes | P2: ≥16 days/year (as 03), with ≥10 as a tuning option. |
| C18 | INPE Argentine coverage marked unconfirmed | yes | §3, §4.3, P16 and gap 10. |
| C23 | Justify ±5 vs ±2.5 min | yes | Labels ±2.5 min on the corrected time, evaluation ±5 min, with reasons. |
| C22 | One Pereira count consistent with 04 | yes | 146,214 / ~192 GB, verified (check 6). |
| C11 | §5.5 as the single owner of matching parameters | yes | Explicit, with IDs. |

### Remaining revision instructions (priority order)

1. **Define *t*VIIRS in P4/P5 and §4.2 step 1, and size its error.** FIRMS `acq_time` is HHMM per granule, not per pixel. In today's NOAA-21 South America file one Argentine overpass has only three values (0510, 0512, 0514). Say which time the label rule uses (FIRMS `acq_time`, the granule start/end from VJ114IMG/VJ214IMG metadata, or a per-scan time from the L2 swath files via earthaccess). Give the granule length for NRT and for archive (SP) data from a NASA/LANCE source. Then either widen the label window to cover the quantization (e.g. ±2.5 min + granule half-length), or name the source that gives a per-pixel time. As written, P4 can reject or accept pixels on a 2–6 min timestamp artefact.
2. **Give the IDECOR WFS/WMS endpoint.** §2.3 and §3 say "WFS/WMS" but no URL. Find the GetCapabilities URL (e.g. through the mapascordoba.gob.ar viewer's layer info or the IDECOR geoservices page), name the layer for 2025 and for the 2026 quarters, and state the license or terms ("Términos y condiciones" link on [S57]). Add the annual 2025 PDF report and the Looker Studio dashboard linked from [S57] as extra references.
3. **Read the MapBiomas Argentina fire ATBD PDF directly:** `https://argentina.mapbiomas.org/wp-content/uploads/sites/8/2026/10/mapbiomas-argentina-fire-atbd-col01.pdf`. Confirm 30 m and monthly maps (or correct them), and replace [S39] as the support in §0 item 5, §2.3 and §3. If the ATBD or the launch material has accuracy figures, add them; otherwise keep gap 2.
4. **Replace "internally inconsistent" for Vanunu Fig. 10 (§5.4).** 22 and 19 are exactly 26 − 4 and 23 − 4, which matches the four fires only CatBoost detected (Table 3). Check Table 3 and say that the Fig. 10 counts probably exclude CatBoost-only fires.
5. **Answer the Brazil transfer question in one paragraph (§2.3 Brazil row or §2.5),** linking 08 §1.8. Brazilian fires under GOES-19 (Cerrado, Pantanal) have smaller view angles and pixels than Argentina, while US labels are on a different satellite view. Say which extra training data, if any, is worth adding to the southern South America AOI. Then check INPE AQ1km/AQ30m once (exists? years, format, license), or remove it from gap 9.
6. **Make the 3×3 footprint figures consistent.** §5.2 row 1 quotes "≈12×12 km in Patagonia" [S12], while P6 says "≈7×14 km in Tierra del Fuego" from 02 §2.2. Keep P6's figures (E–W × N–S from 02) and mark [S12]'s as the paper's round figure.
7. **Close or explicitly drop the four blank cells** (TS-SatFire license, SmokeViz license, Next Day Wildfire Spread size, Mesogeos size). For Next Day Wildfire Spread, the Kaggle API metadata (`https://www.kaggle.com/api/v1/datasets/view/fantineh/next-day-wildfire-spread`) or the Google Cloud Storage bucket in the repo README may give size and license without a browser. If none can be found, write "not found (checked X, Y)" in the cell and remove the rows from gap 7.
8. **Small: give the ACMF (clear-sky mask) Full Disk file size** in the §4.2 volume estimate (one `ls` of `noaa-goes19/ABI-L2-ACMF/` is enough), so the per-frame total is complete.

## 06_open_source.md

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | Every W6 library and question is covered, and the Vanunu repo, CatBoost, the EFIRE reader and the fixed-grid note are now in. Small holes: the cartopy row has no last push or stars, the `GOES` PyPI package that the Vanunu code depends on is not assessed, and the EFIRE file layout and FIRMS public-file latency are open (self-declared). |
| Technical depth | 4 | Exact wheel tags and sizes, a traced code path for the goes2go alias bug, PROJ `geos` parameters, a staged uv dependency plan and a 5-step install smoke test. Missing: how the Colab/Kaggle install interacts with their preinstalled torch/CUDA, and what would have to change to run the Vanunu code on Full Disk input. |
| Evidence | 5 | Primary sources throughout: PyPI JSON, the GitHub API, library source code, official docs (Colab FAQ, the Kaggle Dockerfile, the EE tiers page, PROJ), and direct downloads (FIRMS CSVs, S3 listing). Access dates are given. |
| Accuracy | 5 | 9 checks, 9 OK, 0 FAIL. Both round 1 FAILs (goes2go alias, Vanunu code) are now correct. |
| Actionability | 5 | Clear for a Windows beginner: uv + Python 3.13, an explicit `satellite=19` rule, a stack per milestone M1–M4, account steps for Earth Engine, license consequences for reuse, and a smoke test that is the right first Phase 2 task. |
| Honesty | 5 | FACT / INFERRED / RECOMMENDATION labels are used correctly (the goes2go claim is now really traced). The round 1 error is admitted in the text (§5 gaps), and untested installs and unmeasured latencies are listed. |
| **Average** | **4.67** | |

### Source checks

| # | Claim in file | Source | Verdict | Note |
|---|---|---|---|---|
| 1 | goes2go: `"EAST"` is an alias of both goes16 and goes19; the loop has no `break` and rewrites `satellite`, so "east" → `noaa-goes16` and "west" → `noaa-goes17`; integer 19 → `"19"` → `noaa-goes19` | [8] `data.py` (raw source) | OK | `_satellite` lists `"EAST"` under `noaa-goes16` and `noaa-goes19`, and `"WEST"` under 17 and 18. The resolver is `satellite = str(satellite).upper()` followed by a loop with no break that sets `satellite = key`. After the first match `satellite == "noaa-goes16"`, which is in no alias list, so it stays. Integer 19 becomes "19", which is only in the goes19 list. The file is correct. |
| 2 | Colab runtime 2026.10 = Python 3.13.18; 2026.01/.04/.07 = 3.12; latest runtime is the default; past runtimes kept 1 year | [70] Colab runtime FAQ | OK | 2026.10: 3.13.18; 2026.07 and 2026.04: 3.12.13; 2026.01: 3.12.12. "all notebooks are configured to do by default"; "available for 1 year after their release". |
| 3 | Kaggle image is built on the Colab runtime tagged `20261027` and installs into `/usr/local/lib/python3.13/dist-packages` | [71] Kaggle `Dockerfile.tmpl` | OK | `FROM .../colab-images/public/runtime:release-colab-external-images_20261027-060057_RC00` (GPU and CPU). `ARG PACKAGE_PATH=/usr/local/lib/python3.13/dist-packages`. |
| 4 | torch 2.15.0 released 2026-10-28; `cp313-win_amd64` wheel 126.7 MB; ≥3.11; exact license expression | [65] PyPI JSON for torch 2.15.0 | OK | size 126,736,947 bytes; upload 2026-10-28T15:17:36; requires_python ">=3.11"; the license_expression matches the file character for character. |
| 5 | CatBoost: Apache-2.0, 9,238 stars, pushed 2026-12-10 | [G] GitHub API catboost/catboost | OK | Apache-2.0, 9,238 stars, not archived. pushed_at is now 2026-12-11 (a later push, as expected). |
| 6 | Earth Engine tiers: Community 150 EECU-h for verified noncommercial projects, Contributor 1,000 EECU-h with an active billing account, since 2026-04-27, annual reverification, tier chosen at registration | [56] EE noncommercial tiers | OK | All match. The page also says a project with no tier selected defaults to Community and can change later (not in file; useful for the checklist). |
| 7 | python-telegram-bot `LICENSE.dual`: "You may choose either license" (GPLv3 or LGPLv3) | [66] | OK | "NOTICE: You can find here the GPLv3 license and after the Lesser GPLv3 license. ... You may choose either license." |
| 8 | nasa-wildfires downloads `https://{firms|firms2}.modaps.eosdis.nasa.gov/data/active_fire/{csv_path}` with `requests.get`, no key | [57] `fetch.py` | OK | URL template, both domains and `requests.get` default confirmed. No MAP_KEY anywhere. I also downloaded `J2_VIIRS_C2_South_America_24h.csv` anonymously (5,133 rows today), with the columns given in the file. |
| 9 | Vanunu repo: `src/ notebook/ model/ data/ requirements.txt environment.yml`; Python 3.9; data via the `GOES` PyPI package; "currently designed to work with CONUS scan mode imagery"; LICENSE named in the README but absent; 0 stars | [68] GitHub repo | OK | All confirmed (15 commits, contact asafyu@post.bgu.ac.il). The last-commit date (2025-07-28) was not visible on the page I read, so it is not re-verified. |
| 10 | PROJ `geos`: `+h` = height of the view point above the Earth; `+sweep` default y; "GOES should take sweep as x" | [64] proj.org | OK | Quoted text matches. |

### Round 1 instructions: addressed?

| # | Round 1 instruction (short) | Addressed? | Comment |
|---|---|---|---|
| J1 | Correct the goes2go GOES-19 claim; always `satellite=19`; add to smoke test | yes | §1 warning, §7 smoke test steps 2–3, §8, Biggest gaps. Verified (check 1). |
| J2 | Add the Vanunu repo + Zenodo to §5; remove "no code" claims | yes | Full row with contents, license status, reuse consequence and CONUS limitation. Gaps text corrected. |
| J3 | Colab/Kaggle Python version vs the 3.13 stack; workaround | yes | Both on 3.13 now [70][71], verified. Workaround given. |
| J4 | Complete the CatBoost row; preferred for M4? | yes | Row complete. RF first, then CatBoost. |
| J5 | Verify torch date, cp313 wheel, size; exact license | yes | Verified (check 4). |
| J6 | nasa-wildfires: no key? data source; latency and field differences vs area API; NOAA-21 in south-america | partly | Source, no-key access, columns and NOAA-21 file all done and verified. **Latency vs the area API not measured** (listed as a gap). |
| J7 | ABI fixed grid → lat/lon note | yes | Three methods with sources. PROJ facts verified (check 10). |
| J8 | python-telegram-bot license | yes | Dual license explained (check 7). |
| J9 | Earth Engine registration and tier | yes | Tiers, reverification and outline steps (check 6). |
| C7 | Vanunu code present; remove "no code" | yes | As J2. |
| Naming | Drop "300,000 VIIRS detections"; link 04 | yes | Removed; links 04 §3.1 G1. |
| C2 | Use the M1–M4 scheme; Landsat/S2 DL as an optional track | yes | Header, §1, §3, §8 all use M1–M4 + optional track. |
| Naming | GitHub Actions: ToS caveat / link 07 §2 | yes | §4 links 07 §2 for the hosting choice and the ToS caveat. |
| C17 | EFIRE reader note | yes | §1 row, with a bucket listing checked [61]. Internal layout not inspected (gap). |
| Naming | Trim SoF row, link 01 §4 | yes | One row of facts and a link. Speculation removed. |

### Remaining revision instructions (priority order)

1. **Add a Colab/Kaggle install rule for the `ml-cloud` group (§7 step 3).** Both runtimes come with torch (and CUDA libraries) preinstalled. Installing the pinned `torch==2.15.0` from `uv.lock` on top would replace it with a different build and add a large download every session. State the torch version preinstalled in Colab runtime 2026.10 (the Colab runtime FAQ [70] lists package versions per runtime). Then say: on Colab/Kaggle, keep the preinstalled torch and install only `segmentation-models-pytorch`, `timm` (and optionally `torchgeo`) with `uv pip install --system` or `pip`. Check that smp 0.6.0's torch requirement is met by the preinstalled version (PyPI `requires_dist`). Change "commit the lockfile so ... Colab/Kaggle install the same versions" accordingly.
2. **Measure or cite the update latency of the public FIRMS active-fire files vs the `area` API (gap in §1 and Biggest gaps).** This decides whether `nasa-wildfires` is good enough for M1. A cheap method: at 3–4 times over a day, record the `Last-Modified` header of `J2_VIIRS_C2_South_America_24h.csv` and the newest `acq_date`/`acq_time` in it, and compare with the newest record from the `area` API for the same box. Or cite a FIRMS page that states the refresh interval of the `/data/active_fire/` files. Link 07 for end-to-end latency.
3. **Inspect one NOAA EFIRE VIIRS file (§1 M2 confirmation-tier row).** Opening one ~1 MB `EFIRE-VIIRSI_v1r3_n21_*.nc` and listing groups and variables is a small allowed fact check. Give the names of the lat, lon, time, FRP and confidence variables, and whether the time is per pixel or per granule. If 02 §3.1 already gives this, link it instead. (This also feeds the per-pixel VIIRS time problem raised for 05 P4.)
4. **Say what running the Vanunu code on Full Disk input would need (§5 row).** The README limits it to CONUS. Name the concrete differences: the product (`ABI-L2-MCMIPF` + `ACMF` instead of `MCMIPC` + `ACMC`), the 10-min cadence, and the sector argument of the `GOES` download package. Also assess that `GOES` package in one line (version, last release, license, GOES-19 support), because the repo's notebook depends on it. Record the source of "last commit 2025-07-28" (the GitHub commits API URL).
5. **Fill the cartopy row** (last push and stars from the GitHub API for `SciTools/cartopy`).
6. **Earth Engine steps (§1):** add that a project with no tier selected defaults to Community and can be changed later [56], so the user knows that the "choose a tier" step cannot go wrong.


---

# Round 2 judge: contradictions between files

Scope: research/01 to 08 after the round 2 revisions. This covers judge step 2 only: contradictions between files and the "one owner per fact" convention (`plan.md`, "Shared conventions"). Other judges score each file.

Method: Grep comparisons topic by topic, then reading the surrounding text. Three claims were checked directly on 2026-12-11 (marked **VERIFIED**):
- (a) NOAA EFIRE latency: an anonymous S3 listing of `noaa-nesdis-n21-pds/VIIRS_EFIRE_VIIRSI_EDR/2026/12/10/`, the first 1,000 granules, comparing the granule end time in each file name with S3 `LastModified`.
- (b) The GOES-19 FDC Read-Me PDF (`star.nesdis.noaa.gov/.../G19_ABI_FDC_ReadMe.pdf`), text extracted locally.
- (c) Kalluri et al. 2018, *Remote Sensing* 10(2):177 (MDPI), on the order in which ABI scans the Full Disk.

## Round 1 contradictions: status

**Summary: 19 resolved, 3 partly resolved (C11, C18, C21), 1 not resolved (C10).**

| # | Topic | Status | Note |
|---|---|---|---|
| C1 | First source / MVP order | Resolved | 01 §7 follows M1→M4 and presents SoF's GOES-first order as history only. 03 §9.0 table uses M1–M4, and "simplest working system is FDC" is gone. |
| C2 | Milestone names | Resolved | All eight files use M1–M4 plus "optional track". No v1/v2/v3 milestone labels remain (the only remaining "v" strings are product or paper versions). 03 uses "detector version 1/2". |
| C3 | Where RF/CatBoost trains | Resolved | 07 §1.3 item 4, §2.1 K and §4.3 all say laptop CPU. |
| C4 | S-NPP end time | Resolved | 02 §0 and 05 §0/P1 both give 15:40 UTC, 2 Nov 2026. |
| C5 | Number of live VIIRS satellites | Resolved | 07 §1.1, §3 and the diagram give NOAA-20/21 only, with `VIIRS_SNPP_NRT` marked dead. |
| C6 | FDC codes to alert on | Resolved | 07 §1.3 uses 10, 11, 30, 31, with 13/33 as `possible` only, and quotes the NOAA Read-Me. (A new GOES-19 caveat on codes 30/31 is in N5.) |
| C7 | Vanunu code public? | Resolved | 06 §5 has a row for the repo plus Zenodo, and the "no code" claims are removed. |
| C8 | Vanunu training data public? | Resolved | 04 G1 and §8.2 now say: model only on Zenodo, training data not published. This matches 05 and 06. |
| C9 | Training region | Resolved | 04 §2.2b/§7.2 and 05 (WFIGS row, P17, Australia row) all point to 08 §1.8, with the US as an optional external test set. |
| C10 | Static-mask default | **Not resolved** | The two files swapped values. 05 P2 adopted ≥16 days/year "same as 03", while 03 §9.2 step 6 now says the 05 default is "≥10 separate days". 07 §1.4 is also out of date. See N3. |
| C11 | Matching and clustering parameters | Partly | 07 §1.4 now links 05 §5.5 and withdraws 3 km / ±6 h / 12 h. But it restates "5 km", while 05 P9 sets *r*(lat) = max(5 km, 1.5 × *L*), which is ≈6.3–7 km south of 45°S. See N7. |
| C12 | GOES persistence rule | Resolved | 02 §2.2 and §6 link to 07 §1.4. (03 §9.2 step 7 now has its own variant: see N11.) |
| C13 | View-angle range | Resolved | 03 and 08 use 31–63° and link 02 §2.2. 08 §1.2 notes that its table starts at 26°S. (A new range error in the 08 training box is in N9.) |
| C14 | Argentina share of the full disk | Resolved | 02 gives ~1,010 × 1,255 px, ~4.3%. 03, 05 and 07 say ~4–5% and link 02. |
| C15 | MapBiomas Argentina start year | Resolved | 08 says 1999–2025 everywhere, matching 05. |
| C16 | IDECOR access | Resolved | 05 says WFS/WMS plus downloads, "High for Córdoba", and the old gap is removed. |
| C17 | VIIRS latency / EFIRE missing in 07 | Resolved | 07 adds EFIRE to §1.1, §3 and the diagram, and 06 adds a reader note. (The two files now disagree on the latency *number*: see N1.) |
| C18 | INPE 10-min feed covering Argentina | Partly | 02 §4.6 settled it: 171 points south of 22°S on 2026-12-10, down to 40.7°S, plus 157 `pais = Argentina` rows in the daily file. **05 (§3, §4.3, P16, gap 10) and 08 (§2.4, §3, §5) still say "unconfirmed".** See N4. |
| C19 | RT latency | Resolved | 02 glossary says 20–30 min, matching 02 §4.1 and 07. |
| C20 | MODIS in the pipeline | Resolved | 01 §7, 07 (§0, §1.1, §1.4 tiers, §3, diagram) and 08 §1.8 all say Aqua only, until ~2027, archive or optional. |
| C21 | Which satellites run NGFS | Partly | 03 §4.3 re-checked the CIMSS page (it still says GOES-16 and GOES-19), flags the GOES-16 wording as probably out of date, and says GOES-18 is unconfirmed. The contradiction is now acknowledged but not settled. It does not affect any decision. |
| C22 | Pereira dataset size | Resolved | 04 and 05 both give 146,214 patches / ~192 GB (methods section) and treat the abstract's ">150,000 / >200 GB" as rounding. |
| C23 | Label time window | Resolved | 05 §4.2 step 1 and P4/P5 give ±2.5 min for labels (on the estimated pixel time) and ±5 min for scoring, with reasons. 08 §0 now uses ±2.5 min and links 05. 03 and 04 link 05. |

## New contradictions

| # | Topic | File A says | File B says | Resolution / evidence | Which file must change |
|---|---|---|---|---|---|
| N1 | **Latency of NOAA EFIRE VIIRS files on AWS** (major) | **02** §3.1, §3 summary ("Fastest free VIIRS route … ~15–20 min") and the §5 table: **~15–20 min**, from **one** granule (observed 23:36–23:37 UTC, on S3 at 23:53:45, 2026-12-09). | **07** §0, §1.1 and §3: over ~1,000 granules per satellite on 2026-12-10, **10–60 min after granule end, median ~31–33 min, p90 ~48 min**. Total to Telegram ~35–40 min typical. | **VERIFIED (judge, 2026-12-11):** first 1,000 NOAA-21 granules of 2026-12-10: min 12.1, p10 18.0, **median 32.8**, p90 48.8, max 60.2 min. 07's figures are right. 02's single granule was near the 10th percentile. 07 owns end-to-end latency. | **02**: replace "~15–20 min" in §3.1, the §3 summary line and the §5 table with "median ~33 min (10–60 min), per 07 §3". |
| N2 | **EFIRE and the 90-day archive rule** | **02** §3.1 (re-read 2026-12-11): the JPSS registry explicitly **exempts `VIIRS_EFIRE_VIIRSI_EDR`** and the I1–I5 SDRs from the 90-day rolling retention. | **07** §3 conclusion 2 lists "part of the JPSS bucket is on a 90-day rolling archive" as an **EFIRE caveat**. The §1.1 EFIRE row mentions the rule without saying EFIRE is exempt. | 02 re-read the registry. The round 1 judge also verified the exemption (round_1_parts/02_07.md, row 10). 02 owns product status. | **07**: say that EFIRE is exempt from the 90-day rule (link 02 §3.1). Keep only "experimental use only" as the caveat. |
| N3 | **Static hot-spot mask default** (successor of C10) | **03** §9.2 step 6: "use the project default owned by 05 §5.5. That default is EOG flare sites plus any ABI pixel with alerts on **≥10 separate days** in the previous 12 months". | **05** P2 and §4.1: default **≥16 distinct days in a calendar year** ("the same rule as 03 removes a cross-file contradiction"), with ≥10 as a tuning option. **07** §1.4 describes the 05 default as "many separate days" and calls ≥16 days "an alternative" discussed in 03. | Each file switched to the other's old value. 05 §5.5 is the owner, so its default (≥16 days/year, ≥10 as a tuning option) wins. | **03** §9.2 step 6: give ≥16 days/year as the default and ≥10 as the tuning option, or just link P2 with no number. **07** §1.4: "≥16 days/year (05 P2)". |
| N4 | **INPE 10-min feed covering Argentina** (successor of C18) | **02** §4.6, §5 table and gap 3: **confirmed**. All 144 files of 2026-12-10 had 171 points south of 22°S (166 inside the Argentina box), down to 40.7°S. The feed also carries NOAA-20/21, Aqua, METOP and MSG-03. | **05** §3 INPE row, §4.3, §4.4 step 4, P16 and gap 10: "unconfirmed until 02's gap 3 is checked". **08** §2.4 Brazil row, §3 data table and players table, and §5: "unconfirmed (02 §4.6)". Both link the section that now says "confirmed". | 02 ran the check (one day). 02 owns product facts. | **05** and **08**: replace "unconfirmed" with "confirmed for one day (2026-12-10, down to 40.7°S; 02 §4.6). Southern Patagonia in summer is untested". **05** P16: make the INPE baseline unconditional, or "if the archive is kept". |
| N5 | **Meaning and reliability of GOES-19 FDC codes 30/31** (major) | **02** §2.2 "GOES-19 caveat" and §6: the GOES-19 Read-Me says the temporal filtering "is not functioning as designed and only considers the fire pixels of each scan mode separately", so codes 30–35 "should be treated the same as other fire pixels". Keep your own persistence check. | **03** §4.2 (the **owner** of FDC codes) defines 30–35 only as "a fire was detected within the past 12 hours within ±1 line/element" [7] (the GOES-18 Read-Me), and never mentions the GOES-19 caveat. 01 §4.2 repeats the "temporally filtered" meaning. 07 §1.3 cites only the GOES-18 Read-Me. | **VERIFIED (G19 Read-Me, 6 Mar 2025, item 5):** "The temporal filtering is not functioning as designed and only considers the fire pixels of each scan mode separately, as a result those pixels should be treated the same as other fire pixels." The code *set* to keep (10, 11, 30, 31) does not change. What changes is that a 30/31 on GOES-19 must not be read as "already seen earlier". Nuance for 02: the filter still works *within* one scan mode, and Argentina only gets Full Disk, so "does not by itself prove the fire was seen before" is a slightly stronger reading than NOAA's wording. | **03** §4.2/§4.3: add the GOES-19 caveat with a quote (cite 02 [56]), since 03 owns code meanings. **07** §1.3/§1.4: one line saying 30/31 do not count toward the persistence rule (link 03). |
| N6 | **Full Disk scan order, and when Argentina is scanned** | **05** §4.2 step 1, **FACT** [S58, Kalluri et al. 2018]: the Full Disk is scanned in 22 swaths, west to east, **stepped north to south**. INFERENCE: Argentina is reached ≈7.3–9.3 min after file start. Used for the label pixel time (P4) and for all latencies (§5.5 notation). | **07** §3 GOES row: "Where Argentina falls inside the ~9.5 min scan is **not verified**. I found **no official source on the swath order**", so it uses a conservative bound of 20 s to ~10 min. 02 §2.2: an Argentine pixel is scanned "somewhere inside that 10-min sweep". | **VERIFIED (Kalluri et al. 2018, MDPI):** "the Earth image is collected in 22 swaths … The swaths are scanned west-to-east and stepped north-to-south." 05 is right on the order. Its minute table is still a geometric estimate. With this order, observation → file for Argentina is ~0.5–3 min, not up to 10 min. | **07** §3: cite Kalluri et al. (via 05 §4.2) for the north-to-south order, and tighten the GOES latency bounds (keep "to be measured in Phase 2"). **02** §2.2: one line linking 05 §4.2 for scan timing. |
| N7 | **Event radius** (residue of C11) | **05** P9: *r*(lat) = **max(5 km, 1.5 × *L*(lat))**: 5 km down to ~45°S, ≈6.3 km at Río Gallegos, ≈7 km at Ushuaia. Used for clustering (P10), matching (P11) and new ignitions (P13). | **07** §1.4 clustering and cross-sensor rows: "**05 §5.5:** link if **≤5 km** …", "match radius **5 km** from any event pixel". | 07 says it takes the value from 05 but copies an older fixed value. 05 is the owner. | **07** §1.4: write "*r*(lat) per 05 P9 (5 km in the north, up to ~7 km in Tierra del Fuego)", or give only the link. |
| N8 | **MapBiomas Fogo (Brazil) collection and years** | **05** §2.3: **Collection 5**, 1985–**2025**, launched 2026-07-21 [S60]. | **08** §2.4 Brazil row and §3 players table: **Collection 4**, 1985–**2024** [31] (news item dated 2025-07-06). | 05's source is newer (2026-08-04) and names Col. 5. 08 is a year out of date. | **08**: Col. 5, 1985–2025, and link 05 §2.3. |
| N9 | **View-angle range of the 08 training box** | **08** §1.8 table: training region **15°S–55°S, 75°W–44°W**, "VZA about **30–63°**". | **02** §2.2 owns view angles. The 31° minimum is for Salta (24.8°S). The 08 box reaches 15°S, which is much closer to the sub-satellite point. | Judge's own calculation (spherical Earth, GOES-19 at 75.2°W): 15°S, 75°W ≈ **18°**; 15°S, 44°W ≈ 40°; 55°S ≈ 63°. So the box spans ≈**18–63°**. | **08** §1.8: "VZA ≈18–63° (Argentina alone 31–63°, 02 §2.2)". |
| N10 | **Crop size vs training region** | **02** §2.2/§6, **03** §9, **05** §4.2 (volume estimate) and **07** §1.2: crop to the **Argentina** window, ~1,010 × 1,255 px, ~4–5% of the disk. 05's "1–2 GB stored per season" rests on that. | **08** §1.8: the M4 training box adds Paraguay, Uruguay, Bolivia's Chaco and Brazil's Pantanal, southern Cerrado and Pampa (15°S–55°S, 75–44°W). 04 §7.2(b) also trains "over the 08 §1.8 training region". | A larger box means a larger crop and more storage. Nobody has sized it (INFERRED: roughly 1.5–2× the Argentina window). Not a conflict for M1–M3, but the M4 storage and RAM figures assume a smaller area than the agreed training region. | **05** §4.2: size the label build for the 08 box, or say M4 starts with Argentina only and adds neighbouring biomes later. **08** §1.8: give the box's pixel window, or state that start-with-Argentina choice. |
| N11 | **GOES persistence rule** (minor) | **07** §1.4 (owner per 02's link): **≥2 of the last 3 scans**. | **03** §9.2 step 7 (M3 detector version 1): "≥2 of the last 3 scans, **or within the last 12 h (FDC-style)**". | The "or within 12 h" branch is much looser: a single new detection near a pixel flagged 11 h earlier would pass. It is a detector-internal option, but it reads as the alert rule. | **03**: link 07 §1.4 for the alert-path rule, and label the 12 h branch as a detector-version-2 option to test. |
| N12 | **EFIRE milestone placement** (minor) | **07** §1.3 item 1: M1 `firms_passthrough` converts FIRMS rows "(or NOAA EFIRE records)". **06** §1 row: EFIRE is the "**M2** confirmation tier". | **07** §3 conclusion 2: "FIRMS in M1 and an optional switch to EFIRE once M2 works". **02** §6 Step 3 lists EFIRE as an **M3/M4 label** source. | The files mostly agree, but EFIRE's role is described three ways. 07 owns the build order. | **07** §1.3: drop "(or NOAA EFIRE records)" from M1, or say "optional after M2". **02** §6 Step 3: point to 05 P1 for which VIIRS source is used for labels (see the owner bullet below). |

**Count: 12 new contradictions** (N1–N12). Major: N1, N3, N4, N5. Medium: N6, N7, N10. Minor: N2, N8, N9, N11, N12.

Internal inconsistency in 07 (not counted): EFIRE latency appears as "10–60 min, median ~32" (§0, §1.1), "~15–65 min, typically ~35–40 min" (§3 total to Telegram) and "~20–60 min after a VIIRS overpass" (§1.4 alert-tier row). The first two measure different things (to S3 vs to Telegram), but §1.4's "20–60" matches neither.

## Owner-convention violations

- **02 (non-owner of end-to-end latency) states a different EFIRE latency from 07 (owner):** ~15–20 min vs a median of ~32 min (N1). 02 should give the 07 figure and link it.
- **03 (owner of FDC code meanings) lacks the GOES-19 temporal-filter caveat, which only 02 carries** (N5). Either 03 adds it, or the owner table should say that 02 owns GOES-19 product-maturity caveats. Today the key fact sits in a non-owner file and the owner says something different.
- **03 restates the static-mask number, and restates it wrongly** (N3). The owner is 05 P2. 03 should link only.
- **07 restates the 05 §5.5 radius as a fixed 5 km** (N7). It also describes the 05 static-mask default incorrectly (N3).
- **07 makes its own statement about the 90-day archive status of a product,** which 02 owns, and it differs from 02 (N2).
- **07 §3 states the Full Disk scan order as "no official source"**, although 05 §4.2 holds the cited scan-timing fact used for the label time window (owner 05 §5.5) (N6).
- **05 and 08 still describe INPE Argentina coverage as unconfirmed** after 02, the owner of product and source facts, confirmed it (N4).
- **08 §1.8 states a view-angle range (30–63°) for its box** instead of deriving it from 02 §2.2. The value is wrong for the box's northern edge (N9).
- **08 §3 players table states the SoF–Córdoba agreement as a plain fact** ("Signed an agreement with Córdoba (Aug 2025) [25]"). 01 (owner of SoF facts) labels it **REPORTED**: aggregator articles only, no primary Córdoba source found (01 §2.2, gaps table). 08's [25] is the same Descubre.vc aggregator as 01 [S33]. 08 should say "reported (01 §2.2)".
- **08 §1.2 restates the Sung/Kang (Himawari) paper result** with its own reading ("study sites are not named"). 04 G10 (owner of paper results) gives "5 sites" and R/P values. These don't conflict, but 08 should link 04 G10 instead of summarising separately.
- **02 §6 Step 3 names "VIIRS NOAA EFIRE/FIRMS detections as labels"**, while 05 P1 (owner of the label recipe) specifies FIRMS VIIRS 375 m with nominal/high confidence only. EFIRE confidence classes are not mapped anywhere. 02 should link 05 P1.
- **Section pointers:** 04 §8.2 says "quotas: 07 §2", but the quota table is in 07 §2.1 K. This is not a fact conflict; update the pointer.

## Remaining revision instructions from contradictions

### 01_satellites_on_fire.md
1. §4.2 (SoF 2021 notebook, item 3): after "30–35 are the 'temporally filtered' versions", add "(on GOES-19 the temporal filter does not work as designed; see 03 §4.2)" (N5).

### 02_data_sources.md
1. §3.1, the §3 summary line ("Fastest free VIIRS route … ~15–20 min") and the §5 summary table: replace "~15–20 min" with "median ~33 min, range ~10–60 min (measured over all granules of a day; end-to-end figures owned by 07 §3)". Keep the single-granule example only as an example (N1).
2. §2.2 latency paragraph: add one line saying the Full Disk is scanned north to south (Kalluri et al. 2018; 05 §4.2), so Argentina is scanned late in each sweep, and link 05 §4.2 for the per-latitude estimate (N6).
3. §2.2 GOES-19 caveat: soften "does not by itself prove the fire was seen before" to match NOAA's wording: "treat 30–35 the same as 10–15 on GOES-19". Then make sure 03 carries the caveat (N5).
4. §6 Step 3: replace "VIIRS NOAA EFIRE/FIRMS detections as labels" with "VIIRS labels per 05 P1 (FIRMS NOAA-20/21, nominal/high)". If EFIRE is kept as a label option, say how its confidence classes map to FIRMS's (owner bullet; N12).

### 03_methods_classical.md
1. §9.2 step 6: the static-mask default is **≥16 distinct days per calendar year** (05 P2), with ≥10 days as a tuning option. Better: give only the link to 05 P2 with no number (N3, C10).
2. §4.2 "Temporal filter" and the §4.3 code table: add the GOES-19 Read-Me caveat (6 Mar 2025, item 5: "not functioning as designed … should be treated the same as other fire pixels"), cited as 02 [56]. State that the keep-set 10, 11, 30, 31 is unchanged but that 30/31 are not evidence of persistence on GOES-19 (N5).
3. §9.2 step 7: for the alert path, link 07 §1.4 (≥2 of the last 3 scans). Label "or within the last 12 h" as an experimental detector-version-2 option (N11).
4. §4.3 NGFS: optional. If a newer CIMSS or NOAA source names the satellites, settle GOES-16 vs GOES-18. Otherwise leave it as an open question (C21).

### 04_methods_ml.md
1. §8.2 and the candidate rows: change "Quotas: 07 §2" to "07 §2.1 K" (pointer).
2. §7.2(b): add one line that the 08 §1.8 box is larger than the Argentina crop, and point to 05 §4.2 for the size of the label build (N10).

### 05_datasets.md
1. §3 INPE row, §4.3, §4.4 step 4, P16 and gap 10: INPE's 10-min feed **does** contain Argentine points: confirmed for 2026-12-10, 171 points south of 22°S down to 40.7°S (02 §4.6). Remove "only if … confirmed". Keep "one day checked; southern Patagonia in summer untested" and the note that the folder keeps ~3 days, so the user must archive it (N4, C18).
2. §4.2 "data volume and laptop feasibility": size the label build for the 08 §1.8 training box (15°S–55°S, 75–44°W), not just the Argentina window. Or state explicitly that M4 detector version 1 uses Argentina only and adds neighbouring biomes later (N10).
3. Check internally that the P6 3×3 footprint (≈7×14 km in Tierra del Fuego) and the [S12] row (≈12×12 km in Patagonia) describe the same thing, and use one wording. Do this before 07 copies it (07 says ≈6–12 km).

### 06_open_source.md
1. §1 EFIRE row: label it "optional faster VIIRS route after M2 (07 §3)" so it matches 07's order (N12).

### 07_architecture.md
1. §1.4 static-mask row: state the 05 P2 default correctly (≥16 distinct days per calendar year, plus EOG flares and a fixed list, 2 km buffer, ≥10 days as a tuning option), or give only the link (N3).
2. §1.4 clustering and cross-sensor rows: replace "5 km" with "*r*(lat) from 05 P9 (5 km in the north, up to ~7 km in Tierra del Fuego)" (N7, C11).
3. §3 conclusion 2 and the §1.1 EFIRE row: say that `VIIRS_EFIRE_VIIRSI_EDR` is **exempt** from the 90-day retention (02 §3.1) and remove it from the EFIRE caveats (N2).
4. §3 GOES row: replace "no official source on the swath order" with the north-to-south swath order (Kalluri et al. 2018, cited in 05 §4.2 [S58]). Narrow the observation → file bound for Argentina accordingly (≈0.5–3 min by 05's estimate, to be measured in Phase 2) and update the "Total to Telegram" figures (N6).
5. §1.3 M2 and §1.4 persistence: add that GOES-19 codes 30/31 do not count as evidence of persistence (G19 Read-Me item 5; link 03 §4.2 once 03 adds it) (N5).
6. §1.4 alert-tier row: make the EFIRE confirmation delay match §0/§1.1 and §3 (to S3: 10–60 min, median ~32; to Telegram: ~35–40 min typical). "~20–60 min" matches neither (internal).
7. §1.3 item 1: drop "(or NOAA EFIRE records)" from M1, or mark it "optional after M2", to match §3 conclusion 2 (N12).

### 08_regional_context.md
1. §2.4 Brazil row, §3 data and players tables, and §5: INPE 10-min coverage of Argentina is **confirmed** for one day (02 §4.6). Replace "unconfirmed" (N4, C18).
2. §2.4 Brazil row and §3 players table: MapBiomas Fogo Brazil is **Collection 5, 1985–2025** (05 §2.3 [S60]), not Col. 4, 1985–2024 (N8).
3. §1.8 training-region table: VZA for the 15°S–55°S, 75–44°W box is about **18–63°**, not 30–63° (Argentina alone is 31–63°, 02 §2.2). Also give the box's approximate ABI pixel window, or say M4 starts with Argentina only (N9, N10).
4. §3 players table, SoF row: mark the Córdoba agreement as "reported, no primary government source (01 §2.2)" (owner).
5. §1.2: replace the separate summary of the Sung/Kang Himawari result with a one-line link to 04 G10 (owner).
