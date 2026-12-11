# Phase 2 plan: build a wildfire alert system for Argentina

Written 2026-12-11 by the Phase 1 orchestrator. **This file is the input to the Phase 2 session and is meant to make sense on its own.** It links to the research files for evidence; it does not repeat their detail. Facts are as of December 2026.

---

## 0. Read this first (context for the Phase 2 session)

**Who you are building for.** One person, working a few hours a week, with basic Python and basic classic ML (random forests), no deep-learning or satellite experience, building with heavy AI help. Explain satellite terms in plain language when they first appear in code or docs.

**Hard constraints.**

| Constraint | Consequence for Phase 2 |
|---|---|
| Windows 11 Home laptop, i5-8250U, **8 GB RAM**, ~143 GB free disk, MX150 GPU unusable for training | Crop every satellite file to Argentina right after opening; never hold several full-disk arrays at once. Classic ML trains on the CPU. Deep learning only on Colab/Kaggle, and only in the optional track. |
| Budget ≈ $0 | Free data (NOAA, NASA), free tiers only. Nothing in M1–M4 costs money. |
| Short sessions | Each milestone step is sized to 1–2 sessions of 2–3 hours and ends in a working state. |
| Public GitHub repo (`fire-project`) | Secrets only in `.env` (already in `.gitignore`) and GitHub Actions Secrets. Never commit tokens, keys or data files. |
| Project folder is inside OneDrive | Keep downloaded data, the SQLite DB and large outputs in **`C:\fires-data\`** (outside OneDrive) so sync never copies half-written files ([07 §1.6](07_architecture.md)). |

**Prerequisites.** The user should have finished **Part A (steps 1–7)** of [`09_setup_checklist.md`](09_setup_checklist.md) before M1: Git on PATH, uv + Python 3.13, the `C:\fires-data\` folder, a Telegram bot token and chat ID, a FIRMS MAP_KEY, all in `.env`. **The first Phase 2 task is M1a step 0** (install smoke test and `.gitignore` update).

**Key facts the build depends on** (owner file in brackets; check them again if something fails):

| Fact | Value |
|---|---|
| GOES-East satellite | **GOES-19** (operational since 7 Apr 2025), bucket `noaa-goes19`, anonymous access. **Dates before 2025-04-07 are in `noaa-goes16`** (GOES-16, same 75.2°W slot, same ABI design; the final judge listed `noaa-goes16/ABI-L1b-RadF/2022/032/` and found nothing for 2022 in `noaa-goes19`). [02 §2] |
| GOES fire product | `ABI-L2-FDCF` (full disk, every 10 min, ~1.9 MB per file, NetCDF-4, lands on S3 ~20 s after the scan ends). Maturity: **Provisional**. [02 §1.1, §2.2] |
| Which FDC codes to alert on | **10, 11, 30, 31** (NOAA's advice for users with the lowest tolerance for false alarms). Optionally log 13/33 as "possible". On GOES-19 the temporal filter behind codes 30/31 has a known problem, so **do not treat 30/31 as proof of persistence**: apply your own persistence rule. [03 §4.3, 02 §2.2, 07 §1.3] |
| VIIRS satellites | **NOAA-20 and NOAA-21 only.** Suomi-NPP ended 2 Nov 2026. Terra MODIS ended 1 Dec 2026; Aqua expected to end ~Sep 2027. Do not build on MODIS or S-NPP. [02 §0] |
| FIRMS API | `https://firms.modaps.eosdis.nasa.gov/api/area/csv/[MAP_KEY]/[SOURCE]/[west,south,east,north]/[DAY_RANGE]`, SOURCE = `VIIRS_NOAA20_NRT` and `VIIRS_NOAA21_NRT`, DAY_RANGE 1–5, 5,000 transactions per 10 min. Argentina box ≈ `-73.6,-55.1,-53.6,-21.8`. Key-free 24 h files exist for a first test (`J1_VIIRS_C2_South_America_24h.csv`, `J2_…`). Latency for Argentina: "within 3 hours" (provider statement). [02 §4.1] |
| Faster VIIRS route (optional) | NOAA EFIRE files on AWS (`noaa-nesdis-n20-pds`, `noaa-nesdis-n21-pds`), median ~32–33 min after observation (one day measured). [07 §3] |
| goes2go pitfall | Pass `satellite=19` for live data and `satellite=16` for dates before 2025-04-07. Never rely on the `"east"` alias, which resolves to GOES-16 regardless of date. [06 §1] |
| Pixel size over Argentina | ~5 km² in the north to ~10 km² in Tierra del Fuego (view angle 31–63°). Argentina crop ≈ 1,010 × 1,255 pixels of the 5,424² full-disk grid. [02 §2.2] |
| Evaluation and matching parameters | All in [05 §5.5](05_datasets.md) (P1–P18). Do not invent new values; change them there. |
| Alert volume | ~40–150 new fire cells per day in the Argentina box in early December (low season); several times more in Aug–Sep. Individual messages for every fire are unreadable, so use areas of interest + a daily digest. [07 §1.5] |

**Errata: where the research files still disagree, use this.** The user ended the judge loop after round 2, so a few cross-file conflicts found by the round 2 judge were not fixed in the research files themselves ([judge/round_2.md](judge/round_2.md), N1–N12). Resolved here in favour of the file that owns each fact:

| Topic | Use this | Ignore |
|---|---|---|
| NOAA EFIRE VIIRS latency on AWS | **Median ~32–33 min, range ~10–60 min** after observation (07 §3; the judge re-measured 1,000 granules) | "~15–20 min" in 02 (one granule) |
| Static hot-spot mask default | **≥16 distinct days in a calendar year** + EOG flare sites + fixed industrial/volcano list, 2 km buffer; ≥10 days only as a tuning option (05 §5.5 P2) | "≥10 days" in 03 §9.2 and "many days" in 07 §1.4 |
| Event radius | ***r*(lat) = max(5 km, 1.5 × local pixel length)**: 5 km in most of Argentina, ~7 km in Tierra del Fuego (05 P9) | fixed "5 km" in 07 §1.4 |
| GOES-19 FDC codes 30/31 | Keep 10/11/30/31, but on GOES-19 treat 30/31 **like 10/11**: NOAA's GOES-19 ReadMe says the temporal filter "is not functioning as designed" (02 §2.2) | the "temporally filtered = already seen" reading in 01, 03, 07 |
| Persistence rule on the alert path | **≥2 of the last 3 scans** (07 §1.4) | the extra "or within 12 h" branch in 03 §9.2 step 7 (detector-version-2 experiment only) |
| Full Disk scan order | Swaths go west→east, **stepped north→south** (Kalluri et al. 2018, in 05 §4.2), so Argentina is scanned late in each 10-min sweep: observation → file ≈ 0.5–3 min (estimate; measure it in M2a) | "no official source on the swath order" in 07 §3 |
| JPSS 90-day archive | `VIIRS_EFIRE_VIIRSI_EDR` is **exempt** (02 §3.1) | the EFIRE caveat in 07 §3 |
| INPE 10-min feed covers Argentina? | **Yes, for the one day checked** (2026-12-10, down to 40.7°S; 02 §4.6). It keeps only ~3 days, so archive it yourself if you use it | "unconfirmed" in 05 and 08 |
| View angle of the 08 training box (15°S–55°S) | **≈18–63°** (Argentina alone 31–63°) | "30–63°" in 08 §1.8 |
| MapBiomas Fogo Brazil | Collection 5, 1985–2025 (05 §2.3) | Col. 4 / 2024 in 08 |
| EFIRE's role | Optional faster VIIRS route **after M2**; labels use FIRMS NOAA-20/21 nominal/high (05 P1) | "M1" or "label source" mentions in 07 §1.3 / 02 §6 |

---

## 1. MVP options compared

| | **A. Alerts from ready-made products** (FIRMS VIIRS, then GOES FDC) | **B. Own classical detector on GOES** | **C. Own deep-learning model** (Sentinel-2/Landsat or GOES time series) |
|---|---|---|---|
| What you build | Download → filter to Argentina → dedupe → Telegram | Read GOES L1b bands 7 and 14, brightness-temperature + contextual tests ([03 §9](03_methods_classical.md)) | Train a U-Net or temporal network on labelled imagery ([04 §8.3](04_methods_ml.md)) |
| Time to first alert | **1–2 sessions** | ~6–10 sessions (needs A's pipeline anyway) | ~10–20 sessions, plus GPU quota juggling |
| Skills needed | HTTP, pandas, a Telegram API call | + NetCDF/xarray, satellite geometry, thresholds | + PyTorch, GPUs, large datasets |
| Latency for Argentina | FIRMS ≤3 h; GOES FDC ~1–13 min after the file lands on an always-on host | Same as FDC (10-min data) | Sentinel-2/Landsat: hours to days (not an alert source); GOES temporal: 10 min |
| Expected quality | Good: NASA/NOAA validated algorithms. FDC misses many small fires in Patagonia ([03 §4.4](03_methods_classical.md)) | Worse than FDC at first (no atmospheric/emissivity corrections) | Unknown for Argentina; no published Argentine model |
| Runs on the laptop? | Yes | Yes (cropped ~5 MB per band) | Training no; inference yes |
| Cost | $0 | $0 | $0 with free GPU quotas, which are not guaranteed ([07 §2.1 K](07_architecture.md)) |
| Risk | Depends on upstream feeds | Many false alarms until tuned | High effort before anything works |

**Recommendation: A first, then grow into B and a classic-ML model, with C as an optional learning track.** A gives a working alert in one or two sessions and builds the pipeline (ingest, state, dedup, alerting, monitoring, evaluation) that B and the ML model plug into later. This is the order the research converged on ([02 §6](02_data_sources.md), [07 §4](07_architecture.md), [04 §7.2](04_methods_ml.md)). The milestone names below (M1–M4) are used across all research files ([plan.md](plan.md), "Shared conventions").

---

## 2. Target architecture (built up across milestones)

One Python package with a single **"run once"** entry point: ingest → detect → post-process → alert → store → heartbeat, then exit. It is idempotent: it remembers the last file / acquisition time it processed ("watermarks"), so running it twice sends nothing new. The same command runs on the laptop (Task Scheduler), on GitHub Actions (cron) or on a VM (systemd timer) with no code change. Details and diagram: [07 §4](07_architecture.md).

**Detector contract (never changes between milestones)** ([07 §1.3](07_architecture.md)):

| Element | Content |
|---|---|
| Input | A `Scene`: sensor id, scan start/end time, cropped arrays or product rows, lat/lon of the crop, quality masks |
| Output | A list of `Detection` records: `lat, lon, time_utc, sensor, detector_name, detector_version, confidence (0–1), frp_mw (optional), pixel_area_km2 (optional), source_file` |
| Rule | Detectors are stateless: they never send alerts or touch the database. State lives in post-processing. |

Detectors by milestone: `firms_passthrough` (M1) → `fdc_passthrough` (M2) → `classic_threshold` (M3) → `rf_pixel` (M4).

**Suggested repository layout** (a suggestion; Phase 2 may adjust it, but keep the stage boundaries):

| Path | Purpose |
|---|---|
| `pyproject.toml`, `uv.lock` | uv project, Python 3.13, dependency groups `core`, `geo`, `ml-local`, `ml-cloud` ([06 §7](06_open_source.md)) |
| `src/fires/ingest/` | `firms.py`, `goes.py` (later `efire.py`) |
| `src/fires/detectors/` | one module per detector, all implementing the contract |
| `src/fires/postprocess.py` | country mask, static mask, clustering into incidents, persistence, tiers |
| `src/fires/alert.py` | Telegram send, digest, throttling |
| `src/fires/store.py` | SQLite (incidents, detections, watermarks) + Parquet archive |
| `src/fires/run_once.py` | the pipeline entry point (`--dry-run` prints instead of sending) |
| `src/fires/evaluate.py` | metrics from [05 §5.5](05_datasets.md) (from M2b) |
| `config/settings.toml` | areas of interest, which detectors run, thresholds; **no secrets** |
| `tests/` with `tests/fixtures/` | small saved sample files: a FIRMS CSV, and one cropped FDC window saved as **`.npz`** (< 1 MB). Not `.nc`: `.gitignore` excludes `*.nc` |
| `.env` (git-ignored) | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `FIRMS_MAP_KEY`, `HEALTHCHECK_URL`, `FIRES_DATA_DIR=C:\fires-data` |

**Rules for every milestone.** Use the facts table in §0; if one turns out wrong, fix the research file that owns it and note it in `open_questions.md`. Every milestone ends with tests passing, a short entry in a `CHANGELOG.md`, and a local commit. Never commit `.env`, data files, state files or model files (see `.gitignore`, extended in M1a step 0).

**Shared evaluation set (used from M2b on).** Every detector is scored on the **same sampled set**, so that comparisons are fair and fit the disk and time budget:
- **Window:** 2026-08-15 to 2026-09-13 (peak season, GOES-19 era, NOAA-20/21 reference available).
- **Scans:** the Full Disk scans within ±5 min of each NOAA-20/21 overpass of Argentina in that window (~4–8 per day, ~120–240 scans), **plus 2 full days** at 10-min cadence (288 scans) for false-alarm-per-day and latency counts. That is ~400–530 scans: ~1 GB of FDC files, or ~25–30 GB of L1b bands 7 + 14, downloaded, cropped and deleted as you go.
- **Replay mode:** `run_once --replay START END --no-alert` runs the chosen detectors over archived files instead of live ones and writes detections to a separate table. M2b, M3 and M4 all use it.

---

## 3. Milestone roadmap

Each step lists its goal, inputs, outputs, **acceptance criteria** (all must pass) and **how a judge checks it**. A "judge" here is a fresh reviewer (a person or an AI agent) who did not write the code. They run the listed commands on a clean clone with the user's `.env`.

### M1a: First end-to-end alert from FIRMS (1–2 sessions)

- **Goal:** data in, alert out. The smallest possible working loop.
- **Inputs:** FIRMS area API (`VIIRS_NOAA20_NRT`, `VIIRS_NOAA21_NRT`, Argentina box, DAY_RANGE=1), `.env` with MAP_KEY and Telegram token/chat ID. For a first test without the key: the key-free `J1_…/J2_…_South_America_24h.csv` files.
- **Steps:**
  0. **Install smoke test and repo hygiene (~15 min, first task of Phase 2).** Create the uv project on Python 3.13 with the `core` group (`requests`, `pandas`, `python-dotenv`, `shapely`, `pytest`) and confirm the imports work (the `geo` half of the 06 §7 smoke test waits until M2a). Add `*.db`, `*.sqlite`, `*.parquet`, `*.pkl`, `*.cbm` to `.gitignore`, so state and model files are never committed.
  1. Get an Argentina outline: the Natural Earth "Admin 0 – Countries" layer (naturalearthdata.com, 1:10m or 1:50m), keep the feature whose `ADMIN` is `Argentina`, and save it as a small **GeoJSON** under `config/` (not the `.zip`, which `.gitignore` excludes).
  2. Fetch both FIRMS sources → keep confidence nominal/high → keep points inside the outline → print a summary → send **one** Telegram message (count of detections, top 5 by FRP with lat/lon, acquisition time in UTC and Argentina time, an OpenStreetMap link per point). Log the send time (`sent_at_utc`) and the `message_id` that Telegram returns.
- **Outputs:** `run_once` command; one Telegram message per run; a log line per run.
- **Acceptance criteria:**
  1. `uv run python -m fires.run_once --dry-run` exits with code 0 and prints the number of detections and the sources used (`VIIRS_NOAA20_NRT`, `VIIRS_NOAA21_NRT`, never `VIIRS_SNPP_NRT`).
  2. Every printed detection lies inside the Argentina outline (a test asserts this on a saved fixture CSV that also contains points from Chile and Brazil).
  3. A run without `--dry-run` logs a Telegram `message_id` and a `sent_at_utc` no more than 60 s after the run started fetching, and the user's screenshot shows that message.
  4. `uv run pytest` passes, with at least 3 tests (CSV parsing, Argentina filter, message formatting).
  5. No secrets in git: `git ls-files` lists no `.env` file, and searching the repository (`git grep -F`) for the actual token, chat-ID and MAP_KEY values from the user's `.env` finds nothing.
- **Judge checks:** runs criteria 1, 4 and 5 on a clean clone with the user's `.env`; compares the log line with the user's screenshot (criterion 3); reads the fixture test (criterion 2).

### M1b: Make it a real alert service (1–2 sessions)

- **Goal:** runs on its own, sends each fire once, and tells you when it breaks.
- **Inputs:** M1a code; healthchecks.io check URL; the user's areas of interest (provinces or polygons; default: whole country digest only).
- **Steps:** SQLite store in `C:\fires-data\` (laptop) or a small JSON state file on a `data` branch (Actions) → cluster detections into incidents with the [05 §5.5](05_datasets.md) P9–P10 rules (radius 5 km in most of Argentina, link ≤24 h, close after 72 h) → individual messages only for **new** incidents inside areas of interest, capped (e.g. 30/day). **Re-alert rule:** an incident gets a second individual message only when its tier goes up (e.g. `probable` → `confirmed`, from M2a on), and never more than once per 3 h → one **daily digest** (counts per province + top incidents) → static hot-spot mask, starting with known flare/industrial sites from [05 §5.5](05_datasets.md) P2 (b)–(c) → healthchecks.io ping at the end of each run → schedule: Windows Task Scheduler every 15 min while developing, then **GitHub Actions every 15 min** on odd minutes (see decision D2 in [open_questions.md](open_questions.md)).
- **Outputs:** scheduled runs, incident table, digest, heartbeat.
- **Acceptance criteria:**
  1. Running `run_once` twice in a row against the same data sends **0** messages the second time (test with a fixture and with a live dry run).
  2. Over 3 consecutive days of scheduled runs, healthchecks.io shows no missed period longer than 1 hour (screenshot or the check's log), and the digest arrives each day.
  3. In the `alerts_sent` table (or state file), no incident has two individual messages less than 3 h apart, and every second message is linked to a tier upgrade.
  4. A simulated upstream failure (a `--simulate-fetch-error` flag, or a wrong FIRMS host in a test config) makes the run exit non-zero and send healthchecks.io's `/fail` signal. The next normal run recovers and sends nothing twice. (With the network fully off no ping can be sent; then healthchecks.io itself marks the check "Down" after the grace period.)
  5. Tests cover the clustering rule with a hand-made case: two points 3 km and 2 h apart → one incident; two points 20 km apart → two incidents.
- **Judge checks:** reads the run log or the `alerts_sent` table for 3 days; reruns the dedupe test; inspects the Actions workflow for secrets handled via `${{ secrets.* }}` only.

**After M1b the user has a working free fire-alert service for Argentina with ≤3 h latency.** Everything after this improves speed and quality without changing the pipeline.

### M2a: Add GOES-19 FDC as the fast source (2 sessions)

- **Goal:** alerts within minutes of a 10-minute GOES scan, not hours.
- **Inputs:** `noaa-goes19/ABI-L2-FDCF/<year>/<day-of-year>/<hour>/` (anonymous S3 via `s3fs`, or goes2go with `satellite=19`); add the `geo` dependency group.
- **Steps:** run the `geo` half of the 06 §7 smoke test (imports, goes2go `satellite=19` returns a `noaa-goes19` path) → healthchecks period down to 10 min if the schedule moves to 10 min → list the newest file (watermark = last key processed) → open with xarray → crop to the Argentina window **before** loading arrays → convert the fixed-grid `x`/`y` scan angles to lat/lon with pyproj ([06 §2](06_open_source.md)) → keep `Mask` codes 10, 11, 30, 31 (log 13/33 as `possible`) → `fdc_passthrough` emits Detections with `Power` as FRP → **persistence:** an individual GOES alert needs the same pixel or a ±1 neighbour in ≥2 of the last 3 scans ([07 §1.4](07_architecture.md)) → **tiers:** `possible` / `probable` (persistent FDC) / `confirmed` (VIIRS match within [05 §5.5](05_datasets.md) P11 radius and window) → alerts and digest now say which tier and which sensors.
- **Outputs:** `fdc_passthrough` detector; GOES detections in the incident table; tiered alerts.
- **Acceptance criteria:**
  1. Processing one FDC file uses < 1 GB of RAM (measure peak memory once and record it) and finishes in < 60 s on the laptop.
  2. A unit test with a saved cropped FDC fixture (`.npz`) checks that only codes 10/11/30/31 become candidates and that one known pixel converts to the right lat/lon within 1 km.
  3. Over 24 h of runs (laptop or VM; GitHub Actions is acceptable if it runs every 10 min), at least one GOES-only incident is later matched by VIIRS, and the log shows its GOES first-detection time earlier than its first VIIRS time.
  4. Latency report for 24 h, p50 and p95: (a) from the `e` (scan end) time of the scan that made the incident `probable` to the Telegram send, and (b) from the first scan that showed the pixel to the send. On an always-on host (laptop or VM), (a) p50 must be < 5 min. On GitHub Actions, report the numbers without a pass mark (they depend on GitHub's scheduler, decision D2).
- **Judge checks:** reruns the unit test; reads the 24 h latency report and one matched incident; spot-checks one alerted pixel against the FIRMS map.

### M2b: Evaluation harness and web map (2 sessions)

- **Goal:** measure quality before trying to beat it. Without this, M3 and M4 can't be judged.
- **Inputs:** the **shared evaluation set** (§2: 2026-08-15 to 2026-09-13, sampled scans + 2 full days), replayed through `fdc_passthrough` with `--replay`; FIRMS VIIRS archive (`_SP` sources, or NRT older than 7 days) as reference; [05 §5.5](05_datasets.md) parameters P1–P18.
- **Steps:** build the replay mode → `evaluate.py` scores the **`fdc_passthrough` detections only** (not the whole incident table, which also holds FIRMS-derived incidents and would make a VIIRS comparison circular): event-level precision, recall, F1, false positives per day (and per 100,000 km²) on the 2 full days, detection latency vs first VIIRS for new ignitions, stratified by day/night and latitude band (P14–P18) → a Folium map of the last 7 days' live incidents published to GitHub Pages.
- **Outputs:** a Markdown evaluation report for the shared evaluation set; the public map.
- **Acceptance criteria:**
  1. One command regenerates the report, and it contains every table listed in P14–P18.
  2. M2 (FDC codes 10/11/30/31) event-level precision vs VIIRS + delayed confirmation is reported **with a 95% confidence interval**. This is the pass condition. The ≥ 0.5 target from [05 §5.5](05_datasets.md) is informational: if precision is lower, record it and try tuning persistence or the static mask before M3.
  3. A test checks the matcher on a hand-made case (one hit, one false alarm, one miss → precision 0.5, recall 0.5).
  4. The map URL loads and shows incidents with tier and time.
- **Judge checks:** regenerates the report from the command; checks the hand-made test; opens the map.

### M3: Own classical detector on GOES-19 bands (3–4 sessions; estimate, as the pipeline, replay mode and evaluation already exist)

- **Goal:** understand fire detection by building it, and create the features M4 will reuse.
- **Inputs:** GOES-19 L1b (`ABI-L1b-RadF`) bands 7 (3.9 µm) and 14 (11.2 µm), optionally band 2 by day; or the multiband `ABI-L2-MCMIPF` + cloud mask `ABI-L2-ACMF`. Detector design: [03 §9.2](03_methods_classical.md) (detector version 1: block-outs, cloud mask, candidate filter, background window, contextual tests, static mask, persistence).
- **Data budget:** do **not** download continuously (~7–10 GB/day for three bands, [02 §6](02_data_sources.md)). Tune on fire-season days **outside** the shared evaluation window (e.g. ~20 days of Aug–Oct 2025, GOES-19 era), using scans within ±5 min of VIIRS overpasses plus a few full days for false-alarm counts. Crop and delete originals immediately.
- **Outputs:** `classic_threshold` detector plugged into the same pipeline (it can run in shadow mode: detections stored and evaluated, not alerted).
- **Acceptance criteria:**
  1. One full-disk file → cropped detections in < 2 min and < 2 GB RAM on the laptop.
  2. On the shared evaluation set (via `--replay`), the M2b report is produced for M3 next to M2. **Target: M3 event-level F1 ≥ 0.8 × M2's F1** (honest first goal; M3 is expected to be worse than FDC at first, [03 §9.5](03_methods_classical.md)), with FP/day reported.
  3. The tuned constants and the grid search that chose them are saved in `config/` and described in a short `docs/m3_detector.md` written for a beginner.
- **Judge checks:** runs the detector on one saved file; regenerates the comparison report; checks the constants file matches the report.

### M4: Own classic-ML model (RF / CatBoost) (4–6 sessions; 04 §8.3 estimates 6–10 from scratch, but M2–M3 already built file reading, cropping, matching and evaluation)

- **Goal:** a learned detector that beats FDC over Argentina on the same evaluation.
- **Inputs:** labels from VIIRS NOAA-20/21 (and S-NPP archive before Nov 2026) matched to GOES scans using [05 §5.5](05_datasets.md) P1–P8 (pixel time per row, ±2.5 min, 3×3 rule, 500 negatives per frame at 1:20, cloudy pixels never negative). **Which VIIRS time:** FIRMS `acq_time` is per scan line and comes in steps of a few minutes, about as wide as the ±2.5 min window. Use the GOES pixel time vs the VIIRS `acq_date`+`acq_time` of each point, and log how many labels fall within 1 min of the window edge. If that is more than ~20%, widen the window to ±5 min and note it in 05 §5.5. Training region and hold-outs: [08 §1.8](08_regional_context.md) (hold out Corrientes 2022, Delta 2022, Córdoba 2024, Chubut 2026, La Pampa 2024–25). **Start with the Argentina crop window only** (the size every RAM and disk estimate assumes); add the neighbouring biomes of the full 08 box (15°S–55°S, 75°W–44°W, roughly 1.5–2× the pixels) in a second training run if Argentina alone has too few fire labels. Features: per-pixel bands and band differences, 3×3 neighbourhood statistics, view and sun angles, and M3's background statistics. Recipe reference: Vanunu et al. 2026 ([04 §3.1, §8.3](04_methods_ml.md)); its GitHub code has **no license**, so read it but write your own.
- **GOES-16 for older dates.** Four of the five hold-out events (Corrientes 2022, Delta 2022, Córdoba 2024, La Pampa 2024–25) and every training season before 2025-04-07 come from **GOES-16** (`noaa-goes16`, goes2go `satellite=16`): same slot and instrument design, but a different calibration and product versions. Store the satellite on every row, report hold-out scores per satellite, and train on GOES-19 seasons (Aug–Oct 2025 and 2026, outside the shared evaluation window) first. Only Chubut 2026 is a GOES-19 hold-out.
- **Before training:** confirm the per-pixel scan-time estimate over Argentina from a real file's time variables ([05 §6](05_datasets.md) gap 3).
- **Data budget (sampling rule).** Downloading every scan of a hold-out window is ~50 GB per week of bands 7 + 14 (hundreds of GB per event), more than the 143 GB disk. Download only (a) the full-disk scans within ±5 min of each NOAA-20/21 overpass of the box, for training and pixel scores, and (b) 2 full days of 10-minute scans per hold-out event, for false-alarm and latency counts. Crop each file to the event box immediately and delete the original. Keep a running total of GB downloaded and stop at ~60 GB per session.
- **Outputs:** `rf_pixel` detector loading a model file (kept out of git or attached to a GitHub Release); a training notebook or script that runs on the laptop CPU.
- **Acceptance criteria:**
  1. The labelled table is built from a script, fits in < 2 GB RAM, and its row counts (fire / non-fire per month and latitude band) are logged.
  2. No hold-out region/window appears in training (a test asserts it on the table).
  3. On the hold-out events (sampled as above) and the shared evaluation set, M4 event-level F1 **≥ M2's**, with night-time recall reported separately. Stretch goal: beat M2 F1 by ≥ 0.05.
  4. Because labels come from VIIRS, also report precision against delayed confirmation (MapBiomas Fuego / IDECOR, P12) so the score is not only "agrees with VIIRS" ([04 §0](04_methods_ml.md) caveat 1).
  5. Training finishes in < 1 h on the laptop CPU.
- **Judge checks:** reruns the hold-out test; regenerates the report; checks the label script against P1–P8.

### Optional learning track (any time after M1b)

Deep learning is not needed for the alert path. Good first exercises, in order: (1) run the pretrained Pereira Landsat-8 U-Net-Light on a few patches, then retrain on Colab/Kaggle; (2) the Sentinel-2 California benchmark on a free Kaggle T4; (3) add lag (time) features to M4 before trying a GRU on GOES time series. Details and costs: [04 §8.3](04_methods_ml.md). GPU quotas are not guaranteed ([07 §2.1 K](07_architecture.md)).

---

## 4. Hosting path

| Stage | Where it runs | Why |
|---|---|---|
| M1a | Laptop, run by hand | Simplest |
| M1b | Laptop Task Scheduler, then **GitHub Actions every 15 min** (public repo: free) | Always on without a server. Caveats: 5-min minimum, runs can be delayed or dropped, workflows auto-disable after 60 days without repo activity, and GitHub's terms restrict Actions use "unrelated to" the software project (decision D2) |
| M2+ | GitHub Actions every 10 min, or a free/cheap VM (Oracle Always Free, or Hetzner at ~€5.50/month) | GOES latency benefits from 1–2 min polling on an always-on host |
| Training | Laptop CPU (M4); Colab/Kaggle only for the optional DL track | — |

Full comparison and costs: [07 §2](07_architecture.md).

---

## 5. Known risks for Phase 2

| Risk | Mitigation |
|---|---|
| GOES-19 FDC is still "Provisional" and its temporal filter is unreliable | Own persistence rule; VIIRS confirmation tier; measure precision in M2b |
| FDC misses most small fires: it detected 13% (Patagonia) and 15% (Amazon) of fires that VIIRS saw as a single pixel (GOES-16, 2022; [03 §4.4](03_methods_classical.md)) | Expect it; report recall by latitude band; it is the reason M3/M4 exist |
| Alert flood in Aug–Sep | Areas of interest + digest + daily cap from M1b |
| GitHub Actions schedule delays / terms | Healthchecks; plan a VM move at M2 if needed |
| Upstream outages or renamed products | Data-freshness checks ([07 §1.7](07_architecture.md)); facts table in §0 says which research file to re-check |
| No event-level Argentine ground truth | VIIRS weak labels + MapBiomas Fuego / IDECOR delayed confirmation ([05](05_datasets.md)) |
| Windows install problems (GDAL, satpy) | uv + wheels first; Miniforge fallback ([06 §7](06_open_source.md)) |

Open decisions and unknowns: [open_questions.md](open_questions.md).
