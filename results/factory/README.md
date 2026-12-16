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
