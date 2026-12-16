# Stage 2.7: the data factory on Kaggle (production)

Code: `pipeline/s2_7_factory.py` (NOAA → cube → table → whole-image scores → delete cube), started from the laptop
with `pipeline/s2_7_launch.py`, run on Kaggle by `kaggle/kernel/run_job.py`. Production model: private Kaggle dataset
`tomasschweizer09/fires-models` (E13, B04, frozen threshold, `SHA256SUMS` checked at the start of every run).

## Checks, written before the runs (2026-12-15)

| # | Check | Target |
|---|---|---|
| F0 | DEV check on the laptop: 2 passes rebuilt from NOAA with the factory code | tables and whole-image outputs identical to the existing ones |
| F1 | Trial on Kaggle: 10 passes (4 train, 3 val, 3 test), fresh from NOAA | 10/10 built; model fingerprints OK |
| F2 | Trial tables equal the laptop tables in `fires-tables-v2` | 10/10 identical (same pixels, every value within 1e-4) |
| F3 | Trial whole-image outputs (val + test passes) equal the laptop's | 6/6 identical |
| F4 | Speed measured | passes per hour reported; decides the batch size (≤ 12 h per run) |
| F5 | Test reproduced on Kaggle: all 522 test + Corrientes passes, then `s2_6_score_whole.py` on Kaggle | same 7-criteria numbers as opening 1 (`whole_test_v2.json`) to 4 decimals |
| F6 | Validation whole images reproduced on Kaggle (393 passes) and threshold rule re-run | same frozen threshold |
| F7 | Outputs kept on Kaggle | whole-image outputs saved as a versioned private Kaggle dataset |

## Results

| # | Result |
|---|---|
| F0 | ✅ 2/2 tables and 1/1 whole-image output identical (max difference 0.0), laptop, 2026-12-15 |
| F1 | ✅ Kaggle trial (`fires-factory-trial`, commit `df7e37a`): 10/10 passes built from NOAA; model fingerprints OK. Kaggle has other package versions (lightgbm 4.6.0, pandas 2.3.3, numpy 2.1.3; sklearn 1.6.1 installed) |
| F2 | ✅ 10/10 tables identical to `fires-tables-v2` (max difference 0.0) |
| F3 | ✅ 6/6 whole-image outputs (3 val, 3 test) identical to the laptop's (max difference 0.0) |
| F4 | ✅ 137.6 passes per hour (4 workers, 4 CPUs; median 97 s per pass). Batches: test 2 × ~249, validation 2 × ~197, Corrientes 24, each ~2 h |
| F5 | ✅ Kaggle (`fires-score-v2` version 2, commit `20d9bc0`): 915/915 passes built from NOAA in 5 batches, 0 failed, all 915 tables identical to `fires-tables-v2`. The test result `whole_test_v2.json` recomputed on Kaggle: 365/365 numbers identical (max difference 0.0); model card breakdowns 131/131 identical |
| F6 | ✅ Validation scores 156/156 numbers identical; frozen threshold re-derived on Kaggle, identical (difference 0.0). Version 1 of the run flagged one "difference" that was a bug in the comparison script (`--ignore` missed keys absent from the reference; all numbers were already equal); fixed in `20d9bc0` and re-run |
| F7 | ⚠️ Partly. Outputs are kept as versioned Kaggle kernel outputs (`fires-factory-test-a`, `-test-b`, `-corr`, `-val-a`, `-val-b`, version 1), which later runs attach, as `fires-score-v2` does. Not yet a separate private dataset as planned: the Kaggle command line cannot turn a kernel output into a dataset, and uploading the laptop's copies would make production depend on the laptop again. A dataset can be made from these outputs on kaggle.com ("New dataset → notebook output") when Stage 3 needs it |

Speeds in production: 129–171 passes per hour per batch (4 workers). Reports from the scoring run, including
`factory_summary.json`: `results/factory/score_v2_run/`.

**Verdict:** production works on Kaggle. Models, tables and the official numbers are rebuilt there from NOAA, a
pinned git commit and a fingerprinted model, and they match the laptop to the last digit. Not done yet in 2.7: the
"all 144 images a day" mode (the factory only builds the VIIRS overpass images). It needs new code and is planned
with Stage 3's false-alarm question, after the owner sets the targets.
