# Phase 1: Wildfire Detection from Satellite Imagery (Research & Planning)

## Your role

You are the orchestrator of a multi-agent research project. Don't do most of the research yourself. Plan it, send researcher subagents to do it, have a separate judge subagent grade their work, run revision rounds, and put together the final deliverables. Write everything to files in this project folder.

## Mission

I want to build a system that detects wildfires from satellite imagery as a personal project. It is inspired by Satellites On Fire, an Argentine startup that detects wildfires using satellite data and machine learning. The project has two phases:

- **Phase 1 (this session):** research and planning.
- **Phase 2 (a later, separate session):** implementation.

Your output has to be good enough for two things:
1. A Phase 2 session can start building from it without redoing the research.
2. I know exactly what I have to do on my side (accounts, installs, hardware, costs, decisions).

**Out of scope for this phase:**
- Don't write implementation code. Small checks to confirm a fact are fine, such as checking that a public data bucket or API endpoint exists.
- Don't create accounts, enter credentials or spend money. List those as steps for me.

## About me

- Region:
  - **Target region (where I eventually want detections):** Argentina.
  - **Training region:** whichever region is easiest to train on. That means the best satellite coverage, the most labeled fire data and the most reliable ground truth. Let the research decide. It doesn't have to be Argentina (candidates include the US / California, Australia and Brazil). If you recommend somewhere else, explain how well a model trained there would transfer to Argentina and what it would take to adapt it.
- Hardware: Windows 11 Home laptop. CPU: Intel Core i5-8250U (4 cores / 8 threads). RAM: 8 GB. Disk: about 143 GB free. GPU: NVIDIA GeForce MX150 (probably 2 GB VRAM, driver from 2020, nvidia-smi not installed). Treat it as **unusable for deep learning training**. Training has to run in the cloud (for example Colab, Kaggle or a cheap rented GPU). 8 GB of RAM means satellite data has to be cropped or processed in chunks.
- Monthly budget for cloud and data: close to zero. Recommend free tiers and free data only, unless a paid option is clearly worth it (then say how much it costs and why).
- Hours per week I can spend: few at first, more over time. Milestones have to be small and finishable in short sessions.
- My approach: I don't need a state-of-the-art model. I want **something simple that works end to end as soon as possible**, then I'll improve it with each iteration. I'll build with heavy help from AI coding assistants. Plan Phase 2 around that: a working pipeline first, a better model later.
- Experience:
  - **Python:** basic. Some coding experience.
  - **ML:** basic. I know classic predictive models such as random forests, but I have no deep learning experience.
  - **GIS / remote sensing / satellite data:** none, but I'm eager to learn. Explain satellite concepts (bands, brightness temperature, projections, file formats like NetCDF and GeoTIFF) in plain language, and point me to the best beginner resources.
  - Classic ML (for example a random forest on per-pixel features) may be a good stepping stone before deep learning. Say whether it is.
- First working version: send me an alert (for example on Telegram) when a fire is detected in Argentina, using free data. Speed and accuracy can be modest at first.
- Already set up: Git, GitHub CLI and a public GitHub repo (`fire-project`) for this folder. Python and WSL2 are not installed yet.

Say where any of this changes a recommendation.

**Check that everything is current.** Satellites, data products, APIs, free tiers and libraries change often. For example, the satellites in the GOES-East and GOES-West slots have changed in recent years. Check what is operational and available today, and flag anything deprecated or about to be retired.

## Research workstreams

Give each workstream to its own researcher subagent, running them in parallel where you can. Each one writes its own file.

### W1: Satellites On Fire, the company → `research/01_satellites_on_fire.md`

- What they detect: active fires, smoke, burned area, risk, or something else.
- Which satellites and sensors they use, and whether they combine them with other sources (cameras, weather, reports).
- Claimed detection latency, accuracy and false-alarm rates.
- Model types, cloud provider, tech stack.
- Product, pricing, customers, regions covered, history, the founders' technical backgrounds.
- Where to look: their website and blog, Argentine and international press (Spanish and English), interviews, podcasts, conference talks, YouTube, LinkedIn posts, **job listings** (good hints about the stack), GitHub, patents, accelerator or award pages, and academic papers by team members.
- Label every claim:
  - **CONFIRMED**: the company says it.
  - **REPORTED**: a third party says it.
  - **INFERRED**: your own deduction, with the reasoning.
- Their architecture, training data and parameters are probably proprietary. If you can't find something, say so. Then describe the most likely approach based on W3 and W4 and mark it INFERRED. Never present a guess as a fact.

### W2: Satellite data sources → `research/02_data_sources.md`

- Geostationary: GOES-East/West ABI, Himawari, Meteosat / MTG, and others.
- Polar-orbiting: MODIS, VIIRS (S-NPP, NOAA-20, NOAA-21), Sentinel-2, Sentinel-3 SLSTR, Landsat 8/9, plus commercial and new fire-focused constellations (for example OroraTech and FireSat).
- For each source:
  - spatial and temporal resolution
  - relevant bands (mid-infrared ~3.9 µm, thermal infrared ~11 µm, shortwave infrared)
  - latency from capture to availability
  - coverage of Argentina and South America
  - how to access it (API, AWS or GCP open data, NASA Earthdata, Copernicus Data Space, Google Earth Engine)
  - cost, license for personal and commercial use, account needed
  - file format and data volume per day
- Ready-made fire products and their latency: FIRMS, GOES ABI L2 Fire Detection (FDC), VIIRS active fire (375 m and 750 m), MODIS MOD14/MYD14, Sentinel-3 FRP, INPE Queimadas, and any others.
- Finish with a comparison table and a recommendation for which source to start with.

### W3: Detection methods, physics and classical algorithms → `research/03_methods_classical.md`

- How operational fire detection works: contextual thresholding algorithms (MODIS / Giglio et al., VIIRS 375 m, GOES FDC / WFABBA), brightness-temperature differences, cloud masking.
- Sources of false alarms (sun glint, hot surfaces, industrial sites, cloud edges) and how each one is filtered out.
- Fire radiative power, and the smallest fire each sensor can detect.
- Temporal and change-detection approaches on geostationary time series.
- Include formulas and thresholds wherever they are public.

### W4: Detection methods, ML and deep learning → `research/04_methods_ml.md`

- Do a systematic literature review covering 2015 to today, with weight on the last 3 years. Include surveys and reviews. Topics:
  - active-fire segmentation (Landsat, Sentinel-2)
  - early detection on geostationary time series
  - smoke detection, from satellites and ground cameras
  - burned-area mapping
  - fire spread and risk prediction (as context only)
- For each important paper, record:
  - the task and the input data
  - the architecture
  - the training data, and how its labels were made
  - metrics and results
  - whether code and weights are available
  - the compute used
- Identify the state of the art, and what can be reproduced on a small budget.
- Where to search: Google Scholar, arXiv, Semantic Scholar, Papers with Code, IEEE, MDPI Remote Sensing, Remote Sensing of Environment.

### W5: Datasets, labels and evaluation → `research/05_datasets.md`

- Public labeled datasets for active fire, smoke and burned area, each with its size, sensor, region, license and download link.
- How to build my own labels, for example by using FIRMS detections as weak labels or official Argentine fire records.
- How to evaluate a model:
  - metrics
  - matching detections to ground truth in space and time
  - false positives per day
  - measuring detection latency

### W6: Open-source code and tooling → `research/06_open_source.md`

- Reusable repositories, libraries and complete pipelines, including:
  - data access: satpy, goes2go, earthaccess, sentinelhub, pystac
  - raster processing: rasterio, xarray, rioxarray, GDAL
  - ML: PyTorch, segmentation_models_pytorch, TorchGeo
  - complete projects on GitHub
- For each: whether it is maintained, its last commit, its license, and how it would fit this project.
- Answer this directly: **Python, R or something else for this work, and why?**

### W7: System architecture and deployment → `research/07_architecture.md`

- What an end-to-end near-real-time system looks like:
  - **ingest:** polling, or push notifications (for example SNS/S3 for GOES on AWS)
  - preprocessing
  - inference
  - post-processing: removing duplicates, filtering, confirming across sensors
  - alerting: email, Telegram or a web map
  - storage and monitoring
- Where it could run: my machine, free tiers, a cheap VM, serverless, or Earth Engine. Give a rough monthly cost for each.
- What latency each data source can realistically give.

### W8: Regional context and training region → `research/08_regional_context.md`

- **Choosing the training region:** compare candidate regions (US / California, Australia, Brazil / Amazon, Mediterranean Europe, Argentina itself) on:
  - satellite coverage and revisit time
  - how many labeled fires and public datasets exist
  - quality of official fire records (ground truth)
  - cloud cover during the fire season
  - how similar the vegetation and fire types are to Argentina's
- Recommend one training region and explain how to transfer the model to Argentina.
- For Argentina, the target region:
  - fire seasons and high-risk regions
  - official agencies and data: SNMF (Servicio Nacional de Manejo del Fuego), CONAE, INTA, SMN
  - historical fire records that could serve as ground truth
  - local competitors and possible partners
- Search Spanish-language sources, and Portuguese ones for INPE (Brazil).

## Source rules (for every researcher)

- Give a citation for every non-trivial claim: URL, title, author or organization, publication date, and the date you accessed it.
- Prefer primary sources (papers, official documentation, the company's own statements) over blogs and aggregators. Say when a source may be out of date.
- Open and read each source. Don't cite from search snippets.
- Search in English and Spanish, plus Portuguese where it applies.
- Keep facts and inferences separate. When you're unsure, say so. No filler.
- Add every source to `research/sources.md`, a single bibliography without duplicates that notes which file uses each source.

## Judge loop

When the researchers finish a round, start a **judge subagent with fresh context**: one that wrote none of the work. Give it the Mission, the About me block, the rubric below and the file paths. Don't give it the researchers' reasoning.

The judge must do these four things:

1. **Score each file from 1 to 5** on:
   - **Coverage**: is every question in its workstream answered?
   - **Technical depth**: is it specific enough to build from? (band numbers, thresholds, architectures, hyperparameters, data volumes)
   - **Evidence**: are claims cited, and are the sources primary and current?
   - **Accuracy**: open **at least 5 cited sources per file** and check that each one says what the file claims. List every one that fails.
   - **Actionability**: is it useful to me, given my constraints?
   - **Honesty**: are facts and inferences labeled, and are gaps admitted?
2. **List contradictions** between files.
3. **Write a prioritized list of concrete revision instructions for each file.** Good examples: "Find the latency of X in source Y." "W4 has no papers on smoke detection with geostationary data." "The claim about Z in section 3 has no citation." Don't give general advice.
4. Save the result to `research/judge/round_N.md`.

Then:

- Send researchers back to work on the judge's instructions, only for the files that need it, and run the judge again.
- **Stop** when every file scores 4 or higher on every criterion, or after **3 rounds**, whichever comes first.
- If you hit the round limit, record the unresolved issues in `research/open_questions.md`.

## Synthesis (after the loop)

Write these four files yourself, then run one last judge pass on them:

- **`research/00_executive_summary.md`**: 1–2 pages covering how Satellites On Fire most likely works, the state of the art, what is realistic for me, and the approach you recommend.
- **`research/09_setup_checklist.md`**: an ordered checklist of everything I have to do on my side:
  - accounts to create, with links, approval times and free-tier limits
  - software to install on Windows 11, including whether to use WSL2, conda or uv, and Docker
  - hardware I need
  - cloud services and API keys
  - estimated cost and time for each step

  Explain each step in plain language.
- **`research/10_phase2_plan.md`**: the plan for Phase 2.
  - Compare 2 or 3 MVP options and recommend one. For example:
    - **A:** alerts built on existing products such as FIRMS or GOES FDC
    - **B:** my own classical detector on GOES data
    - **C:** a deep learning model trained on Sentinel-2, Landsat or GOES time series
  - Then give a milestone roadmap for the recommended option. For each milestone, give its goal, its inputs and outputs, **measurable acceptance criteria**, and how a judge will check it.
  - Milestone 1 must give a working end-to-end result (data in, alert out) that I can finish in one or two short sessions. Later milestones replace pieces with better ones (my own detector, then my own model) without breaking the pipeline.
  - This file will be the input to the Phase 2 session, so it has to make sense on its own.
- **`research/open_questions.md`**: the decisions I need to make, and the unknowns that remain.

## Working rules

- First, create the folder structure and write a short `research/plan.md` that explains how you'll split the work.
- Write to files as you go, so nothing is lost if the conversation gets compressed.
- Post a one-line update at each stage, for example "Round 1 started" or "Judge round 1: average score 3.2".
- Prefer depth and precision over length. Use tables for comparisons. Don't repeat content that belongs in another file; link to it instead.
- This folder is a public git repo. Make a local git commit after each round, with a clear message (for example "Phase 1: research round 1"). Don't push unless I ask. Never write credentials or personal data into these files.
- When finished, update the Status section in `CLAUDE.md`.
- When you finish, give me:
  - a summary of the findings in about 10 lines
  - the final judge scores
  - the 5 most important things I have to do
  - the decisions I need to make
