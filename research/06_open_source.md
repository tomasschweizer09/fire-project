# W6: Open-source code and tooling

Researcher: W6. Research date: 2026-12-09. Scope: the libraries, repositories and complete pipelines this project can reuse; whether they are maintained; their licenses; whether they install on Windows; and the language and environment choice.

Related files (linked, not repeated here): data sources and product latency → [`02_data_sources.md`](02_data_sources.md); ML papers → [`04_methods_ml.md`](04_methods_ml.md); datasets → [`05_datasets.md`](05_datasets.md); hosting and ingest design → [`07_architecture.md`](07_architecture.md).

## How the facts were collected

- **Version, release date, Python requirement, license and Windows wheels** come from each package's PyPI JSON API (`https://pypi.org/pypi/<name>/json`) on 2026-12-09. For about ten packages the PyPI project page was also opened. "Windows wheels" means the latest release ships a prebuilt binary file (`.whl`) tagged `win_amd64`, so `pip install` or `uv pip install` works without a C compiler.
- **Stars, license, archived flag and "last push"** come from the GitHub REST API (`https://api.github.com/repos/<owner>/<repo>`) on 2026-12-09. "Last push" (`pushed_at`) is the most recent push to any branch. It is a close stand-in for "last commit", not the same thing.
- Every URL is listed in [Sources](#sources). Short labels: **[P]** means the PyPI JSON for that package and **[G]** means the GitHub API record for that repo (full URLs in Sources §B).
- Labels: **FACT** = stated by the cited source. **INFERRED** = my deduction, with the reasoning given. **RECOMMENDATION** = my advice.

A plain-language note on why Windows matters here: many geospatial Python packages are thin wrappers around C/C++ libraries. The big ones are **GDAL** (reads and writes almost every raster and vector file format), **PROJ** (map projections) and **GEOS** (geometry). On Linux these come from the system package manager. On Windows they used to be painful to install. Since about 2023 the main wrappers have shipped prebuilt Windows wheels that bundle those C libraries, which changes the environment recommendation (see [Environment](#recommended-environment-for-a-windows-11-beginner)).

---

## 1. Data access libraries

| Library | What it does for this project | Latest release (date) | Last push | Stars | License | Python | Windows install |
|---|---|---|---|---|---|---|---|
| **satpy** | Reads raw meteorological satellite files (GOES ABI L1b and L2 fire, VIIRS, Himawari, Meteosat), builds composites, resamples to a regular grid [3][4] | 0.60.0 (2026-03-04) [P] | 2026-12-09 [G] | 1,221 | Apache-2.0 per repo LICENSE [4]. PyPI classifier still says GPLv3 [3] (stale metadata, see note) | ≥3.11 | pip or conda [5]. Pure Python. Its compiled dependencies (pykdtree, pyresample, trollimage, python-geotiepoints) all ship win_amd64 wheels for cp311–cp314 [P] |
| **goes2go** | Downloads GOES-16/17/18/19 ABI and GLM files from NOAA's AWS buckets by product, domain and time; reads them into xarray [6][7] | 2025.10.0 (2025-10-17) [P] | 2026-06-17 [G] | 261 | MIT | ≥3.10 [P] (README still says 3.8+ [6]) | README recommends conda. pip "requires you install Cartopy, MetPy... first" [6]. Cartopy 0.26.0 now has win_amd64 wheels cp311–cp315 [P], so pip/uv should work (INFERRED, not tested) |
| **earthaccess** | Searches and downloads NASA Earthdata (VIIRS/MODIS L1–L2, e.g. VNP14, MOD14) with one login [10][11] | 1.0.0 (2026-11-24) [10] | 2026-12-08 [G] | 659 | MIT | ≥3.12 | Pure Python. Needs a free NASA Earthdata Login (EDL) account [10] |
| **sentinelhub** | Client for Sentinel Hub / Copernicus processing APIs (Sentinel-2, Sentinel-3, Landsat) [12] | 3.12.1 (2026-11-06) [12] | 2026-11-06 [G] | 918 | MIT | ≥3.8 | pip or conda-forge. PyPI page still advises installing shapely first on Windows [12] (an outdated tip: shapely now ships Windows wheels [P]) |
| **pystac** | Reads STAC catalogs. STAC is a JSON standard for listing satellite scenes [13] | 1.16.1 (2026-11-19) [13] | 2026-12-07 [G] | 473 | Apache-2.0 | ≥3.10 | Pure Python |
| **pystac-client** | Searches STAC APIs (Earth Search, Planetary Computer, CDSE) by area, time and cloud cover | 0.9.1 (2026-10-20) [P] | 2026-12-07 [G] | 217 | Apache-2.0 [P] | ≥3.10 | Pure Python |
| **odc-stac** | Turns STAC search results into an `xarray` data cube (`odc.stac.load`) [14] | 0.5.3 (2026-07-30) [P] | 2026-10-27 [G] | 207 | Apache-2.0 [G] | ≥3.10 | Pure Python. Depends on rasterio and dask [P] |
| **s3fs / fsspec** | File-system interface to S3. `S3FileSystem(anon=True)` lists and reads public buckets with no AWS account [15] | 2026.9.0 (2026-09-18) [P] | 2026-12-09 [G] | 1,046 / 1,392 | BSD-3-Clause | ≥3.10 | Pure Python |
| **boto3** | Official AWS SDK. Can also read public buckets anonymously | 1.44.22 (2026-12-09) [P] | 2026-12-09 [G] | 9,952 | Apache-2.0 | ≥3.10 | Pure Python. Anonymous access uses botocore's `UNSIGNED` signature setting, but neither official config page I opened documents it [17][18] |
| **earthengine-api** | Python client for Google Earth Engine, which hosts GOES FDC, FIRMS, MODIS and VIIRS collections server-side | 1.7.56 (2026-12-07) [P] | 2026-12-07 [G] | 3,515 | Apache-2.0 | ≥3.11 | Pure Python. Free only for noncommercial uses such as "an individual developer using Earth Engine for noncommercial purposes" [20] |
| **geemap** | Interactive maps and helpers on top of Earth Engine (Jupyter) | 0.39.0 (2026-11-13) [P] | 2026-12-08 [G] | 4,090 | MIT | ≥3.12 | Pure Python. Heavy dependency tree of Jupyter widgets [P] |
| **pyresample / pyspectral / pyorbital** (Pytroll family) | Resampling swaths to grids; splitting the ~3.7–3.9 µm signal into its reflected-sunlight and emitted-heat parts [39]; sun and satellite angles | 1.35.0 (2025-12-02) / 0.14.4 (2026-11-18) / 1.14.0 (2026-10-12) [P] | All pushed 2026-12-08 [G] | 387 / 83 / 260 | LGPL-3.0 / Apache-2.0 / Apache-2.0 [G] | ≥3.11 | pyresample has win_amd64 wheels cp311–cp314. The other two are pure Python [P] |

**FIRMS-related clients.** NASA publishes no official Python client. The options:

| Client | Status | Notes |
|---|---|---|
| Plain `requests` + `pandas.read_csv` against the FIRMS API | Official API, version 4.2.14 [19] | The `area` endpoint returns hotspots as CSV by area, date and sensor. The `country` endpoint is marked "Feature currently not available" [19]. Needs a free MAP_KEY. Details are in [02](02_data_sources.md) |
| **nasa-wildfires** (datadesk) | 2.1.0, 2026-11-17 [P]; pushed 2026-12-06; 35 stars; MIT [21] | Python API plus CLI. Downloads FIRMS hotspots as GeoJSON or typed records, with fields such as `frp`. Supports a `south-america` region and 24h/48h/7d windows, and needs no API key [21][22]. It notes Suomi-NPP has been decommissioned, so `viirs-suomi` returns nothing; use NOAA-20/21 [21]. Directly usable for MVP v1 |
| firms-sdk | 0.1.3, 2026-02-05; 4 releases; no license declared [P] | Small, young, no license. Avoid |
| `firms` on PyPI | 0.0.11, 2017 [P] | **Unrelated package** ("Fuzzy Information Retrieval for Musical Scores"). Don't `pip install firms` by mistake |

**Note on the satpy license.** The GitHub repo's About panel and README say "Apache-2.0 license" [4], but the PyPI classifier for 0.60.0 still says GPLv3 [3]. I treat the repo LICENSE as authoritative (INFERRED). Either license allows personal use.

**How the data-access libraries fit (RECOMMENDATION):**

| Project stage | Use | Why |
|---|---|---|
| MVP v1: FIRMS hotspots over Argentina → Telegram | `requests` + `pandas` (or `nasa-wildfires`) | No geospatial stack needed at all, so nothing can break on Windows |
| v2: GOES-19 (GOES-East) ABI fire product (FDC) or raw bands | `s3fs` (anonymous) **or** `goes2go`, then `xarray` + `h5netcdf`/`netCDF4` | The NOAA buckets `noaa-goes19`/`noaa-goes18` are public: "No AWS account required" [16]. goes2go's code maps `"EAST"` to `noaa-goes19` [8], and its product table includes `ABI-L2-FDCF/FDCC/FDCM` [9] |
| v2 alternative with less code | `satpy` with readers `abi_l1b` and `abi_l2_nc` | EUMETSAT's fire training notebook loads GOES ABI L1b and the L2 fire product this way [52]. Satpy handles calibration and geolocation for you |
| v3: Sentinel-2 / Landsat chips for training | `pystac-client` + `odc-stac` against a free STAC API (e.g. Element 84 Earth Search, "Free-to-use STAC API" [55]) | Loads only the area you need, which keeps you inside 8 GB of RAM |
| Optional: VIIRS/MODIS swath files | `earthaccess` | One login, one library for all NASA DAACs |
| Optional: exploration without downloads | `earthengine-api` (+ `geemap`) | Server-side compute. The noncommercial terms fit a personal project [20], but they would not allow selling alerts later |

goes2go caveat (FACT): its docs and docstrings still describe "GOES-East/16 and GOES-West/17/18" [7], and GOES-19 appears only in the code mapping [8]. It works for GOES-19 but isn't documented, so check behavior in Phase 2. Its last push was 2026-06-17 and its last PyPI release 2025-10-17, so it is maintained but slowly. INFERRED: because goes2go is a thin layer over public S3 paths, a plain `s3fs` listing is a safe fallback if it breaks.

---

## 2. Raster and vector processing

| Library | Plain-language role | Latest release (date) | Last push | Stars | License | Python | Windows wheels? |
|---|---|---|---|---|---|---|---|
| **rasterio** | Read and write GeoTIFF and other rasters. The friendly Python face of GDAL | 1.5.2 (2026-09-30) [1] | 2026-12-09 | 2,601 | BSD-3-Clause [1] | ≥3.12 | **Yes**, win_amd64 cp312–cp315. "Binary distributions (wheels) containing libgdal and its own dependencies are available" from PyPI, but they "omit many of GDAL's optional format drivers" [2] |
| **xarray** | Labeled N-dimensional arrays. The standard container for NetCDF satellite files (bands × y × x × time) | 2026.12.0 (2026-12-03) [P] | 2026-12-09 | 4,253 | Apache-2.0 | ≥3.12 | Pure Python |
| **rioxarray** | Adds a CRS, reprojection and clipping to xarray (`.rio`) via rasterio | 0.25.2 (2026-12-01) [P] | 2026-12-08 | 638 | Apache-2.0 [P] | **≥3.13** [P] | Pure Python. The repo now resolves to `vylor/rioxarray` (moved from `corteva/rioxarray`) [G] |
| **GDAL (Python bindings `osgeo`)** | The underlying C library plus command-line tools (`gdalinfo`, `gdalwarp`) | 3.13.3 (2026-08-18) [23] | 2026-12-10 | 6,199 | MIT [P] | ≥3.8 | **No**. PyPI has only a source distribution and needs "libgdal and its development headers" [23]. Use conda-forge [23] or Christoph Gohlke's unofficial wheels [25] |
| **pyproj** | Coordinate transforms, e.g. the GOES fixed-grid projection to latitude/longitude | 3.8.0 (2026-09-05) [24] | 2026-12-04 | 1,247 | MIT [24] | ≥3.12 | Yes (binary wheels listed [24]) |
| **geopandas** | Tables of points and polygons: fire detections, provinces, protected areas | 1.2.1 (2026-12-02) [P] | 2026-12-02 | 5,327 | BSD-3-Clause | ≥3.11 | Pure Python. Uses **pyogrio** (0.13.0, win_amd64 wheels [P]) and shapely |
| **shapely** | Geometry operations: "is this hotspot inside Argentina?", buffers | 2.2.0 (2026-10-07) [P] | 2026-12-06 | 4,569 | BSD-3-Clause | ≥3.11 | Yes, cp311–cp315 [P] |
| **netCDF4** | Reader for NetCDF4/HDF5 files (GOES and many NOAA products are NetCDF4) | 1.7.5.1.post1 (2026-10-23) [P] | 2026-12-07 | 845 | MIT | ≥3.11 | Yes, cp311–cp315 [P] |
| **h5netcdf** | Pure-Python NetCDF4 reader via h5py. goes2go depends on it [P] | 1.8.3 (2026-11-11) [P] | 2026-12-01 | 230 | BSD-3-Clause [G] | ≥3.9 | Pure Python. h5py 3.16.0 has win_amd64 wheels [P] |
| **dask** | Out-of-core and parallel arrays. Lets xarray process a scene in chunks that fit in RAM | 2026.11.0 (2026-11-23) [P] | 2026-12-07 | 13,971 | BSD-3-Clause | ≥3.10 | Pure Python |
| **cartopy** | Map plotting (coastlines, projections) | 0.26.0 (2026-09-17) [P] | – | – | BSD-3-Clause | ≥3.11 | Yes, cp311–cp315 [P] |

Key findings:

- **FACT:** As of December 2026, every package in the planned stack except standalone GDAL bindings has either a pure-Python wheel or a `win_amd64` binary wheel on PyPI for **CPython 3.13** (rasterio, shapely, pyproj, netCDF4, h5py, pyresample, pykdtree, scipy, cartopy, scikit-learn, torch) [P][1][24].
- **FACT:** rioxarray 0.25.2 requires Python ≥3.13 and rasterio 1.5 requires ≥3.12 [P]. **INFERRED:** Python **3.13** is the sweet spot. It is the newest version for which every needed package (including pykdtree and pyresample, whose wheels stop at cp314) has wheels, and it isn't so new that wheels are missing.
- **FACT:** The rasterio wheels are "mainly intended to make installation easy for simple applications, not so much for production" and are "not tested for compatibility with all other binary wheels, conda packages, or QGIS" [2]. For this project's formats (GeoTIFF, NetCDF via netCDF4/h5netcdf, not via GDAL) that is acceptable (INFERRED).
- **RECOMMENDATION:** Don't install the standalone `GDAL` Python package at first. rasterio, pyogrio and pyproj cover the needs. If you ever need the `gdal*` command-line tools, install them in a separate Miniforge environment (`conda install -c conda-forge gdal` [23]) rather than mixing them into the pip environment.

---

## 3. Machine learning

| Library | Role in this project | Latest release (date) | Last push | Stars | License | Python | Windows |
|---|---|---|---|---|---|---|---|
| **scikit-learn** | Random forest on per-pixel features (brightness temperatures, band differences, context statistics). The first ML model | 1.10.0 (2026-12-09) [P] | 2026-12-09 | 68,538 | BSD-3-Clause | ≥3.12 | Wheels cp312–cp315 [P] |
| **LightGBM** | Gradient-boosted trees. Usually faster and more accurate than RF on tabular pixel features | 4.7.0 (2026-07-18) [P] | 2026-12-03 | 19,064 | MIT [G] | ≥3.10 | `py3-none-win_amd64` wheel [P]. Repo moved to `lightgbm-org/LightGBM` [G] |
| **XGBoost** | Alternative gradient boosting | 3.4.1 (2026-08-15) [P] | 2026-12-09 | 29,069 | Apache-2.0 | ≥3.12 | Wheel [P] |
| CatBoost | Gradient boosting. The model in a 2026 GOES study (below) | 1.2.10 (2026-02-18) [P] | not checked | – | not checked | – | win_amd64 wheels cp38–cp314 [P] |
| **PyTorch** (`torch`) | Deep learning framework. Training happens on Colab or Kaggle, and inference can run on CPU | 2.15.0 (2026-10-28) [P] | 2026-12-10 | 105,984 | BSD-style (PyPI lists a compound expression) [P] | ≥3.11 | CPU wheels cp311–cp315 on PyPI [P]. The MX150 is not useful (see CLAUDE.md) |
| **segmentation_models_pytorch (smp)** | Ready-made U-Net, U-Net++, FPN, DeepLabV3+, Segformer and others (12 architectures) with pretrained encoders. `in_channels` accepts any band count, e.g. 3 or 10 Landsat bands [31] | 0.6.0 (2026-10-26) [P] | 2026-12-08 | 11,833 | MIT ("primarily") [31] | ≥3.10 | Pure Python |
| **TorchGeo** | Geospatial datasets, samplers that cut patches from large rasters, and weights pretrained on multispectral imagery (e.g. Sentinel-2 MoCo) [32] | 0.10.1 (2026-09-29) [P] | 2026-12-05 | 4,269 | MIT | ≥3.12 | Pure Python, but heavy: pulls in lightning, kornia, rasterio, geopandas and others [P] |
| **timm** | Library of image backbones. smp uses it for encoders [31] | 1.0.32 (2026-12-08) [P] | 2026-12-09 | 37,334 | Apache-2.0 | ≥3.10 | Pure Python |

Findings:

- **FACT:** The TorchGeo 0.10.1 dataset list has **no** active-fire, burned-area or smoke dataset. The nearest is "Western USA Live Fuel Moisture" [33]. So the fire datasets in [05](05_datasets.md) (Landsat-8 active fire, Sen2Fire, TS-SatFire) need a small custom `Dataset` class. TorchGeo's raster samplers are still useful for cutting patches.
- **FACT:** smp handles non-RGB input. With ImageNet weights, it reuses the first-layer weights for extra channels and rescales them [31]. That fits Landsat or Sentinel-2 band stacks.
- **RECOMMENDATION:** Use scikit-learn or LightGBM first, locally on the laptop. Per-pixel tabular models train on CPU in minutes, and the user already knows random forests. A 2026 arXiv study (Vanunu, Nadler & Karnieli) trained CatBoost on GOES ABI pixels labeled with over 300,000 VIIRS detections. It reports F1 gains of 0.16–0.38 over the operational GOES FDC across regions [54]. That paper does not link code [54]. Analysis of the method belongs to [04](04_methods_ml.md). Move to PyTorch + smp on Colab only for v3 (Landsat/Sentinel-2 segmentation).

---

## 4. Alerting and scheduling

| Option | Facts | Fit |
|---|---|---|
| **Plain Telegram Bot API via `requests`** | Every call is an HTTPS request to `https://api.telegram.org/bot<token>/METHOD_NAME`, GET or POST, with JSON responses [35]. Current Bot API is 10.5 (2026-11-22) [35]. Limits: "avoid sending more than one message per second" in a chat, and 20 messages per minute in a group [36]. `requests` 2.34.2 (2026-05-14), Apache-2.0 [P] | **RECOMMENDATION for MVP v1.** One `sendMessage` call per alert is about 10 lines, with no async code and no extra dependency. The token goes in `.env` or a GitHub Actions secret |
| **python-telegram-bot** | 22.8 (2026-06-12), LGPL-3.0-only, built on asyncio since v20, supports Bot API 10.0 [34]. 29,641 stars, pushed 2026-12-08 [G] | Worth it only for an *interactive* bot (commands such as `/subscribe Córdoba`). Async code is harder for a beginner (INFERRED) |
| **GitHub Actions cron** | Scheduled workflows run at most "once every 5 minutes", can be "delayed during periods of high loads" (the top of each hour is a high-load period), run only on the default branch, and in a public repo are "automatically disabled when no repository activity has occurred in 60 days" [37]. Standard GitHub-hosted runners are free in public repositories [38] | **RECOMMENDATION for MVP v1 scheduling.** The user's repo `fire-project` is public, so it's free. Risks: delays, and the 60-day auto-disable. A scheduled commit (e.g. writing a "last seen" state file) counts as activity (INFERRED) |
| Windows Task Scheduler on the laptop | – | Works only while the laptop is on. Fine for development, not for alerts |
| Cloud VM, serverless, or SNS-triggered GOES ingest | NOAA publishes SNS topics such as `NewGOES19Object`, Lambda/SQS only [16] | Belongs to [07](07_architecture.md) |

Existing alert systems with code (see §5): Plant-for-the-Planet **FireAlert** shows a production FIRMS → PostGIS → notification design [49]. **nasa-wildfires** covers the FIRMS fetching step [21].

---

## 5. Complete open-source wildfire projects and pipelines

Ordered by how useful they are to this project.

| Project | Stars / last push / license | What it does | Reusable parts |
|---|---|---|---|
| **pereira-gha/activefire** [46] | 137 / 2026-11-21 / CC-BY-4.0 [G] | Code, dataset and weights for "Active Fire Detection in Landsat-8 Imagery: a Large-Scale Dataset and a Deep-Learning Study". 256×256 10-band patches. Labels come from the Schroeder et al. (2016), Murphy et al. (2016) and Kumar & Roy (2018) algorithms, plus voting and intersection masks and a manually annotated subset. Three U-Net variants with weights [46] | Python implementations of three **classical Landsat active-fire algorithms** (useful as a label generator); pretrained U-Nets; data download scripts. Caveats: written for "Tensorflow (GPU) version 1.13, using Keras 2.2" with a TF2 guide added [46]; weights and data live on Google Drive, which can hit download limits [46]; Murphy masks were made before an equation fix [46] |
| **amanbasu/wildfire-detection** [47] | 31 / 2022-05-14 / MIT | PyTorch U-Net, Swin-Unet and TransUNet trained on the activefire dataset. Reports U-Net IoU 93.58 [47] | A **PyTorch** port of the activefire training loop, easier to combine with smp. Unmaintained since 2022 (PyTorch 1.9, Python 3.9.6 [47]) |
| **Satellites On Fire GitHub org** [43] | 5 public repos | `GOESDetection`: "a notebook that can detect wildfires with GOES-16 and GOES-17 satellites, using its fire mask". Archived; licensed CC BY-NC-ND 4.0 [44]. `satpy`: a fork of pytroll/satpy (updated 2024-03-26) [43]. `cell2fire-sof`: "Packaged redistribution of Cell2Fire v0.11 (GPL-3.0) with Satellites on Fire fixes" (a fire-spread simulator), split out of a project called `sof-ai` [45]. Two archived forks of YOLOv5/DeepSORT and SageMaker notebooks [43] | The GOES notebook is a historical reference only: NoDerivatives forbids modifying it. **INFERRED:** the satpy fork, the GOES fire-mask notebook and the YOLOv5/SageMaker forks hint that their stack has used satpy, GOES FDC, object detection and AWS SageMaker. That is weak evidence and belongs in [01](01_satellites_on_fire.md) as INFERRED |
| **EUMETSAT FANGS fire course** (Jupyter Book) [52] | – / – / GPL-3.0 | Loads GOES-17 ABI L1b with satpy `reader='abi_l1b'` and the L2 fire product with `reader='abi_l2_nc'`, plots FRP (`Power`) over a true-color composite with pyresample and Cartopy [52] | **The best beginner template for reading GOES fire data with satpy.** Note the page's dates are inconsistent (2020 vs 2021) [52] |
| **datadesk/nasa-wildfires** [21][22] | 35 / 2026-12-06 / MIT | FIRMS hotspot downloader (library and CLI) | Ingest step of MVP v1 |
| **Plant-for-the-Planet-org/FireAlert** [49] | 9 / 2026-12-04 / custom `license.txt` (GitHub: NOASSERTION) | Next.js + React Native app. A cron job fetches FIRMS GeoEvents, converts them to PostGIS geometry, intersects them with user sites, creates `SiteAlert`s and notifies by SMS, email, webhook or push [49] | **Architecture reference** for dedup and site-matching logic, not code to copy (TypeScript, unclear license) |
| **pyronear** (pyro-engine, pyro-api) [51] | pyro-engine 21 / 2026-12-09 / Apache-2.0; pyro-api 33 / 2026-12-09 / Apache-2.0; pyro-vision archived 2024 [G] | French nonprofit: **camera-based** smoke detection on edge devices, with an ONNX model from Hugging Face and an alert API (FastAPI + PostgreSQL). Requires "Python 3.11 or higher and uv" [51] | Not satellite-based. Useful as an example of a well-run open-source alert backend and of uv-based packaging |
| **stevengxu/Wildfire-Detection-Using-RPCA** [48] | 2 / 2021-09-24 / no license | Unsupervised GOES-16 fire detection with robust PCA plus a cloud mask, demonstrated on California fires [48] | Idea only. No license, so code can't legally be reused |
| **akarazeev/FirefighterBot** [50] | 5 / 2022-12-08 / no license | Space Apps 2018 Telegram bot using FIRMS MODIS CSV [50] | Shows the FIRMS → Telegram concept. No license, stale |
| **Sen2Fire baseline code** (Zenodo) [53] | – / 2024-03-26 / CC-BY-4.0 | 2,466 Sentinel-2 + Sentinel-5P patches (6.3 GB) and a 16 kB `Baseline_code.zip` [53] | Small baseline. Dataset details in [05](05_datasets.md) |

**Searched for but not found (gaps):**
- **NOAA GOES FDC / WFABBA source code.** I found no public repository with the operational FDC or WFABBA implementation, only algorithm documents (ATBDs, covered by [03](03_methods_classical.md)). Reimplementing it from the ATBD is possible but large. Using the FDC *output* is the realistic path.
- **Code for recent GOES deep-learning papers**, e.g. Zhao & Ban 2022 (GRU) and Vanunu et al. 2026 (CatBoost) [54]. No repository links found.
- **An open-source Argentine satellite fire-alert project.** Searches in Spanish found none. Satellites On Fire's public code is limited to the repos above.
- I could not open the "Todos contra el fuego" (comunes) repository (the server refused automated access), so it is not cited.

---

## 6. Python, R or something else?

**Answer: Python. The project convention is confirmed.**

| Criterion | Python | R | Evidence |
|---|---|---|---|
| Readers for raw geostationary files (GOES ABI L1b and L2 FDC) | satpy readers `abi_l1b`, `abi_l2_nc` [52]; goes2go with FDC products [9] | The CRAN Spatial task view (updated 2026-12-05) lists **no GOES ABI package** and **no fire-detection package**. FIRMS appears only as a data source inside `mapme.biodiversity` [41] | [41][52][9] |
| General raster/NetCDF | rasterio, xarray, netCDF4 | Strong: terra, stars, ncdf4 [41] | Roughly equal |
| Earth Engine | Official `earthengine-api` | `rgee` "is **not** a native Earth Engine API"; it calls the Python API through reticulate, and "miniconda/anaconda is mandatory for Windows users" [40] | [40] |
| Deep learning for segmentation | PyTorch, smp (12 architectures), TorchGeo, timm [31][32] | `torch` for R 0.17.0 exists (libtorch-based, MIT) [42]. I found no R equivalent of smp or TorchGeo | [42] |
| Colab/Kaggle training | Python-first | Possible but secondary | – |
| AI coding-assistant help | Most training data and examples | Less | INFERRED |
| Telegram, cron, cloud | requests, GitHub Actions | Possible | – |

**Why not something else?** JavaScript is the native language of the Earth Engine Code Editor, but it can't run the local ML or alerting parts. Julia and C++ would cost the user's limited hours with little gain. **INFERRED:** R would make sense only for statistical analysis of fire records. Even then, `rgee` shows that the R satellite path depends on Python underneath [40].

---

## 7. Recommended environment for a Windows 11 beginner

### Options compared

| Option | Pros | Cons on this laptop | Verdict |
|---|---|---|---|
| **uv on native Windows** (uv 0.13.13, 2026-12-04, MIT/Apache-2.0 [P]) | One tool installs Python, creates `.venv`, and pins and locks dependencies. "10-100x faster than pip" [26]. Install: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` [26]. Every needed package has Windows wheels for cp313 (§2). pyronear also uses uv [51] | Can't install standalone GDAL bindings (PyPI has no wheel [23]). rasterio wheels lack some optional drivers [2] | **RECOMMENDED default** |
| **Miniforge (conda/mamba, conda-forge only)** | "The conda-forge channel is set as the default (and only) channel" [27]. Includes mamba [27]. Full GDAL with all drivers via `conda install -c conda-forge gdal` [23]. goes2go's documented install path [6] | Slower; a second package manager to learn. Mixing pip and conda in one env causes conflicts (INFERRED from the rasterio warning about mixing binaries [2]). The installer warns about paths with spaces or special characters [27] | **Fallback**, only if a needed package fails under uv |
| **WSL2 (Ubuntu)** | Linux is the platform most geo docs assume. `wsl --install` works on Windows 11 [28] | WSL2's VM takes "50% of total memory on Windows" by default [29], so about 4 GB on this laptop. Two file systems to understand. More concepts for a beginner | **Not needed** for MVP. Revisit only if a Linux-only tool appears |
| **Docker Desktop** | Reproducible environment | On Windows Home it only runs Linux containers via the WSL 2 backend, and its listed hardware prerequisite is "8GB system RAM" [30], the laptop's entire RAM. Free for personal use [30] | **Not on the laptop.** GitHub Actions runners already give a clean Linux environment |
| Gohlke wheels [25] | Real GDAL 3.13.3 wheels for Windows, cp312–cp315 (release 2026.11.14) | "unofficial", for "testing and evaluation purposes", and need the VC++ 2022 redistributable [25] | Emergency option only |

### Concrete recommendation (RECOMMENDATION)

1. Install **uv** with the official PowerShell one-liner [26]. Let uv install **Python 3.13** (`uv python install 3.13`, then pin it with `uv python pin` [26]). Reason: rioxarray needs ≥3.13 [P] and all binary dependencies have cp313 wheels [P].
2. Make one uv project in the repo with dependency groups added stage by stage:
   - **core (MVP v1):** `requests`, `pandas`, `python-dotenv`. Optionally `nasa-wildfires`.
   - **geo (v2):** `xarray`, `netCDF4` *or* `h5netcdf`, `s3fs`, `pyproj`, `rasterio`, `rioxarray`, `geopandas`, `shapely`, `matplotlib`, `cartopy`. Later `satpy` and `goes2go`.
   - **ml-local (v2):** `scikit-learn`, `lightgbm`.
   - **ml-cloud (v3, Colab/Kaggle only):** `torch`, `segmentation-models-pytorch`, `timm`, optionally `torchgeo`. Don't install these on the laptop until needed: the torch wheel alone is large and the GPU is unusable.
3. **Commit the lockfile** (`uv.lock`) so GitHub Actions and Colab install the same versions. Keep the Telegram token and FIRMS MAP_KEY in `.env` (excluded from git) locally and in GitHub Actions secrets in CI, per CLAUDE.md.
4. **INFERRED (no source):** the project folder is inside **OneDrive**. Keep downloaded satellite data in a folder *outside* OneDrive (e.g. `C:\fires-data`) so gigabytes of NetCDF don't sync to the cloud, and consider excluding `.venv` from sync. Check this in Phase 2 setup.
5. Process GOES full-disk files lazily: open with `xarray` plus `dask` chunks, or clip to an Argentina bounding box right after opening. 8 GB of RAM can't hold many full-resolution arrays at once (INFERRED; data volumes are in [02](02_data_sources.md)).
6. Install Miniforge or WSL2 only if a specific package fails. Record the failure in `open_questions.md` first.

What could go wrong (INFERRED risks): (a) a dependency drops cp313 wheels in a future release; pinning via `uv.lock` prevents surprises. (b) Satpy's optional reader dependencies are installed per reader [5], so a missing import may appear only when a new reader is first used. (c) goes2go's documented install path is conda [6], so pip installs are less tested by its author.

---

## 8. Summary: the stack per milestone

| Milestone | Libraries | Runs where | Windows risk |
|---|---|---|---|
| MVP v1: FIRMS → Telegram | requests, pandas (nasa-wildfires optional), python-dotenv | Laptop for development, GitHub Actions cron for operation [37][38] | None (pure Python) |
| v2a: Read GOES-19 FDC directly from AWS | s3fs (anon) / goes2go, xarray, netCDF4 or h5netcdf, pyproj, geopandas | Same | Low (all wheels) |
| v2b: Own per-pixel model on GOES bands, labeled with VIIRS | + satpy (abi_l1b), pyspectral, scikit-learn / LightGBM | Laptop training (CPU) | Low |
| v3: Landsat/Sentinel-2 active-fire segmentation | pystac-client, odc-stac, rasterio, PyTorch, smp, timm (TorchGeo optional); activefire data and weights [46] | Colab/Kaggle for training, CPU for inference | Low locally (only inference) |

## Biggest gaps and uncertainties

- No open source code found for the operational GOES FDC/WFABBA algorithms or for recent GOES ML papers.
- goes2go's GOES-19 support is in the code but not in the docs. Needs a live test in Phase 2.
- pip installs of satpy, goes2go and rioxarray on Windows were checked only by wheel availability. Nothing was installed, per the rules. Phase 2's first task should be a 15-minute install smoke test.
- The PyPI and GitHub license metadata disagree for satpy (Apache-2.0 vs GPLv3) and python-telegram-bot (LGPL-3.0 on PyPI vs GPL-3.0 detected by GitHub [34][G]).
- Plant-for-the-Planet FireAlert's license type couldn't be confirmed from the page [49].

---

## Sources

All accessed 2026-12-09.

### §A Pages opened and read

1. https://pypi.org/project/rasterio/ — rasterio 1.5.2 on PyPI — Rasterio project / PyPI — 2026-09-30
2. https://rasterio.readthedocs.io/en/stable/installation.html — Installation — Rasterio documentation — n.d.
3. https://pypi.org/project/satpy/ — satpy 0.60.0 on PyPI — Pytroll / PyPI — 2026-03-04
4. https://github.com/pytroll/satpy — pytroll/satpy repository — Pytroll — n.d.
5. https://satpy.readthedocs.io/en/stable/install.html — Installation Instructions — Satpy documentation — n.d.
6. https://github.com/blaylockbk/goes2go — goes2go repository README — Brian K. Blaylock — n.d.
7. https://goes2go.readthedocs.io/en/latest/ — goes2go documentation — Brian K. Blaylock — n.d.
8. https://raw.githubusercontent.com/blaylockbk/goes2go/main/src/goes2go/data.py — goes2go data.py source — Brian K. Blaylock — n.d.
9. https://raw.githubusercontent.com/blaylockbk/goes2go/main/src/goes2go/product_table.txt — goes2go product table — Brian K. Blaylock — n.d.
10. https://pypi.org/project/earthaccess/ — earthaccess 1.0.0 on PyPI — earthaccess developers / PyPI — 2026-11-24
11. https://earthaccess.readthedocs.io/en/latest/ — earthaccess documentation — earthaccess developers — n.d.
12. https://pypi.org/project/sentinelhub/ — sentinelhub 3.12.1 on PyPI — Sinergise / Planet / PyPI — 2026-11-06
13. https://pypi.org/project/pystac/ — pystac 1.16.1 on PyPI — stac-utils / PyPI — 2026-11-19
14. https://odc-stac.readthedocs.io/en/latest/ — odc-stac documentation — Open Data Cube — n.d.
15. https://s3fs.readthedocs.io/en/latest/ — S3Fs documentation — fsspec developers — n.d.
16. https://registry.opendata.aws/noaa-goes/ — NOAA GOES on AWS (Registry of Open Data) — NOAA / AWS — n.d.
17. https://docs.aws.amazon.com/boto3/latest/guide/configuration.html — Boto3 Configuration guide — Amazon Web Services — n.d.
18. https://docs.aws.amazon.com/botocore/latest/reference/config.html — botocore Config reference — Amazon Web Services — n.d.
19. https://firms.modaps.eosdis.nasa.gov/api/ — FIRMS API — NASA LANCE FIRMS — n.d.
20. https://earthengine.google.com/noncommercial/ — Earth Engine noncommercial use — Google — n.d.
21. https://github.com/datadesk/nasa-wildfires — nasa-wildfires README — Los Angeles Times Data Desk — n.d.
22. https://palewi.re/docs/nasa-wildfires/ — nasa-wildfires documentation — palewi.re (datadesk maintainers) — n.d.
23. https://pypi.org/project/GDAL/ — GDAL 3.13.3 on PyPI — OSGeo / PyPI — 2026-08-18
24. https://pypi.org/project/pyproj/ — pyproj 3.8.0 on PyPI — pyproj developers / PyPI — 2026-09-05
25. https://github.com/cgohlke/geospatial-wheels — Geospatial library wheels for Python on Windows — Christoph Gohlke — 2026-11-14 (release)
26. https://docs.astral.sh/uv/ — uv documentation — Astral — n.d.
27. https://github.com/conda-forge/miniforge — Miniforge README — conda-forge — n.d.
28. https://learn.microsoft.com/en-us/windows/wsl/install — Install WSL — Microsoft — 2026-06-02 (updated)
29. https://learn.microsoft.com/en-us/windows/wsl/wsl-config — Advanced settings configuration in WSL — Microsoft — 2026-10-16 (updated)
30. https://docs.docker.com/desktop/setup/install/windows-install/ — Install Docker Desktop on Windows — Docker Inc. — n.d.
31. https://github.com/qubvel-org/segmentation_models.pytorch — segmentation_models.pytorch README — qubvel-org — n.d.
32. https://github.com/torchgeo/torchgeo — TorchGeo README — TorchGeo contributors — n.d.
33. https://docs.torchgeo.org/en/stable/api/datasets.html — torchgeo.datasets (0.10.1) — TorchGeo contributors — n.d.
34. https://pypi.org/project/python-telegram-bot/ — python-telegram-bot 22.8 on PyPI — python-telegram-bot team / PyPI — 2026-06-12
35. https://core.telegram.org/bots/api — Telegram Bot API — Telegram — 2026-11-22 (Bot API 10.5)
36. https://core.telegram.org/bots/faq — Bots FAQ — Telegram — n.d.
37. https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows — Events that trigger workflows — GitHub — n.d.
38. https://docs.github.com/en/billing/concepts/product-billing/github-actions — GitHub Actions billing — GitHub — n.d.
39. https://pyspectral.readthedocs.io/en/latest/ — PySpectral documentation — Pytroll — n.d.
40. https://github.com/r-spatial/rgee — rgee README — r-spatial — n.d.
41. https://cran.r-project.org/web/views/Spatial.html — CRAN Task View: Analysis of Spatial Data — CRAN — 2026-12-05
42. https://cran.r-project.org/package=torch — torch (R) 0.17.0 — CRAN / Posit — 2026-04-11
43. https://github.com/satellitesonfire — Satellites On Fire GitHub organization — Satellites On Fire — n.d.
44. https://github.com/satellitesonfire/GOESDetection — GOESDetection (Live Fire Detection) — Satellites On Fire — 2021 (archived)
45. https://github.com/satellitesonfire/cell2fire-sof — cell2fire-sof README — Satellites On Fire — 2026-08-11 (last update)
46. https://github.com/pereira-gha/activefire — activefire README — Pereira, Fusioka, Nassu, Minetto (pereira-gha) — n.d.
47. https://github.com/amanbasu/wildfire-detection — wildfire-detection README — amanbasu (GitHub user) — 2022
48. https://github.com/stevengxu/Wildfire-Detection-Using-RPCA — Wildfire Detection Using Streaming Satellite Imagery — Steven Xu (stevengxu) — 2021
49. https://github.com/Plant-for-the-Planet-org/FireAlert — FireAlert README — Plant-for-the-Planet — n.d.
50. https://github.com/akarazeev/FirefighterBot — FirefighterBot README — akarazeev — 2018–2022
51. https://github.com/pyronear/pyro-engine — pyro-engine README — Pyronear — n.d.
52. https://fire.trainhub.eumetsat.int/docs/figure3_GOES17_L1B_and_L2.html — GOES-17 ABI L2 FRP and L1B radiances (FANGS course) — EUMETSAT / Copernicus — n.d.
53. https://zenodo.org/records/10881058 — Sen2Fire dataset and baseline code — Sen2Fire authors / Zenodo — 2024-03-26
54. https://arxiv.org/abs/2610.01994 — Comparing a gradient boosting algorithm to the GOES FDC for wildfire detection — A. Vanunu, B. Nadler, A. Karnieli — 2026-10-01
55. https://element84.com/earth-search/ — Earth Search — Element 84 — n.d.

### §B Metadata APIs (read 2026-12-09; [P] and [G] in tables)

PyPI JSON: `https://pypi.org/pypi/<package>/json` for satpy, goes2go, earthaccess, sentinelhub, pystac, pystac-client, s3fs, fsspec, boto3, earthengine-api, geemap, odc-stac, rasterio, xarray, rioxarray, GDAL, geopandas, shapely, netCDF4, h5netcdf, dask, scikit-learn, lightgbm, xgboost, catboost, torch, segmentation-models-pytorch, torchgeo, timm, python-telegram-bot, requests, pyresample, pyspectral, pyorbital, pykdtree, python-geotiepoints, trollimage, scipy, h5py, cartopy, pyogrio, numpy, uv, nasa-wildfires, firms-sdk, firms.

GitHub REST API: `https://api.github.com/repos/<owner>/<repo>` for pytroll/satpy, blaylockbk/goes2go, earthaccess-dev/earthaccess, sentinel-hub/sentinelhub-py, stac-utils/pystac, stac-utils/pystac-client, fsspec/s3fs, fsspec/filesystem_spec, boto/boto3, google/earthengine-api, gee-community/geemap, opendatacube/odc-stac, rasterio/rasterio, pydata/xarray, vylor/rioxarray, OSGeo/gdal, pyproj4/pyproj, geopandas/geopandas, shapely/shapely, Unidata/netcdf4-python, h5netcdf/h5netcdf, dask/dask, scikit-learn/scikit-learn, lightgbm-org/LightGBM, dmlc/xgboost, pytorch/pytorch, qubvel-org/segmentation_models.pytorch, torchgeo/torchgeo, huggingface/pytorch-image-models, python-telegram-bot/python-telegram-bot, astral-sh/uv, conda-forge/miniforge, pytroll/pyresample, pytroll/pyspectral, pytroll/pyorbital, cgohlke/geospatial-wheels, pyronear/pyro-engine, pyronear/pyro-vision, pyronear/pyro-api, pereira-gha/activefire, amanbasu/wildfire-detection, Plant-for-the-Planet-org/FireAlert, datadesk/nasa-wildfires, akarazeev/FirefighterBot, stevengxu/Wildfire-Detection-Using-RPCA; plus `https://api.github.com/orgs/satellitesonfire/repos` and `https://api.github.com/orgs/pyronear/repos`.
