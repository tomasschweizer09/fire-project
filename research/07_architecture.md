# W7: System architecture and deployment

Researcher W7. Researched 2026-12-09. Scope: how to build an end-to-end near-real-time fire alert system for Argentina at about zero cost, where it can run, and how fast each data source can realistically be.

Related files (not duplicated here):
- Sensor and product details (bands, resolution, overpass times, licences): `02_data_sources.md`
- Detection algorithms and false-alarm physics: `03_methods_classical.md`
- Evaluation (matching detections, false positives per day, latency measurement): `05_datasets.md`
- Libraries (satpy, goes2go, xarray, earthaccess, and others): `06_open_source.md`

Labels used: **FACT** (from a cited source), **MEASURED** (a small check I ran on 2026-12-09 against a public endpoint), **INFERRED** (my own reasoning, explained), **RECOMMENDATION** (my advice).

---

## 0. Summary

- **Fastest free data for Argentina is GOES-19 (GOES-East) on AWS.** In a sample I measured, the ready-made Fire Detection product (FDC, Full Disk) was in the public S3 bucket about 10 to 20 seconds after NOAA created the file, and about 10 minutes after the scan started [S2][S3]. NOAA publishes SNS "new object" topics for each GOES bucket, but they accept **only Lambda and SQS subscribers** [S1]. That means you need an AWS account. Polling the bucket listing needs no account.
- **FIRMS (VIIRS/MODIS) is the easiest source, but slower.** You get a free MAP_KEY with a limit of 5,000 transactions per 10 minutes [S6]. You query a bounding box for 1 to 5 days at a time [S7]. The sub-minute URT and 20 to 30 minute RT feeds cover only the US and Canada [S7][S11]. Argentina gets standard NRT (stated as ≤3 h by NASA; see the latency section for caveats).
- **Hosting.** GitHub Actions cron is free for public repos [S27], but the minimum interval is 5 minutes, runs may be delayed or dropped [S26], and GitHub's terms restrict Actions use that is "unrelated to" the software project [S29]. The most capable free always-on VM is Oracle Always Free. Its Ampere A1 allowance was cut to 2 OCPU / 12 GB on 2026-06-15 [S32][S34], and idle instances can be reclaimed [S32].
- **RECOMMENDATION.** Write one Python "run once" pipeline with a pluggable `detector` stage. Run it first on the laptop, then on GitHub Actions every 10 to 15 minutes for always-on coverage. Start with GOES-19 FDC plus FIRMS NRT as the detectors, Telegram for alerts, and a Folium map on GitHub Pages. Later, move the same code to an always-on VM and swap in a custom detector.

---

## 1. Reference pipeline, stage by stage

```
 [Ingest] -> [Preprocess] -> [Detect (pluggable)] -> [Post-process] -> [Alert] 
     |             |                  |                    |              |
     +-------------+------------------+--------------------+--> [Storage] + [Monitoring]
```

### 1.1 Ingest: polling vs push

| Source | Push option | Poll option | Notes |
|---|---|---|---|
| GOES-19 / GOES-18 on AWS (`noaa-goes19`, `noaa-goes18`, us-east-1) | SNS topics `arn:aws:sns:us-east-1:123901341784:NewGOES19Object` and `...:NewGOES18Object` (also `NewGOES16Object`, `NewGOES17Object`) [S1] | Anonymous S3 listing (`aws s3 ls --no-sign-request s3://noaa-goes19/`) [S1], or plain HTTPS `ListObjectsV2` (MEASURED [S2]) | FACT: each topic "allows only Lambda and SQS protocols" [S1], so there is no email or HTTP push. GOES-19 became operational GOES-East in April 2025. GOES-16 distribution is off and GOES-17 is in storage [S1]. Path layout: `<Product>/<Year>/<DayOfYear>/<Hour>/<file>` [S4]. |
| FIRMS (NASA) | No push API found. FIRMS has e-mail "Fire Alerts" [S13], but their latency and cadence are not documented on the notes page | REST: `/api/area/csv/[MAP_KEY]/[SOURCE]/[west,south,east,north]/[DAY_RANGE]` [S7] | Sources: `VIIRS_SNPP_NRT`, `VIIRS_NOAA20_NRT`, `VIIRS_NOAA21_NRT`, `MODIS_NRT`, `LANDSAT_NRT` (US/Canada only), plus `_SP` archive versions. DAY_RANGE is 1 to 5 [S7]. The `country` endpoint was marked "currently unavailable" on 2026-12-09 [S5], so use a bounding box. Also, public 24 h CSVs per region exist (e.g., `J1_VIIRS_C2_South_America_24h.csv`, ~625 KB on 2026-12-09, MEASURED [S14]). |
| FIRMS geostationary layers (GOES FDC, etc.) | None | Map viewer only | FACT: GOES/Himawari every 10 min, Meteosat every 15 min, latency "roughly 30 minutes or less", provisional. The blog describes map access, not an API [S10]. Not in the API SOURCE list [S7]. The FIRMS wiki (updated 2026-04-16) lists the geostationary, NOAA-21 and STA additions as blog posts [S8]. |
| NASA Earthdata / LANCE (raw VIIRS/MODIS granules) | None verified | Search and download with an Earthdata login (tooling in `06_open_source.md`) | GAP: the earthdata.nasa.gov pages returned HTTP 403 to automated fetching on 2026-12-09, so LANCE details are not verified here. See `02_data_sources.md`. |
| Sentinel-3 SLSTR FRP (NRT) | EUMETSAT Data Store notifications: **unverified** (the doc portal did not render for the fetcher) | EUMETSAT Data Store APIs | FACT: NRT FRP is "generated and maintained by EUMETSAT"; NRT means "less than 3 hours after data acquisition" [S19]. |
| Copernicus Data Space (Sentinel-1/2/3 catalogue) | Subscriptions API, PUSH (to your endpoint) or PULL (queue) | OData/STAC search | FACT: at most 2 running subscriptions per user. The PULL queue holds up to 100,000 notifications. A subscription is paused after 60 days with no activity [S23]. |

**Push vs poll for GOES (INFERRED trade-off):**
- **Push (SNS → SQS in your AWS account → your poller, or SNS → Lambda).**
  - Latency: seconds after the file lands.
  - Cost: SNS deliveries to Lambda/SQS have no per-message charge, but the data transfer is billed at internet rates [S41]. SQS gives 1 million requests per month free [S42], and Lambda 1M requests plus 400,000 GB-s [S40].
  - Volume risk: the topic announces *every* object in the bucket (all products and sectors). Unfiltered volume could exceed the free tiers. Subscription filter policies can cut it down [S43]. Attribute-based filtering is free, but payload-based filtering is billed per data scanned, with a minimum of 1 KB per message, and filtered-out messages count too [S41].
  - GAP: I could not verify whether NOAA's messages carry usable attributes. Treat push as a later optimisation and set an AWS budget alarm.
- **Poll (list the `ABI-L2-FDCF/<year>/<doy>/<hour>/` prefix every 1 to 2 minutes).**
  - No account and no cost.
  - Adds up to one poll interval of latency.
  - Needs a "last processed key" watermark, which is simple because filenames contain the scan-start (`s`), scan-end (`e`) and creation (`c`) times [S4].

### 1.2 Preprocessing (8 GB RAM laptop)

Data sizes (MEASURED, GOES-19, 2026-12-08 15:00–16:00 UTC, Full Disk, 10-minute cadence) [S2][S3]:

| Product | File size | Files/day | Volume/day |
|---|---|---|---|
| `ABI-L2-FDCF` (fire product, full disk) | ~1.9 MB | 144 | ~275 MB |
| `ABI-L1b-RadF` band 7 (3.9 µm) | ~23 MB | 144 | ~3.3 GB |

INFERRED guidance:
- **Crop before loading.** The GOES full disk at 2 km is a fixed 5,424 × 5,424 grid. Compute the row/column window that covers Argentina once, using the geostationary projection (libraries in `06_open_source.md`). Then read only that window lazily with xarray. Argentina's window is very roughly ~5% of the disk, so a band crop is a few MB in memory. RAM is not a constraint for 2 km products. Avoid the 0.5 km band 2 full disk (~21,696² pixels) on the laptop.
- **Detect in the native grid and reproject only the outputs.** Convert detected pixel centres to lat/lon. Do not resample whole images. This is cheaper and avoids smearing small hot pixels.
- **Argentina bounding box** for FIRMS queries: about `-73.6,-55.1,-53.6,-21.8` (west,south,east,north) (INFERRED from national extent). Then filter to the national polygon in post-processing to remove Chile, Uruguay, Paraguay, Bolivia and Brazil.
- **Do not archive raw L1b continuously** (3.3 GB/day for one band). Keep detections, plus small crops around detections for later labelling (`05_datasets.md`).

### 1.3 Inference: the pluggable detector stage (RECOMMENDATION)

Define a single contract so the pipeline never changes when the detector does:

| Contract element | Content |
|---|---|
| Input | A `Scene`: sensor id, scan start/end time, cropped arrays (bands or product layers), lat/lon of the crop, and quality masks |
| Output | A list of `Detection` records: `lat, lon, time_utc, sensor, detector_name, detector_version, confidence (0–1), frp_mw (optional), pixel_area_km2 (optional), source_file` |
| Rule | The detector is stateless (it never sends alerts or reads the DB). State lives in post-processing. |

Detector implementations, in order of build:
1. `fdc_passthrough`: reads GOES FDC `Mask`, `Power` and `Temp` and keeps the high/medium-confidence fire classes. Class codes and the filtered variants are covered in `03_methods_classical.md`; the GEE catalog lists the mask categories [S16].
2. `firms_passthrough`: converts FIRMS CSV rows into Detections.
3. `classic_threshold`: your own brightness-temperature test on L1b bands 7 and 14 (`03_methods_classical.md`).
4. `rf_pixel`: a random forest on per-pixel features, trained in Colab/Kaggle on FIRMS-labelled crops (`04`, `05`). It is loaded from a model file, so inference on the laptop CPU is cheap (INFERRED).

Because the GOES L1b and FDC files arrive at almost the same time (L1b band 7 landed ~5 s before FDC in my sample [S2][S3]), a custom detector does not cost latency. It only adds your processing time.

### 1.4 Post-processing: dedup, static sources, confirmation

INFERRED design (thresholds are starting points to tune with `05_datasets.md` metrics):

| Step | What it does | Starting parameters |
|---|---|---|
| National mask | Drop detections outside Argentina's polygon | n/a |
| Static hot-spot mask | Drop or flag detections inside known persistent heat sources (gas flares, industry, volcanoes) | FIRMS publishes an experimental "Static Thermal Anomalies" (STA) mask. It is built from 2023 MODIS + VIIRS detections summarised on a 400 m grid, keeping cells with ≥5 detections, filtered against industrial inventories [S9]. No download format is documented, so it is view-only in the FIRMS map. Rebuild a similar mask yourself from the FIRMS archive (`_SP` sources [S7]) for Argentina. Vaca Muerta flaring is an obvious target (W8). |
| Spatial clustering | Merge adjacent fire pixels into one "event" | Cluster radius ≈ 2 pixels: ~5 km for GOES (2 km nominal, larger at Argentine latitudes [S10]) and ~1 km for VIIRS 375 m |
| Temporal dedup / incident tracking | One incident = an open cluster. New detections within radius R and window T update it. Only a *new* incident triggers an alert. Updates are throttled (e.g., at most 1 message/incident/3 h). | R = 5 km, T = 12 h. Close the incident after T with no detections. |
| Persistence check (GOES) | Single-scan GOES detections are noisy. Require ≥2 of the last 3 scans (10-minute cadence) before alerting. | Adds 10–20 min latency in exchange for fewer false alarms |
| Cross-sensor confirmation | Upgrade an incident's status when another sensor sees it (e.g., VIIRS NRT within 3 km and ±6 h) | Alert tiers: `possible` (GOES, 1 scan; not sent or sent silently), `probable` (GOES persistent), `confirmed` (GOES + VIIRS/MODIS, or VIIRS alone with nominal/high confidence) |

Reference point: NOAA's experimental Next Generation Fire System (NGFS) uses GOES spatial and temporal metrics with event-based outputs. It covers the US and only "partial coverage of surrounding countries", so not Argentina [S60]. It shows the incident-based design is the norm.

### 1.5 Alerting

**Telegram (primary, RECOMMENDATION)**

| Topic | Fact |
|---|---|
| Setup | Create the bot with @BotFather and get a token. Requests go to `https://api.telegram.org/bot<token>/METHOD` [S24][S25]. You message the bot once, then read your `chat_id` via `getUpdates`. Updates come either by long polling (`getUpdates`) or a webhook, never both [S24][S25]. A send-only alert bot needs neither after setup. |
| Limits | About 1 message/second per chat, 20 messages/minute in a group, and about 30 messages/second for bulk broadcasts [S24]. Text is 1–4,096 characters; photos up to 10 MB [S25]. |
| Version | Bot API 10.5, 2026-11-22 [S25] |
| Content | INFERRED: tier, lat/lon, Google Maps/OSM link, time (UTC and Argentina time, UTC−3), sensor(s), FRP, and a link to the web map. Optionally a small PNG crop. |
| Secrets | Keep the token in `.env` locally and in GitHub Actions Secrets in the cloud. Never commit it (CLAUDE.md rule). |

**E-mail.** Secondary channel. Not researched in depth. Monitoring (healthchecks.io) already sends e-mail [S50].

**Web map.** Folium builds Leaflet maps from Python [S56]. Write the map to HTML or GeoJSON and publish with GitHub Pages. Limits: 1 GB site, 100 GB/month soft bandwidth, 10 builds/hour soft limit (the limit does not apply when publishing through a custom Actions workflow), and a 10-minute deploy timeout [S31]. Hugging Face *static* Spaces are a free alternative host [S47].

### 1.6 Storage

| Option | Fit | Key limits |
|---|---|---|
| SQLite file | Incidents, detections, watermarks. One writer at a time, which fits a single pipeline [S55]. | SQLite warns against network filesystems because of broken locking [S55]. INFERRED: keep the DB **outside the OneDrive-synced project folder** (e.g., `C:\fires-data\`), because sync clients can copy a half-written file. |
| Parquet (daily partitions) | Append-only archive of all detections for analysis and training labels | Libraries in `06_open_source.md` |
| Git repo ("git scraping") | When running on GitHub Actions, runners are ephemeral. Commit small state files (open incidents as JSON/GeoJSON, daily CSVs) back to the repo. The commit history becomes a changelog [S57]. | Artifacts 500 MB and cache 10 GB per repo on Free [S27][S28]. INFERRED: don't commit a binary SQLite file every 10 minutes (repo bloat). Use a separate `data` branch and prune. |
| Neon (hosted Postgres) | Shared state between laptop, Actions and a VM | Free: 1 GB storage/project, 100 CU-hours/project, 5 GB egress, scale-to-zero after 5 min, no overage billing (updated 2026-12-07) [S54] |
| Supabase | Same use | Free: 500 MB DB, 2 active projects, **paused after 1 week of inactivity**, 5 GB egress [S53] |

### 1.7 Monitoring

- **Heartbeat** (RECOMMENDATION): ping healthchecks.io at the end of each run. Send `/start` and `/fail` signals and use a cron-style schedule with grace time. The check goes "Down" and e-mails you if runs stop [S50]. The free Hobbyist plan includes 20 checks and 100 log entries per check [S49].
- **Data-freshness checks** (INFERRED): alert if no new GOES FDC file has appeared in >30 minutes, if FIRMS returns errors, or if MAP_KEY usage approaches the limit [S6]. Also send a daily "still alive, N detections today" Telegram digest, which doubles as a smoke test.
- **Outage pages**: FIRMS links an outages page from the API docs [S5]. NGFS warns its own feed can have unannounced outages [S60], which is a reminder that every upstream can fail.

---

## 2. Where it can run: hosting options

Costs are per month and exclude the user's internet connection. "Latency achievable" means satellite file availability → Telegram message, on top of the data latency in §3.

### 2.1 Option notes

**A. The user's laptop (Windows 11 Home)**
- Cost: about $0 cash. INFERRED electricity: about 5–20 kWh/month if it stays on 24/7 (assumes 7–25 W average for an i5-8250U laptop, screen off).
- Sleep: Windows defaults sleep the machine after 5 min (Modern Standby) or 15 min (S3) when plugged in [S59]. Set "When plugged in, make my device sleep after: Never" under Settings > System > Power & battery [S59].
- Modern Standby caveat: since Windows 11 24H2, if "excessive battery drain" is detected, most wake sources are disabled [S58]. So do not rely on timers waking a sleeping laptop. Keep it awake and on AC.
- Other risks (INFERRED): Windows Update restarts, Wi-Fi drops, the lid closing, and OneDrive file locking. Scheduling via Task Scheduler (every 5 minutes) or a long-running Python loop.
- Best for development and for Phase-1 "it works end to end".

**B. GitHub Actions scheduled workflows (public repo `fire-project`)**
- Cost: $0. Standard GitHub-hosted runners are free in public repos [S27]. Jobs run up to 6 h each, with 20 concurrent jobs on Free [S28].
- Scheduling limits [S26]:
  - minimum interval 5 minutes
  - "can be delayed during periods of high loads"
  - "High load times include the start of every hour"
  - "some queued jobs may be dropped"
  - runs only on the default branch, in UTC by default
  - in public repos, schedules are auto-disabled after 60 days without repository activity
- INFERRED: schedule at odd minutes (e.g., `7,22,37,52 * * * *`) to avoid the top-of-hour peak. For more punctual triggers, an external free cron (cron-job.org, down to 1 minute, custom method/headers/body [S51]) can call the `workflow_dispatch` REST endpoint `POST /repos/{owner}/{repo}/actions/workflows/{id}/dispatches` [S30]. That needs a token with `repo` scope (classic PAT) [S30] stored at a third party, which is a security trade-off.
- **Terms risk (FACT + INFERRED):** GitHub's terms say Actions should not be used "as part of a serverless application" or for "any other activity unrelated to the production, testing, deployment, or publication of the software project" [S29]. A small scheduled job that builds and publishes this project's own map and alerts is arguably "publication" of the project, and git scraping is a widely documented pattern [S57]. It is still a grey area. Keep runs short and infrequent (10–15 min), and plan to migrate to a VM.
- State: runners are ephemeral, so commit state or use Neon (see §1.6).

**C. Oracle Cloud Always Free**
- Always Free resources [S32]:
  - Ampere A1: **1,500 OCPU-hours + 9,000 GB-hours/month = 2 OCPU / 12 GB** in total
  - 2 × `VM.Standard.E2.1.Micro` (AMD)
  - 200 GB block storage
  - 10 TB/month outbound
  - home region only
- **Change:** the A1 allowance was halved from 4 OCPU / 24 GB, effective 2026-06-15, without an announcement [S34]. Over-limit A1 instances are disabled and then deleted after 30 days unless you upgrade [S33].
- **Idle reclamation:** instances count as idle if, over 7 days, 95th-percentile CPU <20%, network <20% and (A1) memory <20% [S32]. INFERRED: a light every-5-minutes pipeline could look idle, so this is a real risk. A paid (pay-as-you-go) upgrade avoids it but adds billing exposure.
- Sign-up needs a phone number and a credit card (not charged unless you upgrade) [S33]. "Out of host capacity" errors happen for Always Free shapes [S32].
- Best free always-on Linux box once you are comfortable with SSH.

**D. Google Cloud**
- Free Trial: $300 for 90 days. A billing account with a payment method is required, even for the Free Tier [S35].
- e2-micro VM:
  - Always Free: 1 non-preemptible e2-micro/month in us-west1, us-central1 or us-east1, with 30 GB disk and 1 GB North America egress [S35]
  - spec: 2 vCPU at 0.25 fractional, 1 GB RAM [S36]
  - INFERRED: enough for FDC crops and FIRMS, tight for L1b processing.
- Cloud Run:
  - Always Free: 2M requests, 180,000 vCPU-s and 360,000 GB-s per month [S35]
  - can be scheduled through Cloud Scheduler [S37]
  - INFERRED arithmetic: a 30-second, 1 vCPU / 1 GiB job every 10 min ≈ 4,320 runs ≈ 129,600 vCPU-s and GB-s, which fits.
  - GAP: I could not read Cloud Scheduler pricing (free job count unverified).
- Cloud Run functions: 2M invocations/month free [S35].

**E. AWS**
- Accounts created after **2025-07-15** follow the new free tier [S39]:
  - choose a Free plan or a Paid plan
  - $100 credits plus up to $100 more for completing activities [S38][S39]
  - the Free plan ends after 6 months or when credits run out [S38][S39]
  - "Always Free" offers continue on the Paid plan [S39]
- Always Free allowances: Lambda 1M requests + 400,000 GB-s/month [S40], SQS 1M requests/month [S42].
- Main draw: the only **push** path for GOES, since the SNS topics live in us-east-1 [S1].
- INFERRED: IAM, SNS subscription and filter policy make the setup the hardest for a beginner. Set a budget alarm (see §1.1 on filtering cost).

**F. Azure**
- New customers get 12 months of free services plus 65+ always-free services [S44].
- Functions free grants: Consumption gives 1M executions + 400,000 GB-s, and Flex Consumption gives 250,000 executions + 100,000 GB-s. Both apply **only to paid (pay-as-you-go) subscriptions** [S45].
- INFERRED: no advantage here, because the data lives in AWS us-east-1 and NASA.

**G. Cheap VPS (Hetzner)**
- Shared-vCPU plans, excluding VAT [S46]:
  - CPX02: 1 vCPU / 1 GB / 20 GB, €5.49 (Helsinki) or €6.49 (Falkenstein/Nuremberg)
  - CPX12: 1 vCPU / 2 GB / 40 GB, €9.99–€11.99
  - US locations cost more (CPX11 €17.99)
  - Locations: Germany, Finland, Singapore, and the USA (Hillsboro, Ashburn). There is no South American location [S61].
- INFERRED: the simplest reliable always-on option if Oracle reclaims or capacity fails. EU latency to AWS us-east-1 is irrelevant at 10-minute cadence.

**H. Google Earth Engine**
- Has GOES-19 FDCF (`NOAA/GOES/19/FDCF`) at 10-minute cadence. The catalog showed images from the same day when checked [S16]. GAP: ingest delay not quantified.
- FIRMS MODIS daily is also available [S15].
- Noncommercial quotas, since **2026-04-27** [S17]:
  - Community 150 EECU-hours/month
  - Contributor 1,000 (needs a billing account, not charged)
  - Partner up to 100,000 (by application)
  - annual re-verification of noncommercial status
  - after the quota runs out, "restricted mode" allows one batch task at a time
- Interactive limit: 40 concurrent requests per project [S18].
- INFERRED: GEE has no built-in scheduler, so something else (Actions, Cloud Run) must trigger it. It is better suited to building training data and historical analysis than to the real-time loop.

**I. Hugging Face Spaces**
- FACT: Gradio/Docker Spaces now **require a paid plan**. The exception is up to 2 ZeroGPU Gradio Spaces on free accounts. Static Spaces stay free.
- Free hardware sleeps when unused, and disk is not persistent [S47].
- INFERRED: unsuitable for the pipeline. Usable only as a static map host.

**J. Cloudflare Workers (trigger only)**
- Free: 100,000 requests/day, 5 cron triggers, 10 ms CPU per invocation [S52].
- INFERRED: too little CPU for processing. Usable only as a free punctual trigger or relay.

**K. Colab / Kaggle: training only**
- Colab: resources "not guaranteed and not unlimited", sessions up to 12 h, idle timeouts, and it prioritises interactive users [S48]. So it is not a host for an always-on service.
- GAP: Kaggle's docs page did not render, so quotas are unverified here (see `04`/`06`).

### 2.2 Comparison table

| Option | Cash cost/month | Achievable alert latency after data is available | Beginner setup difficulty | Reliability | Main risk |
|---|---|---|---|---|---|
| Laptop (Task Scheduler, every 2–5 min) | $0 (+ electricity, INFERRED 5–20 kWh) | 1–6 min | Low | Low–medium | Sleep, updates, Wi-Fi, lid [S58][S59] |
| GitHub Actions cron (public repo) | $0 [S27] | 5–30+ min (5-min floor, delays and drops [S26]) | Low–medium (YAML, secrets) | Medium | Delayed/dropped runs [S26]; ToS grey area [S29]; 60-day auto-disable [S26] |
| GitHub Actions + cron-job.org trigger | $0 [S51] | ~2–10 min (INFERRED; runner start-up) | Medium | Medium | PAT stored at a third party [S30] |
| Oracle Always Free A1 (2 OCPU/12 GB) | $0 [S32] | 1–3 min (polling); seconds with SQS push | High (Linux, SSH, firewall) | Medium–high | Idle reclamation, capacity, limits changed without notice [S32][S34] |
| GCP e2-micro (US region) | $0 within limits [S35] | 1–3 min | High | Medium–high | 1 GB RAM [S36]; billing account required [S35] |
| GCP Cloud Run job + Scheduler | ~$0 within limits (INFERRED arithmetic) [S35] | 2–5 min | High | High | Billing exposure; Scheduler pricing unverified |
| AWS Lambda/SQS + SNS push | ~$0 within Always Free [S40][S42]; watch SNS filtering/data transfer [S41] | Seconds to 1 min after file lands | Highest (IAM) | High | Free plan ends at 6 months [S39]; message volume cost |
| Azure Functions | ~$0 on pay-as-you-go [S45] | 2–5 min | High | High | Free grants only on paid subscriptions [S45] |
| Hetzner CPX02/CPX12 | €5.49–€11.99 + VAT [S46] | 1–3 min | Medium–high | High | Small cash cost |
| Google Earth Engine | $0 noncommercial (quota tiers) [S17] | Not a real-time host (needs external trigger; ingest delay unverified) | Medium | Medium | Quotas/eligibility [S17] |
| HF Spaces | $0 static only [S47] | n/a (map hosting only) | Low | Medium | Compute Spaces need a paid plan [S47] |
| Colab/Kaggle | $0 | n/a (training only) | Low | n/a | No guarantees [S48] |

---

## 3. Realistic end-to-end latency per data source

Latency = (observation → file available to you) + (your poll wait) + (processing) + (alert send).

| Source | Observation → available | Poll wait (design) | Processing | Total to Telegram (INFERRED) | Revisit over Argentina |
|---|---|---|---|---|---|
| **GOES-19 FDC Full Disk on AWS** | Full disk every 10 min. In my sample, files were created ~8 s after scan end and appeared in S3 ~10–20 s later, ~10 min after scan start (MEASURED [S2]). INFERRED: Argentina is scanned during the later part of each full-disk scan, so ~1–9 min elapse from seeing Argentina to the file landing. | 0 s (SNS) / ≤1–2 min (VM polling) / 5–30 min (Actions) | <30 s (1.9 MB file, crop) | **~2–12 min** on an always-on host; **~10–40 min** on Actions. Add +10–20 min if 2-scan persistence is required. | Every 10 min, day and night |
| **GOES-19 L1b + own detector** | Same as FDC. Band 7 landed ~5 s before FDC (MEASURED [S2][S3]). | Same | ~0.5–3 min (download ~23 MB per band + detector, INFERRED) | **~3–15 min** (always-on) | Every 10 min |
| **FIRMS geostationary layer** | "Roughly 30 minutes or less" [S10] | Map only, no API [S7][S10] | n/a | Not usable for automated alerts | 10 min |
| **FIRMS VIIRS/MODIS NRT (Argentina)** | NASA LANCE target ≤3 h after observation. NOTE: the NASA pages stating this (earthdata.nasa.gov) returned HTTP 403 to automated fetching and are **not verified here**; see `02_data_sources.md`. RT/URT data are removed after 6 h once NRT is processed [S7]. | 5–15 min (API) | <10 s (small CSV) | **~0.5–3.5 h** | A few overpasses/day from 3 VIIRS satellites + MODIS (see `02`) |
| **FIRMS URT / RT** | URT <60 s; RT 20–30 min [S11]. **Received only from US stations (Madison, Hampton, Mayagüez; RT: Honolulu, Monterey)** [S11]. FIRMS says URT covers "much of the US and Canada" [S7]. | n/a | n/a | **Not available for Argentina** | n/a |
| **Sentinel-3 SLSTR FRP (NRT)** | "Less than 3 hours after data acquisition" (NRT definition) [S19]. Distributed by EUMETSAT [S19]. | 15–60 min | ~1 min | **~1.5–4 h** | ~daily (see `02`) |
| **Landsat 8/9** | Level-1 available 4–6 h after acquisition [S22]. The FIRMS Landsat NRT feed (~30 min) is US/Canada only [S7][S12]. | 1 h | minutes | **~5–8 h** | 8 days combined (see `02`) |
| **Sentinel-2** | Historical nominal publication 6–7 h after generation (2018 notice; may be out of date) [S21]. Revisit 5 days with 2 satellites (2B, 2C; 2A on an extension campaign) [S20]. | 1 h | minutes | **~6–12 h+** | 5 days |

INFERRED conclusions:
1. Only GOES-19 offers minute-scale alerts for Argentina using free data. Everything else is hours.
2. FIRMS NRT is the confirmation layer: hours late, but much better resolution (375 m) and fewer false alarms than GOES (`03`).
3. Landsat and Sentinel-2 are for training labels and post-event mapping, not alerting.
4. The hosting choice matters only for GOES. For FIRMS-only alerts, GitHub Actions every 15 min loses almost nothing against a ~3 h data latency.

---

## 4. Recommended MVP architecture (RECOMMENDATION / INFERRED)

### 4.1 Design principles
1. **One codebase, one entry point:** a "run once" command that does ingest → detect → post-process → alert → store → heartbeat, then exits. It is idempotent thanks to watermarks (last GOES key processed, last FIRMS acquisition time).
   - On the laptop it runs from Task Scheduler.
   - On Actions it runs from cron.
   - On a VM it runs from a systemd timer or a loop.
   No rewrite is needed to move between them.
2. **Pluggable detectors** behind the contract in §1.3. A config file lists which detectors run for which source.
3. **State is small and portable:** open incidents and watermarks in SQLite locally, or in a JSON file on a `data` branch / Neon when on Actions.
4. **Secrets only in `.env` / Actions Secrets.** These are the Telegram token, FIRMS MAP_KEY and healthchecks URL.

### 4.2 Diagram

```mermaid
flowchart LR
  subgraph Sources
    G[GOES-19 ABI on AWS S3<br/>noaa-goes19: ABI-L2-FDCF, ABI-L1b-RadF]
    F[NASA FIRMS API<br/>VIIRS SNPP/N20/N21 + MODIS NRT]
  end
  subgraph Pipeline["run_once (laptop -> GitHub Actions -> VM)"]
    I[Ingest<br/>poll S3 prefix / FIRMS bbox<br/>watermarks]
    P[Preprocess<br/>crop to Argentina window<br/>lat/lon of pixels]
    D{{Detector plug-in<br/>v1: fdc_passthrough, firms_passthrough<br/>v2: classic_threshold<br/>v3: rf_pixel}}
    PP[Post-process<br/>country mask, static mask,<br/>cluster, incident tracking,<br/>persistence, cross-sensor tiers]
  end
  S[(Storage<br/>SQLite / JSON state<br/>Parquet archive)]
  T[Telegram bot]
  M[Folium map -> GitHub Pages]
  H[healthchecks.io heartbeat]
  G --> I
  F --> I
  I --> P --> D --> PP
  PP --> S
  PP --> T
  PP --> M
  PP --> H
  G -. later: SNS NewGOES19Object -> SQS .-> I
```

### 4.3 Evolution path

| Step | Hosting | Detectors | Expected latency | Why |
|---|---|---|---|---|
| v0 | Laptop, manual or Task Scheduler | `firms_passthrough` | ~0.5–3.5 h | Smallest end-to-end loop: API → Telegram |
| v1 | GitHub Actions every 10–15 min (odd minutes) + healthchecks | + `fdc_passthrough` with persistence + VIIRS confirmation | GOES ~15–40 min; FIRMS unchanged | Always on, $0, no server admin |
| v2 | Oracle A1 or Hetzner CPX12 (systemd timer, 1–2 min polling); optional SNS→SQS push | + `classic_threshold` on L1b | GOES ~3–12 min | Removes the Actions limits [S26][S29] |
| v3 | Same; training in Colab/Kaggle | + `rf_pixel` (model file pulled from the repo/releases) | Same | Detector swap only; pipeline untouched |

### 4.4 Decisions and actions for the user
- Accounts:
  - FIRMS MAP_KEY: free, e-mail only [S6]
  - Telegram bot via BotFather [S24]
  - healthchecks.io free [S49]
  - later, optionally: Oracle (card + phone [S33]) or Hetzner (paid), or AWS for push (card; free plan expires at 6 months [S39])
- Repo settings: GitHub Pages on, Actions Secrets for the tokens, and keep the repo active so schedules are not auto-disabled at 60 days [S26].
- Laptop: set plugged-in sleep to Never while it runs as the host [S59]. Keep the data and DB folder outside OneDrive (INFERRED, [S55]).

---

## 5. Gaps and uncertainties

1. **SNS topic volume and filterability.** The topics exist and accept only Lambda/SQS [S1]. I did not verify message format, attributes or daily message count, so the cost of push is uncertain [S41][S43]. Check with a short trial plus a budget alarm.
2. **EUMETSAT Data Store notifications.** Not verified (documentation portal did not render). The Copernicus Data Space subscription service is verified [S23].
3. **NASA LANCE/FIRMS NRT latency figure (≤3 h)** and the FIRMS FAQ could not be opened (HTTP 403 from earthdata.nasa.gov). The 3-hour figure is not independently verified here.
4. **GOES latency over Argentina** is based on one hour of S3 timestamps [S2][S3] and an assumption about where Argentina falls in the scan. A Phase 2 task should log `s`/`e`/`c` times versus S3 arrival over a week.
5. **GitHub Actions terms** [S29]: whether a scheduled detection pipeline is acceptable use is a judgment call.
6. **Not verified:** Cloud Scheduler free-job count, Kaggle quotas, and Telegram `sendLocation` details.

---

## Sources

All accessed 2026-12-09.

- [S1] https://registry.opendata.aws/noaa-goes/ — "NOAA Geostationary Operational Environmental Satellites (GOES) 16, 17, 18 & 19", Registry of Open Data on AWS / NOAA NODD, n.d.
- [S2] https://noaa-goes19.s3.amazonaws.com/?list-type=2&prefix=ABI-L2-FDCF/2026/342/15/ — S3 bucket listing, GOES-19 ABI-L2-FDCF, 2026-12-08 15 UTC (own measurement), NOAA NODD, 2026-12-08.
- [S3] https://noaa-goes19.s3.amazonaws.com/?list-type=2&prefix=ABI-L1b-RadF/2026/342/15/OR_ABI-L1b-RadF-M6C07 — S3 bucket listing, GOES-19 ABI-L1b-RadF band 7 (own measurement), NOAA NODD, 2026-12-08.
- [S4] https://github.com/NOAA-Big-Data-Program/nodd-data-docs/tree/main/GOES — "nodd-data-docs: GOES", NOAA Big Data Program, n.d.
- [S5] https://firms.modaps.eosdis.nasa.gov/api/ — "FIRMS API" (v4.2.14), NASA FIRMS, n.d.
- [S6] https://firms.modaps.eosdis.nasa.gov/api/map_key/ — "FIRMS MAP_KEY", NASA FIRMS, n.d.
- [S7] https://firms.modaps.eosdis.nasa.gov/api/area/ — "FIRMS API: Area", NASA FIRMS, n.d.
- [S8] https://wiki.earthdata.nasa.gov/spaces/FIRMS/pages/32079892/Fire+Information+for+Resource+Management+System+FIRMS — "Fire Information for Resource Management System (FIRMS)", NASA Earthdata Wiki, last updated 2026-04-16.
- [S9] https://wiki.earthdata.nasa.gov/spaces/FIRMS/blog/2025/02/28/425855667/FIRMS+incorporates+static+thermal+anomalies+data+to+help+users+differentiate+between+vegetation+and+non+vegetation+fires. — "FIRMS incorporates static thermal anomalies data…", NASA FIRMS, 2025-02-28.
- [S10] https://wiki.earthdata.nasa.gov/spaces/FIRMS/blog/2024/6 — "Geostationary Active Fire Detection Data in FIRMS" (blog, June 2024), NASA FIRMS, 2024-06-25.
- [S11] https://wiki.earthdata.nasa.gov/x/qJDEE — "Wildfire detection in the US and Canada within a minute of satellite observation", NASA FIRMS, 2022-07-14.
- [S12] https://wiki.earthdata.nasa.gov/x/i48vE — "New Near Real-Time Product in FIRMS – Landsat Active Fire Data", NASA FIRMS, 2022-09-29.
- [S13] https://firms.modaps.eosdis.nasa.gov/alerts/notes.php — "FIRMS Fire Alerts: Important Notes", NASA FIRMS, n.d.
- [S14] https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-20-viirs-c2/csv/J1_VIIRS_C2_South_America_24h.csv — "NOAA-20 VIIRS active fire, South America, last 24 h (CSV)", NASA FIRMS, 2026-12-09.
- [S15] https://developers.google.com/earth-engine/datasets/catalog/FIRMS — "FIRMS: Fire Information for Resource Management System", Google Earth Engine Data Catalog, n.d.
- [S16] https://developers.google.com/earth-engine/datasets/catalog/NOAA_GOES_19_FDCF — "GOES-19 FDCF Series ABI Level 2 Fire/Hot Spot Characterization Full Disk", Google Earth Engine Data Catalog, n.d.
- [S17] https://developers.google.com/earth-engine/guides/noncommercial_tiers — "Noncommercial tiers", Google Earth Engine, n.d. (quotas effective 2026-04-27).
- [S18] https://developers.google.com/earth-engine/guides/usage — "Earth Engine quotas / usage", Google Earth Engine, n.d.
- [S19] https://sentiwiki.copernicus.eu/web/slstr-products — "SLSTR Products", Copernicus SentiWiki (ESA), n.d.
- [S20] https://sentiwiki.copernicus.eu/web/s2-mission — "S2 Mission", Copernicus SentiWiki (ESA), n.d.
- [S21] https://sentinels.copernicus.eu/-/sentinel-2-products-publication-back-to-nominal-operations — "Sentinel-2 products publication back to nominal operations", ESA Copernicus, 2018-07-20.
- [S22] https://www.usgs.gov/landsat-missions/landsat-collection-2-level-1-data — "Landsat Collection 2 Level-1 Data", USGS, n.d.
- [S23] https://documentation.dataspace.copernicus.eu/APIs/Subscriptions.html — "Subscriptions", Copernicus Data Space Ecosystem documentation, n.d.
- [S24] https://core.telegram.org/bots/faq — "Bots FAQ", Telegram, n.d.
- [S25] https://core.telegram.org/bots/api — "Telegram Bot API" (Bot API 10.5), Telegram, 2026-11-22.
- [S26] https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows — "Events that trigger workflows (schedule)", GitHub Docs, n.d.
- [S27] https://docs.github.com/en/billing/concepts/product-billing/github-actions — "GitHub Actions billing", GitHub Docs, n.d.
- [S28] https://docs.github.com/en/actions/reference/limits — "Actions limits", GitHub Docs, n.d.
- [S29] https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features — "GitHub Terms for Additional Products and Features (Actions)", GitHub, n.d.
- [S30] https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event — "REST API: Create a workflow dispatch event", GitHub Docs, n.d.
- [S31] https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits — "GitHub Pages limits", GitHub Docs, n.d.
- [S32] https://docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm — "Always Free Resources", Oracle Cloud Infrastructure Documentation, 2026 (no page date).
- [S33] https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier.htm — "Oracle Cloud Free Tier", Oracle Cloud Infrastructure Documentation, n.d.
- [S34] https://infoq.com/news/2026/07/oracle-cloud-free-tier-limits/ — "Oracle Quietly Halves Free Tier Ampere A1 Compute Limits…", Steef-Jan Wiggers / InfoQ, 2026-07-03.
- [S35] https://docs.cloud.google.com/free/docs/free-cloud-features — "Google Cloud Free Program features", Google Cloud, n.d.
- [S36] https://docs.cloud.google.com/compute/docs/general-purpose-machines — "General-purpose machine family (E2 shared-core)", Google Cloud, n.d.
- [S37] https://docs.cloud.google.com/run/docs/execute/jobs-on-schedule — "Execute jobs on a schedule", Google Cloud Run docs, n.d.
- [S38] https://aws.amazon.com/free/ — "AWS Free Tier", Amazon Web Services, n.d.
- [S39] https://docs.aws.amazon.com/en_us/awsaccountbilling/latest/aboutv2/free-tier.html — "Explore AWS services with AWS Free Tier", AWS Billing docs, n.d.
- [S40] https://aws.amazon.com/lambda/pricing/ — "AWS Lambda pricing", Amazon Web Services, n.d.
- [S41] https://aws.amazon.com/sns/pricing/ — "Amazon SNS pricing", Amazon Web Services, n.d.
- [S42] https://aws.amazon.com/sqs/pricing/ — "Amazon SQS pricing", Amazon Web Services, n.d.
- [S43] https://docs.aws.amazon.com/sns/latest/dg/sns-message-filtering.html — "Amazon SNS message filtering", AWS docs, n.d.
- [S44] https://azure.microsoft.com/en-us/pricing/free-services — "Azure free services", Microsoft, n.d.
- [S45] https://azure.microsoft.com/pricing/details/functions/ — "Azure Functions pricing", Microsoft, n.d.
- [S46] https://www.hetzner.com/cloud/regular-performance — "Hetzner Cloud: Regular Performance", Hetzner Online, n.d.
- [S47] https://huggingface.co/docs/hub/spaces-overview — "Spaces Overview", Hugging Face, n.d.
- [S48] https://research.google.com/colaboratory/faq.html — "Colab FAQ", Google, n.d.
- [S49] https://healthchecks.io/pricing/ — "Pricing", Healthchecks.io, n.d.
- [S50] https://healthchecks.io/docs/ — "Documentation", Healthchecks.io, n.d.
- [S51] https://cron-job.org/en/ — "cron-job.org: Free cronjobs", cron-job.org, n.d.
- [S52] https://developers.cloudflare.com/workers/platform/limits/ — "Workers limits", Cloudflare, n.d.
- [S53] https://supabase.com/pricing — "Pricing", Supabase, n.d.
- [S54] https://neon.com/faqs/free-plan-limits-and-quotas — "Free plan limits and quotas", Neon, 2026-12-07.
- [S55] https://www.sqlite.org/whentouse.html — "Appropriate Uses For SQLite", SQLite, n.d.
- [S56] https://python-visualization.github.io/folium/latest/ — "Folium documentation", python-visualization (Rob Story et al.), n.d.
- [S57] https://simonwillison.net/2020/Oct/9/git-scraping/ — "Git scraping: track changes over time by scraping to a Git repository", Simon Willison, 2020-10-09.
- [S58] https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/modern-standby-wake-sources — "Modern Standby Wake Sources", Microsoft Learn, 2025-04-15.
- [S59] https://support.microsoft.com/en-us/windows/how-to-adjust-power-and-sleep-settings-26f623b5-4fcc-4194-863d-b824e5ea7679 — "Power settings in Windows 11", Microsoft Support, n.d.
- [S60] https://cimss.ssec.wisc.edu/ngfs/ — "Next Generation Fire System (NGFS)", CIMSS/SSEC, University of Wisconsin, n.d.
- [S61] https://www.hetzner.com/cloud — "Hetzner Cloud", Hetzner Online, n.d.
