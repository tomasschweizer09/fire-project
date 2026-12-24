# Running the project on Kaggle (free, 16–30 GB RAM)

Production lives here (owner's decision, 2026-12-15); the laptop is for development and only starts runs and reads
their results. Design: `research/12_stage2_plan.md` "Infrastructure"; factory checks: `results/factory/README.md`.

## What is on Kaggle

- **Data:** private dataset `tomasschweizer09/fires-tables-v2` (pixel tables for the 2,007 overpasses, labels,
  pass list, grid). Update it from the laptop with
  `uv run python -X utf8 pipeline/s2_kaggle_upload.py --message "text"`.
- **Production model:** private dataset `tomasschweizer09/fires-models` (`E13.lgb.txt`, `B04.rf.joblib`,
  `frozen_threshold.json`, `SHA256SUMS`). Every run checks the fingerprints first and stops if one differs.
- **Code:** each run downloads this repo from GitHub when it starts and prints the commit, so push code first.
- **Factory outputs:** each factory run (kernel) keeps its output (`tables/`, `whole/<tag>/`, `factory_report.json`,
  `factory_log.jsonl`) as a versioned kernel output. Later runs attach them with `--kernels`.

## How a run works

`kaggle/kernel/run_job.py` is the program every run executes. A job file in `kaggle/jobs/` says what it does:

- `script` + `args`, or `steps` (a list of scripts run in order; all of them run, and the run fails if any step
  failed; the exit code of each step is in `run_info.json`);
- `data_mode: "factory"` gives the run a writable data folder (needed when it builds tables from NOAA);
- `link_whole`: whole-image tags from attached kernel outputs to put back in place before scoring;
- `pip`: extra packages (B04 needs `scikit-learn==1.6.1`);
- `{models}`, `{tables_ref}`, `{out}` in arguments are replaced with the model folder, the reference tables and the
  output folder.

Start a run from the laptop:

```
uv run python -X utf8 pipeline/s2_7_launch.py --name <kernel-name> --job kaggle/jobs/<job>.json [--kernels a,b] [--wait]
```

`--wait` checks the status every 5 minutes; `--fetch` downloads the whole output to `C:\fires-data\kaggle\runs\<name>`
(only for small outputs: factory runs hold every table).

## Jobs

| Job | What it does |
|---|---|
| `factory_trial.json` | 10 passes from NOAA, compared with the laptop tables and whole-image outputs (checks F1–F4) |
| `factory_test_a/b.json`, `factory_corr.json` | the 522 test and Corrientes passes, in batches (locked: needs the opening line in `results/model_v2/test_openings.md`) |
| `factory_val_a/b.json` | the 393 validation passes, in batches |
| `harvest_<run>.json` | Stage 4.1: every image of 6 days, the detector's new alerts and their patches (written by `pipeline/s4_1_days.py`; started in order by `pipeline/s3_queue.py`; about 8.5 hours each) |
| `examples_a/b.json` | Stage 4.2: labelled examples; attach the harvest kernels of their runs (`fires-harvest2-<run>` for train00–05, `fires-harvest-<run>` for the rest) |
| `baseline.json` | Stage 4.3: the simple reviewer; attach `fires-examples-a` and `fires-examples-b` |
| `score_v2.json` | attaches the five batches, recomputes the test result, the model card and the frozen threshold, and compares each number with the committed laptop results (checks F5, F6) |

The old training runner (`kaggle/job.json`, kernel `fires-model-v2-runner`) still works the same way:
`uv run kaggle kernels push -p kaggle/kernel`.

Limits of the free tier: 12 hours per run, about 20 GB of disk, 4 CPUs; about 138 passes per hour in the factory.

Login: an API token in `%USERPROFILE%\.kaggle\access_token`, created on kaggle.com under Settings → API. It is
never stored in this repo.
