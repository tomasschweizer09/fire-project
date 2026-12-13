# Running the project on Kaggle (free, 16–30 GB RAM)

Design: `research/12_stage2_plan.md` "Infrastructure". The data factory (step 2.7) and the training runner both run
here; the laptop only controls them.

- **Data:** private Kaggle dataset `tomasschweizer09/fires-tables-v2` (pixel tables plus labels). Update it from the
  laptop with `uv run python -X utf8 pipeline/s2_kaggle_upload.py --message "text"`.
- **Code:** the notebook (`kaggle/kernel/run_job.py`) downloads this repo from GitHub when it starts, so push code
  changes first.
- **What it runs:** `kaggle/job.json` (script and arguments).

Steps:
1. Edit `kaggle/job.json`, then commit and push to GitHub.
2. `uv run kaggle kernels push -p kaggle/kernel` starts a run on Kaggle's computers.
3. `uv run kaggle kernels status tomasschweizer09/fires-model-v2-runner` shows whether it's finished.
4. `uv run kaggle kernels output tomasschweizer09/fires-model-v2-runner -p C:\fires-data\kaggle\out` downloads the
   results (the `results/` folder of that run).

Login: an API token in `%USERPROFILE%\.kaggle\access_token`, created on kaggle.com under Settings → API. It is
never stored in this repo.
