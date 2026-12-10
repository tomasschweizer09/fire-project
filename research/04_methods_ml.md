# 04 — Detection methods: machine learning and deep learning

Workstream W4. Systematic literature review, 2015 to December 2026, weighted to 2023–2026.
Author: researcher W4. Accessed / written: 2026-12-09.

Related files (read these rather than expecting duplication here):
- `03_methods_classical.md` covers the physics and the threshold algorithms (MODIS/VIIRS contextual tests, GOES FDC). Many ML papers below use those algorithms to make labels.
- `05_datasets.md` covers dataset size, licence and download in detail. Here I name datasets only where a paper needs them.
- `06_open_source.md` covers libraries (PyTorch, segmentation_models_pytorch, TorchGeo, satpy) and free compute tiers.
- `02_data_sources.md` covers which satellites see Argentina, and how often.

---

## 0. Summary for the user (plain language)

- **Two families of methods.** "Classic ML" means a model such as a random forest (RF) or gradient boosting (CatBoost, XGBoost, LightGBM). You give it a table: one row per pixel, with columns such as band values and statistics of the neighbouring pixels. "Deep learning" (DL) means neural networks that look at the image directly. A **U-Net** is the standard network for *segmentation*, which means labelling every pixel (fire or not fire).
- **Where the field is (fact).** On high-resolution images (Landsat 30 m, Sentinel-2 20 m), U-Net-style networks reproduce or slightly beat hand-made fire rules [S1][S3][S4]. On geostationary images (GOES, Himawari, MTG: one image every 5–15 min, 1–2 km pixels), trained models beat the operational threshold products on recall and on detection time. This holds both for a **gradient-boosting model with neighbourhood features** [S11][S13] and for CNNs [S16].
- **The most useful single finding for this project (fact).** A 2026 preprint trained a CatBoost model on GOES ABI pixels. It labelled the pixels with VIIRS fire detections and used 102 simple per-pixel and 3×3-neighbourhood features. It beat the operational GOES fire product (FDC) on F1 by 0.16–0.38 in five test regions, and it detected fires at night, where FDC's recall was near zero [S11]. The code and a trained model are public [S12]. *Caveat:* it was tested only in North America and only on the CONUS scan sector, so it would need retraining for Argentina.
- **Is classic ML a good stepping stone? Yes (inference, argued in §7).** On geostationary data, classic ML is not a toy. In the MTG study, CatBoost was close to the deep models at 2 km resolution [S13]. It trains on a laptop CPU, it needs no GPU, and it reuses what you already know. Go to deep learning once you have a working pipeline and labels. That is when its extra benefit shows up (spatial patterns, sharper images, smoke, cameras).
- **The biggest caveat across the literature (fact).** Almost every satellite fire model is trained on labels produced by *another algorithm*: VIIRS active-fire points, or the Schroeder, Murphy or Kumar-Roy rules. So high scores often mean "agrees with the rule", not "finds real fires" [S1][S3][S11]. Independent ground truth is rare. W5 covers this.
- **Gap.** I found no peer-reviewed ML/DL active-fire or burned-area study trained or validated in Argentina. Brazil has one large operational DL burned-area product (MapBiomas Fogo) [S37].

---

## 1. Method and scope

**Search process.** I ran web searches that target arXiv, MDPI *Remote Sensing* / *Sensors* / *Fire*, Elsevier (RSE, ISPRS, JAG, Data in Brief), IEEE (TGRS, JSTARS, GRSL, IGARSS), NeurIPS datasets track, Hugging Face, GitHub and Zenodo. I used English queries, plus Spanish and Portuguese queries for South American work. Semantic Scholar's API returned HTTP 429 (rate limited), and several publisher pages (ScienceDirect, Taylor & Francis, IEEE Xplore, DOAJ) returned 403. Where that happened I read an open copy instead: arXiv/ar5iv full text, PMC, an institutional repository, or the authors' GitHub. I say so in the table when only the abstract or repository was readable.

**Inclusion rule.** Every paper cited here was opened. For most I read the methods and results. Where only the abstract or the code repository could be read, the table says "abstract only" or "repo only". I did not cite anything from search-result snippets alone. Two papers I wanted (Zhao, Ban & Sullivan 2023, IEEE TGRS, VIIRS transformer; Fusioka et al. 2024, IEEE JSTARS) are paywalled or blocked. I describe them only through the openly readable companion material and mark them that way.

**Recency warning.** Several 2026 items are arXiv preprints from September–October 2026 that are not yet peer reviewed: [S5][S11][S13]. Their numbers may change.

**Glossary (used below).**
- *Precision*: of the pixels the model called fire, the share that were fire.
- *Recall*: of the real fire pixels, the share the model found.
- *F1*: the balance (harmonic mean) of precision and recall.
- *IoU* (intersection over union): overlap between the predicted fire area and the true fire area, from 0 to 1.
- *Weak labels*: labels made automatically, for example from FIRMS/VIIRS points, instead of by a human.

---

## 2. Active-fire segmentation on high-resolution imagery (Landsat-8/9, Sentinel-2)

### 2.1 Key papers

| # | Paper | Task / input | Architecture | Training data and labels | Results | Code / weights | Compute |
|---|---|---|---|---|---|---|---|
| A1 | Pereira, Fusioka, Nassu, Minetto 2021, *ISPRS J.* (arXiv 2101.03409) [S1][S2] | Pixel-wise active fire, Landsat-8, 256×256 patches; 10 bands or 3 bands (7, 6, 2) | U-Net (10c, 34.5 M params); U-Net (3c); **U-Net-Light (3c), 2.16 M params, 8.5 MB** | 146,214 patches from 8,194 scenes (Aug 2020, worldwide). Labels from the Schroeder 2016, Murphy 2016 and Kumar-Roy 2018 rules, plus their intersection and their majority vote. Manual test set: 9,044 patches from 13 scenes (Sep 2020), annotated by the authors | Against the automatic labels: F1 up to 94.2%. Against the manual labels: the best combination (voting, U-Net-Light 3c) reached P 87.2%, R 92.4%, F1 89.7%, beating the rules themselves (Schroeder 78.1%, Murphy 85.2%, Kumar-Roy 74.7%) | Yes. Code, dataset (Google Drive, split into 11 regions) and weights; CC-BY-4.0. Code updated for Landsat Collection 2 and Landsat-9 | Titan Xp 12 GB, 64 GB RAM, TensorFlow 1.13/Keras; 25–37 ms per patch at inference. The repo warns that evaluation loads all data into RAM |
| A2 | Rostami et al. 2022, *Remote Sensing* 14(4):992 [S45] | Landsat-8; SWIR2, SWIR1, Blue + "AFI" (SWIR2/Blue) | "MultiScale-Net": encoder-decoder with parallel 3/5/7 kernels and dilated convolutions, about 45 M params | Only 144 patches taken from A1 (100 train/val, 44 test); intersection labels | Best F1 91.6%, IoU 84.5% (on intersection labels) | No code | **Google Colab, Tesla T4** |
| A3 | Fusioka, Pereira, Nassu, Minetto 2024, *IEEE GRSL*, doi 10.1109/LGRS.2024.3443775 (repo only) [S4] | Sentinel-2 active fire | U-Net, DeepLabV3+, SegFormer-B0; pre-trained on Landsat-8 (A1 voting masks), fine-tuned on Sentinel-2 | 26 manually annotated Sentinel-2 images (22 with fire), from the companion JSTARS 2024 benchmark. Also a set of "seam-line" no-fire patches to suppress a known Sentinel-2 false alarm | F1 up to 88.4% on Sentinel-2, at least 19 points above three threshold algorithms (repo README) | Code yes (CC-BY-4.0). **No pre-trained weights**; you train your own | Not stated in repo |
| A4 | Mitra, Narimani, Farajpoor 2026, *Data in Brief* 69:113357 [S3] | Sentinel-2 L2A, 3-channel B12-B11-B8A at 20 m, 512×512 chips | U-Net with ResNet-34 encoder (ImageNet init) | 2,148 chips from 25 California fires (2020–2026), split by fire (18/3/4). Labels from a SWIR "hot-target" rule (B12 ≥ 0.35 and B12/B8A ≥ 4 for seeds, then region growing). One analyst reviewed 233 test chips | Test (4 unseen fires, against the rule masks): IoU 0.837, P 0.897, R 0.926. Analyst agreement at chip level: 89.7% | Data on Zenodo (CC BY 4.0), code MIT | **Kaggle Tesla T4**, mixed precision, 40 epochs, batch 8 |
| A5 | Kovaleski, Premebida, Paulo 2026, arXiv 2609.01392 (abstract only) [S5] | Landsat-8, SWIR band configurations | U-Net vs DeepLabV3+ vs SegFormer | Not stated in abstract | U-Net most robust across fire-size regimes; SWIR2 the best band; DeepLabV3+ has low recall | None linked | Not stated |
| A6 | Agarwal et al. 2025, arXiv 2504.13776 (abstract only) [S46] | Landsat-8 (A1 dataset) | ViTs vs CNN vs tuned U-Net | A1 | Tuned U-Net best (IoU 93.6%); ViTs "comparable" to CNNs but not better | None linked | Not stated |
| A7 | Devecioglu et al. 2023, PIERS (arXiv 2304.09721, abstract only) [S6] | Active fire (dataset not stated in abstract) | Compact "Operational U-Net" (Self-ONN layers) | — | Claims better detection at lower compute (no numbers in abstract) | None linked | — |
| A8 | Xu, Berg, Haglund 2024, IGARSS, "Sen2Fire" (arXiv 2403.17884, abstract only) [S7] | Sentinel-2 (13 bands) + Sentinel-5P aerosol; 2,466 patches of 512×512 | Not named in abstract | Patch-level wildfire benchmark | Selected bands and indices beat "all bands"; adding the aerosol product helps | Code and data on Zenodo 10881058 | — |

### 2.2 What this tells us

**Facts.**
- U-Net is the workhorse. On Landsat-8 and Sentinel-2, a plain U-Net matches or beats transformer alternatives (SegFormer, ViT) on these datasets [S4][S5][S46].
- Very small U-Nets work. U-Net-Light, with 2.16 M parameters and 3 bands, was the best combination against human labels in A1 [S1].
- The SWIR bands do most of the work. A1's 3-channel model uses bands 7/6/2 [S1], A4 uses B12/B11/B8A [S3], and A5 finds SWIR2 alone strongest [S5].
- Pretraining on Landsat-8 then fine-tuning on Sentinel-2 works with very little Sentinel-2 labelling [S4].

**Facts (limitations reported by the authors).**
- Labels come from threshold rules, so test scores measure agreement with those rules. A4's authors say this explicitly [S3].
- A1 has persistent false positives in urban areas, the Sahara and Greenland, and suggests temporal analysis as the fix [S1].
- A1 manual labels come from a single annotator and a single month (Sep 2020) [S1].

**Inference (mine).**
- For this project, Landsat (16-day revisit per satellite) and Sentinel-2 (about 5-day revisit) are too infrequent to be the *alerting* sensor. W2 confirms revisit times.
- Their value here is twofold. They are the easiest place to learn deep-learning segmentation, because public labelled data and weights exist. They can also later serve as a high-resolution *confirmation* layer for a geostationary alert.

---

## 3. Early detection on geostationary time series (GOES ABI, Himawari AHI, GK2A, MTG FCI)

This is the topic closest to the user's MVP (alerts in Argentina). The ML/DL literature here is thinner than for Landsat/Sentinel-2.

### 3.1 Key papers

| # | Paper | Task / input | Model | Training data and labels | Results | Code / weights | Compute |
|---|---|---|---|---|---|---|---|
| G1 | **Vanunu, Nadler, Karnieli 2026**, arXiv 2610.01994 (preprint) [S11][S12] | Per-pixel fire on GOES ABI MCMI (CONUS/PACUS sectors), 2 km | **CatBoost (gradient boosting)**: 500 iterations, depth 8 | Features: 16 ABI bands + Fire Index FI = (BT3.9 − BT11.2)/(BT3.9 + BT11.2), as centre value + 3×3 mean/median/min/max/std = **102 features**. Cloudy neighbours excluded using the ABI cloud mask (ACM). Labels: VIIRS VNP14IMG points rasterised to the ABI grid; the highest-FI pixel in a 3×3 window is labelled fire if ≥ 2 VIIRS points and FI > 0. 65,877 fire vs 1,317,540 non-fire pixels (1:20). Trained on SE US + northern Mexico, 2022–23 | Test in 2024 on 5 regions (GA, TX, CA–OR, AZ–UT, British Columbia): F1 0.16–0.38 above FDC everywhere, including regions outside training. Precision about 0.81–0.88. **Night:** CatBoost F1 0.17–0.69 vs FDC 0.01–0.1. Of 51 events, 26 detected before both VIIRS and FDC (FDC: 6). Training on only 2,000 fire pixels raised false alarms sharply | GitHub repo with a pre-trained CatBoost model and inference/mapping code (needs CONUS-mode MCMI + ACM); data on Zenodo 10.5281/zenodo.19047285. Licence not shown on repo page | Not reported (CatBoost on tabular data is CPU-trainable; my inference) |
| G2 | **Vanunu, Nadler, Karnieli 2026**, arXiv 2610.05154 (preprint) [S13][S14] | MTG FCI, 1 km (HR) and 2 km (NR); 4 bands (0.6, 2.2, 3.8, 10.5 µm) + FI | CatBoost (30 features, 3×3 neighbourhood) vs **MAnet** (MiT transformer encoder) vs **U-Net++** (SE-ResNeXt encoder); 128×128×4 patches, focal loss | VIIRS 375 m labels (low confidence removed), matched within ±3 min, same 3×3 highest-FI rule. Europe, Ethiopia, South Sudan, Turkey; tested on Balkans, Levant, Nigeria and others | 1 km ML models: F1 about 0.56–0.61 vs 0.25 (FCI FIR product) and 0.38 (LSA SAF FRP-PIXEL). Gains mostly from recall. **At 2 km, CatBoost was close to its 1 km version while DL dropped.** Single-pixel fires: DL detection probability 0.33–0.39 vs 0.05–0.18 for the products. Mean lead time 33 min (CatBoost) to about 60 min (DL) when earlier than FIR | Code, examples and models on GitHub (Git LFS for DL weights) | i7-10700, 64 GB RAM, **RTX 2080 SUPER 8 GB**; CatBoost 1.2.8, segmentation-models-pytorch 0.5.0 |
| G3 | Zhao & Ban 2022, *Remote Sensing* 14(17):4347 [S10] | Per-pixel time series, GOES-R ABI: normalised difference of B7 (3.9 µm) and B14 (11.2 µm); B15 > 280 K as cloud/smoke mask; 11×11 neighbourhood flattened; 20 time steps | Deep **GRU** (5 recurrent layers; text and table disagree on 256 vs 512 units), focal loss | VIIRS VNP14IMG (375 m) as labels; 4 California 2020 fires, about 60,000 samples | 24 of 38 test fires (N and S America) detected earlier than VIIRS/FIRMS. Burned-area F1/IoU against Sentinel-2 dNBR. **RF baseline had slightly higher F1 than the GRU in some cases.** Authors report internal inconsistencies in counts | "Samples of the code" on request only | **Google Colab, Tesla K80**; RF/SVM on CPU were slower and used more memory |
| G4 | Kang, Jang, Im, Kwon 2022, *GIScience & RS* 59(1):2019–2035 (abstract via repository) [S16] | Himawari-8 AHI, 10-min, South Korea forests | RF vs CNN, with/without temporal and spatial inputs | Korean forest fire records (study region) | Best RF: P 0.89, R 0.41, F1 0.54. Best CNN: P 0.91, R 0.63, **F1 0.74**. All test fires found within 12 min on average. **Temporal inputs cut latency; spatial inputs cut false alarms; both together were best** | Not stated in abstract | Not stated in abstract |
| G5 | Maeda & Tonooka 2022, *Sensors* 23(1):210 [S15] | Himawari-8 AHI, Australia 2016–2021, early-stage fires | **Random forest** (100 trees, depth 20) on 4 MOD14-style contextual parameters + 9 bands + solar zenith + 5 weather variables | Labels: 1,564 fire / 2,715 non-fire pixels; fire onset found by running a modified MOD14 *backwards in time* from MODIS detections, then visually checked. Train 2016–19, test 2020–21 | RF with all features: P 86.1%, R 92.7%, F1 89.3%. **Contextual features alone: F1 88.3%; bands alone: F1 37.8%.** 108 of 109 fires detected within 60 min, mean delay 18 min | Not stated | Not stated |
| G6 | Jang et al. 2019, *Remote Sensing* 11(3):271 [S18] | Himawari-8 AHI, South Korea | Adaptive threshold → **RF false-alarm filter** → forest-mask post-processing | 64 fires from Korea Forest Service records (2,165 fire / 18,085 non-fire pixels). 26 features selected by RF importance from 191 band combinations | RF: POD 93%, false-detection probability 0.07%. 13/14 validation fires detected (vs 6–8 for operational products); median first detection 20 min | Not stated | Not stated |
| G7 | Hong et al. 2022, *Front. Environ. Sci.* 10:794028 [S17] | Himawari-8, 16 bands + M×M neighbourhood mean/std per pixel; Guangdong/Guangxi, China | "FireCNN" (multi-scale 1-D-style conv + residual), compared with SVM, RF, BPNet | 1,823 fire / 3,646 non-fire pixels from a ground station's algorithm + field surveys | Reports P = R = 1.000 on the test set | None | GTX 1060, 8 GB RAM, PyTorch |
| G8 | Badhan et al. 2024, *Remote Sensing* 16(4):715 [S20] | GOES-17 ABI Ch7 brightness temperature, 5-min, western US | Convolutional autoencoder that "sharpens" GOES fire pixels toward VIIRS 375 m | VIIRS VNP14IMGTDL_NRT points rasterised. 5,869 windows of 128×128 (2019–21); blind tests against radar-derived perimeters | IoU and a PSNR variant (exact values in tables I could not read) | Data on request; no code | RTX 3090; 15–20 min per model |
| G9 | Phan & Nguyen 2019, RiTA / EPFL preprint (abstract only) [S19] | GOES-16 streaming, multi-band, temporal | "Advanced deep learning architecture" (not described in abstract) | Not described | Claims F1 94% and 1.5× faster detection than baselines | None | — |

### 3.2 What this tells us

**Facts.**
- Every recent geostationary study labels its training data with **polar-orbiter detections** (VIIRS 375 m, or MODIS) [S10][S11][S13][S20], or with national fire records [S16][S18].
- Trained models consistently beat the operational threshold products on **recall** and on **time-to-first-detection**. The biggest gains are at night and for small fires [S11][S13][S15][S16][S18].
- **Neighbourhood ("contextual") features dominate.** In G5, context-only features reached F1 0.88 while raw bands alone reached 0.38 [S15]. In G1, the standard deviation of FI in the 3×3 window and the 3.9 µm band were the top features [S11].
- **Temporal information reduces latency** [S16]. G1 and G2 do *not* use temporal features [S11][S13], which leaves an easy improvement unexplored.
- The deep vs gradient-boosting gap depends on resolution. At MTG 1 km, DL wins (F1 about 0.6 vs CatBoost a bit lower, and much better on single-pixel fires). At 2 km, CatBoost holds up and DL degrades [S13].
- Known failure modes:
  - false alarms at high viewing angles and latitudes (G3 in British Columbia) [S10]
  - cloud and smoke hiding early fire stages [S10]
  - small fires missed at 2 km by all methods [S11]

**Flags.**
- G7's perfect 1.000 scores on a small, 1:2-balanced pixel sample should not be taken as representative [S17].
- G9 gives no architecture details [S19].
- G3 has internal inconsistencies that the authors' own tables expose [S10].

**Inference (mine) for Argentina.**
1. Argentina is outside the GOES CONUS/PACUS sectors used in G1. A model for Argentina would run on **full-disk** imagery, where Argentina sits far from the sub-satellite point, so pixels are larger than 2 km. W2 and W3 have the geometry. The G1 model must therefore be **retrained**, not just reused. The G1 recipe (VIIRS-matched labels + 102 neighbourhood features) transfers directly, because VIIRS covers Argentina too.
2. G1 found that more fire pixels meant far fewer false alarms. Argentina's VIIRS archive should give thousands of fire pixels per season, but I have not verified that count; W5/W8 should.
3. The DL-wins-at-1-km result does not apply to GOES ABI, whose fire bands are 2 km. So on GOES, **gradient boosting is a strong, not merely introductory, choice**.

---

## 4. Smoke detection (ground cameras and satellites)

### 4.1 Ground cameras

| # | Paper | Task / input | Architecture | Data and labels | Results | Code / data | Compute |
|---|---|---|---|---|---|---|---|
| C1 | Dewangan et al. 2022, *Remote Sensing* 14(4):1007, "FIgLib & SmokeyNet" [S21] | Smoke yes/no per image from fixed mountaintop cameras (HPWREN, S. California), current + previous frame, tiled 224×224 | **SmokeyNet**: ResNet-34 CNN → LSTM → ViT, 56.9 M params | FIgLib: 315 fire sequences, about 24,800 images, about 81 frames per fire (±40 min around ignition); image-level labels, plus boxes/contours for 144 fires | Test: accuracy 83.5%, F1 82.6%, P 89.8%, R 76.5%; **mean time-to-detection 3.12 min**; 51.6 ms per image. Human baseline F1 82.8% | Dataset at HPWREN; code on the NRP GitLab | One RTX 2080Ti; 25 epochs |
| C2 | Lostanlen et al. (Pyronear, CENIA, U. de Chile), arXiv 2402.05349 v3, Oct 2025 [S22][S24] | Smoke bounding boxes, images and videos | YOLOv8 (small) single-frame; plus a frozen YOLOv8 + ResNet-50 + 1-layer LSTM over 4 frames | PyroNear2025: 4,228 images + 1,049 videos of 640 fires (France, Spain, **Chile**, US); volunteer annotation, 5 annotators per image | Video set: single-frame F1 0.790 (1.76 min to detect) vs sequential F1 0.822 (**1.17 min**). Image set trained on everything: F1 0.852 | Code + data link on GitHub (no licence shown); paper CC BY 4.0 | Not reported; designed for GPU-less edge sites |
| C3 | Pyronear "Pyro-SDIS" v2.0 dataset (Hugging Face) [S23] | Smoke detection, YOLO format | Card's example: YOLOv8n, 50 epochs, 640 px | 12,378 images (10,744 with smoke + 1,634 real false positives) from French fire-service cameras, 2023–25 | — | Apache-2.0 | — |

**Facts.** Temporal context (LSTM over frames) improves both recall and time-to-detection over single frames [S21][S22]. Camera systems detect within minutes of smoke appearing, which no satellite can match at present resolutions [S21][S22].

**Inference.** Cameras are a different product (hardware on towers). The user's MVP is satellite-based, so this is context for a later version. Satellites On Fire reportedly adds tower cameras (see W1).

### 4.2 Smoke from satellites

| # | Paper | Task / input | Architecture | Labels | Results | Code / data |
|---|---|---|---|---|---|---|
| S-1 | Ba et al. 2019, *Remote Sensing* 11(14):1702, "SmokeNet" [S25] | Scene classification (6 classes: smoke, cloud, dust, haze, land, seaside), MODIS true colour, 256×256 at 1 km | Residual attention CNN with spatial + channel attention | USTC_SmokeRS: 6,225 images, labelled by 5 annotators using news, MOD14 and visual checks | 92.75% accuracy (64% training split) | Dataset via Baidu Pan; no code. Trained on 2× RTX 2080Ti |
| S-2 | Wen & Burke 2021, arXiv 2109.01637 (abstract only) [S26] | Smoke plume segmentation, geostationary (GOES) imagery | Deep CNNs | NOAA HMS analyst-drawn plumes ("noisy", US only) | Evaluated by how well plumes explain surface PM2.5, not IoU | None linked |
| S-3 | Koki et al. 2025, NeurIPS Datasets, "SmokeViz" (abstract only) [S27] | Smoke detection and segmentation dataset | Pseudo-label method (PLDR) that picks the best-matching satellite frame for each analyst annotation | >160,000 NOAA analyst annotations | Dataset paper | Data on a NOAA GSL public S3 bucket |
| S-4 | Andrade, Shafiei, Mehlitz 2025, NASA NTRS / *Science of Remote Sensing* preprint (abstract only) [S28] | Smoke vs cloud vs neither, GOES-R true colour | Pre-trained, fine-tuned U-Net | 3-class pixel labels | 85% accuracy, 68% mIoU; about 52 s segmentation within a 74 s end-to-end pipeline | NTRS record |

**Facts.** Satellite smoke labels are mostly NOAA HMS analyst polygons, which are coarse in time and space. Recent work focuses on cleaning them up [S26][S27]. Smoke segmentation scores (mIoU about 0.68) are far below active-fire scores [S28].

**Inference.** HMS covers North America, not Argentina, so a smoke model would need its own labels or transfer. Smoke is not a good first target for this user. One useful idea from S-4: classify smoke vs cloud to reduce missed fires and false alarms in the fire detector [S28].

---

## 5. Burned-area mapping

| # | Paper | Task / input | Architecture | Data and labels | Results | Code / weights | Compute |
|---|---|---|---|---|---|---|---|
| B1 | Knopp et al. 2020, *Remote Sensing* 12(15):2422 [S29] | Burned area from a single post-fire Sentinel-2 L1C image, 6 bands at 10 m | U-Net from scratch, 256×256×6 | 184 scenes → 2,637 tiles. Labels: CAL FIRE and Portuguese ICNF perimeters + DLR automatic masks; test on 3 Copernicus EMS sites | Test tiles: OA 0.98, kappa 0.94, P = R = 0.95. **Random forest: OA 0.02 lower, kappa 0.07 lower** | Not stated | Quadro P4000, **about 4 h training**; CPU inference 2.2 s/megapixel |
| B2 | Pinto et al. 2020, *ISPRS J.* 160:260–274, "BA-Net" (repo + project page) [S34][S35] | Burned area *and burn date* from daily VIIRS 750 m sequences (0.01° grid) + VIIRS active fires | Deep spatio-temporal network (sequence of 64 days, 128×128 tiles) | Targets: MODIS MCD64A1 C6; 5 study regions | Competitive with MCD64A1 / FireCCI51 on mapping; better dating (per repo) | `pip install banet`, Apache-2.0; pre-trained weights + about 160 GB dataset on Google Drive | **8 GB GPU** for training at batch 1 |
| B3 | Rege Cambrin, Colomba, Garza 2023/24, *IEEE GRSM* 11(3), "CaBuAr" [S36] | Burned area, Sentinel-2 L2A 12 bands at 20 m, pre/post fire | U-Net, SegFormer-B0/B3 vs spectral indices | 340 California fires; CAL FIRE perimeters rasterised; manual QC | Post-fire only: U-Net F1 0.707 / IoU 0.583; best index (NBR2 + Otsu) F1 0.226. Adding a pre-fire image did **not** help the networks | Data on Hugging Face, code on GitHub | V100 32 GB |
| B4 | Jakubik et al. 2023, arXiv 2310.18660, "Prithvi" [S32][S30][S31] | Burn scars from HLS (Landsat + Sentinel-2 harmonised), 6 bands, 512×512 | Prithvi-100M (ViT foundation model, masked-autoencoder pretraining) + small conv decoder | HLS Burn Scars: about 804 scenes, CONUS 2018–21, MTBS perimeters | Burn-scar IoU 73.6 (pretrained Prithvi) vs 71.0 (U-Net/DeepLabV3) vs 72.3 (Prithvi, random init). Comparable results with about ¼ of the labels | Model and data on Hugging Face (Apache-2.0 / CC-BY-4.0); fine-tuning configs public | Pretraining up to 64 A100s; fine-tuning batch 4, 50 epochs (GPU not stated) |
| B5 | Szwarcman et al. 2024–26, arXiv 2412.02732, "Prithvi-EO-2.0" (abstract only) [S33] | Successor foundation model, multi-temporal HLS | ViT with time + location embeddings | 4.2 M global samples | +8% on GEO-Bench over v1 (no burn-scar number in abstract) | Hugging Face / TerraTorch | — |
| B6 | Zhao, Gerard, Ban 2025, *Scientific Data* 12:1817, "TS-SatFire" [S8][S9] | Active fire + daily burned area + next-day spread from VIIRS I1–I5 + M11 time series (375 m), plus weather, fuel, terrain | 2D (U-Net, SwinUNETR), temporal (GRU, LSTM, T4-Fire), 3D (U-Net-3D, UNETR-3D, SwinUNETR-3D) | 3,552 images, 71 GB, CONUS 2017–21. Active-fire training labels from the VIIRS AF product (visually filtered); test labels by manual I4/I5 thresholds | Active fire: UNETR-3D F1 0.811 / IoU 0.706. Burned area: SwinUNETR-3D F1 0.855. Spread: best F1 only 0.375 | Kaggle dataset + GitHub code (CC BY 4.0 paper) | GPU not named |
| B7 | Alencar et al. 2022, *Remote Sensing* 14(11):2510 (MapBiomas Fogo) [S37] | Monthly burned area, Brazil 1985–2020, Landsat 5/7/8 minimum-NBR mosaics, 4 bands (RED, NIR, SWIR1, SWIR2) | **Per-pixel multilayer perceptron** (a small, simple network) per region | 280 M manually collected sample pixels guided by MCD64A1 and INPE hotspots; 21 regional models | OA 89.4%, omission 14.9%, commission 6.8% | Earth Engine scripts + MapBiomas data | Google Earth Engine + GCP VM (8 vCPU, 32 GB, GPU) |

**Facts.**
- U-Nets and foundation models (Prithvi) lead on Sentinel-2/HLS burned area [S29][S32].
- Pretraining saves labels [S32].
- Spectral indices with automatic thresholds score far worse than trained models on CaBuAr [S36].
- In Brazil, a simple per-pixel MLP on 4 bands runs operationally at national scale for 35+ years of data [S37]. This is the closest-to-Argentina large ML fire product I found.

**Inference.** Burned area is *after-the-fact* mapping, not alerting. It is still a good *second* product: labels exist (MTBS, CAL FIRE, and possibly Argentine records; W8 checks), and errors are less time-critical.

---

## 6. Fire spread and risk prediction (context only)

| # | Paper | What it is | Key point |
|---|---|---|---|
| R1 | Huot et al. 2022, *IEEE TGRS* (arXiv 2112.02447), "Next Day Wildfire Spread" [S38] | US dataset of 2D maps: fire mask + terrain, vegetation, weather, drought, population | A convolutional model beat logistic regression and RF baselines (abstract) |
| R2 | Gerard, Zhao, Sullivan 2023, NeurIPS D&B, "WildfireSpreadTS" [S39] | 607 US fires, 13,607 daily images, 23 channels at 375 m, 2018–21 | Labels are noisy (smoke, clouds, AF detection errors) and heavily imbalanced |
| R3 | Lahrichi et al. 2025, WACV 2026 (arXiv 2502.12003) [S40] | WSTS+ benchmark (+4 years) | Time-series inputs gave the best next-day accuracy |
| R4 | Prapas et al. 2022, NeurIPS CCAI workshop (arXiv 2211.00534) [S41] | Global datacube 2001–21 (the SeasFire cube) | Burned-area presence forecast 8–64 days ahead as segmentation |

**Fact.** Spread prediction is much harder than detection. On TS-SatFire, the best next-day F1 was 0.375 [S9]. **Inference:** out of scope for an MVP. It only matters later, if the user adds risk maps.

---

## 7. Classic ML for active-fire detection, and whether it is a good stepping stone

### 7.1 Evidence

| Study | Classic model | Features | Compared with | Result |
|---|---|---|---|---|
| Vanunu 2026, GOES [S11] | CatBoost | 102: bands + FI + 3×3 statistics | GOES FDC (operational) | F1 +0.16 to +0.38 over FDC; works at night |
| Vanunu 2026, MTG [S13] | CatBoost | 30: 4 bands + FI + 3×3 statistics | MAnet, U-Net++, FIR, FRP-PIXEL | Beats products; slightly below DL at 1 km; **close to its 1 km version at 2 km, where DL degrades** |
| Maeda & Tonooka 2022, Himawari [S15] | Random forest | MOD14 contextual tests + bands + weather | Jang 2019 method | F1 0.89 vs 0.52 |
| Jang 2019, Himawari [S18] | RF as false-alarm filter after a threshold | 26 band differences/ratios | COMS, AHI-FSA, MODIS products | 13/14 fires vs 6–8 |
| Kang 2022, Himawari [S16] | RF vs CNN | spectral + temporal + spatial | — | CNN better (F1 0.74 vs 0.54), mainly recall |
| Zhao & Ban 2022, GOES [S10] | RF, SVM vs GRU | patch time series | — | RF "slightly higher F1" than GRU in some cases |
| Knopp 2020, Sentinel-2 burned area [S29] | RF vs U-Net | 6 bands | — | U-Net better, but by only 0.02 OA / 0.07 kappa |
| Alencar 2022, Landsat burned area [S37] | Per-pixel MLP (shallow neural net) | 4 bands | — | Operational national product |

### 7.2 Answer: yes, classic ML is a good stepping stone for this user (inference, with reasons tied to the evidence)

1. **It is competitive where the MVP lives.** For 2 km geostationary data (GOES ABI over Argentina), gradient boosting with neighbourhood features is a published method that beats the operational product [S11]. In a head-to-head it stayed close to deep networks at 2 km [S13]. It is not a throwaway.
2. **It forces the hard parts to be built first.** Most of the work in every paper above is *data*, not the model:
   - reading the imagery and computing brightness temperatures
   - cloud masking
   - matching VIIRS points to the coarser grid in space and time
   - balancing classes
   - splitting train/test by region and time
   
   A CatBoost or RF pipeline needs all of this [S11][S13][S15], and a later deep model reuses it unchanged.
3. **It fits the hardware and the skills.**
   - Tabular models on about 1–2 M rows × 100 features train on a laptop CPU. That table is roughly 1 GB in float32 (inference from the row and feature counts in [S11]).
   - The user already knows random forests.
   - Deep models need the cloud GPU (Colab/Kaggle; see 06).
4. **It is interpretable.** Feature importance shows *why* the model fires, for example the FI standard deviation and the 3.9 µm band [S11], or contextual tests over raw bands [S15]. That helps when debugging false alarms in Argentina, such as hot bare soil in the Monte or Patagonian steppe, or industrial sites (W3 covers false-alarm sources).
5. **Where it stops being enough (facts):**
   - Spatial pattern learning and augmentation gave CNNs much better recall on Himawari [S16].
   - Deep models win at 1 km and on single-pixel fires [S13].
   - Deep models are standard for segmentation of high-resolution imagery [S1][S29].
   - Temporal sequence models win for smoke from cameras [S21][S22].
   
   These are the triggers to move to deep learning.

**Recommended progression (inference):**
- **(a)** Use the operational product (FIRMS / GOES FDC) as the baseline alert.
- **(b)** Train a CatBoost/RF per-pixel model on GOES full-disk over Argentina or a training region, with VIIRS labels (G1 recipe).
- **(c)** Add simple temporal features, such as the difference from the same pixel 10/20/60 min earlier or from a clear-sky median. Kang et al. showed temporal inputs reduce latency [S16], and G1/G2 did not use them.
- **(d)** Only then try a small CNN/U-Net on GOES patches, or a GRU over pixel time series [S10].
- **(e)** In parallel, learn DL on the easy, well-labelled Landsat/Sentinel-2 datasets (§8 ranks 2–3).

---

## 8. State of the art, reproducibility, and ranked candidates

### 8.1 State of the art per topic (as of Dec 2026)

| Topic | Strongest published approach | Typical score | Main caveat |
|---|---|---|---|
| Active fire, Landsat-8/Sentinel-2 | U-Net (even a light one), Landsat→S2 transfer; transformers not better [S1][S4][S5][S46] | F1 about 0.88–0.90 vs human labels; IoU about 0.84 vs rule labels | Labels mostly from rules; few manual test sets |
| Active fire, geostationary | DL segmentation (MAnet/U-Net++) at 1 km MTG; gradient boosting at 2 km GOES; CNN with temporal input on Himawari [S11][S13][S16] | F1 about 0.55–0.75 vs VIIRS; leads of tens of minutes | Validated in N. America, Europe/Africa, E. Asia, Australia; **not in South America** |
| Active fire, VIIRS time series | 3D transformers (UNETR-3D) [S9] | F1 about 0.81 | US-centred labels |
| Smoke, cameras | CNN + temporal (LSTM/ViT) on frame sequences [S21][S22] | F1 about 0.82; about 1–3 min to detect | Needs camera hardware |
| Smoke, satellite | U-Net segmentation; label cleaning of HMS [S27][S28] | mIoU about 0.68 | Noisy US-only labels |
| Burned area | Foundation model (Prithvi) or U-Net on S2/HLS; 3D transformers on VIIRS; MLP at national scale [S9][S32][S37] | IoU about 0.58–0.77 depending on dataset | Perimeter labels are coarse |
| Spread / risk | Time-series models (UTAE etc.) on WSTS [S40] | Low (F1 about 0.38 on TS-SatFire) | Hard, noisy problem |

### 8.2 What is reproducible on a near-zero budget

Constraints: 8 GB RAM laptop with no usable GPU, and free Colab/Kaggle GPUs (T4-class; quotas in 06/07).

| Work | Reproducible? | Why (facts) | Risk |
|---|---|---|---|
| Vanunu GOES CatBoost [S11][S12] | **Yes, on the laptop** | Tabular model; code + model + data public | Repo expects CONUS-mode imagery; retraining needed for Argentina full disk; licence not stated |
| Vanunu MTG [S13][S14] | Partly | Code + models public; DL trained on an 8 GB GPU | MTG is centred on 0° longitude; Argentina coverage is a W2 question. Mainly useful as a method reference |
| Pereira Landsat-8 U-Net [S1][S2] | **Yes (Colab/Kaggle)** | Weights + data + code; U-Net-Light is only 2.16 M params | Full dataset 192 GB, so download one region or the sample; old TF 1.13 code (TF2 notes exist); evaluation script loads everything into RAM |
| Mitra Sentinel-2 benchmark [S3] | **Yes (Kaggle T4)** | Trained on a Kaggle T4 by the authors; small dataset; MIT code; modern PyTorch stack | Labels are a rule; California only |
| Fusioka L8→S2 [S4] | Yes (Colab) | Code public | No weights; must pretrain on Landsat-8 first |
| Prithvi burn scars [S30][S31][S32] | Likely (Colab/Kaggle) | 2.65 GB dataset, configs public, batch size 4 | 100 M-param ViT may be slow on T4 (inference, untested); mmseg/TerraTorch tooling has a learning curve |
| CaBuAr [S36] | Yes | Data on Hugging Face, code on GitHub | Authors used a V100 32 GB; a T4 needs a smaller batch |
| BA-Net [S34][S35] | Partly | pip package + weights | 160 GB dataset; 8 GB GPU for training |
| SmokeyNet [S21] | Hard | 56.9 M params, high-res frames, 2080Ti | Camera data only |
| Pyronear YOLOv8n [S22][S23] | Yes (Colab) | Small model; Apache-2.0 dataset | Not satellite |
| Zhao & Ban GRU [S10] | Re-implement only | Trained on free Colab K80; recipe described | No public code; paper inconsistencies |
| TS-SatFire [S9] | Partly | Kaggle data + GitHub | 71 GB; 3D models need more VRAM |

### 8.3 Ranked candidates for this user

1. **GOES ABI + VIIRS labels + CatBoost/RF (Vanunu et al. 2026 recipe) [S11][S12].**
   - *Why first:* it targets the MVP sensor class (geostationary, which covers Argentina), runs on the laptop CPU, uses the user's existing RF knowledge, has public code and a trained model to compare against, and is documented to beat the operational GOES fire product.
   - *What to change:* retrain on full-disk imagery over the chosen training region and then Argentina (see W8), and add temporal features.
   - *Status:* preprint, not yet peer reviewed.
2. **Pereira et al. 2021 Landsat-8 U-Net-Light (3c) [S1][S2].**
   - *Why:* the best first deep-learning exercise. Pre-trained weights exist, the model is tiny, the labels are documented, and there is a human-labelled test set to measure real accuracy.
   - *Role in the system:* a high-resolution confirmation layer. Landsat-9 is supported by the updated code.
3. **Sentinel-2 California active-fire benchmark (Mitra et al. 2026) [S3]**, or Fusioka L8→S2 transfer [S4] as a stretch goal.
   - *Why:* a fully modern recipe (PyTorch, ResNet-34 U-Net, AdamW, Dice + CE) that the authors themselves ran on a free Kaggle T4. Splitting by fire teaches honest evaluation.
4. **Temporal model on GOES: GRU over pixel time series (Zhao & Ban 2022) [S10], informed by Kang et al. 2022 [S16].**
   - *Why:* the natural "v3" once candidate 1 works. It addresses latency, which is the whole point of geostationary data. It was trained on free Colab hardware in the original paper.
   - *Caveat:* there is no public code. Start by adding lag features to the gradient-boosting model before trying a recurrent network.
5. **Prithvi-100M burn-scar fine-tuning [S30][S32]** (or CaBuAr U-Net [S36]).
   - *Why:* a first taste of foundation models and of burned-area mapping, with good results from few labels, which suits a region (Argentina) with limited labels.
   - *Caveat:* burned area is not an alert product, and the tooling is heavier.

Not ranked but worth knowing: Pyronear YOLOv8n smoke detection [S22][S23]. It is easy to train, but it is a camera product, and Pyronear has Chilean deployments.

---

## 9. Gaps and open questions

- **No Argentine ML/DL fire study found.** Searches in Spanish and Portuguese found operational monitoring (CONAE, Satellites On Fire press) and threshold-based theses, but no peer-reviewed ML active-fire or burned-area model trained or validated in Argentina. Brazil has MapBiomas Fogo [S37], but I found no GOES-plus-neural-network fire paper for Brazil either. Transfer to Argentina is therefore unmeasured. W8 should address this.
- **No geostationary ML paper validates in South America** except Zhao & Ban's mixed North/South America test fires [S10]. The Vanunu models explicitly were not tested in the Amazon or Patagonia [S11].
- **Label circularity.** High-resolution active-fire models are scored against rule-made labels [S1][S3]. Geostationary models are scored against VIIRS, which itself misses fires under cloud and between overpasses [S11][S13]. Independent validation (field reports, official records) is rare: only Jang/Kang (Korea Forest Service) [S16][S18] and Maeda (MODIS-guided, visually checked) [S15].
- **Compute is often not reported** (G1, G4, G5, A3, A5, B6). The free-GPU feasibility judgements above are partly my inference.
- **Papers not fully read:**
  - Fusioka et al. 2024 JSTARS (Sentinel-2 benchmark paper): blocked. Known only via the GRSL companion repo [S4].
  - Zhao, Ban & Sullivan 2023 TGRS (VIIRS tokenised transformer): blocked. Superseded in practice by TS-SatFire [S9].
  - Kang et al. 2022: abstract only [S16].
  - The Himawari multi-scale spatio-temporal paper (*JAG* 2025, ScienceDirect) and the dynamic context-adaptive fusion paper (*RSE* 2026): both returned 403. **Not cited**. They should be checked if access becomes possible.
- **Very recent preprints** ([S5][S11][S13], Sep–Oct 2026) are not peer reviewed.
- **Numbers to re-check in the papers' tables:** the G1 per-region precision/recall (in figures only), the G8 IoU values, and the B3 and BA-Net per-region metrics.

---

## Sources

All accessed 2026-12-09.

- [S1] https://arxiv.org/abs/2101.03409 (full text read via https://ar5iv.labs.arxiv.org/html/2101.03409). "Active Fire Detection in Landsat-8 Imagery: a Large-Scale Dataset and a Deep-Learning Study". de Almeida Pereira, G.H.; Fusioka, A.M.; Nassu, B.T.; Minetto, R. 2021-01-09 (v2 2021-07-02); ISPRS J. Photogramm. Remote Sens., doi 10.1016/j.isprsjprs.2021.06.002.
- [S2] https://github.com/pereira-gha/activefire. "activefire: Active fire detection and segmentation with CNN" (repository). Pereira et al. n.d. (continuously updated).
- [S3] https://pmc.ncbi.nlm.nih.gov/articles/PMC13720251/. "A Sentinel-2 benchmark dataset for deep-learning active-fire segmentation across 25 California wildfires, July 2020–August 2026". Mitra, S.; Narimani, M.; Farajpoor, P. Data in Brief 69:113357, 2026-10-15, doi 10.1016/j.dib.2026.113357.
- [S4] https://github.com/Minoro/l8tos2-transf-seamlines. "Sentinel-2 Active Fire Segmentation: Analyzing Convolutional and Transformer Architectures, Knowledge Transfer, Fine-Tuning and Seam-Lines" (code repository). Fusioka, A.M.; Pereira, G.H.A.; Nassu, B.T.; Minetto, R. IEEE GRSL 2024, doi 10.1109/LGRS.2024.3443775.
- [S5] https://arxiv.org/abs/2609.01392. "Scale-based Approach for Active Wildfire Segmentation on Satellite Imagery". Kovaleski, M.F.; Premebida, C.; Paulo, J.R. 2026-09-01.
- [S6] https://arxiv.org/abs/2304.09721. "Improved Active Fire Detection using Operational U-Nets". Devecioglu, O.C.; Ahishali, M.; Sohrab, F.; Ince, T.; Gabbouj, M. 2023-04-19.
- [S7] https://arxiv.org/abs/2403.17884. "Sen2Fire: A Challenging Benchmark Dataset for Wildfire Detection using Sentinel Data". Xu, Y.; Berg, A.; Haglund, L. 2024-03-26.
- [S8] https://arxiv.org/html/2412.11555. "TS-SatFire: A Multi-Task Satellite Image Time-Series Dataset for Wildfire Detection and Prediction" (preprint full text). Zhao, Y.; Gerard, S.; Ban, Y. 2024-12-16.
- [S9] https://pmc.ncbi.nlm.nih.gov/articles/PMC12630597/. "TS-SatFire: A Multi-Task Satellite Image Time-Series Dataset for Wildfire Detection and Prediction". Zhao, Y.; Gerard, S.; Ban, Y. Scientific Data 12:1817, 2025-11-19.
- [S10] https://www.mdpi.com/2072-4292/14/17/4347. "GOES-R Time Series for Early Detection of Wildfires with Deep GRU-Network". Zhao, Y.; Ban, Y. Remote Sensing 14(17):4347, 2022-09-01.
- [S11] https://arxiv.org/abs/2610.01994 (full text https://arxiv.org/html/2610.01994v1). "Comparing a gradient boosting algorithm to the GOES FDC for wildfire detection". Vanunu, A.; Nadler, B.; Karnieli, A. 2026-10-01.
- [S12] https://github.com/asafvanunu/GOES_wildfire_detection. "GOES_wildfire_detection" (repository). Vanunu, A. n.d.
- [S13] https://arxiv.org/abs/2610.05154 (full text https://arxiv.org/html/2610.05154v1). "Construction and Evaluation of Machine Learning Models for Near-Real-Time Fire Detection from MTG FCI Imagery". Vanunu, A.; Nadler, B.; Karnieli, A. 2026-10-04.
- [S14] https://github.com/asafvanunu/Github_repo_MTG_ML_DL_fire_detection. "MTG ML/DL fire detection" (repository). Vanunu, A. n.d.
- [S15] https://pmc.ncbi.nlm.nih.gov/articles/PMC9823964/. "Early Stage Forest Fire Detection from Himawari-8 AHI Images Using a Modified MOD14 Algorithm Combined with Machine Learning". Maeda, N.; Tonooka, H. Sensors 23(1):210, 2022-12-25.
- [S16] https://sciwatch.kiost.ac.kr/handle/2020.kiost/43468. "A deep learning model using geostationary satellite data for forest fire detection with reduced detection latency". Kang, Y.; Jang, E.; Im, J.; Kwon, C. GIScience & Remote Sensing 59(1):2019–2035, 2022-12, doi 10.1080/15481603.2022.2143872.
- [S17] https://www.frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2022.794028/full. "Active Fire Detection Using a Novel Convolutional Neural Network Based on Himawari-8 Satellite Images". Hong, Z. et al. Front. Environ. Sci. 10, 2022-03-04.
- [S18] https://www.mdpi.com/2072-4292/11/3/271. "Detection and Monitoring of Forest Fires Using Himawari-8 Geostationary Satellite Data in South Korea". Jang, E.; Kang, Y.; Im, J.; Lee, D.-W.; Yoon, J.; Kim, S.-K. Remote Sensing 11(3):271, 2019-01-30.
- [S19] https://infoscience.epfl.ch/record/270339. "Remote Sensing meets Deep Learning: Exploiting Spatio-Temporal-Spectral Satellite Images for Early Wildfire Detection". Phan, T.C.; Nguyen, T.T. 2019.
- [S20] https://www.mdpi.com/2072-4292/16/4/715. "Deep Learning Approach to Improve Spatial Resolution of GOES-17 Wildfire Boundaries Using VIIRS Satellite Data". Badhan, M. et al. Remote Sensing 16(4):715, 2024-02-18.
- [S21] https://www.mdpi.com/2072-4292/14/4/1007. "FIgLib & SmokeyNet: Dataset and Deep Learning Model for Real-Time Wildland Fire Smoke Detection". Dewangan, A. et al. Remote Sensing 14(4):1007, 2022-02-18.
- [S22] https://arxiv.org/html/2402.05349v3. "Constructing a Real-World Benchmark for Early Wildfire Detection with the New PyroNear2025 Dataset". Lostanlen, M.; Isla, N.; Guillen, J.; Zanca, R.; Veith, F.; Buc, C.; Barriere, V. v3 2025-10-14.
- [S23] https://huggingface.co/datasets/pyronear/pyro-sdis/blob/main/README.md. "Pyro-SDIS dataset card". Pyronear. n.d. (v2.0).
- [S24] https://github.com/joseg20/wildfires2025. "wildfires2025" (code for PyroNear2025 paper). Guillen, J. et al. n.d.
- [S25] https://www.mdpi.com/2072-4292/11/14/1702. "SmokeNet: Satellite Smoke Scene Detection Using Convolutional Neural Network with Spatial and Channel-Wise Attention". Ba, R.; Chen, C.; Yuan, J.; Song, W.; Lo, S. Remote Sensing 11(14):1702, 2019-07-18.
- [S26] https://arxiv.org/abs/2109.01637. "Wildfire smoke plume segmentation using geostationary satellite imagery". Wen, J.; Burke, M. 2021-09-03.
- [S27] https://neurips.cc/virtual/2025/poster/121682. "SmokeViz: A Large-Scale Satellite Dataset for Wildfire Smoke Detection and Segmentation". Koki, R. et al. NeurIPS 2025.
- [S28] https://ntrs.nasa.gov/citations/20250005198. "Smoke or Cloud: Real-Time Satellite Image Segmentation in a Wildfire Data Integration Application". Andrade, S.; Shafiei, N.; Mehlitz, P. 2025-06-02.
- [S29] https://www.mdpi.com/2072-4292/12/15/2422. "A Deep Learning Approach for Burned Area Segmentation with Sentinel-2 Data". Knopp, L.; Wieland, M.; Rättich, M.; Martinis, S. Remote Sensing 12(15):2422, 2020-07-28.
- [S30] https://huggingface.co/ibm-nasa-geospatial/Prithvi-100M-burn-scar. "Prithvi-EO-1.0-100M-burn-scar model card". IBM / NASA. n.d.
- [S31] https://huggingface.co/datasets/ibm-nasa-geospatial/hls_burn_scars. "HLS Burn Scars dataset card". IBM / NASA. n.d.
- [S32] https://arxiv.org/abs/2310.18660 (full text https://arxiv.org/html/2310.18660v2). "Foundation Models for Generalist Geospatial Artificial Intelligence". Jakubik, J. et al. 2023-10-28 (v2 2023-11-08).
- [S33] https://arxiv.org/abs/2412.02732. "Prithvi-EO-2.0: A Versatile Multi-Temporal Foundation Model for Earth Observation Applications". Szwarcman, D. et al. 2024-12-03 (v3 2026-03-06).
- [S34] https://github.com/mnpinto/banet. "BA-Net: A deep learning approach for mapping and dating burned areas using temporal sequences of satellite images" (repository). Pinto, M.M. et al. n.d.; paper ISPRS J. 160:260–274, 2020.
- [S35] https://mnpinto.github.io/banet. "BA-Net documentation". Pinto, M.M. n.d.
- [S36] https://arxiv.org/abs/2401.11519 (full text https://arxiv.org/html/2401.11519v1). "CaBuAr: California Burned Areas dataset for delineation". Rege Cambrin, D.; Colomba, L.; Garza, P. 2024-01-21; IEEE GRSM 11(3), 2023.
- [S37] https://www.mdpi.com/2072-4292/14/11/2510. "Long-Term Landsat-Based Monthly Burned Area Dataset for the Brazilian Biomes Using Deep Learning". Alencar, A.A.C. et al. Remote Sensing 14(11):2510, 2022-05-24.
- [S38] https://arxiv.org/abs/2112.02447. "Next Day Wildfire Spread: A Machine Learning Data Set to Predict Wildfire Spreading from Remote-Sensing Data". Huot, F. et al. 2021-12-04; IEEE TGRS 2022.
- [S39] https://neurips.cc/virtual/2023/poster/73593. "WildfireSpreadTS: A dataset of multi-modal time series for wildfire spread prediction". Gerard, S.; Zhao, Y.; Sullivan, J. NeurIPS 2023.
- [S40] https://arxiv.org/abs/2502.12003. "Improved Wildfire Spread Prediction with Time-Series Data and the WSTS+ Benchmark". Lahrichi, S.; Bova, J.; Johnson, J.; Malof, J. 2025-02-17 (v3 2025-11-12).
- [S41] https://arxiv.org/abs/2211.00534. "Deep Learning for Global Wildfire Forecasting". Prapas, I. et al. 2022-11-01 (v3 2023-10-16).
- [S42] https://www.mdpi.com/2072-4292/15/7/1821. "Deep Learning Approaches for Wildland Fires Remote Sensing: Classification, Detection, and Segmentation". Ghali, R.; Akhloufi, M.A. Remote Sensing 15(7):1821, 2023-03-29.
- [S43] https://arxiv.org/abs/2003.00646. "A review of machine learning applications in wildfire science and management". Jain, P. et al. 2020-03-02; Environmental Reviews 28(4):478–505.
- [S44] https://www.mdpi.com/2571-6255/8/8/316. "Remote Sensing for Wildfire Mapping: A Comprehensive Review of Advances, Platforms, and Algorithms". Guiop-Servan, R.E. et al. Fire 8(8):316, 2025-08-07.
- [S45] https://www.mdpi.com/2072-4292/14/4/992. "Active Fire Detection from Landsat-8 Imagery Using Deep Multiple Kernel Learning". Rostami, A. et al. Remote Sensing 14(4):992, 2022-02-17.
- [S46] https://arxiv.org/abs/2504.13776. "Fighting Fires from Space: Leveraging Vision Transformers for Enhanced Wildfire Detection and Characterization". Agarwal, A.; Gearon, J.; Rank, R.; Chenevert, E. 2025-04-18.

### Notes on the surveys

These reviews framed the search but are not the basis for the per-paper tables.
- Jain et al. 2020 [S43] reviewed 298 ML-in-wildfire papers. Random forests were the most frequent method at the time, and deep learning was under-used.
- Ghali & Akhloufi 2023 [S42] reviewed 48 DL papers. They cover UAV and ground imagery, not satellites. They highlight dataset scarcity, class imbalance and small fires as the main challenges.
- Guiop-Servan et al. 2025 [S44] reviewed 192 wildfire-mapping papers. They found Landsat and Sentinel dominate. Argentina does not appear among the countries covered.
