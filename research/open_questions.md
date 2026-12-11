# Open questions: decisions for you, remaining unknowns, unfinished fixes

Written 2026-12-11 at the end of Phase 1. Three parts: **decisions you need to make** (with a recommendation for each), **unknowns** that Phase 2 should measure or check, and **revision items the judges left open** in the research files.

---

## 1. Decisions you need to make

None of these block M1a. Each has a default, so Phase 2 can start without waiting for your answer.

| # | Decision | Options | Recommendation (default if you don't decide) | Needed by |
|---|---|---|---|---|
| D1 | **Which areas get individual alerts?** In early December 2026 there were ~40–150 new ~10 km fire cells a day in a box around Argentina (an upper bound; it includes parts of neighbouring countries), and the Aug–Sep peak is likely several times higher ([07 §1.5](07_architecture.md)) | Whole country / a few provinces / your own polygons (a town, a park) | 2–4 areas you care about get individual messages; the rest of Argentina goes into one daily digest | M1b |
| D2 | **Where should the always-on pipeline run?** | (a) GitHub Actions, free but in a terms-of-use grey area: GitHub restricts Actions use "unrelated to" the software project; runs can be delayed or dropped; workflows stop after 60 days with no repository activity. (b) Oracle Always Free VM: $0, but Linux setup, card + phone sign-up, idle reclamation. (c) Hetzner VM: ~€5.49+/month, simple and reliable. (d) Laptop only: free, but stops when it sleeps. ([07 §2](07_architecture.md)) | (a) for M1b, since this repo *is* the alerting software and FIRMS latency is hours anyway. Revisit at M2: if runs are often late, choose (c) if you're happy to pay ~€6/month, else (b) | M1b, M2 |
| D3 | **Alert language** | Spanish / English | Spanish messages (the alerts are about Argentina), English code and docs | M1a |
| D4 | **What to do about agricultural burns** (many hotspots are deliberate burns, [08 §1.9](08_regional_context.md)) | Alert on all / tag them / drop them | Alert on all for now. Tag points on cropland later using MapBiomas Argentina land cover; don't drop anything until M2b's evaluation shows how many there are | M2b |
| D5 | **M4 training area** | Argentina crop only / the full 08 box (15°S–55°S, 75°W–44°W, with Paraguay, Uruguay, Bolivia's Chaco, Brazil's Pantanal and southern Cerrado) | Start with Argentina only (all RAM and disk estimates assume it). Add the neighbours if Argentina alone has too few fire labels | M4 |
| D6 | **Reusing the Vanunu et al. CatBoost code** (GitHub repo has **no license**, so copying it into your public repo is not clearly allowed, [06 §5](06_open_source.md)) | Write your own code using the paper / e-mail the author asking for a license | Write your own (the method is simple). Optionally e-mail the author; a license would let you compare against their model directly | M4 |
| D7 | **Request Argentina's historical fire database?** SNMF says it has one (dates, location, area, cause), but it isn't downloadable ([05 §6](05_datasets.md)) | Ask SNMF / the provinces by e-mail / skip | Optional. Worth one polite e-mail before M4: it would give real ignition times for latency tests | M4 |
| D8 | **Public web map** | Publish the map on GitHub Pages (public) / keep it local | Public is fine: it only shows satellite detections that NASA and NOAA already publish | M2b |
| D9 | **Optional deep-learning track: when, and which first?** | Pereira Landsat-8 U-Net / Sentinel-2 California benchmark / GOES temporal model ([04 §8.3](04_methods_ml.md)) | Only after M1b works. Start with the Pereira pretrained U-Net (smallest step) | any time |
| D10 | **Evaluation window** used to compare M2, M3 and M4 ([10 §2](10_phase2_plan.md), "Shared evaluation set") | Any 30-day fire-season window in the GOES-19 era | 2026-08-15 to 2026-09-13 (peak season; NOAA-20/21 reference available). Keep it fixed once chosen, so scores stay comparable | M2b |
| D11 | **Contact local players?** (MapBiomas Argentina, Córdoba's IDECOR, CONAE, universities, [08 §3](08_regional_context.md)) | Now / after M2 / never | After M2b, when you have numbers to show. Not needed for the build | later |

---

## 2. Unknowns that Phase 2 should measure or check

Ordered by how much they matter for the build. "Phase 2 action" says when and how.

| # | Unknown | Why it matters | Phase 2 action |
|---|---|---|---|
| U1 | **Real FIRMS NRT latency for Argentina.** Only NASA's "within 3 hours" statement is available; nobody measured it ([02 §4.1](02_data_sources.md)) | Sets M1's real speed | M1b: log `acq_date`/`acq_time` vs the time each point first appears; report median and p95 after a week |
| U2 | **GOES-19 FDC behaviour over Argentina.** The product is still "Provisional"; NOAA says its temporal filter "is not functioning as designed"; no study of FDC over Argentina with GOES-19 exists. With GOES-16 (2022), FDC caught only 13–15% of fires that VIIRS saw as a single pixel in Patagonia and the Amazon ([03 §4.4](03_methods_classical.md)) | Sets M2's quality and how much M3/M4 can add | M2b evaluation report; check NOAA's STAR site for a "Full maturity" GOES-19 ReadMe |
| U3 | **When Argentina is scanned inside each 10-min Full Disk.** Swath order is documented (north→south), but the minutes-after-start table is a geometric estimate ([05 §4.2](05_datasets.md)) | Label timing (M4) and latency numbers | M2a: read the per-pixel time variables of one L1b file; or log S3 arrival vs scan times for a week |
| U4 | **Which VIIRS time to use for labels.** FIRMS `acq_time` comes in steps of a few minutes, as wide as the ±2.5 min label window ([judge round 2, 05 item 1](judge/round_2.md)) | Wrong labels in M4 | M4: follow the rule in [10 §3 M4](10_phase2_plan.md); check whether EFIRE or the L2 swath files give per-pixel time |
| U5 | **Peak-season alert volume.** Measured only for early December (low season) | Sizing the digest / caps | M1b: count Aug–Sep 2026 Argentine points from INPE's key-free monthly CSV or the FIRMS `_SP` archive |
| U6 | **How fast the key-free FIRMS 24 h files update** compared with the API ([06, "Biggest gaps and uncertainties"](06_open_source.md)) | Whether M1a can skip the MAP_KEY | M1a: record `Last-Modified` 3–4 times in a day |
| U7 | **Windows installs of satpy, goes2go, rioxarray.** Checked only by whether ready-made wheels exist; nothing was installed ([06 §7](06_open_source.md)) | Setup friction | The 06 §7 smoke test: core part at M1a step 0, geo part at the start of M2a ([10 §3](10_phase2_plan.md)) |
| U8 | **NOAA EFIRE file layout** (variable names, per-pixel time?) | Only if you switch to EFIRE after M2 | Open one file when needed |
| U9 | **No event-level ground truth for Argentina.** National data are province totals; MapBiomas Fuego accuracy figures not yet found; CONAE catalogue export and SMN data access unverified ([05 §6](05_datasets.md), [08 §5](08_regional_context.md)) | Honest evaluation of M2–M4 | M2b uses VIIRS + MapBiomas/IDECOR delayed confirmation; you can check the CONAE catalogue export once by hand in a browser |
| U10 | **Cost of push notifications (SNS → SQS/Lambda) for GOES** in dollars; never computed ([07 gaps](07_architecture.md)) | Only if you later want seconds-level latency | Not needed: polling is enough |
| U11 | **Free GPU quotas** (Colab publishes none; Kaggle's ~30 h/week comes from a secondary source) | Optional DL track only | Check your Kaggle account settings when needed |
| U12 | **Satellites On Fire internals** (model architecture, training data, patents, independent accuracy) | Curiosity only; doesn't affect the build | None. An Espacenet patent search (applicant "SOFARG") was not run |
| U13 | **GOES-16 vs GOES-19 data for M4.** Four of the five hold-out events and every season before 2025-04-07 are GOES-16 data (`noaa-goes16`). Same slot and instrument design, but calibration and product versions differ | Could make hold-out scores look worse or better than live performance | M4: store the satellite on each row, report hold-out scores per satellite, train on GOES-19 seasons first ([10 §3 M4](10_phase2_plan.md)) |
| U14 | **Product retirements during Phase 2.** Aqua MODIS is expected to end ~Sep 2027; FireSat data-access terms for South America are not yet published | Nothing in the plan depends on them | Re-check [02 §0](02_data_sources.md) if Phase 2 starts much later |

---

## 3. Revision items the judges left open

The judge loop stopped after round 2. Every file scored ≥4 on every criterion (overall average 4.48), and you asked to skip round 3. These items were not sent back to the researchers.

**Cross-file contradictions (N1–N12)** are resolved in the **errata table in [10_phase2_plan.md §0](10_phase2_plan.md)**. That table overrides the research files where they disagree.

**Per-file items still open** (full text in [judge/round_2.md](judge/round_2.md)). None changes the milestone order. The 05 timestamp item (U4) changes the M4 label rule, which is now covered in [10 §3 M4](10_phase2_plan.md):

| File | Main open items |
|---|---|
| 01 | Move the "field staff label alerts" quote from the sr-goes model section to the camera section (it is about smoke-camera alerts); fix source attribution for the Córdoba deal terms and two performance claims; note conflicting hectare figures (41 M vs 92 M ha in 2026); patent search not run; codes 20/50/90 in the app's category map are unexplained; the "Mode 6 default since 2019" wording |
| 02 | EFIRE latency still says ~15–20 min (use the ~32–33 min median, see errata); soften the GOES-19 30/31 wording to NOAA's exact phrasing; the NOAA-21 NRT product name `VJ214IMGTDL_NRT` is unverified; the Sentinel-2 latency figure (6–7 h, 2018 notice, in 07) is missing |
| 03 | Static-mask default (use 05 P2, see errata); add "GOES-16, 2022" to the Patagonia FDC evidence; ABI constants rest on one ATBD PDF that the judges couldn't open, so a second source is wanted |
| 04 | CatBoost size estimate ignores that negatives must lie inside the VIIRS swath (still well under 1 GB); some "models beat operational products" citations are abstract-only; minor compute and pointer fixes |
| 05 | Define which VIIRS timestamp the label window uses (U4); give the IDECOR WFS URL and terms; read the MapBiomas Argentina fire ATBD directly; a few dataset sizes and licenses are blank |
| 06 | Colab/Kaggle install rule: keep their preinstalled PyTorch, install only smp/timm; measure FIRMS file refresh (U6); what running Vanunu's code on Full Disk input would need |
| 07 | EFIRE is exempt from the 90-day archive rule (see errata); give SNS push cost in dollars (U10); measure peak-season volume (U5); the GOES-19 30/31 caveat |
| 08 | Recount fire volume for the recommended box only (the score may drop from 5 to 4; the choice still wins); hold-out events need a download sampling rule (now in [10 §3 M4](10_phase2_plan.md)); small number fixes (Santiago del Estero 180,502); CONAE catalogue and SMN access need a manual check |
