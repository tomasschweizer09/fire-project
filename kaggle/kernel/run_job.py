"""Kaggle notebook entry point (pushed with `kaggle kernels push -p kaggle/kernel`).

1. Downloads the project code from GitHub.
2. Finds the private dataset tomasschweizer09/fires-tables-v2 under /kaggle/input and points FIRES_DATA_DIR at it.
3. Runs the script and arguments in kaggle/job.json, then copies results/ to /kaggle/working/out (fetched with
   `kaggle kernels output`).
"""
import glob
import json
import os
import shutil
import subprocess
import sys

W = "/kaggle/working"
subprocess.run(["git", "clone", "--depth", "1", "https://github.com/tomasschweizer09/fire-project.git", f"{W}/repo"],
               check=True)
hits = glob.glob("/kaggle/input/**/passes_selected.csv", recursive=True)
if not hits:
    sys.exit("dataset not found under /kaggle/input")
src = os.path.dirname(hits[0])
os.makedirs(f"{W}/data", exist_ok=True)
if not os.path.exists(f"{W}/data/stage2"):
    os.symlink(src, f"{W}/data/stage2")
print("dataset at", src, "tables:", len(glob.glob(f"{src}/tables/*.parquet")), flush=True)
commit = subprocess.run(["git", "-C", f"{W}/repo", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
print("code commit", commit, flush=True)
job = json.load(open(f"{W}/repo/kaggle/job.json"))
env = dict(os.environ, FIRES_DATA_DIR=f"{W}/data", PYTHONUNBUFFERED="1")
r = subprocess.run([sys.executable, "-X", "utf8", job["script"], *job["args"]], cwd=f"{W}/repo", env=env)
shutil.copytree(f"{W}/repo/results", f"{W}/out", dirs_exist_ok=True)
shutil.rmtree(f"{W}/repo", ignore_errors=True)
shutil.rmtree(f"{W}/data", ignore_errors=True)
sys.exit(r.returncode)
