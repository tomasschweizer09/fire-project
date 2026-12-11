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
