# Fires project

A personal project to detect wildfires from satellite imagery, inspired by Satellites On Fire (Argentina). The goal is something simple that works end to end, improved in each round. It doesn't need to be state of the art.

## Phases

1. **Research and planning.** Prompt: `prompts/phase1_research_prompt.md`. Output goes in `research/`.
2. **Implementation.** Model-first since 2026-12-11: follow `research/11_model_plan.md` (stages 1–4). Stage 2 details and targets: `research/12_stage2_plan.md`. `research/10_phase2_plan.md` (alert-first) is kept for reference. Visual explainer: `explainer/index.html`.

## Goals (set by the owner, 2026-12-15)

- **End product:** a web page with **live fire detection from two models side by side**: the tree model (E13 line) and a deep learning model. It shows their evaluation and metrics, and documents the whole project. Models should be decent enough to get the attention of companies and people ("shockingly good for one person"), not perfect.
- **The three real-life questions.** Every test from Stage 3 on is judged on these, not on pixel F1 against VIIRS alone:
  1. **Detection:** of the real fires, what share do we catch, by fire size?
  2. **False alarms:** how many false alarms per day over Argentina, **at all hours**, not only at the VIIRS overpasses (~13:30 / 01:30)? Checked against independent evidence (persistence, other satellites, burn scars, official records).
  3. **Speed:** how many minutes before VIIRS / FIRMS do we flag a fire?

  Results are also shown next to a reference panel (owner, 2026-12-30; `research/17_benchmark.md`): NASA against NASA by fire size, the best published GOES model, minutes before NASA's notice, share of alerts confirmed. It doesn't replace the targets.

  Targets come from published benchmarks (with some leeway: one person, free tools) and are fixed by the owner before any run.
- **Production lives on Kaggle.** Anything we keep (data, models, evaluations that count) must run on Kaggle from a pinned dataset version and git commit, with the model fingerprint (SHA-256) recorded. The laptop only controls things and runs quick checks. The 2.6 test was reproduced on Kaggle exactly (2026-12-16); `kaggle/README.md` says how runs work.
- **No new loops without the owner's criteria.** Finish what is pre-registered, then propose and wait.

## Status

- [x] Phase 1 prompt written
- [x] Phase 1 run: research, judge rounds, synthesis (finished 2026-12-11; 2 judge rounds, average 4.48; start with `research/00_executive_summary.md`)
- [x] Tools: Git, uv, Python 3.13, project packages (`pyproject.toml`)
- [x] Visual explainer with real GOES-19 / VIIRS / Sentinel-2 data and a first toy model
- [x] Stage 1.1 dataset v1 (60 overpasses, 528 fires, 9/9 checks; `results/dataset_v1/README.md`)
- [x] Stage 1.2 split by date (7/7 checks; `results/split_v1/README.md`)
- [x] Stage 1.3 baselines: NOAA F1 0.17, threshold rule 0.06 on test (`results/baselines_v1/README.md`)
- [x] Stage 1.4 model v1: hybrid (NOAA by day, random forest at night), test F1 0.30 vs NOAA 0.17 (`results/model_v1/README.md`; rules and judge loop in `prompts/stage1_4_model_prompt.md`)
- [x] Stage 2.0 plan and targets: `research/12_stage2_plan.md` (2019–2026, GOES-16+19, FIRMS labels, 7 test criteria)
- [x] Stage 2.1 labels + overpass catalogue (4/4 checks; `results/dataset_v2/README.md`)
- [x] Stage 2.2 downloader v2 + 10-overpass trial (6/6 checks)
- [x] Stage 2.3 full download: 2,007 of 2,024 passes → pixel tables (2.9 GB); 17 failed because NOAA files are missing (finished 2026-12-14)
- [x] Stage 2.3b all 2,007 tables on Kaggle dataset `tomasschweizer09/fires-tables-v2` (version 2; `pipeline/s2_kaggle_upload.py`)
- [x] Stage 2.4 split checks + baselines v2 on Kaggle (5/5 checks; validation F1: model v1 recipe 0.56, NOAA 0.38, best day 0.50; `results/baselines_v2/README.md`)
- [x] Stage 2.5 model v2 chosen and frozen: E13 (LightGBM, `max_delta_step`), validation F1 0.749 on every pixel vs NOAA 0.38; all 7 criteria pass on validation; 3 judge rounds (`results/model_v2/README.md`, `test_plan.md`)
- [x] Stage 2.6 test, opening 1 (2026-12-15, laptop): 6/7 criteria pass. F1 0.602 vs NOAA 0.227, 90% of big fires found; criterion 4 fails (precision 0.852 vs NOAA strict 0.924) (`results/model_v2/test_openings.md`)
- [x] Stage 2.6b model card (`results/model_v2/MODEL_CARD.md`)
- [x] Stage 2.7 production on Kaggle (2026-12-16): data factory (NOAA → tables + whole-image scores, no stored images) rebuilt all 915 val/test/Corrientes passes, tables identical to the laptop's; the 2.6 test and the frozen threshold reproduced on Kaggle to the last digit (`results/factory/README.md`). The all-144-images-a-day mode is not built yet: it moves to Stage 3 (false-alarm question)
- [ ] Stage 2.8 laptop holds no needed data (training works without C:\fires-data)
- [x] Stage 3.0 benchmark research done (`research/13_benchmarks.md`); targets set by the owner 2026-12-16 (the §6 minimums); plan written, `research/13_stage3_plan.md`, approved by the owner 2026-12-16 (no stop between E13's scorecard and training)
- [x] Stage 3.1-3.3 labels at new hours (Terra MODIS), all-day factory, E13's real-life scorecard on 30 development days: detection and speed targets pass, false alarms fail (136 a day over Argentina, target 10) (`results/stage3/README.md`)
- [x] Stage 3.4-3.6 model v3 (V09, 12 experiments) and the locked test, opening 2 (2026-12-19): false alarms 37–47 a day vs E13 121–172 (target 10), detection kept except D1 88.9%, speed ✅; blind 17–20 h (all-"no fire" training images at those hours) (`results/stage3/test_v3/README.md`)
- [x] Stage 3.7-3.8 blind spot fixed (fires at unlabelled hours), tree model closed (2026-12-22): **W02**, raw 2.0, 2 of 3 images; dev: 63 false or doubtful a day, 30% of fires, sees all hours; not on locked days. Model card `results/stage3/MODEL_CARD.md`, frozen record `tree_final.json`. Owner takes it live; same model at raw 0.5 is the Stage 4 detector
- [x] Stage 4 plan: deep learning reviewer of the tree's alerts (hybrid), `research/14_stage4_plan.md`; approved by the owner 2026-12-22 (success ≤ 20 false or doubtful a day, 120 days, 10 versions, opening 3 tests both)
- [ ] Stage 4 deep learning: harvest (150 days) and labelled examples done and checked on Kaggle (2026-12-27); R01 (simple reviewer) and R02 (deep learning) scored 2026-12-28: **success line (≤ 20 a day) not reached**, lowest 39 and it loses big fires there; at the tree's alert level the reviewer finds 39% of fires vs 30%. scorecard corrected the same day (warm-up day; always-yes = detector alone, H2 passes; lowest now 37, fewest meeting D1–D6 and H2 127; speed ✅) and errors analysed: the "no" given when a spot is born silences it for the day (`results/stage4/README.md`). Version 3 (R03, the reviewer that keeps asking) approved and launched the same day with the harvest of the 10 warm-up days: rules in `research/14_stage4_plan.md` §11. Scored 2026-12-29: 14 a day meeting D1–D6 (34 of 37 big fires) but H2 fails, quiet at 15–22 h because the labels follow the satellite's timetable; fewest meeting D1–D6 and H2 129, **success not reached**; Version 4 (R04, corrected afternoon labels, plan §12) scored 2026-12-29: 100 a day meeting D1–D6 and H2, 19.6 meeting only D1–D6, **success not reached**, small gain over R03; 6 of 10 versions left, version 5 waits for the owner. Hybrid candidate frozen the same day by joining W02, R03 and R04 without training (`results/stage4/combine/candidate.json`): 51 a day, 41% of fires, 36 of 37 big, H2 fails only at 18 h; about 41% (22–61%) of its unconfirmed 15–19 h alerts look like real fires by burn scars (`research/15_reviewer_next.md`). R05 (deep learning on the sequence, burn scar labels, plan §13) trained the same day: its gate on training days failed (−2%, needed 10%), no scorecard, version 5 not spent; cause found 2026-12-30 (examples not well mixed); repaired, the gate passed (14%) but the scorecard, version 5 of 10, gave 58 a day vs the candidate's 51: **candidate unchanged**. R06 (examples really mixed, plan §14) ready, waits for the owner. Diagnosis the same day (`research/16_path_to_live.md`): live W02 24% confirmed on 23–29 Dec; proposed rule with NOAA's code instead of the tree's afternoon yes, 38 a day on development days, to be confirmed on new days before anything else is trained. Tested on 23–29 Dec the same day and **passed**: unconfirmed 53 → 22 a day (−59%), confirmed 120 → 110 (92%), share confirmed 24% → 42% (`research/16_path_to_live.md` §7); live beside W02 since 2026-12-30 (Stage 5.3). R06's burn scar labels must be remade first (`research/14_stage4_plan.md` §13, note). Kaggle queues now run from GitHub (`.github/workflows/kaggle_queue.yml`)
- [ ] Stage 5.1 live runner for W02 on GitHub Actions (results on branch `live`), trial 9 of 9 images without errors on 2026-12-22, limit removed the same day by the owner (owner: 8 or 9 images are enough; runner and website tab built before the results); started every 10 minutes by a Google Apps Script because GitHub's schedule did not start (`docs/live.md`); first day checked with `pipeline/s5_2_trial_check.py`: 24 of 74 alerts confirmed; page published 2026-12-23
- [ ] Stage 5.3 four steps approved by the owner on 2026-12-30 (`research/18_next_steps.md`): NASA's points saved every day on GitHub (branch `nasa-points`) ✅; the new rule live as **v2** beside W02 (v1), workflow `live_rule.yml`, branch `live-rule`, checks L1–L3 ✅, page with a switch ✅; daily check of both (`pipeline/s5_9_daily_check.py`) ✅; 150 labels checked by eye by the owner (2026-12-31) ✅: "no fire" pixels with NOAA's strict code are mostly real fires (2,503, 1% of the fire labels), worth correcting; one training with them corrected (**W04**, approved and launched on Kaggle 2026-12-31 with `kaggle/queue_w04.json`; rule and result in `research/18_next_steps.md` §5) read 2027-01-01: **not better**, 62.1 unconfirmed a day against 62.1, W02 stays; trial of the 12 unused bands: 14.9% fewer false alerts (target 20%), in between, the owner chooses
- [x] Stage 6 the Córdoba test (approved by the owner 2027-01-01): v1, v2 and NOAA against the province's official record of fires, January 2024 to June 2025, nothing trained; rules in `research/20_cordoba_test.md`; read 2027-01-02: **v2 passed the three criteria** (98% of the big fires NASA saw; 79% of those of 50 ha or more against NOAA's 64%; 59% of its alerts backed, 54% without luck, v1 40%), `results/stage6/README.md`
- [ ] Stage 7 a neural network as detector (N01, version 6 of 10, only if it passes its filter): investigation, design and rules in `research/21_network_detector.md`, launched 2027-01-01 with the owner's permission (`kaggle/queue_n01.json`): 6,000 images of 2019–2023, four networks compete; 2024–June 2025 only for a last training if it passes the exam
- [ ] Stage 5 trial on newer images before going live: over a few days, score the model on the newest images (not live detection, just pictures newer than anything it has seen; how many images and days to be set later). Build the live runner and website only if the results stay good (owner decision, 2026-12-15)

Update this list when a step is finished. The public overview is `README.md`, the whole story (source for the owner's website texts) is `docs/story.md`: update both when a stage closes.

## Constraints

- **Target region:** Argentina. Training region (decided in Phase 1): GOES-East imagery of southern South America, centred on Argentina, with VIIRS weak labels (`research/08_regional_context.md` §1.8).
- **Laptop:** Windows 11 Home, i5-8250U, 8 GB RAM, about 143 GB free disk.
  - The GPU (MX150, about 2 GB VRAM) can't train models.
  - Crop or chunk satellite data to stay within 8 GB of RAM.
- **Infrastructure (cloud-first, decided 2026-12-13):** heavy work runs on Kaggle; the laptop only controls it. Code on GitHub, pixel tables in a private Kaggle dataset, training in a Kaggle notebook that clones the repo (`kaggle/README.md`, `research/12_stage2_plan.md` "Infrastructure"). Kaggle token in `%USERPROFILE%\.kaggle`, never in git.
- **Budget:** close to zero. Use free data and free tiers.
- **Time:** a few hours a week for now. Keep tasks small and finishable in one short session.
- **Experience:**
  - basic Python
  - basic ML (random forests and other classic models, no deep learning)
  - no experience with satellite data or GIS, but eager to learn

  Builds with heavy AI help. Explain things in plain language, and don't assume prior knowledge of satellite or GIS concepts.

## Conventions

- **Before proposing a test or a training, read `docs/lecciones.md`** (mistakes made, paths already tried, what is still unknown, and a checklist). Add to it in the same session whatever is learned, failures included.
- **Live: W02 (v1) and the new rule (v2), side by side** (owner, 2026-12-30). Nothing else goes to production, and v1 stays as it is, until the owner says otherwise.
- Language: Python (no R).
- Keep `LOG.md` up to date: one entry per work session (what, why, checks against targets set in advance with ✅/❌, what to look at, decisions for the user) and update its scorecard. The user follows the project through it.
- Big data lives in `C:\fires-data` (`FIRES_DATA_DIR`), never in the repo or the OneDrive folder. Code is in `src/fires/` (shared) and `pipeline/` (one script per plan step).
- Cite sources for factual claims about data, sensors and methods.
- Usage cap: hooks stop Claude at 85% of the 5-hour usage limit (weekly limit ignored, owner choice) (`.claude/hooks/usage_cap.sh`, wired in the gitignored `.claude/settings.local.json`). Override: create `.claude/usage_cap_off`. Plan long runs around the remaining budget.
- Never commit API keys or credentials. Keep them in a `.env` file that is excluded from git.
