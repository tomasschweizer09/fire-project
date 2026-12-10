# Judge round 1

Date: 2026-12-10. Produced by 5 fresh judge subagents that wrote none of the research (see `research/plan.md`, "Change on 2026-12-10"). Their parts are combined verbatim below; the originals stay in `research/judge/round_1_parts/`.

## Score summary

| File | Coverage | Depth | Evidence | Accuracy | Actionability | Honesty | Avg |
|---|---|---|---|---|---|---|---|
| 01_satellites_on_fire | 4 | 4 | 4 | 4 | 4 | 5 | 4.17 |
| 02_data_sources | 4 | 5 | 4 | 4 | 5 | 5 | 4.50 |
| 03_methods_classical | 4 | 5 | 4 | 4 | 4 | 5 | 4.33 |
| 04_methods_ml | 4 | 4 | 4 | 4 | 4 | 5 | 4.17 |
| 05_datasets | 4 | 4 | 4 | 4 | 4 | 5 | 4.17 |
| 06_open_source | 4 | 4 | 4 | **3** | 4 | 4 | 3.83 |
| 07_architecture | 4 | 4 | 4 | **3** | 4 | 5 | 4.00 |
| 08_regional_context | 4 | 4 | 4 | 4 | 4 | 5 | 4.17 |

**Overall average: 4.17.** Files with any score below 4: **06** (Accuracy), **07** (Accuracy).
Cross-file check: 23 contradictions (8 major), with revision instructions for every file.

---
## 01_satellites_on_fire.md

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | Answers every W1 question: detection types, sensors, latency/accuracy/false alarms, stack, pricing, customers, regions, history and founders. Gaps: the podcast, YouTube and LinkedIn-post search is thin, and the Argentine INPI patent search was never tried. |
| Technical depth | 4 | The JS-bundle analysis (source labels, FDC mask codes, sr-goes footprint) and the 2021 notebook walkthrough are specific and useful. The reconstructed sr-goes model is properly hedged. |
| Evidence | 4 | Mostly primary sources: the company's site, app, GitHub, Solve entries and Allianz. Press is dated. The key evidence [S3] is a hashed bundle file that will change on the next deploy, so it can't be reproduced. One citation (S29) claims more than the source says. |
| Accuracy | 4 | 8 sources opened. 6 OK and 2 PARTIAL (minor overstatements). No material FAIL. |
| Actionability | 4 | §5 (why "35 min before FIRMS" is mostly revisit plus latency) and §7 turn the findings into MVP guidance: GOES FDC from AWS, then FIRMS cross-check, then labels from alert logging. |
| Honesty | 5 | Every claim carries a CONFIRMED/REPORTED/INFERRED label. Contradictory company figures are flagged, unfound items are listed with the methods tried, and a confidence level is given for each inference. |
| **Average** | **4.17** | |

### Source checks

| # | Claim in file | Source | Verdict |
|---|---|---|---|
| 1 | US$2.7M seed led by Dalus Capital; 35 min ahead of FIRMS on average; US$0.02–10/ha/yr; >8 satellites (NASA, NOAA, ESA); 20,000+ field-validated reports; Watch Duty and Aon; 1:40 a.m. case "seven hours before NASA" citing Newsweek Nov 2025; 55k users, 21 countries | [S14] TNW, 2026-04-06 | OK. All items match. |
| 2 | US$0.40/ha/yr and US$6,500/camera/yr; "6 satellites"; 10 min vs FIRMS 4×/day; 20 m × 20 m; "50% more wildfires than NOAA GOES algorithm"; "quadruple the resolution"; AWS Lambda/DynamoDB/Cognito/AppSync/S3; team 3 FT / 4 PT / 4 contractors; 19k users, 11+ countries; 75%/90% within 3/5 min; US$500k; CTO IOI claim; AI lead (Oxford/NASA/ESA) | [S10] MIT Solve 2024 | OK. Note: the same page also says "190 million hectares" alongside "200 million". |
| 3 | Earthshot 2026 Clean Our Air winner was Mahindra Last Mile Mobility; ceremony 17 Nov 2026 in Mumbai; SoF did not win | [S23] Euronews | OK. Mahindra is confirmed as the winner. SoF is not named, so "did not win" is a valid inference. |
| 4 | First commercial company in the FireSat Early Adopter Program; first 3 operational FireSat satellites in orbit July 2026; shares data distribution with Watch Duty; 92M ha in 21 countries | [S17] Forbes AR, 2026-09-10 | OK |
| 5 | Allianz Spain launch built on SoF, >50M ha, initial summer phase; geostationary and polar constellations; 35 min; 30% more fires; −40% false negatives | [S19] Allianz, 2026-07-20 | OK. "Initial summer phase" is a paraphrase of "during the summer… initial implementation phase". Acceptable. |
| 6 | FIRMS "added geostationary detections (GOES, Himawari, Meteosat) **in 2024**", provisional, ≤30 min after observation, "significant errors of commission and/or omission" | [S29] FIRMS blog, 2024-06-25 | PARTIAL. Latency, provisional status and the warning quote are correct. The blog does **not** say when geostationary data was added, so "in 2024" is unsupported by this citation. |
| 7 | 2021 notebook reads ABI-L2-FDCF anonymously from noaa-goes16/17 (day 068 of 2021) and keeps Mask 10–15 and 30–35. Bugs: only the first pixel per row is stored; "lat/lon variable names are swapped" | [S6] raw notebook | PARTIAL. Everything is correct except the swap: the names are swapped *inside* the function, but the return order and the caller unpack consistently, so the output coordinates are **not** swapped. The file reads as if it were a functional bug. The first-pixel-per-row bug is confirmed. |
| 8 | 70k+ users, 21 countries, 92M ha, 2,000+ fires assisted in 2025, 100,000+ Allianz warnings in two months, 70 fire stations, 35 min faster than NASA | [S20] Earthshot page | OK |

Not opened but not suspicious: [S28] GOES-19 operational as GOES-East on 7 Apr 2025. This matches the NOAA record as far as I know.

**Outdated claims (Dec 2026):** none found. Press and app evidence are from 2026. The file itself flags the 2021–2024 technical sources.

### Revision instructions (prioritized)

1. **§1 / §4.3 / §6 evidence fragility [S3].** The central technical finding depends on `/static/js/main.3e38c89c.js`, which disappears at the next deploy. Quote the exact strings inline in §4.1 so the claim survives once the URL is dead: the source-label array, the category map for codes 0/10–15/30–35/101, the `sr` grouping logic and the 187.5 m / 1000 m radius constants (a short code excerpt for each). Note that the claims can't be re-verified after a redeploy.
2. **§5 "Is 35 min plausible?", first bullet.** The "2024" date for FIRMS adding geostationary data isn't in [S29]. Find the date in the FIRMS release notes or the FIRMS "What's new" page, or reword to "by June 2024".
3. **§4.2 notebook bugs.** Reword "the latitude and longitude variable names are swapped": they are mislabelled inside `lat_lon_reproj`, but the return order and the caller's unpack are consistent, so output coordinates are correct. As written, it suggests the plotted points are wrong.
4. **§4.1 "Every 5 minutes vs every 10 minutes".** Add that ABI mesoscale sectors (1-min, or 30-s with two sectors) can be pointed at South America during events. This is a second explanation for "5 minutes" and matters for the user's latency expectations over Argentina. Cite the NOAA/GOES-R ABI scan-mode documentation and cross-reference 02_data_sources.md.
5. **§8 gaps that were not really searched:**
   - Run the Argentine INPI patent search (portaltramites.inpi.gob.ar), or a Google Patents query by assignee "SOFARG" or the founders' names, and record the result.
   - Search YouTube and podcasts in Spanish, e.g. "Franco Rodríguez Viau entrevista", "Satellites On Fire charla", "Ulises López Pacholczak". Founder talks often name the model type and stack.
   - Check Getonbrd and Workana for "Satellites On Fire" listings.

   If nothing turns up, say exactly which queries were run.
6. **§2.2 / §3.4.** Add the Solve 2024 internal inconsistency (190M vs 200M ha on the same page [S10]) to the "Contradictions to flag" list.
7. **§7 Actionability.** Add one line linking the lesson to concrete user steps: Milestone 1 = poll `noaa-goes19` `ABI-L2-FDCF` on AWS anonymously, filter Mask 10–15/30–35 to an Argentina bounding box, and send to Telegram. Also flag that SoF's own 2021 code is CC BY-NC-ND, so the user should not copy it into a public repo but rewrite it.
8. **§3.2 customers (cross-file gap).** 08_regional_context.md cites an August 2025 agreement between SoF and Córdoba's Ministerio de Seguridad: a free trial over 1M ha, with extension to about 16M ha requested (Descubre.vc, 2025-08-17). W1's customer table and timeline omit it. Verify it and add it, ideally from a primary Córdoba government source.

## 08_regional_context.md

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | All W8 questions are addressed: region comparison, recommendation, transfer plan, seasons, agencies (SNMF, CONAE, INTA, SMN), historical records, competitors, and Spanish/Portuguese sources. Two of the five comparison axes are thin: cloud cover is not quantified for any region, and fire/hotspot counts are given only for Argentina and Brazil. |
| Technical depth | 4 | The VZA and pixel-growth table (I recomputed it and it matches), the weighted scoring and the shift→mitigation table are concrete. Missing: concrete bounding boxes for the training and hold-out regions and event dates. |
| Evidence | 4 | Strong primary sources: CIAM CSVs, Decreto 225/2025, IDECOR, CONAE, NOAA. Weak spots: the Argentine fire-incidence study is cited via an Engormix repost, not Ecología Austral; INTA figures come via El Litoral; the key transfer-learning evidence [42] is a non-peer-reviewed EGU abstract on Himawari. |
| Accuracy | 4 | 9 sources opened plus a geometry recomputation. 7 OK, 2 PARTIAL (a minor data error and an inexact quotation). No material FAIL. |
| Actionability | 4 | §1.8–1.9 and §4 give a clear plan: GOES-East with weak VIIRS labels, VZA as a feature, named Argentine test events, Córdoba WFS polygons. It doesn't tell the beginner how to get the hotspot labels for that region in practice, which also affects the 8 GB RAM limit (a FIRMS archive download sized for a region and season). |
| Honesty | 5 | Facts and inferences are consistently separated, the scoring table is labelled as judgement, conflicting official figures are listed, and unread documents are explicitly not cited. |
| **Average** | **4.17** | |

### Source checks

| # | Claim in file | Source | Verdict |
|---|---|---|---|
| 1 | Yearly totals 2017–2026 (1,696,570 … 52,989); Corrientes 2022 88,631; Santa Fe 2020 315,640; La Pampa 2017/2018/2025; San Luis 2022/2023; Córdoba 2024 87,091; Chubut 2025 88,439 and 2026 32,761; "Santa Fe, Chaco **and Santiago del Estero** have no data (s/d) for 2024" | [3] CIAM CSV dt_id=416 | PARTIAL. Every number matches. But Santiago del Estero 2024 = **42 ha**, not "s/d". Only Santa Fe and Chaco are s/d. |
| 2 | Corrientes reported only 302 ha to the SNMF by 21 Feb 2022 | [12] Chequeado | OK. The same article gives INTA's 785,238 ha (15 Jan–16 Feb), which the file could add to show the timeline. |
| 3 | INTA EEA Corrientes mapped 1,042,514 ha by 27 Feb 2022, ~12% of the province, wetlands most affected | [17] El Litoral 2022-03-08 | OK. The article itself is internally inconsistent on wetland area (333k vs 611k ha). Not used by the file. |
| 4 | Decreto 225/2025 (20 Mar, BO 21 Mar 2025) creates AFE as a deconcentrated body of the Ministerio de Seguridad Nacional; the executive director administers the SNMF under Ley 26.815 | [8] argentina.gob.ar normativa | OK |
| 5 | 6 Aug 2026: Senate passed the Ley de Inviolabilidad de la Propiedad Privada 37–33 and removed the chapter changing arts. 22 bis/22 quáter of Ley 26.815; bill goes to Diputados | [14] Espacio de Opinión | OK. A regional outlet; a national source (Senado, La Nación, Chequeado) would be stronger. |
| 6 | Córdoba 2025: 675 fires, 21,183 ha; Mesa Técnica (IDECOR, INTA, CONAE…); polygons via Mapas Córdoba and OGC WMS/WFS; series since 2022 | [23] IDECOR 2026-02-11 | OK |
| 7 | Sung et al.: CNN "performed poorly under … high satellite zenith angle" unless view angle was input; threshold algorithms ignore environment, "which limits its generalization across large areas"; recall 0.86 and precision 0.96 over five sites | [42] EGU23-4969 | PARTIAL. The metrics, five sites, SAZ issue and SAZ-as-input are correct. But the second phrase in quotation marks is **not in the source** (the abstract says "poor generalization performance for large areas"). The first quote elides that poor performance was under "high RH, high SAZ, and transition time between day and night". The source is a Himawari AHI conference abstract over East Asia, not a peer-reviewed paper, and the file doesn't say so. |
| 8 | OroraTech + GPTech, Río Negro, ~20M ha, control centres in Bariloche and El Bolsón, announced 25 Feb 2026 | [27] OroraTech | OK |
| 9 | VZA table (Córdoba ~38°/1.4×, TdF ~62°/2.5×, Chaco ~34°, Patagonia ~49°, California from GOES-West ~47° and from GOES-East ~65°, NSW ~40°, Greece ~50°) | W8's own computation | OK. I recomputed with the stated formula and all values match to ±0.5°. |

**Outdated claims (Dec 2026):** none found. The CIAM CSV totals match the live file. The legal and institutional status is current to Aug 2026. Australia's Bushfire Historical Extents (to Aug 2024, "no plans" to update) is correctly flagged as static.

### Revision instructions (prioritized)

1. **§1.5 cloud cover is unquantified, although it is one of the five required comparison axes.** For each candidate region, give the fire-season mean cloud frequency (e.g. Argentina centre-north Aug–Sep, Andean Patagonia Jan–Mar, Cerrado Aug–Oct, California Jul–Oct, SE Australia Dec–Feb, Iberia/Greece Jul–Sep). Use the EarthEnv monthly cloud-frequency layers [41] or MODIS cloud fraction (NASA NEO / Giovanni), then update the "Cloud" row of the §1.7 scoring table from those numbers, not judgement.
2. **§1.4 label volume for non-South-American regions is missing ("not compiled here").** Use the FIRMS archive or country yearly summaries to give one comparable number per region: VIIRS 375 m detections per year for ARG, BRA, USA (California), AUS, PRT+ESP+GRC. Also list 1–2 public labelled ML datasets per region by name (from 05_datasets.md), since W8 asks "how many labelled fires and public datasets exist".
3. **§2.2 caveats.** Fix "Santa Fe, Chaco and Santiago del Estero have none for 2024": Santiago del Estero shows 42 ha. (42 ha for a high-fire province is itself worth flagging as likely under-reporting.)
4. **§1.2 and §1.9, Sung et al. [42].** Replace both quoted passages with the exact abstract wording, or paraphrase without quotation marks. State that it is a 2023 EGU conference abstract using Himawari-8 AHI over East Asian sites. Search for a peer-reviewed version by Sung, Kang and Im (2023–2025, e.g. in Remote Sensing of Environment / GIScience & Remote Sensing) and cite it if it exists. Better still, add one GOES-specific source on view-angle effects on fire detection, e.g. GOES FDC ATBD or Schmidt et al. on FDC performance at high VZA.
5. **§1.8 and §4, make the recommendation buildable.**
   - Give explicit lat/lon bounding boxes for the training region (e.g. ~15°S–45°S, ~70°W–45°W) and the hold-out test areas.
   - Give exact date windows for the 4–6 test events (Corrientes 15 Jan–28 Feb 2022; Delta Jun–Sep 2022; Chubut 5 Jan–Feb 2026; etc.).
   - Estimate the data volume of one test event (GOES ABI bands 7 and 14 for the Argentina crop, one week) so the user knows it fits in 8 GB RAM and on disk. Cross-reference the volumes in 02.
6. **§1.6 evidence.** Cite the original Cavallero, Peinetti & López (2023), *Ecología Austral* 33(3):773–797 (journal URL/DOI), instead of the Engormix repost [29]. Similarly, look for INTA's own Corrientes 2022 report (inta.gob.ar) to replace or support El Litoral [17]. Add Chequeado's INTA 785,238 ha (to 16 Feb) figure to show how the estimate grew.
7. **§2.3 SMN and §5 gaps.**
   - Try the SMN open-data page (smn.gob.ar "Descarga de datos" / the ssl.smn.gob.ar/dpd file server) and state whether daily station data, the FWI or fire-danger products can be downloaded free.
   - For the CONAE catalogue [20], state definitively whether export needs registration and how far back it goes.
   - For MapBiomas Argentina Fuego, find the collection number, resolution (likely 30 m Landsat), and download path (GEE asset or platform). It is named as a key validation source, but its access is unverified.
8. **§2.1 Pampeana row.** Fill "not verified" months for La Pampa / Buenos Aires / Mendoza from the CIAM monthly-by-province data (dt_id=427 or the hotspots-by-month dataset [5]) or SNMF regional reports.
9. **§2.5 legal [14].** Confirm the 6 Aug 2026 Senate vote with a national or primary source (senado.gob.ar session record, or Chequeado/La Nación) and check whether Diputados has acted on it by Dec 2026.
10. **§3 partners.** Add whether any Argentine actor offers free data or API access usable by a hobbyist: CONAE catalogue export, INPE BDQueimadas download for Argentina, MapBiomas. Mark each "usable now / needs request / institutional only", so the user knows whom to contact and what to sign up for.


---

# Judge round 1: files 02 and 07

Judge date: 2026-12-10.

## 02_data_sources.md

Overall this is a strong file. It checks bucket contents and latency directly, labels facts and inferences consistently, and gives a clear first step for a beginner. Its problems are a few overstated or unsupported details, not structural.

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | Every source and ready-made product asked for in W2 is covered, with a comparison table and a recommendation. Gaps: the Sentinel-3 overpass time and looks/day, and the Landsat and Sentinel-2 latencies, are not established (07 has a USGS Landsat figure that 02 lacks). |
| Technical depth | 5 | Gives bucket key patterns, mask codes, file sizes and files per day, band tables, an Argentina pixel-size table, API endpoint syntax and SNS ARNs. Enough to build from. |
| Evidence | 4 | Mostly primary and current (NOAA, NASA, ESA, AWS registry, own bucket listings). Weak spots: the "≤3 h" NRT latency rests on a 2022 poster [36] and the FIRMS home page. GOES-19 FDC maturity, the VIIRS swath and the CONAE NRT basis rest on snippets labelled UNVERIFIED. |
| Accuracy | 4 | 10 sources checked: 8 OK, 2 PARTIAL, no material FAIL. The 90-day retention warning is misleading for the fire EDR. The GOES-16 storage longitude is not in the cited source. |
| Actionability | 5 | Clear start: FIRMS first, then GOES-19 FDCF. Gives an exact bbox, source names, mask codes and "do not start with" warnings, sized for 8 GB RAM and a zero budget. |
| Honesty | 5 | Labels FACT, CHECKED, INFERRED and UNVERIFIED throughout, has an explicit open-issues list, and admits the HTTP 403 failures. |
| **Average** | **4.5** | |

### Source checks (fetched 2026-12-10)

| # | Claim in file | Source | Verdict | Note |
|---|---|---|---|---|
| 1 | S-NPP delivery ends 2 Nov 2026 13:00 UTC. NOAA-21 is primary, NOAA-20 secondary. Direct broadcast is also stopped. | [19] NESDIS notice | OK | Notice dated 3 Aug 2026; matches exactly. |
| 2 | Terra stops science data on 1 Dec 2026 and is powered off in Jan 2027 (aging systems, drifting orbit). | [13] NASA Science, 17 Nov 2026 | OK | |
| 3 | Aqua end of science projected for Sep 2027. Terra's crossing time moved from 10:30 to 10:15 by fall 2022. | [14] NASA "Terra: The End of an Era" | OK | |
| 4 | `noaa-goes19` in us-east-1, SNS `arn:aws:sns:us-east-1:123901341784:NewGOES19Object`, switch planned 4 Apr 2025, license wording | [3] AWS registry | OK | Registry confirms Lambda/SQS-only protocols and the 4 April 1500 UTC switch. License quote is exact. |
| 5 | GOES-19 East, GOES-18 West, GOES-16/17 on-orbit backups, "GOES-16 → 104.7°W" | [1] NESDIS geostationary page | PARTIAL | Slots and backup status OK. The page gives **no storage longitude**, so 104.7°W is unsupported. |
| 6 | MAP_KEY: free by e-mail; 5,000 transactions per 10 min; multi-day requests count as several | [32] FIRMS MAP_KEY | OK | |
| 7 | FDC mask codes 10–15 / 30–35 (temporal filter, 12 h); NOAA recommends 10, 11, 30, 31; water-cloud false alarms at higher latitudes; missing blocks "most often observed in South America"; no terrain correction; GOES-18 Full Validation on 4 Jan 2025 | [7] G18 FDC ReadMe (17 Dec 2024) | OK | All confirmed. Nuance: the ReadMe lists two separate block problems. Item 6 is blocks missing because processing takes too long when BT7−BT14 > 10 K (South America). Item 7 is random rectangular blocks from L1b issues. The file merges them. |
| 8 | CDSE free tier: 4 concurrent, 20 MB/s, 12 TB per rolling 30 days, 10,000 Sentinel Hub PU/month | [43] CDSE Quotas | OK | Source adds that after 12 TB the limit drops to 1 MB/s and 1 connection. |
| 9 | Sentinel-3C launched 15 Sep 2026 on Vega-C VV30, will replace 3A, EUMETSAT will operate it | [38] ESA press release | OK | |
| 10 | Since 14 Sept 2026 "some JPSS products on AWS keep only a 90-day rolling archive — download what you need for training"; bucket and SNS names | [25] AWS JPSS registry | PARTIAL | Buckets and ARNs OK. The registry explicitly lists **`VIIRS_EFIRE_VIIRSI_EDR` and VIIRS I1–I5 SDR as NOT subject** to the 90-day policy, so the warning does not apply to the fire product the file recommends. |

Outdated as of Dec 2026: nothing material found. The file already handles the S-NPP, Terra, GOES-16 and Sentinel-2A changes.

### Revision instructions (priority order)

1. **§3.1 (90-day archive):** Rewrite the sentence to say the JPSS registry [25] exempts `VIIRS_EFIRE_VIIRSI_EDR` and VIIRS I1–I5 SDR from the 90-day rolling retention. Name which products *are* subject to it, or say the registry does not list them.
2. **§2.1 table, "GOES-16 → 104.7°W":** Find a source for this storage longitude (e.g. a NESDIS/OSPO GOES-16 status notice) or delete it. [1] does not state it.
3. **§4.1 and §3.1, "≤3 h" NRT latency:** Find a current primary statement other than the 2022 poster [36]. Try the FIRMS FAQ via a non-earthdata mirror, the LANCE pages on `nrt3.modaps.eosdis.nasa.gov`, or the FIRMS "About" page. Then align the wording with 07, which calls the same figure "not verified".
4. **§2.2 known issues:** Split the merged claim into two. (a) Blocks are missing when processing times out in areas where BT7−BT14 > 10 K, most often in South America (ReadMe item 6). (b) Random rectangular gaps come from upstream L1b problems (item 7).
5. **§3.3 Sentinel-3 overpass and looks/day:** The ~10:00 crossing time and "~1–2 looks per satellite" are unverified. Cite the SentiWiki S3 mission page (or the EUMETSAT Sentinel-3 page) for local crossing time and revisit at Argentine latitudes.
6. **§3.5 and §5, Landsat latency "hours (not verified)":** Use USGS "Landsat Collection 2 Level-1 Data" (cited in 07 as [S22], 4–6 h), so 02 and 07 agree. For Sentinel-2, find a current (2025–2026) CDSE/ESA timeliness statement to replace the "typically same day" inference.
7. **§2.2 GOES-19 FDC maturity:** Try `https://star.nesdis.noaa.gov/atmospheric-composition-training/documents/` (the same folder as the G18 ReadMe; look for a G19 FDC ReadMe). If it is found, replace the UNVERIFIED snippet with it.
8. **§6 Step 3 data budget:** Add a monthly estimate for GOES L1b B6+B7+B14 (~7–10 GB/day ≈ 210–300 GB/month download). State that training data should be built from sampled days or scenes, not a continuous 24/7 download, given 143 GB of disk and a home connection.
9. **§4.1 FIRMS:** Mention the key-free regional 24 h CSV files (e.g. `.../data/active_fire/noaa-20-viirs-c2/csv/J1_VIIRS_C2_South_America_24h.csv`, measured in 07 [S14]) as an even simpler v0 option, and state their refresh cadence if found.
10. **§4.6 INPE:** To settle the "Argentina coverage unconfirmed" question, filter one `diario/` file from a day with known fires in northern Argentina for lat < −22. Report whether Argentine points are present.
11. **§4.7 CONAE:** Terms of use were "not checked". Open the catalogue's terms or registration page and record the license.


## 07_architecture.md

This is a solid, well-sourced architecture file. Every cloud and free-tier figure I checked was correct as of December 2026. The problems are inside the recommended MVP design itself: it still lists data sources that have ended, and its GOES fire-class choice goes against NOAA's own guidance.

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | All W7 stages (ingest, preprocessing, inference, post-processing, alerting, storage, monitoring), 11 hosting options with monthly cost, and a latency table per source. Gaps: e-mail alerting is "not researched", alert volume during fire season is not estimated, and Cloud Scheduler free jobs and Sentinel-3/EUMETSAT push are unverified. |
| Technical depth | 4 | Concrete detector contract, post-processing parameters, cron strings, SNS ARNs, file sizes and free-tier numbers. Missing: SNS message volume per day (needed to judge push cost) and alert count per day in peak season. |
| Evidence | 4 | Almost all claims cite primary vendor or agency docs, with access dates. The LANCE "≤3 h" figure is admitted as unverified. The Oracle over-limit behaviour is cited to [S33] but not confirmed (see below). |
| Accuracy | 3 | All 10 source checks came back OK. But the recommended pipeline contains material errors that are out of date or contradict sources: S-NPP and MODIS (Terra) are still listed as live inputs, and `fdc_passthrough` keeps the FDC classes NOAA reserves for users with high tolerance for false alarms. |
| Actionability | 4 | Very usable path for a beginner: v0 laptop + FIRMS, then v1 Actions, then v2 VM, with a clear account list and secrets handling. The errors above would push a beginner toward a dead S-NPP feed and noisy GOES alerts. |
| Honesty | 5 | FACT, MEASURED, INFERRED and RECOMMENDATION labels are used consistently. There is an explicit gaps section, and grey areas such as the GitHub terms are flagged rather than glossed over. |
| **Average** | **4.0** | |

### Source checks (fetched 2026-12-10)

| # | Claim in file | Source | Verdict | Note |
|---|---|---|---|---|
| 1 | GOES SNS topics `NewGOES19Object` / `NewGOES18Object` in us-east-1 allow only Lambda and SQS | [S1] AWS registry | OK | |
| 2 | Actions schedule: 5-min minimum, delays at high load including the top of the hour, queued jobs may be dropped, default branch only, UTC, auto-disabled after 60 days without activity in public repos | [S26] GitHub Docs | OK | All quoted points confirmed. |
| 3 | Oracle Always Free: 1,500 OCPU-h + 9,000 GB-h = 2 OCPU / 12 GB; 2 × E2.1.Micro; 200 GB block; 10 TB egress; idle rule over 7 days (95th-percentile CPU <20%, network <20%, memory <20% for A1); "out of host capacity" | [S32] Oracle docs | OK | |
| 4 | A1 allowance halved from 4/24 to 2/12, effective 2026-06-15, without announcement | [S34] InfoQ, 3 Jul 2026 | OK | InfoQ adds two points the file omits. Over-limit instances on free-only accounts are **halted until resized**. Pay-As-You-Go accounts reportedly keep 4/24 (not confirmed by Oracle). The file's "deleted after 30 days" is attributed to [S33], which I did not open. |
| 5 | GEE noncommercial quotas from 2026-04-27: Community 150, Contributor 1,000 (billing account), Partner up to 100,000 EECU-h; annual re-verification; restricted mode with one batch task at a time | [S17] GEE docs | OK | |
| 6 | HF Spaces: Gradio/Docker need a paid plan except up to 2 ZeroGPU Gradio Spaces; static free; free hardware sleeps; disk not persistent | [S47] HF docs | OK | |
| 7 | Neon free: 1 GB storage per project, 100 CU-h per project, 5 GB egress, scale-to-zero after 5 min, no overage billing (updated 2026-12-07) | [S54] Neon FAQ | OK | |
| 8 | Hetzner CPX02 1 vCPU / 1 GB / 20 GB at €5.49 (HEL) / €6.49 (FSN/NBG); CPX12 €9.99–11.99; US CPX11 €17.99; no South American location | [S46][S61] Hetzner | OK | |
| 9 | FIRMS geostationary: GOES/Himawari every 10 min, Meteosat every 15 min, "roughly 30 minutes or less", provisional, map access; GOES pixels larger at Argentine latitudes | [S10] FIRMS blog | OK | The blog says pixel distortion "increases towards the poles", which supports the claim. |
| 10 | AWS accounts after 2025-07-15: Free or Paid plan, $100 + up to $100 credits, Free plan ends at 6 months or when credits are used up | [S39] AWS docs | OK | Nuance: Always Free offers also apply on the Free plan, not only on the Paid plan. |

Outdated as of Dec 2026 (not a source failure; the file's own text is out of date):
- §1.1 FIRMS row lists `VIIRS_SNPP_NRT` as a source with no warning. The §4.2 diagram node F says "VIIRS SNPP/N20/N21 + MODIS NRT". The §3 FIRMS row says "a few overpasses/day from 3 VIIRS satellites + MODIS". But S-NPP delivery ended 2 Nov 2026 (NESDIS notice, verified in the 02 checks) and Terra MODIS ended science on 1 Dec 2026 (NASA, verified). The truth is 2 VIIRS satellites (NOAA-20, NOAA-21) plus Aqua MODIS only.

### Revision instructions (priority order)

1. **Remove S-NPP and Terra as live inputs.** Edit the §1.1 FIRMS row, the §3 FIRMS NRT row and diagram node F in §4.2 to use `VIIRS_NOAA20_NRT` and `VIIRS_NOAA21_NRT` only. Add "S-NPP ended 2 Nov 2026; `MODIS_NRT` = Aqua only since 1 Dec 2026, end of science ~Sep 2027", citing the NESDIS and NASA notices used in 02 ([19], [13], [14] there).
2. **Fix `fdc_passthrough` (§1.3 item 1).** It currently "keeps the high/medium-confidence fire classes". The NOAA G18 FDC ReadMe (02's source [7]) says codes 13/14/15 (and 33/34/35) are "intended for users with a high tolerance for false alarms" and recommends **10, 11, 30, 31** for operational use. Make 10/11/30/31 the default for alerts. Optionally log 12–15 and 32–35 as `possible` tier only, and cite the ReadMe directly in 07.
3. **Reconcile the GOES crop method with 02.** 07 §1.2 says "read only that window lazily with xarray" and "~5% of the disk". 02 says the whole NetCDF is downloaded, then cropped in memory, and that Argentina is "<10%". Choose one. Either state the exact method for partial reads (e.g. `s3fs` + `h5netcdf` with HTTP range requests, and whether the ABI files are internally chunked) or say "download the full 1.9 MB/23 MB file, then crop". Use one coverage percentage in both files, ideally from computing the actual row/column window.
4. **Oracle over-limit behaviour (§2.1 C).** Open [S33] and confirm or remove "disabled and then deleted after 30 days". Add InfoQ's points: instances are halted until resized, and Pay-As-You-Go accounts reportedly keep 4 OCPU / 24 GB (unconfirmed by Oracle).
5. **Alert volume.** Use the FIRMS South America 24 h CSV ([S14]) or the FIRMS area API for Argentina on 2–3 peak-season days (e.g. Aug–Sep in the north, or Jan–Feb in Patagonia; see 08). Report how many NOAA-20/21 detections and clusters per day to expect. Check the §1.4 throttling and the Telegram limits (1 msg/s per chat) against that number. Add a daily-digest fallback if counts are in the hundreds.
6. **SNS push cost (§1.1, gap 1).** Estimate objects per day in `noaa-goes19` by listing one hour across all top-level prefixes (no account needed). Compare that with the SQS free tier of 1M requests/month, counting that each message costs at least a receive and a delete.
7. **GitHub Actions 60-day auto-disable (§2.1 B).** Check in GitHub Docs whether commits pushed by the workflow itself (git scraping via `GITHUB_TOKEN`) count as "repository activity". If they do, the risk disappears for the recommended setup. If not, give the fix.
8. **GCP Cloud Scheduler pricing (gap 6).** Open `https://cloud.google.com/scheduler/pricing` and record the number of free jobs per billing account.
9. **E-mail alerting (§1.5).** W7 lists e-mail as an option. Add one free route with its limits (e.g. Gmail SMTP with an app password, or a free transactional-mail tier), or explicitly drop e-mail with a reason.
10. **§3 GOES latency inference.** "Argentina is scanned during the later part of each full-disk scan" is INFERRED. Cite the ABI scan pattern (north-to-south swaths; NESDIS ABI scan-mode page, 02's source [2]) or the PUG timing.


## Contradictions between 02 and 07

1. **Sources still active:** 02 correctly says S-NPP ended (2 Nov 2026) and Terra ended (1 Dec 2026). 07 §1.1, §3 and the §4.2 diagram still treat S-NPP and Terra MODIS as live inputs.
2. **GOES fire classes:** 02 §2.2 and §6 say keep codes 10, 11, 30, 31 (NOAA guidance). 07 §1.3 says keep the high/medium-confidence classes (codes 13/14).
3. **GOES crop method:** 02 §2.2 says download the whole file, then crop in memory, with Argentina "<10%" of the disk. 07 §1.2 says read the window lazily, with Argentina "~5%" of the disk.
4. **FIRMS NRT "≤3 h":** 02 cites it as fact [29, 36]. 07 §3 and gap 3 call it unverified. Align both on one source and one confidence label.
5. **Landsat latency:** 02 §5 says "hours (not verified)". 07 §3 cites USGS 4–6 h [S22].


---

# Judge round 1: W3 and W4

Judge date: 2026-12-10. Judge wrote none of the reviewed work.

## 03_methods_classical.md

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | Every W3 bullet is answered (MODIS C6, VIIRS 375 m, ABI FDC/WFABBA, BTD, cloud masks, false alarms, FRP, minimum fire size, temporal methods). Gaps: SLSTR thresholds, Giglio 2003 background/desert tests, and no number for the minimum detectable fire over Argentina itself. |
| Technical depth | 5 | Band numbers, thresholds, window sizes, mask codes and confidence formulas are given in tables a Phase 2 session can code from. |
| Evidence | 4 | Almost all claims cite primary sources (papers, ATBDs, user guides). The ABI ATBD used is v2.7 (2020), with no check for a newer revision. Several key sources are PDFs that are hard to re-verify. |
| Accuracy | 4 | No FAIL. Six checks OK, one PARTIAL (minor). Four key sources, including the ABI ATBD that Section 4 and Section 9 rely on, were UNREACHABLE for this judge, so the ABI thresholds remain unverified. |
| Actionability | 4 | Section 9 gives a sensible beginner path ("consume FDC first, home-made detector second") and a step-by-step v1/v2 design. It does not size the data volume or RAM for the Argentina crop, and it does not say how to tune thresholds without labels. |
| Honesty | 5 | INFERRED calculations and recommendations are clearly labelled. Unretrieved sources are listed as gaps (Section 10) rather than guessed. |
| **Average** | **4.33** | |

### Source checks

| # | Claim in file | Source | Verdict | Note |
|---|---|---|---|---|
| 1 | MODIS C6 contextual tests: ΔT > ΔT̄+3.5δ, ΔT > ΔT̄+6 K, T4 > T̄4+3δ4, T11 > T̄11+δ11−4 K, δ′4 > 5 K; absolute test 360 K / 320 K; day/night decision rules | [1] Giglio 2016 (checked via PMC6110110, since the earthdata link returned 403) | OK | Exact match, including the decision logic. |
| 2 | Dynamic thresholds: 301×30 window, +5 K, clamps 300–330 K and 10–35 K, fallback below 2,000 pixels | [1] | OK | Exact match. |
| 3 | Forest-clearing test (3.7δ11, ρ̄0.86 > 0.28, T4 < 325 K); glint thresholds (2°, 10°, 15°); commission 1.2% vs 2.4% (C5), none at night; omission 86%, <10% at ≥140 ASTER pixels, ~5% plateau; a = 3.0×10⁻⁹ | [1] | OK | All match. The omission plateau is at ">~250 ASTER fire pixels" (the file omits that number, but this is not an error). |
| 4 | GOES-19 FDC operational since 7 Apr 2025; codes 10, 11, 30, 31 recommended for the lowest false-alarm tolerance; "false alarms can still occur"; 10-min full disk | [8] Earth Engine GOES-19 FDCF | OK | Exact match. |
| 5 | Xie 2018 STCM: residual > 8 K (4 K night) or T7 > 320 K (300 K); absolute T7 > 340 K (320 K); Otsu; window 5×5–11×11; 5-slot temporal correction; DTCs from the previous month; ~73% omission < 30 MW | [18] MDPI | PARTIAL (minor) | All numbers match. The paper's absolute test also has a second branch (T7 > 320 K with residual > 15 K, or 300 K with > 8 K at night) that the file leaves out. |
| 6 | NGFS covers "the United States and partial coverage of surrounding countries", GOES-16 and GOES-19, experimental, "spatial and temporal metrics" | [10] CIMSS NGFS | OK | Matches. Supports "not a source for Argentina". |
| 7 | Planck table (Section 1.3), 2,200× / 18× ratios, view zenith ~44° at Buenos Aires and ~57° at 50°S 70°W (INFERRED) | Judge recalculation | OK | All five table rows and both ratios reproduce to 0.1 K. The view-zenith geometry also reproduces (44.0° and 57.5°). |
| 8 | ABI minimum fire ~0.004 km² at 800 K at the sub-satellite point; band-7 saturation ~412 K; 12 h ±1 pixel temporal filter; block-out angles; cloud codes 200–245 | [7] ABI FDC ATBD v2.7 | UNREACHABLE | The PDF came back as compressed binary. The alternate route (STAR GOES-R product page) confirms only "bands 7 and 14 required" and the Dozier method. A web search found "0.004 km²" only as a Beta-stage fill value for fire *area*, not as a detection limit, so the 800 K claim needs re-checking against the ATBD text. |
| 9 | MODIS fire mask 0–9, confidence classes, MCD14ML type 2 = "≥16 detection days/year or urban", ~1000/100/50 m² minimum fire sizes | [2] MOD14 C6.1 user guide | UNREACHABLE | The PDF was not parseable. The ≥16-days rule could not be confirmed. |
| 10 | FRP MIR method ±12% for 665–1365 K; 0.368 ± 0.015 kg/MJ; 14 ± 3% radiated | [11] Wooster 2005 | UNREACHABLE | The PDF was not parseable and the NASA abstract mirror would not resolve. A search snippet confirms 14 ± 3% only. |
| 11 | VIIRS C2 fire mask codes, 3×/17× ratios, May 2025 type fix | [5] VIIRS C2 user guide v1.2 | UNREACHABLE | HTTP 403. |

No FAIL found. Outdated as of Dec 2026: the file calls MODIS the "reference design" (fine) but never mentions that the Terra and Aqua missions are ending (orbits drifting, end of science operations expected around 2026–2027). The file should say MODIS-based fire products are winding down and VIIRS is the continuity sensor.

### Revision instructions (priority order)

1. **Re-verify the ABI minimum detectable fire (Section 0 item 6, Section 1.3, Section 6.1).** Quote the exact ATBD sentence for "0.004 km² at 800 K" with a page number. A web search turns up 0.004 km² mainly as the Beta-product minimum *fire-area fill value*, which is a different thing. If the ATBD sentence can't be found, replace the number with a sourced one, for example from a GOES-16/17 FDC validation paper.
2. **Add a sourced minimum detectable fire / FRP for GOES-East over Argentina.** The INFERRED view zenith (44–57°) is correct, but the pixel area and minimum FRP at those angles are missing. Cite a GOES-16 FDC validation study over South America (for example GOES-16 FDC vs VIIRS 375 m in Brazil, the Pantanal or Argentina), or at least the ABI pixel-area-vs-latitude figure. This is the most decision-relevant number for the project.
3. **Add evidence on FDC performance in South America.** Report detection rate, commission and latency vs VIIRS from a published study. Today Section 4 has only US examples (Topaz Solar Farm, the 2019 update).
4. **Check whether ABI FDC ATBD v2.7 (Nov 2020) is still the latest.** Search the NOAA STAR GOES-R documentation for a 2022–2026 revision (for example for GOES-18/19 or algorithm version 2.x/3.x) and state the result with an access date. Also resolve the open gap "FDC vs NGFS status".
5. **Section 2.3 / Section 5, MCD14ML type 2 rule (≥16 detection days/year).** Add the exact quote and page of [2], because Section 9 step 6 reuses this rule as a design parameter. Also say explicitly (INFERRED) that a rule tuned for 1 km MODIS at ~4 looks/day does not transfer one-to-one to 2 km ABI at 144 looks/day, and propose an ABI-specific starting value.
6. **Section 8, Xie 2018 row.** Add the second branch of the absolute-fire test (T7 > 320 K and residual > 15 K by day; 300 K and 8 K at night).
7. **Add a currency note on MODIS end of life.** Terra and Aqua are drifting and near end of mission as of 2026. Cite NASA, and state that VIIRS (S-NPP, NOAA-20, NOAA-21) is the continuity source, so a classical baseline should not depend on MOD14.
8. **Section 9, add practical sizing for the beginner.** Give the size of one ABI band 7 + band 14 full-disk file, the size of the Argentina crop in pixels and MB, and confirm it fits in 8 GB RAM. Also give a concrete tuning procedure for the contextual constants, for example a grid search against FDC codes 10–13/30–33 and VIIRS 375 m matches over N days, with a link to 05_datasets.md.
9. **Fill or explicitly close the gaps.** The gaps are Giglio 2003 background-fire exclusion thresholds (try the UMD MODIS fire site or the ATBD [3] Section 3.3, which reproduces them) and the SLSTR thresholds (try the Sentinel-3 SLSTR FRP ATBD on sentinels.copernicus.eu). If they stay unreachable, mark them "not needed for MVP" so Phase 2 does not wait on them.


## 04_methods_ml.md

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | All five W4 topics are covered: active fire, geostationary early detection, smoke from satellites and cameras, burned area, and spread. Three surveys are included, and the per-paper fields (task, architecture, labels, metrics, code, compute) are mostly filled in. Missing: ML used as a false-alarm filter on top of operational hotspot products (the most MVP-relevant use), and two 2025–26 geostationary DL papers that were blocked and then dropped. |
| Technical depth | 4 | Features, label rules, architectures, parameter counts and GPUs are given for the key papers. For the #1 candidate it lacks the VIIRS–ABI time-matching window, the class-imbalance handling and the learning rate, and it gives no size estimate for a full-disk Argentina feature table. |
| Evidence | 4 | Sources are primary, and most were read in full via arXiv, PMC or MDPI. But the top recommendation rests on two Oct 2026 arXiv preprints by the same group (flagged as such). Several rows are "abstract only". |
| Accuracy | 4 | No material FAIL in 8 checks. There are minor errors: the MTG U-Net++ encoder is SE-ResNet, not SE-ResNeXt; "single-pixel fires" really means k = 1 VIIRS detections; and the GOES training/test regions overlap (Texas and Georgia appear in both), which the summary hides. |
| Actionability | 4 | It answers "is classic ML a stepping stone?" with evidence and gives a ranked, constraint-aware path (CatBoost on the laptop CPU, U-Net on a Kaggle T4). Missing: how to adapt the CONUS-only repo to full-disk Argentina, and the RAM/disk cost of doing so. |
| Honesty | 5 | Preprints, abstract-only rows, blocked papers, inferences and label circularity are all clearly flagged. |
| **Average** | **4.17** | |

### Source checks

| # | Claim in file | Source | Verdict | Note |
|---|---|---|---|---|
| 1 | G1: CatBoost 500 iterations / depth 8; 102 features; VNP14IMG labels with ≥2 points and FI > 0; 65,877 vs 1,317,540 pixels; F1 +0.16–0.38 over FDC; night F1 0.17–0.69 vs 0.01–0.1; 26/51 events earlier; CONUS/PACUS; code + Zenodo | [S11] arXiv 2610.01994v1 | PARTIAL | All numbers confirmed. Two issues. (a) Training used FL, AL, MS, LA, OK, Chihuahua, Durango **plus Texas and Georgia**, so 2 of the 5 "test regions" were also training regions. Only CA–OR, AZ–UT and BC are out-of-region. (b) Precision 0.81–0.88 is quoted for 3 regions only. "26 of 51" holds for the FDC processed+saturated categories; it is 23 when "high" is included. |
| 2 | G2: MTG FCI 4 bands; CatBoost 30 features vs MAnet (MiT) vs U-Net++ (**SE-ResNeXt**); F1 0.56–0.61 vs 0.25 / 0.38; 2 km CatBoost holds up; single-pixel DP 0.33–0.39 vs 0.05–0.18; lead 33 / ~60 min; i7-10700 / 64 GB / RTX 2080 SUPER 8 GB | [S13] arXiv 2610.05154v1 | PARTIAL (minor FAIL) | The U-Net++ encoder is **SE-ResNet**. "Single-pixel fires" is really k = 1 VIIRS detection per MTG pixel. Lead times are vs FIR only; vs FRP-PIXEL they are 45 / 65–70 min. FI is a CatBoost feature but not a DL input. The abstract's "up to 260 min earlier" is inconsistent within the paper itself (the file sensibly does not repeat it). |
| 3 | A1: U-Net-Light 2.16 M params, U-Net 10c 34.5 M; 146,214 patches / 8,194 scenes; manual set 9,044 / 13; P 87.2 R 92.4 F1 89.7; rules 78.1 / 85.2 / 74.7; Titan Xp, 64 GB; 25–37 ms/patch | [S1] ar5iv 2101.03409 | OK | All match. |
| 4 | G5: RF 100 trees / depth 20; 19 features; 1,564 / 2,715 px; train 2016–19, test 2020–21; P 86.1 R 92.7 F1 89.3; context-only 88.3; bands-only 37.8; 108/109 within 60 min, mean 18 min; Jang 2019 F1 0.52 | [S15] Maeda & Tonooka (PMC gave a bot check; read via MDPI) | OK | All match. The paper says "layers", not depth. |
| 5 | A4: 2,148 chips, 25 CA fires, B12-B11-B8A 512², seed rule B12 ≥ 0.35 and B12/B8A ≥ 4, ResNet-34 U-Net, IoU 0.837 P 0.897 R 0.926, 89.7% on 233 chips, Kaggle T4 40 epochs batch 8, CC BY 4.0 / MIT | [S3] PMC13720251 | OK | Matches. Detail omitted: region growing is limited to B12 ≥ 0.25 and ratio ≥ 2, two steps, then a sieve. |
| 6 | B4: Prithvi burn-scar IoU 73.6 / 71.0 / 72.3; ~804 scenes; batch 4, 50 epochs; comparable with ~¼ of labels | [S32] arXiv 2310.18660v2 | OK | IoUs exact. The paper says 805 scenes. The ¼-label claim is shown only in a figure. |
| 7 | B3: CaBuAr 340 fires; U-Net F1 0.707 / IoU 0.583; NBR2 + Otsu F1 0.226; pre-fire image did not help; V100 32 GB | [S36] arXiv 2401.11519v1 | OK | All match. Note the index F1 has a very large SD (±0.269). |
| 8 | GOES repo has a pre-trained CatBoost model, needs CONUS MCMI + ACM, licence not shown | [S12] GitHub | OK | Matches. ACM is optional (accuracy drops without it). |

Outdated as of Dec 2026: nothing found to be outdated. The file correctly treats GOES-19 era data and 2026 work. Note for the user that Papers with Code (named in the W4 search list) was shut down in 2025. The file silently didn't use it, but it should say so.

### Revision instructions (priority order)

1. **Qualify the headline "CatBoost beats FDC by F1 0.16–0.38" (Section 0, Section 3.1 G1, Section 7.1, Section 8.3).** Add two facts. (a) The score is measured against VIIRS labels, and the model was *trained* to reproduce VIIRS, while FDC was not. Part of the gap is therefore label agreement, not real-fire skill (this is the circularity the file itself names in Section 9). (b) Texas and Georgia were in both training and test, so the only truly out-of-region tests are CA–OR, AZ–UT and BC. Report the F1 gain for those three separately.
2. **Add a section on ML as a false-alarm filter for operational hotspots** (FIRMS / GOES FDC → classifier → keep or drop). This is the cheapest ML step for MVP v1 ("consume FDC, alert on Telegram"). Today only Jang 2019 [S18] touches it. Search 2019–2026 for "false alarm" + "active fire" + "random forest/XGBoost" on MODIS, VIIRS or GOES FDC, and record labels, features and gains.
3. **Make the #1 candidate concrete for Argentina (Section 8.3 item 1).** State (a) which ABI product replaces CONUS MCMIPC: full-disk MCMIPF (10-min) or CMIPF per band; (b) the VIIRS–ABI time-matching window used by G1 (and by G2: ±3 min); (c) the CatBoost learning rate and class-weighting / 1:20 sampling; (d) an estimate of rows, features and GB for one Argentine fire season on full disk, and whether that fits in 8 GB RAM, or needs chunking or Kaggle CPU sessions.
4. **Fix the G2 details:** U-Net++ uses an SE-ResNet encoder. "Single-pixel fires" means k = 1 VIIRS detection per FCI pixel. Lead times of 33 / ~60 min are vs FIR, and 45 / 65–70 min vs FRP-PIXEL. FI is not a DL input.
5. **Recover the two dropped 2025–26 geostationary DL papers** (Himawari multi-scale spatio-temporal, JAG 2025; dynamic context-adaptive fusion, RSE 2026). Try author or institutional repositories, arXiv versions, or the Google Scholar "All versions" links, and add them to the G table. The geostationary section is the one that matters most for the MVP and has the fewest peer-reviewed DL entries.
6. **Verify the Kang 2022 [S16] numbers and the "CNN beats operational products" claim in Section 0.** Section 0 cites [S16] as evidence that CNNs beat operational threshold products, but G4 only reports RF vs CNN, from the abstract. Either find the comparison with the operational Himawari product in an open copy, or remove [S16] from that sentence.
7. **Add a short paragraph on domain transfer to Argentina from the literature.** Look for papers that train a fire or burned-area model in one region and test it in another, especially in South America (MapBiomas Fogo regional models [S37], the Vanunu BC test [S11], TS-SatFire generalization). Say what accuracy drop to expect. Today this is only asserted ("must be retrained").
8. **Add one line per ranked candidate on the time cost for a beginner** (rough sessions and hours). Also state explicitly whether each one needs Colab/Kaggle GPU quota or only CPU. Candidates 2–5 currently say "Colab/Kaggle" without a quota check against 06/07.
9. **Minor fixes:** the Prithvi dataset has 805 scenes (Section 5, B4). Add the A4 region-growing limits. Note in Section 1 that Papers with Code is no longer available (shut down 2025), since the prompt lists it as a search venue.



---

# Judge round 1: W5 (05_datasets.md) and W6 (06_open_source.md)

Judge date: 2026-12-10.

## 05_datasets.md

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | Answers all W5 questions (datasets, own labels, metrics, matching, FP/day, latency). Gaps: no Brazil reference data (MapBiomas Fogo Brazil, INPE burned area), although Brazil is a candidate training region and GOES-19 covers it. A few rows lack license or size (TS-SatFire, SmokeViz, Next Day Wildfire Spread, Mesogeos). |
| Technical depth | 4 | Concrete recipe (±5 min, 3×3, FI>0, 1:20, VZA ≥ 19°) and a numeric evaluation protocol. Missing: Full Disk scan timing over Argentina, label-building data volumes, and an inconsistency between the 5 km radius and the 3×3 window (see instructions 2 and 3). |
| Evidence | 4 | Nearly every claim is cited, mostly to primary sources (Zenodo, arXiv, MDPI, NOAA, FIRMS). Weak spots: VIIRS confidence definitions cite the GEE catalog copy rather than the VIIRS user guide. MapBiomas "30 m, monthly" relies on a news article [S39]. Hall et al. 2023 and Fusioka 2024 were not read. |
| Accuracy | 4 | 10 sources checked: 7 OK, 3 PARTIAL, 0 FAIL. The PARTIALs are misreadings that change what the user would do (training-data availability) or sit at the edge of the text (abstract vs body numbers). |
| Actionability | 4 | The ranking table and the MVP protocol are directly usable. Missing: how much GOES/VIIRS data one season of labels needs and whether it fits 8 GB RAM / 143 GB disk. Pereira and TS-SatFire "use Colab" advice has no size of a practical subset. |
| Honesty | 5 | FACT/INFERENCE/RECOMMENDATION labels are used consistently. Unread pages and unverified datasets are flagged (Fusioka, Hall et al., 403s), and gaps are listed in Section 6. |
| **Average** | **4.17** | |

### Source checks

| # | Claim in file | Source | Verdict | Note |
|---|---|---|---|---|
| 1 | S-NPP data to users ended 2026-11-02 15:40 UTC, permanently | [S48] NOAA NESDIS Update #4 | OK | Page says outage "Permanent". It also says S-NPP is being lowered for reentry around 2026-12-12. |
| 2 | Sen2Fire: 2,466 patches, 6.3 GB zip, CC BY 4.0, MOD14A1 labels | [S3] Zenodo 10881058 | OK | Split is 1,458/504/504 (not in file; worth adding). |
| 3 | Pereira Landsat-8: CC BY 4.0, Google Drive + gdown, "too many users" warning, 3 algorithms, manual subset | [S1] GitHub pereira-gha/activefire | OK | The README does not give the >150k / >200 GB figures; those come from [S2] (not re-checked). The CC BY 4.0 statement covers the "work"; no separate code license. |
| 4 | California S2 set: 2,148 pairs, 937 MB, CC BY 4.0, SWIR rule + growth, 233 hand-checked test chips, 18/3/4 split by fire | [S6] Zenodo 22713948 | OK | Zenodo calls the rule a "modified HOTMAP" SWIR rule on B12 and B12/B8A. |
| 5 | VIIRS confidence classes; nighttime low-confidence pixels only in 11°E–110°W, 7°N–55°S (SAMA); removed from FIRMS NRT | [S44] GEE catalog | OK | Matches word for word. |
| 6 | MapBiomas Argentina Fuego Col. 1: 1999–2025, ~1.01 M fires, CC BY 4.0, platform + GEE download, logistic regression → SNIC → BART | [S38] MapBiomas page | OK | The page gives no resolution and no launch date. "30 m" and "2026-12-11 launch" rest on the news article [S39] only. Accuracy is on a separate page (correctly flagged as a gap). |
| 7 | FDC false alarms 26–36% without buffer → 7–15% with 3×3. ~12% misaligned. ±5 min. 1/cos(VZA). Bow-tie at VZA ≥ 19°. Smaller window recommended over 7×7 | [S12] MDPI Remote Sens. 18(6):906 | PARTIAL | All match the abstract. But the body (Sect. 3.2) gives about 21–26% for the no-buffer case, so the paper disagrees with itself. The paper also notes that 7×7 gives the highest P/R/F1. |
| 8 | Vanunu et al. arXiv: 65,877 / 1,317,540 pixels, 4,330 images, ±2.5 min, ≥2 VIIRS + FI>0, 500/image at 1:20, 51 fires (26 vs 6), −8/+2 h, 10 km WFIGS buffer | [S9] arXiv 2610.01994 | OK | All numbers match. The 26/6 result is the first analysis (processed + saturated FDC). With "high" added it is 23/9; the file should say so. |
| 9 | Vanunu: training pixels only "available on request". FDC night recall ≈ 0.03 | [S9], [S10] Zenodo 19047285 | PARTIAL | The data statement says primary data are "openly available in Zenodo" and only *additional* data are on request. Yet the Zenodo record holds only the model (2.2 MB: .pkl, feature_importances.csv, accuracy.png) and states no license. Night recall 0.03 appears only in the abstract; Sect. 4.2 says 0 or almost 0. |
| 10 | INPE 10-min CSVs (`lat,lon,satelite,data`) with GOES-19 detections, ~3 days kept; FIRMS archive dates (S-NPP to 2026-11-02, NOAA-21 from 2023-03-01), ~5-month NRT→SP lag | [S50] INPE listing + sample CSV; [S47] FIRMS download page | PARTIAL / OK | INPE: header confirmed, and a sampled file (2026-12-09 18:00) has only GOES-19 rows. About 3.5 days of files are kept. NOAA-20 rows were not seen in my sample (one file only). FIRMS: all dates and the 5-month lag match. The page also says archive data must be older than 7 days (not in file). |

### Revision instructions (priority order)

1. **Fix the Vanunu training-data statement (Key finding 1, Sect. 2.1 row, Sect. 2.5).** The paper's data statement says primary data are "openly available in Zenodo", but Zenodo 19047285 holds only the model, feature importances and one PNG. State both facts. Check the GitHub repo [S11] for any data link. Also say that the Zenodo record has no license, so reusing the .pkl model is legally unclear.
2. **Add Full Disk scan timing to the recipe (Sect. 4.2, step 1).** A Full Disk scan takes about 10 min, north to south. Argentina (and especially Patagonia) is scanned several minutes after the file's start time. A ±5 min window applied to the file *start* time can therefore be badly off. Cite the ABI scan-mode documentation, give the approximate offset for Argentine latitudes, and say whether to use per-row scan time or an adjusted reference time. Check whether Vanunu et al. [S11] use start time with CONUS (5-min scan), and explain why that does not carry over directly.
3. **Fix the spatial-tolerance inconsistency in Sect. 5.5.** The pixel-level tolerance is 3×3 ABI pixels "≈6–12 km over Argentina". The event match radius is 5 km, justified as "≈ 3×3 ABI pixels at mid-latitude". In Patagonia a 5 km radius is less than one ABI pixel (pixels there are about 4 km or more). Either give a latitude-dependent radius (e.g. 1.5 × local ABI pixel size) or justify 5 km separately. Also give the actual ABI pixel size at 25°S, 35°S and 50°S from GOES-19 at 75.2°W, with a citation.
4. **Add Brazil reference data, since Brazil is a candidate training region in W8 and is under GOES-19.** Cover at least MapBiomas Fogo (Brazil) collection (years, resolution, monthly maps, license, GEE asset) and INPE burned-area products (AQ1km / AQ30m) if still published. Give size, license and link like the other rows. Say whether a Brazil GOES-19 + VIIRS label set would transfer better to Argentina than a US one.
5. **Give label-building data volumes and laptop feasibility (Sect. 4.2).** Estimate the size of one GOES-19 Full Disk L1b/MCMI file for the bands needed (3.9 µm band 7, 11.2 µm band 14, plus the cloud mask). Estimate the count of frames within ±5 min of NOAA-20/21 overpasses over Argentina per season, and the total GB. Say whether subsetting to the AOI on the fly (download → crop → delete) keeps it under 8 GB RAM and the 143 GB disk, or whether this step should run in Colab/Kaggle. Cite the AWS `noaa-goes19` bucket or 02_data_sources.md for file sizes.
6. **Qualify two numbers taken only from abstracts.** (a) The FDC no-buffer false-alarm rate: the abstract says 26–36%, the body (Sect. 3.2) says about 21–26%. Report both or pick the body figure and explain. (b) FDC night recall "≈ 0.03" is the abstract figure; Sect. 4.2 says 0 or almost 0. Also state that the 26-vs-6 result is the processed + saturated FDC comparison, and that it becomes 23 vs 9 when the "high" category is included. Sect. 5.5 recommends both baselines, so this matters.
7. **Fill missing license and size cells.** TS-SatFire dataset license (check the Kaggle page from a browser, or the repo). SmokeViz license (check the NOAA GSL bucket README or the paper). Next Day Wildfire Spread size and license (Kaggle page). Mesogeos size. For Pereira, cite the >150k / >200 GB figure to [S2] explicitly and give the size of the smallest usable region zip or the manual-annotation subset, so the user knows what fits on the laptop.
8. **Back the MapBiomas "30 m" and "monthly" claims with a primary source.** Use the ATBD PDF linked from [S38] (or the platform), not only the news article [S39]. After the 2026-12-11 launch, open the "Análisis de precisión" page and add overall accuracy and omission/commission figures.
9. **Cite the VIIRS active-fire user guide or the Schroeder et al. 2014 paper** for the confidence classes, not only the GEE catalog copy. Try the LAADS/NASA Earthdata PDF mirror, or the VIIRS 375 m ATBD on another host, since earthdata.nasa.gov returned 403.
10. **Add the FIRMS archive "data must be older than 7 days" rule** [S47] to Sect. 4.1. It decides when a test window can be scored with archive (SP/NRT) data rather than the NRT API.
11. **Either verify or drop Fusioka et al. (JSTARS 2024).** Try the IEEE Xplore abstract page or the authors' GitHub (the same group as Pereira, so check the pereira-gha / UTFPR repos) for a data release.
12. **Add a note on SAMA nighttime filtering for NOAA-20/21.** The SAMA statement [S44] is from the S-NPP catalog page. Confirm that the same rule (low-confidence nighttime only in SAMA, removed from NRT) applies to VJ114IMG/VJ214IMG, citing the NOAA-20 or NOAA-21 catalog page.

## 06_open_source.md

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | Covers every library named in W6 with release, last push, license, Python version and Windows wheels. Lists complete projects and answers "Python, R or other" directly. Gaps: the CatBoost row is incomplete ("not checked" for license and push), although CatBoost is the model of the closest published recipe. The Vanunu GitHub repo is missing from §5 entirely. |
| Technical depth | 4 | Specific versions, wheel tags, a staged uv dependency plan and a stack per milestone. Missing: Colab/Kaggle Python version compatibility with the pinned 3.13 stack, and the exact goes2go call that selects GOES-19. |
| Evidence | 4 | Uses primary metadata (PyPI JSON, GitHub API) and official docs throughout. The method is clearly stated. One "FACT" (the goes2go EAST mapping) was drawn from reading code without tracing the logic. |
| Accuracy | 3 | 9 claims checked: 6 OK, 1 PARTIAL, 2 FAIL. Both FAILs are material: the goes2go "EAST" alias resolves to GOES-16, not GOES-19, and "no code found" for Vanunu et al. is wrong (a public repo with a pretrained CatBoost model exists, and 05 cites it). |
| Actionability | 4 | Very usable for a Windows beginner: uv + Python 3.13, no standalone GDAL, data outside OneDrive, GitHub Actions cron limits. The goes2go error would send v2 ingest to a retired satellite's bucket without warning. |
| Honesty | 4 | FACT/INFERRED/RECOMMENDATION labels are used well, and untested installs and license conflicts are flagged. But the EAST→GOES-19 mapping is labelled FACT when it is wrong, and the "not found" claim for Vanunu code was not cross-checked against 05. |
| **Average** | **3.83** | |

### Source checks

| # | Claim in file | Source | Verdict | Note |
|---|---|---|---|---|
| 1 | satpy 0.60.0 (2026-03-04), Python ≥3.11. PyPI says GPLv3, repo LICENSE says Apache-2.0. ~1,221 stars, pushed 2026-12-09 | [3] PyPI JSON, [4]/[G] GitHub API | OK | PyPI: license "GPLv3", classifier GPLv3+. GitHub API: Apache-2.0, pushed 2026-12-09, 1,222 stars. The conflict is real and correctly reported. |
| 2 | rioxarray 0.25.2 (2026-12-01), requires Python ≥3.13, repo moved to `vylor/rioxarray`, Apache-2.0 | [P] PyPI JSON | OK | All confirmed (license_expression Apache-2.0, project URL vylor/rioxarray). |
| 3 | "goes2go's code maps `"EAST"` to `noaa-goes19`" [8] | [8] goes2go `data.py` (raw source, downloaded and read) | **FAIL** | `_satellite` lists "EAST" for both noaa-goes16 and noaa-goes19. In `_check_param_inputs` the loop is `for key, aliases in _satellite.items(): if satellite in aliases: satellite = key`, with no break. The first match rewrites `satellite` to "noaa-goes16", so the later entries never match. **`satellite="east"` returns the GOES-16 bucket** (GOES-16 is no longer operational East), and "WEST" returns GOES-17. Use `satellite=19` / `"G19"` / `"noaa-goes19"`. |
| 4 | GitHub Actions schedule: minimum 5 min, delays at high load (top of hour), default branch only, auto-disabled after 60 days without activity in public repos | [37] GitHub Docs | OK | All quoted text matches. |
| 5 | Vanunu et al.: CatBoost on GOES ABI pixels with >300,000 VIIRS detections, F1 0.16–0.38 above FDC | [54] arXiv abs 2610.01994 | OK | Both figures are in the abstract. |
| 6 | "That paper does not link code" / "Code for recent GOES deep-learning papers, e.g. … Vanunu et al. 2026 (CatBoost) … No repository links found" | [54]; checked against github.com/asafvanunu/GOES_wildfire_detection and Zenodo 19047285 | **FAIL** | The arXiv abstract page has no link, but a public repo exists with `src/`, `notebook/`, `model/` (pretrained CatBoost), `requirements.txt` and `environment.yml`. A Zenodo model record exists too, and the paper's HTML data statement points to Zenodo. 05_datasets.md cites both, so the files contradict each other. Repo license not shown (a LICENSE is named in the README tree but not present in the file listing). |
| 7 | torch 2.15.0 (2026-10-28), Python ≥3.11, compound BSD-style license, CPU wheels cp311–cp315 | [P] PyPI JSON | PARTIAL | Version, ≥3.11 and compound license_expression (Apache-2.0 AND … BSD-3-Clause … MIT …) confirmed. Release date and wheel tags were not in the part of the JSON I could read. The file says "BSD-style" while the expression leads with Apache-2.0; "compound expression" is accurate. |
| 8 | pereira-gha/activefire: CC-BY-4.0, Google Drive + gdown, download-limit warning, three classical algorithms, manual subset | [46] GitHub README | OK | Confirmed (same page checked for 05). |
| 9 | Sen2Fire on Zenodo: 2,466 patches, 6.3 GB, 16 kB `Baseline_code.zip`, CC BY 4.0 | [53] Zenodo 10881058 | OK | Confirmed. |

### Revision instructions (priority order)

1. **Correct the goes2go GOES-19 claim (§1 "How the data-access libraries fit" and the goes2go caveat).** In `data.py` the alias loop has no `break` and reassigns `satellite`. So `satellite="EAST"` resolves to `noaa-goes16` and `"WEST"` to `noaa-goes17` (both no longer the operational satellites). Tell Phase 2 to always pass `satellite=19` (or `"G19"` / `"noaa-goes19"`), never `"east"`. Note that this may be a bug worth reporting upstream. Add it to the "Phase 2 smoke test": list the latest `ABI-L2-FDCF` file for `satellite=19` and confirm the bucket name.
2. **Add the Vanunu et al. code to §5 and remove "No repository links found" for it (§3 findings, §5 gaps, "Biggest gaps").** Give a row for github.com/asafvanunu/GOES_wildfire_detection: contents (pretrained CatBoost model, src, notebook, requirements.txt, environment.yml, example GOES-18 MCMI/ACM data), last commit date (GitHub API), license status (none found: say what that means for reuse), and the Zenodo model 19047285 (2.2 MB, no license). Say how it fits v2b: a reference implementation of the per-pixel GOES model. Align with 05_datasets.md.
3. **Check that the pinned Python 3.13 stack runs on Colab and Kaggle** (current default Python versions as of Dec 2026, from their release notes or `!python --version` documentation). rioxarray 0.25.2 needs ≥3.13. If Colab or Kaggle is on 3.12, the plan to "commit uv.lock so … Colab install the same versions" breaks. Give the workaround (uv-managed Python 3.13 on Colab, or pin rioxarray <0.25 for the cloud group).
4. **Complete the CatBoost row.** Add license (GitHub API for catboost/catboost), last push, stars and Python requirement, and say whether it is preferred over LightGBM for v2b given that the reference GOES study used it.
5. **Verify the torch wheel claim.** On https://pypi.org/project/torch/2.15.0/#files, confirm the 2026-10-28 date and that win_amd64 CPU wheels exist for cp313. State the wheel size, since §7 warns it is large, so the user can judge the 143 GB disk and download time. Change "BSD-style" to the actual license_expression (it starts with Apache-2.0).
6. **Check `nasa-wildfires` for "needs no API key" and its data source.** If it uses the FIRMS public 24h/48h/7d files rather than the MAP_KEY API, say so and give the latency and field differences from the area API (cross-reference 02). Confirm that its `south-america` region file includes NOAA-21, since S-NPP is gone.
7. **Add a minimal ABI fixed-grid → lat/lon note to §2 (pyproj row).** Give the projection parameters source (GOES-R PUG or the `goes_imager_projection` variable). Name the library function that does it (e.g. satpy `area` or pyproj with `+proj=geos +sweep=x`). This is the first GIS step a beginner will hit when rasterizing VIIRS onto the ABI grid (05 §4.2, step 3).
8. **Reconcile the python-telegram-bot license.** The file says PyPI is LGPL-3.0-only and GitHub detects GPL-3.0. Open the repo's LICENSE files (it ships LICENSE and LICENSE.lesser) and state the effective license in one line. Minor, but it currently sits under "uncertainties".
9. **Earth Engine row: add the current registration requirement.** Check whether noncommercial use still needs a Google Cloud project registered for noncommercial use and a quota tier ([20]). Give the steps for the user's setup checklist, since this is an account action the user must take.


---

# Round 1 judge: contradictions between files

Scope: research/01 to 08. This covers judge step 2 only: contradictions, naming and duplication. Other judges score each file.
Method: Grep comparison topic by topic, then reading the surrounding text. Four claims were checked on the web on 2026-12-10 (marked VERIFIED).

## Contradictions between files

| # | Topic | File A says | File B says | Resolution / evidence | Which file must change |
|---|---|---|---|---|---|
| C1 | **First data source / MVP v1 order** | **02** §0 item 1 and §6: start with FIRMS (VIIRS NOAA-20/21) and add GOES-19 FDCF "as the second source" ("Step 2 (same or next milestone)"). **06** §1 table and §8: "MVP v1: FIRMS → Telegram"; GOES FDC is "v2a". **07** §4.3: v0 = `firms_passthrough`, v1 = + `fdc_passthrough`. | **01** §7 row 1: "Milestone 1 can do the same [read GOES FDC from AWS]"; row 3: "Add VIIRS/MODIS from FIRMS later". **03** §9.0: "The simplest working system is to consume FDC". | This is a planning choice, not a fact. Three files (02, 06, 07) and the user's "simplest end-to-end first" goal favour FIRMS first, with GOES FDC right after. 01 and 03 put them the other way round. | 01 §7 and 03 §9.0: follow 02/06/07, or state the disagreement and the reason. |
| C2 | **Milestone numbering (v1/v2/v3) and what "v3" is** | **06** §8: v1 FIRMS; v2a GOES FDC; v2b own per-pixel model on GOES bands; **v3 = Landsat/Sentinel-2 segmentation**. §3 also says "Move to PyTorch + smp on Colab only for v3 (Landsat/Sentinel-2 segmentation)". | **07** §4.3 and the §4.2 diagram: v0 FIRMS; v1 + FDC; v2 + `classic_threshold`; **v3 = `rf_pixel`**. **04** §7.2: (a) product baseline, (b) CatBoost/RF, (c) temporal features, (d) CNN/GRU on GOES, (e) Landsat/S2 deep learning "in parallel". **03** §9.2/§9.3: "v1, single image" and "v2 temporal upgrade" of the threshold detector. | The same label means different things in different files. 06's v3 also conflicts with 02 §6, 03 §7 ("Landsat and Sentinel-2 revisit too rarely for alerting"), 04 §2.2 and 07 §3 conclusion 3. All of these say Landsat/S2 are for labels and validation, not for the alert path. | 06 §3 and §8, 07 §4.3, 03 §9: use one milestone scheme. Suggested: v0 FIRMS → v1 FDC → v2 classic threshold → v3 RF/CatBoost → v4 DL on GOES, with Landsat/S2 DL as an optional learning track (as in 04). |
| C3 | **Where the RF/CatBoost model trains** | **07** §1.3 item 4: `rf_pixel` is "trained in Colab/Kaggle"; §4.3 v3: "training in Colab/Kaggle". | **04** §7.2 item 3 and §8.2 row 1: "Yes, on the laptop"; tabular models "train on a laptop CPU". **06** §3 RECOMMENDATION and §8 row v2b: "Laptop training (CPU)". | 04 and 06 give the reason: 1–2 M rows × ~100 features ≈ 1 GB float32, which fits in 8 GB RAM. Colab is optional. | 07. |
| C4 | **Suomi-NPP end time** | **02** §0 item 2 and §3.1: delivery ended "2 November 2026, 13:00 UTC" [19]. | **05** §0 item 3: "2026-11-02 at 15:40 UTC" [S48]. | **VERIFIED (NOAA Update #4):** cessation "took effect today at 15:40 UTC". 13:00 UTC was the time planned in Update #2, which Updates #3 and #4 replaced. 05 is right. | 02: use 15:40 UTC and note that 13:00 UTC was the planned time. |
| C5 | **Number of live VIIRS satellites** | **02** §0 and §3.1, **05** §0, **06** §1 (nasa-wildfires note): S-NPP has ended; only NOAA-20 + NOAA-21 remain. | **07** §3 row "FIRMS VIIRS/MODIS NRT": "a few overpasses/day from **3 VIIRS satellites** + MODIS". §4.2 diagram node F: "VIIRS **SNPP**/N20/N21 + MODIS NRT". §1.1 lists `VIIRS_SNPP_NRT` with no note that it is dead. | 07 is out of date. | 07. |
| C6 | **FDC mask codes to alert on** | **02** §2.2 and §6: codes **10, 11, 30, 31** (NOAA's low-false-alarm set). **03** §4.3 and §9.0: the same, "optionally 13/33". | **07** §1.3 item 1: `fdc_passthrough` "keeps the **high/medium-confidence** fire classes" (codes 13/14 and 33/34). | 07 goes against both files and against the NOAA guidance they cite (02 [7], 03 [8]). Medium probability (14/34) is one of the noisiest classes. | 07: list the codes explicitly (10, 11, 30, 31; optionally 13, 33) and link 03 §4.3. |
| C7 | **Vanunu et al. GOES CatBoost: is the code public?** | **04** §3.1 G1, §8.2 and §8.3 #1: GitHub repo `asafvanunu/GOES_wildfire_detection` with a pre-trained model and inference code [S12]. **05** §2.1: code on GitHub, model on Zenodo [S10][S11]. | **06** §3 RECOMMENDATION: "That paper does not link code [54]". §5 gaps: "Vanunu et al. 2026 (CatBoost) ... No repository links found". "Biggest gaps": "No open source code found ... for recent GOES ML papers". | **VERIFIED:** the Zenodo record links the GitHub repo. 06 only checked the arXiv abstract, so 06 is wrong. | 06: add the repo to the §5 table and remove the three "no code" claims. |
| C8 | **Vanunu et al. GOES CatBoost: is the training data public?** | **04** §3.1 G1: "data on Zenodo 10.5281/zenodo.19047285". §8.2: "code + model + data public". | **05** §0 item 1 and §2.1: Zenodo holds "only the **model** (2.2 MB)"; the training pixels are "available on request". | **VERIFIED (Zenodo record):** 3 files totalling 2.2 MB (`catboost_model_...pkl`, `accuracy.png`, `feature_importances.csv`), no license stated, no training data. 05 is right. This matters because Phase 2 must build its own labels. | 04. |
| C9 | **Training region** | **08** §1.8: train on GOES-East over southern South America centred on Argentina. The US is "not the training region", only an optional external check. | **05** §2.3 WFIGS row: "**High for the US training region**". §2.5: "US latency reference (if the US is the training region)". **04** §7.2(b) and §8.3 #1: "over Argentina or a training region" and "the chosen training region and then Argentina (see W8)", which leaves the question open. | 08 owns this decision and backs it with a scoring table. 05 is written as if the US might be chosen. | 05: describe the US rows as an "optional external test set (per 08 §1.8)". 04: name the region as 08 does. |
| C10 | **Rule for the static-source (persistent hot spot) mask** | **03** §9.2 step 6: flag ABI pixels with fire on **≥16 distinct days** in one year (MODIS rule [2]). | **05** §5.5: ABI pixels with alerts on **≥10 separate days** in the previous 12 months, buffered 2 km. **07** §1.4: FIRMS STA keeps cells with **≥5 detections** (2023, 400 m grid) and says "rebuild a similar mask yourself". | Each file cites its rule correctly, but Phase 2 needs one starting value for one component. | 03, 05, 07: agree on one default (suggested: ≥16 days/year as cited in 03, with 05's ≥10 as a tuning option) and cross-link. |
| C11 | **Event clustering and cross-sensor matching parameters** | **05** §5.5: link events within ≤5 km and ≤**24 h**; an event ends after **72 h** with no detection. Match radius **5 km**; time window **−8 h / +12 h**. Pixel tolerance 3×3 ABI pixels (≈6–12 km over Argentina). | **07** §1.4: incident R = 5 km, **T = 12 h**, closed after 12 h. Cross-sensor confirmation is "VIIRS NRT within **3 km** and **±6 h**". | 05 §0 item 6 and §5.2 show that GOES and VIIRS detections of the same fire are often several km apart. A 3×3 buffer is the documented fix [S12]. With 07's 3 km radius, many real GOES fires in Patagonia would never be "confirmed". 05's values are evidence-based. | 07: use 05 §5.5 values, or link to them and explain any difference (alerting can close incidents sooner than evaluation does). |
| C12 | **GOES persistence rule** | **02** §6: "require persistence (e.g. 2 consecutive scans)". | **07** §1.4: "Require ≥2 of the last 3 scans". | A minor difference, but it is the same filter. | 02: link to 07 §1.4 instead of giving its own rule. |
| C13 | **Range of view angles over Argentina** | **02** §0 item 3 and §2.2: **31–63°** (Salta 31°, Ushuaia 63°). **08** §1.2 and §1.9: **34°→62°** (Chaco 34°, Tierra del Fuego 62°). | **03** §6.1 ("What this means for Argentina") and §9.4: "~**44–57°**" (Buenos Aires 44°, 50°S 57°). | 02 and 08 roughly agree; they start from different reference points. 03 leaves out the north (NOA/NEA, where most fires happen) and Tierra del Fuego, so it understates the range. 03 also says "W2 should give pixel sizes", but 02 §2.2 already does. | 03: use 31–63° and link 02 §2.2. 08: note that its table starts at 26°S (Salta, 24.8°S, is 31°). |
| C14 | **Share of the GOES full disk that Argentina covers** | **02** §2.2 "Argentina crop": "under ~**10%** of the full-disk pixels". | **07** §1.2: "very roughly ~**5%** of the disk". | Judge's own calculation (GOES fixed-grid projection, Argentina bounding box): about a 1,010 × 1,255 pixel window at 2 km, which is ≈**4.3%** of the 5,424² grid. 07 is closer. 02's "under 10%" is true but loose. | 02: give "~4–5%, a window of about 1,000 × 1,250 pixels at 2 km". |
| C15 | **Start year of MapBiomas Argentina Fuego** | **05** §0 item 5 and §3: Collection 1 covers **1999**–2025 [S38][S39]. | **08** Summary, §2.4 table, §3 players table: "since **1998**" [30]; §5 gaps: "(1998–) confirmed from the home page". | 05 opened the product page and a news item titled "...desde 1999". 08 says its own product pages returned 404 (§6). 05 is right. | 08: change to 1999–2025 and link 05. |
| C16 | **Access to IDECOR (Córdoba) burned-area polygons** | **05** §2.3 and §3: "Viewer only ... No download format confirmed"; §6 gap 3: "viewer only, so far". Years 2022–2026. | **08** Summary and §2.4 table: polygons "served over WMS/WFS, several formats" [23]. Years 2022–2025. | **VERIFIED (IDECOR page, 2026-02-11):** "es posible acceder a los datos a través de geoservicios OGC (formatos WFS y WMS)" and they can be "descargar en diversos formatos". 08 is right. Years: 2022–2025 annual editions, plus 2026 quarterly releases, so both year ranges can stand if labelled. | 05: change to "WFS/WMS and downloads [08 ref 23]", remove gap 3 and the "ask IDECOR for an export" advice. |
| C17 | **Latency of VIIRS for Argentina ("only GOES is fast")** | **02** §3.1: NOAA EFIRE (`EFIRE-VIIRSI`) on AWS `noaa-nesdis-n20/n21-pds`, anonymous; measured **~15–20 min** from observation to S3, "much faster than FIRMS NRT" [CHECKED]. §5 table lists it too. | **07** §0 and §3: VIIRS is available only through FIRMS NRT (~0.5–3.5 h). Conclusion 1: "Only GOES-19 offers minute-scale alerts for Argentina using free data. Everything else is hours." EFIRE is never mentioned. | 02 measured this directly; 07 missed the source. This changes the architecture: a VIIRS confirmation tier is possible ~20 min after an overpass, not 3 h. Caveats from 02: "experimental use only" label, 90-day rolling archive. | 07: add an EFIRE row to the §1.1 ingest table and the §3 latency table, and revise conclusion 1 and the confirmation-tier timing. 06: add a reader note (xarray + NetCDF4; no special library). |
| C18 | **INPE Queimadas 10-minute feed: contents and coverage of Argentina** | **02** §4.6: the sample file had **GOES-19 and MSG-03** detections. The §5 table says "Argentina coverage unconfirmed", and the gaps list repeats this. | **05** §3: "10-minute files with GOES-19 and **NOAA-20** detections"; §4.3: "the operational GOES detections over South America", proposed as a baseline to beat. **08** §3 players table and §2.4 table: "Alternative hotspot labels covering Argentina". | Unresolved (the judge did not download files). The satellite lists may both be true for different files. Whether there are points south of 22°S is the open question, and 05 and 08 assume it without checking. | 05 and 08: mark Argentina coverage as unconfirmed until 02's gap 3 is checked. 02: add that NOAA-20 also appears (per 05). |
| C19 | **RT latency** | **02** §1 glossary: RT is "~20–60 min". | **02** §4.1 and **07** §0 and §3: RT is "20–30 min". | 02 contradicts itself, and 07 matches the §4.1 figure. It doesn't matter for Argentina (RT does not cover it), but it is inconsistent. | 02 glossary: 20–30 min. |
| C20 | **MODIS in the alert and label pipeline** | **02** §3.2: "Do not plan an alert pipeline around `MODIS_NRT`", which carries Aqua only until ~Sep 2027. | **07** §4.2 diagram and §1.4 tiers: MODIS NRT is an input and a "confirmed" source. **08** §1.8: "Use VIIRS/MODIS hotspots as weak labels" (no caveat). | 02 has the current status (Terra ended 1 Dec 2026). MODIS is fine for historical labels, not for new pipeline inputs. | 07: drop MODIS from v1 inputs or mark it "until Aqua ends (~2027)". 08: say MODIS is archive only. |
| C21 | **Which satellites run NGFS** | **03** §4.3 "Currency": NGFS runs "on GOES-16 and GOES-19". | **02** §2.1: GOES-16 is a backup in storage and its data distribution is off. GOES-West is GOES-18. | 03's wording is probably out of date (GOES-16 is no longer operational). Not verified. No impact on decisions, because both 03 and 07 say NGFS does not cover Argentina. | 03: check the source again and probably change to GOES-18/19. |
| C22 | **Size of the Pereira Landsat-8 dataset** | **04** §2.1 A1: "146,214 patches"; §8.2: "Full dataset 192 GB". | **05** §0 item 2 and §2.1: ">150,000 patches, >200 GB". | Probably both come from the same paper (the abstract says ">150,000 ... >200 GB"; 146,214 may be the count in the methods section). Unresolved. A builder only needs one number plus the size of the smallest usable subset. | 04 or 05: give one figure with its source location, and link the other file. |
| C23 | **Time window for matching VIIRS to GOES when building labels** | **04** §3.1 G1 and **05** §5.2 row 2: the CatBoost labels used **±2.5 min** [S9]. | **05** §4.2 step 1 (the label recipe) and §5.5: **±5 min** [S12] (the window from the FDC evaluation paper). **08** §0 primer example: "±10 minutes". | Each number is cited correctly but for a different purpose. For label building, 05 should say why it uses ±5 min instead of the CatBoost recipe's ±2.5 min. 08's number is only an example. | 05 §4.2: justify ±5 min or switch to ±2.5 min. 08: use the 05 value. |

**Count: 23 contradictions** (8 major: C1, C2, C3, C6, C7, C8, C11, C17; the rest minor or factual fixes).

## Naming and duplication issues

- **Product naming for the GOES fire product.** Files use "FDC", "FDCA", "FHS" (02 [7] title "Fire and Hot Spot Characterization"), "Fire Detection product" (07 §0), "ABI L2 Fire product" (02 §0), "FDCF", `ABI-L2-FDCF` and `NOAA/GOES/19/FDCF`. Phase 2 should use one name: **`ABI-L2-FDCF` (GOES FDC, full disk)**, with a glossary line in 02 mapping the aliases.
- **"Operational" vs "Provisional" for the GOES-19 fire product.** 03 §4.3: "operational production began 7 April 2025; earlier data are provisional". 02 §2.2: the G19 fire product is at **Provisional maturity** until ~2027. These are different things: production status vs validation maturity. One file should define both and the other should link to it.
- **Detector plug-in names exist only in 07** (`fdc_passthrough`, `firms_passthrough`, `classic_threshold`, `rf_pixel`). 03 §9, 04 §7.2 and 06 §8 describe the same components under other names. A single milestone/component table (see C2) would fix this.
- **VIIRS fire product IDs.** 05 §2.1 says Vanunu used `VNP14IMG` (S-NPP only). 04 G8 uses `VNP14IMGTDL_NRT`. 02 uses `VJ114IMG`/`VJ214IMG` and FIRMS IDs `VIIRS_NOAA20_NRT`/`VIIRS_NOAA21_NRT`. 02 also has NOAA's `EFIRE-VIIRSI`. Phase 2 needs a mapping table: FIRMS source ID ↔ NASA product ↔ NOAA product ↔ satellite. It belongs in 02, and other files should link to it.
- **"Fire Index (FI)"** is defined in 04 §3.1 G1 and used in 05 §2.1 as "max Fire-Index pixel (Section 4.2)". 05 should link to the definition in 04.
- **Two different Vanunu 2026 papers are easy to confuse.** One is the arXiv CatBoost preprint 2610.01994: 04 [S11], 05 [S9], 06 [54]. The other is the *Remote Sensing* 18(6):906 misalignment paper (05 [S12] only). A third is the MTG preprint (04 [S13]). 05 §5.2 cites both GOES papers close together. Each file should give the full short title at first mention.
- **Citation numbers for the same source differ by file** (e.g. the Vanunu repo is 04 [S12] and 05 [S11]). This is expected per file, but `research/sources.md` should give each source one canonical ID.
- **Satellites On Fire facts repeated outside 01.** 08 §3 players table repeats SoF claims ("alerts about 25 min before public systems", 70K users, 90,000 events) and quotes only the 25-min website figure. 01 §5 shows the most-repeated claim is 35 min and that the two differ. 08 should cut its row to one line plus a link to 01 §5. 06 §5's SoF GitHub row duplicates 01 §4.2 to §4.4, and the licenses match (CC BY-NC-ND 4.0, archived). 06 already says the analysis belongs in 01, so it should drop the INFERRED stack speculation.
- **FIRMS API details are repeated** in 02 §4.1, 05 §4.1, 06 §1 and 07 §1.1 (endpoint, DAY_RANGE, 5,000 transactions/10 min, `country` endpoint down). They agree now, but four copies will drift apart. Keep 02 §4.1 as the source and replace the others with a link.
- **GOES bucket sizes and latency are repeated** in 02 §2.2 and 07 §1.2/§3 (both MEASURED, and they agree: 1.9 MB, 144/day, ~275 MB/day; ~20 s after scan end). Keep 02 for sizes and 07 for end-to-end latency, and link between them.
- **Circular reference for cloud GPU quotas.** 04 §8.2: "quotas in 06/07". 07 §2 and §5: Kaggle quotas "unverified here (see 04/06)". 06 has no quotas at all. No file gives Colab or Kaggle free-tier GPU limits. One file (suggested: 07 §2) must own this and the others should link to it.
- **Hosting risk is stated in one file only.** 06 §4 recommends GitHub Actions cron for MVP v1 without the Terms-of-Service caveat that 07 §0 and §5 raise ("unrelated to" the software project). 06 should link to 07 instead of making a separate hosting recommendation.
- **Earth Engine licensing can be read two ways.** 02 §0 item 5 and §2.2: every recommended source "allows commercial reuse", and EE says NOAA data are not copyrighted. 06 §1: EE's noncommercial terms "would not allow selling alerts later". Both are true (data license vs platform terms), but a builder could misread them. 02 should add one sentence that the EE *platform* is noncommercial.
- **Vanunu training volume.** 06 §3: "labeled with over 300,000 VIIRS detections". 04 and 05: "65,877 fire / 1,317,540 non-fire pixels". These are different units (VIIRS points vs ABI pixels). 06 should drop its number and link 04.
- **Sung et al. (view angle as a model input)** is cited only in 08 [42] (EGU 2023 abstract). It is a geostationary ML result (recall 0.86, precision 0.96), so it belongs in 04 §3.1. 08 should link to it.
- **03 §6.1 still says "W2 should give pixel sizes"**, and 04 §9 says "W8 should address this" (transfer to Argentina). Both have since been answered (02 §2.2, 08 §1.9). Replace these with links.
- **Argentina's angle range is given three ways** (02: 31–63°, 08: 34–62°, 03: 44–57°). Keep 02 §2.2 as the one source (see C13).

## Revision instructions from contradictions

### 01_satellites_on_fire.md
1. §7 rows 1 and 3: either follow the project order (FIRMS v0, GOES FDC v1, per 02 §6 / 06 §8 / 07 §4.3) or say clearly that SoF's own order (GOES first) is shown only as history. Remove "Add VIIRS/MODIS from FIRMS later" (C1).
2. §7 row 3: drop MODIS as a future confirmation source. Terra ended 1 Dec 2026 and Aqua is expected to end ~Sep 2027 (02 §3.2) (C20).

### 02_data_sources.md
1. §0 item 2 and §3.1: S-NPP cessation time is **15:40 UTC on 2 Nov 2026** (NOAA Update #4). Note that 13:00 UTC was the planned time in Update #2 (C4).
2. §1 glossary: RT latency 20–30 min, to match §4.1 (C19).
3. §2.2 "Argentina crop": replace "under ~10%" with "~4–5% of the 5,424² grid (a window of about 1,000 × 1,250 pixels)" (C14).
4. §6: replace "2 consecutive scans" with a link to 07 §1.4's persistence rule (C12).
5. §4.6: add that 05 found NOAA-20 points in other 10-min files, and run gap 3 (points south of 22°S) so 05 and 08 can rely on it (C18).
6. Add a short product-ID mapping table (FIRMS source ID ↔ NASA product ↔ NOAA EFIRE ↔ satellite) and a GOES fire-product alias line (FDC/FDCA/FHS = `ABI-L2-FDCF`). Define "Provisional maturity" vs "operational production" (Naming).
7. §0 item 5: add that the Earth Engine *platform* terms are noncommercial even though NOAA data are not (Naming).

### 03_methods_classical.md
1. §9.0: change "the simplest working system is to consume FDC", or reconcile it with the project order: FIRMS v0, FDC v1 (C1).
2. §9.2/§9.3: rename "v1/v2" to the project-wide milestone scheme, or call them "detector version 1/2" to avoid a clash with the pipeline milestones (C2).
3. §6.1 and §9.4: replace "~44–57°" with 02's 31–63° (Salta to Ushuaia) and link 02 §2.2. Delete "W2 should give pixel sizes" (C13).
4. §9.2 step 6: agree a single static-mask default with 05 §5.5 and 07 §1.4, and cross-link (C10).
5. §4.3 "Currency": check again which satellites NGFS runs on. GOES-16 is in storage (02 §2.1), so it is probably GOES-18/19 (C21).

### 04_methods_ml.md
1. §3.1 G1 and §8.2 row 1: the Zenodo record 19047285 holds **only the model** (2.2 MB: `.pkl`, `accuracy.png`, `feature_importances.csv`, no license). The training data are "on request" (05 §2.1). Remove "data public" (C8).
2. §7.2(b) and §8.3 #1: replace "Argentina or a training region" with 08 §1.8's recommendation (GOES-East over southern South America centred on Argentina) (C9).
3. §8.2: give the Colab/Kaggle GPU quotas, or link to the one file that will own them (Naming: circular reference).
4. §2.1 A1 / §8.2: reconcile "146,214 patches / 192 GB" with 05's ">150,000 / >200 GB". Give the source page for each number (C22).
5. §3.1: add Sung et al. (EGU 2023, view-angle input; cited in 08 [42]) as a geostationary ML entry, or say why it is left out (Naming).
6. §9: replace "W8 should address this" with a link to 08 §1.9 (Naming).

### 05_datasets.md
1. §2.3 IDECOR row, §3 row, and §6 gap 3: IDECOR serves the polygons via **WFS/WMS and downloads in several formats** (IDECOR 2026-02-11 page, 08 ref [23]). Update "Fit for this project" to "High for Córdoba" (C16).
2. §2.3 WFIGS row and §2.5 "US latency reference" row: describe the US as an optional external test set, per 08 §1.8, not as "the US training region" (C9).
3. §5.5 static-source mask: agree one default with 03 §9.2 step 6 and 07 §1.4 (C10).
4. §3 and §4.3 INPE rows: mark Argentine coverage of the 10-min feed as unconfirmed until 02 gap 3 is checked. Note that 02 saw MSG-03 in its sample (C18).
5. §4.2 step 1: explain why the label recipe uses ±5 min ([S12], evaluation paper) instead of the CatBoost recipe's ±2.5 min ([S9]), or switch to ±2.5 min (C23).
6. §0 item 2 / §2.1 Pereira: one patch count and size, consistent with 04 (C22).
7. Make §5.5 the one source for matching and clustering parameters, and ask 07 to link here (C11).

### 06_open_source.md
1. §3 RECOMMENDATION, §5 gaps, and "Biggest gaps": remove "That paper does not link code" and "No repository links found" for Vanunu et al. Add `github.com/asafvanunu/GOES_wildfire_detection` (with license status and last push) and Zenodo 19047285 (model only) to the §5 project table (C7).
2. §3: replace "over 300,000 VIIRS detections" with a link to 04 §3.1 G1 (65,877 fire / 1,317,540 non-fire ABI pixels) (Naming).
3. §3 and §8: v3 should not be "Landsat/Sentinel-2 segmentation" as the main next step. Use the project-wide milestone scheme. Present Landsat/S2 DL as an optional learning track, as in 04 §7.2(e) (C2).
4. §4 GitHub Actions row: add 07's Terms-of-Service caveat, or link 07 §2 instead of giving its own hosting recommendation (Naming).
5. §1: add a one-line note that NOAA EFIRE VIIRS files (02 §3.1) are NetCDF-4 read with xarray, anonymous via s3fs (C17).
6. §5 SoF row: cut it to the facts plus a link to 01 §4. Drop the INFERRED stack speculation, which 06 itself says belongs in 01 (Naming).

### 07_architecture.md
1. §1.3 item 1: `fdc_passthrough` must keep mask codes **10, 11, 30, 31** (optionally 13, 33), not "high/medium-confidence classes". Link 03 §4.3 (C6).
2. §1.3 item 4 and §4.3 v3: RF/CatBoost trains on the laptop CPU (04 §7.2, 06 §8). Colab/Kaggle is needed only for deep learning (C3).
3. §1.1 FIRMS row, §3 FIRMS row, and §4.2 diagram node F: S-NPP ended on 2 Nov 2026. Say "2 VIIRS satellites (NOAA-20, NOAA-21)" and mark `VIIRS_SNPP_NRT` as dead (C5).
4. §1.1 and §3: add **NOAA EFIRE VIIRS on AWS** (`noaa-nesdis-n20-pds` / `n21-pds`, anonymous, ~15–20 min measured in 02 §3.1). Revise conclusion 1 ("everything else is hours") and the timing of the confirmation tier (C17).
5. §1.4: change the cross-sensor confirmation radius and window (3 km, ±6 h) and the incident timing (12 h) to match 05 §5.5 (5 km, −8/+12 h; 24 h linking, 72 h close), or explain the difference. The 3 km radius is smaller than the documented GOES–VIIRS offset (05 §5.2) (C11).
6. §1.4 static mask: agree a default with 03 and 05 (C10).
7. §4.2 diagram and §1.4 tiers: mark MODIS NRT as "until Aqua ends (~Sep 2027)" or drop it (C20).
8. §4.3: use the same milestone names as 06, 03 and 04 (C2).
9. §2: own the Colab/Kaggle free-tier GPU quotas (the other files point here), or state clearly which file owns them (Naming).

### 08_regional_context.md
1. Summary, §2.4 table, §3 table and §5 gaps: MapBiomas Argentina Fuego covers **1999–2025** (Collection 1), not "since 1998". Link 05 §3 (C15).
2. §2.4 and §3 INPE rows: "covering Argentina" is unconfirmed for the 10-min feed (02 gap 3). Qualify it (C18).
3. §1.8: say MODIS hotspots are archive-only labels (Terra ended, Aqua ~2027; 02 §3.2) (C20).
4. §0 primer: replace the "±10 minutes" weak-label example with 05 §4.2's window (C23).
5. §1.2: say the table starts at 26°S, so the full Argentine range is 31–63° per 02 §2.2 (C13).
6. §3 players table, SoF row: cut it to one line and link 01 §5. If a latency claim is kept, give both the 35-min and 25-min figures (Naming).
