# Final synthesis judge report

Judge: a fresh-context reviewer who wrote none of the work. Date: 2026-12-11.
Files judged: `00_executive_summary.md`, `09_setup_checklist.md`, `10_phase2_plan.md`, `open_questions.md`.
Method: I checked claims against research files 01–08 and `judge/round_2.md`. I checked 11 claims against the live web or a live bucket (marked **WEB**). WebFetch was blocked for `firms.modaps.eosdis.nasa.gov` and `healthchecks.io`, so for those I made one plain HTTP request each from PowerShell, which worked. I also made two anonymous S3 listings.

## Score table

| File | Coverage | Tech. depth | Evidence | Accuracy | Actionability | Honesty | Avg |
|---|---|---|---|---|---|---|---|
| 00_executive_summary | 5 | 4 | 4 | 4 | 4 | 5 | **4.33** |
| 09_setup_checklist | 4 | 4 | 4 | 4 | 5 | 5 | **4.33** |
| 10_phase2_plan | 5 | 4 | 4 | 4 | **3** | 5 | **4.17** |
| open_questions | 4 | 4 | 5 | 4 | 5 | 5 | **4.33** |

Overall average: **4.29**. Only one score is below 4: Actionability of `10_phase2_plan.md`. Several acceptance criteria there would fail on a clean clone, or cannot work as written. These are cheap to fix (see §3).

---

## 1. `00_executive_summary.md`

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 5 | It covers all four required parts: how SoF works, the state of the art, what is realistic, and the recommended approach. Data-status and ground-truth sections are added. It is about two pages. |
| Technical depth | 4 | The detail is right for a summary: product IDs, codes, the training box, hold-outs and the milestone table. |
| Evidence | 4 | Every section links its owner file. One claim has no source ("trains on your laptop's CPU in minutes"; 04 only says "runs on the laptop CPU"). |
| Accuracy | 4 | 14 checks: 11 OK and 3 PARTIAL. The most important PARTIAL: "same satellite … as in use" is false for 4 of the 5 hold-out events, which come from the GOES-16 era. |
| Actionability | 4 | The recommendation is clear and tied to milestones. It overstates how fast the user gets a "service": M1a sends a one-off message, and the scheduled service is M1b, so 2–4 sessions in total. |
| Honesty | 5 | CONFIRMED/REPORTED/INFERRED labels are kept. It states the preprint and circularity caveats and admits that the ground truth is weak. It fixes the round 2 misattribution of the field-staff labels. |

### Checks

| # | Claim | Checked in | Verdict |
|---|---|---|---|
| 1 | SoF input strings include GOES-16/17/18/19, VIIRS S-NPP/N20/N21, MODIS, S3, Landsat, Himawari-9, Meteosat-12, GFW, `sr-goes`, `sr-goes-v2` | 01 §4.1 (line 198 bundle table) | OK |
| 2 | `sr-goes-v2` is 2 km → 375 m super-resolution, REPORTED, from a Dec 2025 CEO interview. The field-staff labels are about cameras | 01 §1, round 2 01 check 2 | OK (the round 2 correction is applied) |
| 3 | The 2021 version read `ABI-L2-FDCF` from the public AWS bucket | 01 §4.2 | OK |
| 4 | $2.7M seed (Apr 2026), FireSat early adopter, Earthshot 2026 finalist; 30% more fires; 10–15% false alerts | 01 §1, timeline | OK |
| 5 | GOES-19 has been East since Apr 2025. FDCF lands about 20 s after the scan | 02 §2.2 line 124; **WEB**: `noaa-goes19` listing for 2026-344 hour 12: three files with `_e` …09:51.6 / 19:51.6 / 29:51.6 and LastModified 12:10:16 / 12:20:29 / 12:30:17 | OK. The lag was 25–37 s in my sample, which is "~20–40 s". It doesn't change anything |
| 6 | S-NPP ended 2 Nov 2026, Terra 1 Dec 2026, Aqua ~Sep 2027 | 02 §0, §5 table | OK |
| 7 | FIRMS delivers "within 3 hours"; the faster feeds are US/Canada only | 02 §4.1; round 2 02 check 5 | OK |
| 8 | "Over Patagonia, FDC caught only 13–15%…" | 03 §4.4 table: **Patagonia 0.13, Amazonas 0.15** (GOES-16, 2022) | **PARTIAL.** 15% is the Amazon figure, and the GOES-16/2022 qualifier is missing |
| 9 | CatBoost beats FDC by 0.16–0.38 F1, with two caveats | 04 §0, G1 | OK |
| 10 | Training box 15°S–55°S, 75°W–44°W; five hold-outs | 08 §1.8 | OK |
| 11 | "Same satellite and same viewing angles as in use" | 08 §1.8 hold-out dates; 02 line 79; **WEB**: `noaa-goes16` has `ABI-L1b-RadF/2022/032` band 7 files (27.7 MB); `noaa-goes19` has 0 keys for 2022/032 | **PARTIAL.** Corrientes 2022, Delta 2022, Córdoba 2024 and La Pampa 2024–25 predate GOES-19's East service (7 Apr 2025). They exist only as GOES-16 data in the same slot. The slot is the same, but the satellite is not |
| 12 | Corrientes 2022: 1.04 M ha (INTA) vs 88,631 ha (national) | 08 Summary, §2.2 | OK |
| 13 | Classic ML "trains on your laptop's CPU in minutes" | 04 §7.2, §8.3; 10 M4 criterion 5 (< 1 h) | **PARTIAL.** No source gives "minutes". 10 uses < 1 h |
| 14 | Hetzner ~€5.50/month; uv + Python 3.13; no WSL2/Docker needed | 07 §2.1 G (€5.49); 06 §7 | OK |

### Revision instructions (prioritized)

1. **§4 "Training region" bullet.** Replace "Same satellite and same viewing angles as in use" with "Same orbital slot (75.2°W) and viewing angles as in use. Hold-outs before 7 Apr 2025 (Corrientes 2022, Delta 2022, Córdoba 2024, La Pampa 2024–25) were imaged by GOES-16, whose instrument is nearly identical (02 §2.1)."
2. **§3 "The weak spot" bullet.** Change it to "FDC detected only 13% (Patagonia) and 15% (Amazon) of fires that VIIRS saw as a single pixel (GOES-16, 2022; 03 §4.4)."
3. **§4 first bullet.** Change "A free Telegram alert service … in 1–2 short sessions" to "A first Telegram alert in 1–2 short sessions (M1a), and a scheduled, de-duplicated service in 1–2 more (M1b)".
4. **§4 second bullet.** Replace "trains on your laptop's CPU in minutes" with "trains on your laptop's CPU (target < 1 h, 10 §3 M4)", or cite a source for "minutes".

---

## 2. `09_setup_checklist.md`

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | It has every required element: accounts with links, limits and waits; a Windows install decision covering WSL2, conda, uv and Docker; hardware; cloud services and keys; cost and time per step. Gaps: there are no links for Telegram, Kaggle or Colab, the FIRMS key wait is unknown (stated as such), and there is no "check it worked" step after `uv python install`. |
| Technical depth | 4 | Exact commands, an exact `.env` layout, the `git check-ignore` check and the healthchecks period/grace are given. |
| Evidence | 4 | Most facts link to research sections. Two are unsourced: Earthdata approval "usually immediate", and the Git PATH problem, which comes from a session observation rather than a research file. |
| Accuracy | 4 | 13 checks: 12 OK and 1 PARTIAL. The "~40–150 new fire spots per day" figure for Argentina is really new ~10 km cells in a bounding box that includes neighbouring countries. |
| Actionability | 5 | The order is right, Part A is the minimum needed for M1a, it is plain language throughout, and it says what not to install and why. |
| Honesty | 5 | It says plainly what was not verified (FIRMS key delivery time, Kaggle phone verification, quotas). |

### Checks

| # | Claim | Checked in | Verdict |
|---|---|---|---|
| 1 | uv install command `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` | **WEB** docs.astral.sh/uv/getting-started/installation | OK (exact) |
| 2 | FIRMS MAP_KEY limit: 5,000 requests per 10 min | 02 §4.1; **WEB** firms.modaps.eosdis.nasa.gov/api/area/ (via HTTP): "MAP_KEY limit is 5000 transactions / 10-minute interval. Larger transactions may count as multiple requests" | OK. Could add that multi-day requests count as several |
| 3 | healthchecks.io free plan has 20 checks | 07 §1.7; **WEB** healthchecks.io/pricing: "Hobbyist $0 / month, Monitor 20 jobs, 100 log entries per job" | OK |
| 4 | Docker Desktop lists 8 GB RAM as its minimum | 06 §7; **WEB** docs.docker.com Windows install: "8GB system RAM" | OK. The page also does not list Windows 11 Home among the supported editions, which is one more reason to skip Docker |
| 5 | WSL2 takes ~4 GB of 8 GB by default | 06 §7 ("50% of total memory") | OK |
| 6 | GitHub restricts Actions use "unrelated to" the project | 07 §0; **WEB** GitHub Terms for Additional Products: "any other activity unrelated to the production, testing, deployment, or publication of the software project…" | OK |
| 7 | Oracle A1 was cut to 2 OCPU / 12 GB on 2026-06-15; card + phone needed | 07 §2.1 lines 218–225 | OK |
| 8 | Hetzner from ~€5.49/month + VAT | 07 §2.1 G | OK |
| 9 | Kaggle ~30 GPU-h/week (secondary source); Colab ≤12 h | 07 §2.1 K | OK |
| 10 | GOES crops are ~5 MB per band (03 §9.1); continuous bands are ~210–300 GB/month | 03 line 642/681; 02 §2.2 line 142 | OK |
| 11 | M2 is ~275 MB/day on the laptop | 02 §2.2 line 130 (1.9 MB × 144) | OK |
| 12 | `.env` is already in `.gitignore` | repo `.gitignore` line 2 | OK |
| 13 | "Argentina has ~40–150 new fire spots per day even in December" | 07 §1.5: "43–154 cells/day new", in a bounding box that "also contains parts of Chile, Paraguay, Uruguay, Bolivia and Brazil" | PARTIAL (wording: cells, and an upper bound) |

### Revision instructions (prioritized)

1. **Step 5, item 3: fix a dangerous sentence.** "never paste it into a file other than `.env`, a chat with Claude, or a public place" grammatically *allows* all three. Replace it with: "Put it **only** in `.env`. Never paste it into a chat (including with Claude), a code file, a screenshot or anywhere public."
2. **Step 2: add a check.** After `uv python install 3.13`, run `uv python list` and confirm that 3.13 appears.
3. **Step 11 (and open_questions D1): fix the wording.** Use "~40–150 new ~10 km fire cells per day in a box around Argentina (an upper bound; it includes parts of neighbouring countries), early December (07 §1.5)".
4. **Step 14: add the links** `https://colab.research.google.com` and `https://www.kaggle.com`. **Step 5: add** `https://telegram.org/apps`.
5. **Step 12.** Mark "usually immediate" as "not verified by the research", or delete it.
6. **Step 8.** Add: "When M2 switches to 10-minute runs, change the check period to 10 min."
7. **Step 1.** Say the Git PATH problem was observed in the Phase 1 session. It is not a research finding, so the user should not worry if `git --version` already works.
8. **Optional.** Add `*.cbm`, `*.pkl`, `*.parquet`, `*.db` and `*.sqlite` to `.gitignore` now, and say why. The M4 model and the M1b state files would otherwise be committable. This is a Phase 2 concern, but the checklist owns the user's repo setup.

---

## 3. `10_phase2_plan.md`

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 5 | It compares three MVP options and recommends one. Each milestone has a goal, inputs, outputs, criteria and judge checks. It also covers the detector contract, repo layout, hosting path, risks, and an errata table that resolves all 12 round 2 contradictions (N1–N12 each checked against round_2.md). |
| Technical depth | 4 | It gives exact endpoints, codes, bucket paths, the crop window and parameter IDs. Gaps: the GOES-16 data source for pre-2025 hold-outs, a replay/backfill mode for the 30-day evaluation, and shapely missing from the `core` group. |
| Evidence | 4 | The facts table names the owner file for each fact. The session estimates (M3 3–4, M4 4–6) have no source, and M4's 4–6 disagrees with 04 §8.3's "6–10 short sessions". |
| Accuracy | 4 | 14 checks: 12 OK and 2 PARTIAL. The "13–15% in Patagonia" error in §5 is the same as in 00. The session estimate disagrees with 04. |
| Actionability | **3** | M1a is doable as planned. But a fresh reviewer following the plan literally hits these problems: (a) M1a criterion 5 fails on any clean clone, because `git grep -n MAP_KEY=` matches 09 line 90 and this file's own line 122. (b) M1b criterion 4 cannot happen: you can't send a "fail" ping with the network off. (c) The saved FDC test fixture (`.nc`) is git-ignored, so the M2a test fails on a clean clone. (d) M3 criterion 2 and M4 criterion 3 need a full-cadence 30-day L1b window: about 230 GB of downloads and about 4,300 files at up to 2 min each, which breaks the data budget the plan itself sets. (e) 4 of the 5 M4 hold-outs exist only in `noaa-goes16`, but the plan says only "GOES-19" and `satellite=19`. |
| Honesty | 5 | It says the product is provisional, the evidence is a preprint, the targets are honest first goals ("M3 expected worse"), and unknowns point to open_questions. |

### Checks

| # | Claim | Checked in | Verdict |
|---|---|---|---|
| 1 | FIRMS endpoint `…/api/area/csv/[MAP_KEY]/[SOURCE]/[w,s,e,n]/[DAY_RANGE]`, DAY_RANGE 1–5, 5,000 per 10 min | 02 §4.1 line 267–268; **WEB** FIRMS area page: "/api/area/csv/[MAP_KEY]/[SOURCE]/[AREA_COORDINATES]/[DAY_RANGE]", "Day Range 1 2 3 4 5" | OK |
| 2 | Key-free `J1_…_South_America_24h.csv` exists for a first test | 02/06; **WEB** HEAD `…/data/active_fire/noaa-20-viirs-c2/csv/J1_VIIRS_C2_South_America_24h.csv` → 200, 416,785 bytes, Last-Modified 11 Dec 2026 13:42 GMT | OK |
| 3 | `noaa-goes19/ABI-L2-FDCF/<year>/<doy>/<hour>/`, ~1.9 MB per file, `e` timestamp in the file name | **WEB** S3 listing (sizes 1,847,499–1,849,041 B; names `…_s…_e…_c….nc`) | OK |
| 4 | Argentina box `-73.6,-55.1,-53.6,-21.8`; crop 1,010 × 1,255 px | 02 §4.1, §2.2 | OK |
| 5 | goes2go: pass `satellite=19`, because `"east"` resolves to GOES-16 | 06 §1; round 2 06 check 1 | OK |
| 6 | Errata rows N1–N12 | judge/round_2.md "New contradictions" | OK. All 12 are present, and each is resolved in favour of the owner file |
| 7 | M1b clustering: radius 5 km in most of Argentina, link ≤ 24 h, close after 72 h | 05 §5.5 P9–P10 | OK |
| 8 | M2b precision target ≥ 0.5 | 05 §5.5 acceptance targets (line 292) | OK |
| 9 | M4 labels: ±2.5 min, 500 negatives per frame at 1:20, cloudy never negative | 05 P4; 04 G1; round 2 04 check 6 | OK |
| 10 | M4 data budget: ~50 GB per week for bands 7 + 14 | 08 §1.8 line 201 | OK |
| 11 | `core` group is used for M1a, including the Argentina polygon filter | 06 §7 line 208: core = `requests`, `pandas`, `python-dotenv` | **PARTIAL.** A point-in-polygon test needs `shapely` (or geopandas, which is in `geo`) |
| 12 | §5 "FDC misses most small fires in Patagonia (13–15% …)" | 03 §4.4 (Patagonia 0.13 / Amazonas 0.15) | **PARTIAL** |
| 13 | M4 is "4–6 sessions" | 04 §8.3 #1: "about 6–10 short sessions (roughly 15–25 h)" | **PARTIAL.** Partly explained by reuse of M3 code, but this is not stated |
| 14 | M2a hosting: GOES alerts < 15 min p50 "on an always-on host" | 07 §3; 02 §2.2 | OK as an estimate. The criterion is ambiguous (see below) |

### Specific questions from the task

**Is every acceptance criterion measurable and checkable by a fresh reviewer?** Most are. These are not, as written:

| Milestone / criterion | Problem | Fix |
|---|---|---|
| M1a #5 | `git grep -n MAP_KEY=` matches `research/09_setup_checklist.md:90` (`FIRMS_MAP_KEY=...`) and `10_phase2_plan.md:122` itself, so it can never "find nothing" | Use `git grep -nE "MAP_KEY=[0-9a-f]{20,}" -- ':!research'` (FIRMS keys are lowercase alphanumeric; the page's own check uses `^[0-9a-z]+$`). Better: `git ls-files \| findstr /i "\.env$"` returns nothing, **and** the actual key and token values from `.env` do not appear in `git grep -F` |
| M1a #3 | "within 1 minute of the command finishing" can only be checked from a screenshot, with no timestamps | Log `sent_at_utc` and the Telegram `message_id` returned by `sendMessage`. The judge compares that with the screenshot's time |
| M1b #4 | With the network off, the `/fail` ping cannot reach healthchecks.io | "Simulate an upstream failure (e.g. a wrong FIRMS host in config, or `--simulate-fetch-error`) → the run exits non-zero and sends `/fail`; with the network fully off, healthchecks.io marks the check Down after the grace period; the next normal run recovers and resends nothing" |
| M1b #3 | "One individual message per 3 h per incident", but the steps only send messages for **new** incidents. No re-alert rule is defined, so the criterion tests behaviour that was never specified | Define a re-alert rule in the steps (for example, re-alert only on a tier upgrade, at most once per 3 h), or change the criterion to "each incident gets at most one individual message" |
| M2a #2, and every test using `tests/fixtures/*.nc` | `.gitignore` has `*.nc`, so the fixture is not in a clean clone and the test fails | Save the fixture as `.npz`/`.csv`, or add `!tests/fixtures/*.nc` to `.gitignore` and keep it < 1 MB |
| M2a #4 | "Median < 15 min … on an always-on host" doesn't say (a) whether GitHub Actions counts, or (b) which scan's `e` time to use when persistence needs 2 of the last 3 scans. Measured from the *first* scan it is at least 10 min by construction | "Measured from the `e` time of the scan that made the incident `probable`. Report separately the lag from the first scan with that pixel. Host = the one chosen in D2; if Actions, report p50/p95 as they are and don't fail on them" |
| M2b #2 | "target ≥ 0.5", then "if lower, record it": is it pass or fail? | Pass = "precision is reported with its 95% CI". The ≥ 0.5 target is informational. Score **fdc_passthrough output only**, not the incident table, which also contains FIRMS-derived incidents and would make the VIIRS comparison circular |
| M2b inputs | The "30-day window" is taken from "the incident table", which only exists from M2a onward (a few days) | Add a replay mode, `run_once --replay START END --no-alert`, that runs `fdc_passthrough` over archived FDC files (30 days × 275 MB ≈ 8 GB, deleted as it goes). Name one fixed window, e.g. **2026-08-15 to 2026-09-13** (peak season, GOES-19 era, NOAA-20/21 reference available) |
| M3 #2 / M4 #3 | "Same 30-day window as M2b" with L1b bands means ~30 × 144 × (27.7 + ~26 MB) ≈ **230 GB** downloaded and ~4,300 files at up to 2 min each (≈ 140 h). That contradicts the M3 "do not download continuously" budget and is far more than 1–2 sessions | Define an **evaluation subset**: the sampled scans (±5 min of each NOAA-20/21 overpass, for 30 days ≈ 30 × ~4–8 frames) plus 2 full days. Score M2, M3 and M4 **on the same subset** |

**Is M1a doable in 1–2 short sessions by a beginner after 09 Part A?** Yes. Part A adds up to about 51 min and gives every secret M1a needs. The key-free J1/J2 files (verified live) remove the risk of waiting for the MAP_KEY. The work is small: two HTTP GETs, a pandas filter, a point-in-polygon test, one `sendMessage`, and three tests. With AI help it fits in 2 × 2–3 h, provided `shapely` is added and the Natural Earth download step is spelled out (URL, the `ADMIN == "Argentina"` filter, saved as a small GeoJSON under `config/` and *not* as a `.zip`, which `.gitignore` excludes).

**Does it stand alone?** Mostly. A session with only this file and the repo could start M1a and M1b without further research. From M2b on it depends on 05 §5.5 (P11–P18) for values it does not restate. That is acceptable, because 05 is in the repo, but the M2b/M4 criteria would be easier to check with a compact table of those values. The "first Phase 2 task = install smoke test" rule (06 §7, open_questions U7) is missing here.

**Constraint breaks (8 GB RAM / 143 GB disk / $0).** RAM: none. The FDCF mask is 5,424² int16 ≈ 59 MB, and one L1b band ≈ 120 MB as float32. Cost: none in M1–M4. Disk and time: **M3 criterion 2 and M4 criterion 3** break the disk/time budget, as shown above. M4's 60 GB-per-session cap is fine.

### Revision instructions (prioritized)

1. **M4 inputs and §0 facts table: add the GOES-16 source for old dates.** Add: "Hold-outs and training seasons before 2025-04-07 use `noaa-goes16` (`satellite=16` in goes2go; same 75.2°W slot; verified: `noaa-goes16/ABI-L1b-RadF/2022/032/` exists and `noaa-goes19` has nothing for 2022). Corrientes 2022, Delta 2022, Córdoba 2024 and La Pampa 2024–25 are GOES-16. Only Chubut 2026 is GOES-19. Log the satellite per row and report hold-out scores per satellite." Change the goes2go row to "pass `satellite=19` for live data; `16` for dates before 2025-04-07".
2. **M3 criterion 2, M4 criterion 3 and M2b: define one evaluation set that fits the budget.** Fix the window dates. Add a `--replay` mode, and score M2/M3/M4 on the same sampled scans (see the table above). Delete "the same 30-day window" wherever full cadence is implied.
3. **M1a criterion 5:** replace the grep with one that cannot match the docs (see the table). **M1b criterion 4:** rewrite it as a simulated upstream failure.
4. **Fixtures:** say "fixtures are saved as `.npz`/`.csv`", or add a `.gitignore` exception. Also add to the "Rules" paragraph: "add `*.cbm`, `*.pkl`, `*.db`, `*.sqlite`, `*.parquet` to `.gitignore`".
5. **M1a steps:** "core group + `shapely`". Give the Natural Earth URL and the filter, and save the polygon as GeoJSON. Insert "Step 0: the 15-min install smoke test from 06 §7 (core only for M1a; the `geo` part at the start of M2a)", so the file matches U7.
6. **M2a criterion 4 and M2b criterion 2:** make them unambiguous (see the table). Evaluate the `fdc_passthrough` detections, not the whole incident table.
7. **M1b:** write down the re-alert rule that criterion 3 tests.
8. **§0 Prerequisites:** "steps 1–6" → "**steps 1–7 (Part A)**". The `.env` file is step 7.
9. **§5 risk row:** "13–15%" → "13% (Patagonia; 15% Amazon; GOES-16, 2022)".
10. **M4 session estimate:** either "6–10 sessions (04 §8.3)", or "4–6 sessions, because M3 already built reading and cropping (04 §8.3 estimates 6–10 from scratch)". M3: cite 03 §9 or mark it as an estimate.
11. **Minor:** use "~32–33 min" for EFIRE in both the facts table and the errata. Say M1b's healthchecks period changes to 10 min at M2.

---

## 4. `open_questions.md`

### Scores

| Criterion | Score | Reason |
|---|---|---|
| Coverage | 4 | It has 10 decisions with defaults and a "needed by" milestone, 13 unknowns with a Phase 2 action, and the per-file judge items. Missing: the GOES-16 vs GOES-19 data question for the M4 hold-outs and training seasons. Some round 2 items are left out (02's Sentinel-2 latency; 01's bundle codes 20/50/90 and the Mode 6 wording). |
| Technical depth | 4 | Each unknown names the measurement and the milestone that should do it. |
| Evidence | 5 | Every factual row links its source section or the round 2 judge. |
| Accuracy | 4 | 10 checks: 9 OK and 1 PARTIAL (D1 "fire spots", same as 09). U7 conflicts with 10 (see Consistency). |
| Actionability | 5 | Each decision has a default, so nothing blocks M1a. The order and timing are clear. |
| Honesty | 5 | It is explicit that the loop stopped at round 2 and that items were not sent back. U2 states the GOES-16/2022 limitation correctly. |

### Checks

| # | Claim | Checked in | Verdict |
|---|---|---|---|
| 1 | D2: GitHub restricts Actions use "unrelated to" the project; workflows stop after 60 days without activity | 07 §0; **WEB** GitHub terms (quote above); round 2 07 check 7 | OK |
| 2 | D2: Hetzner ~€5.49+/month; Oracle card + phone, idle reclamation | 07 §2.1 | OK |
| 3 | D6: the Vanunu repo has no license | 06 §5; round 2 05 check 4 / 06 check 9 | OK |
| 4 | D7: SNMF describes a historical database with no download | 05 §3 line 99, §6 item 1 | OK |
| 5 | U1: only NASA's "within 3 hours" statement exists for FIRMS latency | 02 §4.1 | OK |
| 6 | U2: GOES-16 (2022) FDC caught 13–15% in Patagonia **and the Amazon** | 03 §4.4 | OK (correct here, unlike 00 and 10) |
| 7 | U4: FIRMS `acq_time` comes in steps of a few minutes | round 2 05 check 10 / instruction 1 | OK |
| 8 | U6: FIRMS file refresh is unmeasured | 06 Biggest gaps; round 2 06 instruction 2 | OK |
| 9 | §3: every file ≥ 4, average 4.48, round 3 skipped at the user's request | round_2.md lines 7–18 | OK |
| 10 | D1: "~40–150 new fire spots a day" | 07 §1.5 | PARTIAL (cells in a bounding box that includes neighbours) |

### Revision instructions (prioritized)

1. **Add U14: "GOES-16 vs GOES-19 for M4".** Four of the five hold-outs, and any training season before Apr 2025, are GOES-16 data. Both satellites sit in the same slot and carry the same ABI design, but calibration and FDC versions differ. Phase 2 action (M4): log the satellite per row, report hold-out scores per satellite, and train on GOES-19 seasons (Aug–Oct 2025 and 2026) first.
2. **U7.** Make it agree with 10. Either 10 adds the smoke test as M1a Step 0 (recommended), or U7 says "before M2a".
3. **D1.** Use the same "cells, upper bound, early December" wording as 09 step 11.
4. **§3 table.** Add 02: "Sentinel-2 latency figure (6–7 h, 2018 notice) missing", and 01: "bundle codes 20/50/90 unexplained; Mode 6 'default since' wording". Change "none changes a recommendation" to "none changes the milestone order. The 05 timestamp item (U4) changes the M4 label rule, now in 10 §3 M4".
5. **Optional D11.** Add "evaluation window and replay" (which 30-day window M2b–M4 use), with a default of 2026-08-15 to 09-13, once 10 is fixed.

---

## 5. Consistency issues

| # | Issue | Files | Fix |
|---|---|---|---|
| C1 | 10 §0 says setup "steps 1–6" before M1; 09 says Part A (steps 1–7) is needed for M1a, and step 7 is the `.env` that 10 itself requires | 10 §0 vs 09 | 10: "steps 1–7" |
| C2 | Install smoke test: 06 §7 and open_questions U7 say "first Phase 2 task"; 10 never schedules it | 10 vs open_questions, 06 | Add it to M1a as Step 0 |
| C3 | FDC Patagonia figure: 00 §3 and 10 §5 give "13–15% in Patagonia"; open_questions U2 and 03 §4.4 give 13% Patagonia / 15% Amazon | 00, 10 vs open_questions, 03 | Use the 03 wording everywhere |
| C4 | "Same satellite" (00 §4) vs hold-out dates before GOES-19's East service (08 §1.8, 02 §2.1); 10 never names `noaa-goes16` | 00, 10, open_questions vs 08, 02 | See 00 #1, 10 #1, OQ #1 |
| C5 | "Alert service in 1–2 sessions" (00 §4) vs M1a + M1b = 2–4 sessions (10 §3) | 00 vs 10 | 00 #3 |
| C6 | M4 effort: 10 says 4–6 sessions, 04 §8.3 says 6–10. Option B in 10 §1 says ~6–10 sessions, M3 says 3–4 (the difference is the pipeline, not stated) | 10 vs 04; within 10 | Cite and explain |
| C7 | EFIRE median "~32 min" (00, 10 facts table) vs "~33 min" (10 errata) | 00, 10 | Use "~32–33 min" |
| C8 | Alert volume: "fire spots" for Argentina (09, OQ D1) vs 07's new ~10 km cells in a bounding box that includes neighbours | 09, OQ vs 07 | Same wording everywhere |
| C9 | Healthchecks period of 15 min (09 step 8) vs the 10-min schedule from M2 (10 §4) | 09 vs 10 | Note the change at M2 |
| C10 | The repo `.gitignore` (`*.nc`, `*.zip`) conflicts with 10's `tests/fixtures/` FDC file and a Natural Earth download kept as a zip; model files (`.cbm`/`.pkl`) and state files (`.db`/`.parquet`) are not ignored, although 10 says they are kept out of git | 10 vs repo | See 10 #4 |

**Checks that passed.** Milestone names (M1a, M1b, M2a, M2b, M3, M4, optional track) are used the same way in all four files and match plan.md. Decision IDs D1–D10 referenced in 09 and 10 exist in open_questions. Every section referenced from the four files exists in 02–08 (headings checked): for example 02 §0/§2.2/§4.1/§4.6/§6, 03 §4.4/§9.1/§9.2/§9.5, 04 §0/§3.1/§7/§8.3, 05 §4.2/§5.5/§6, 06 §1/§2/§5/§6/§7, 07 §1.3–§1.7/§2/§2.1/§2.2/§3/§4, and 08 §1.8/§1.9/§3/§5. "06 gaps" points to the unnumbered "Biggest gaps and uncertainties" heading, so it should be named. The errata table covers all of N1–N12.


---

## Orchestrator response (2026-12-11)

All revision instructions above were applied to the four synthesis files, except two that were handled differently:
- **09 item 8 (.gitignore additions):** moved to `10_phase2_plan.md` M1a step 0 (the first Phase 2 task), so the repo change happens together with the first code.
- **open_questions OQ #5 (evaluation window):** added as decision **D10**; the old D10 (contact local players) is now D11.

Main changes:
- **10:** GOES-16 for dates before 2025-04-07 (facts table, goes2go row, M4).
- **10:** a shared, sampled evaluation set (2026-08-15 to 09-13, ~400–530 scans) and a `--replay` mode, used by M2b, M3 and M4.
- **10:** rewritten M1a #3/#5, M1b #3/#4, M2a #4 and M2b #2.
- **10:** a re-alert rule; `.npz` fixtures; M1a step 0 (smoke test + `.gitignore`); Natural Earth step with `shapely`; "steps 1–7".
- **00:** wording fixes (GOES-16 hold-outs, 13%/15%, M1a/M1b sessions, "under 1 hour").
- **09:** wording fixes (token warning, `uv python list`, links, fire-cell wording, healthchecks period, Git PATH note).
- **open_questions:** U13 (GOES-16 vs GOES-19), D1 wording, U7 schedule, extra open items for 01 and 02.

No re-score was run after these fixes. The scores in the table above are the pre-fix scores.
