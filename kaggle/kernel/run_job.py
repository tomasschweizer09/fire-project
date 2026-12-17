"""Kaggle notebook entry point (pushed with `kaggle kernels push -p <kernel folder>`).

1. Downloads the project code from GitHub (the commit is printed and saved).
2. Finds the attached private datasets under /kaggle/input:
   - fires-tables-v2 (pixel tables + small inputs), found by its passes_selected.csv;
   - fires-models (production models), found by its SHA256SUMS; the fingerprints are checked before running.
3. Data folder:
   - "data_mode": "dataset" (default): FIRES_DATA_DIR/stage2 points at the read-only tables dataset (training);
   - "data_mode": "factory": a writable FIRES_DATA_DIR/stage2 with links to the small input files only, so the
     factory (pipeline/s2_7_factory.py) builds new tables, whole-image outputs and logs there.
4. Optional "pip": packages to install first (e.g. scikit-learn==1.6.1 for model B04).
5. Runs the script and arguments in the job file. In arguments, {models} becomes the models folder, {tables_ref}
   the dataset's tables folder, {out} the output folder.
6. Copies results/ (and, in factory mode, stage2/tables, stage2/whole and the factory log) to /kaggle/working/out,
   fetched with `kaggle kernels output`.

JOB_FILE is replaced by pipeline/s2_7_launch.py when a kernel is made for another job.
"""
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys

JOB_FILE = "kaggle/job.json"
W = "/kaggle/working"
OUT = f"{W}/out"
subprocess.run(["git", "clone", "--depth", "1", "https://github.com/tomasschweizer09/fire-project.git", f"{W}/repo"],
               check=True)
commit = subprocess.run(["git", "-C", f"{W}/repo", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
print("code commit", commit, "job", JOB_FILE, flush=True)
job = json.load(open(f"{W}/repo/{JOB_FILE}"))
os.makedirs(OUT, exist_ok=True)

# attached kernel outputs also hold a copy of passes_selected.csv (in results/), so ask for the dataset's grid.npz too
hits = [h for h in glob.glob("/kaggle/input/**/passes_selected.csv", recursive=True)
        if os.path.exists(os.path.join(os.path.dirname(h), "grid.npz"))]
if not hits:
    sys.exit("dataset fires-tables-v2 not found under /kaggle/input")
src = os.path.dirname(hits[0])
print("tables dataset at", src, "tables:", len(glob.glob(f"{src}/tables/*.parquet")), flush=True)

models_dir = ""
sums = glob.glob("/kaggle/input/**/SHA256SUMS", recursive=True)
if sums:
    models_dir = os.path.dirname(sums[0])
    checked = {}
    for line in open(sums[0]):
        want, name = line.split()
        name = name.lstrip("*")
        h = hashlib.sha256(open(f"{models_dir}/{name}", "rb").read()).hexdigest()
        checked[name] = h == want
        print(f"model file {name}: sha256 {'OK' if h == want else 'MISMATCH ' + h}", flush=True)
    if not all(checked.values()):
        sys.exit("model fingerprints do not match SHA256SUMS")

data = f"{W}/data"
os.makedirs(data, exist_ok=True)
if job.get("data_mode") == "factory":
    s2 = f"{data}/stage2"
    os.makedirs(s2, exist_ok=True)
    for f in ("passes.parquet", "viirs_points.parquet", "grid.npz", "keep_mask.npz"):
        if not os.path.exists(f"{s2}/{f}"):
            os.symlink(f"{src}/{f}", f"{s2}/{f}")
    for f in ("modis_points.parquet", "masks_s3.npz"):   # private dataset fires-stage3-inputs (stage 3 jobs)
        got = glob.glob(f"/kaggle/input/**/{f}", recursive=True)
        if got and not os.path.exists(f"{s2}/{f}"):
            os.symlink(got[0], f"{s2}/{f}")
    for d in job.get("link_dirs", []):   # folders of earlier runs' outputs, e.g. "normal", "tables_s3"; "tables" = stage 2
        os.makedirs(f"{s2}/{d}", exist_ok=True)
        got = glob.glob(f"{src}/tables/*.parquet") if d == "tables" else \
            glob.glob(f"/kaggle/input/**/{d}/*.*", recursive=True)
        for f in got:
            if not os.path.exists(f"{s2}/{d}/{os.path.basename(f)}"):
                os.symlink(f, f"{s2}/{d}/{os.path.basename(f)}")
        print(f"linked {len(os.listdir(f'{s2}/{d}'))} files in {d}", flush=True)
    if job.get("link_allday"):   # all-day factory outputs of earlier runs (attached kernel outputs)
        os.makedirs(f"{s2}/allday", exist_ok=True)
        n = 0
        for f in glob.glob("/kaggle/input/**/allday/*.*", recursive=True):
            if not os.path.exists(f"{s2}/allday/{os.path.basename(f)}"):
                os.symlink(f, f"{s2}/allday/{os.path.basename(f)}")
                n += 1
        print(f"linked {n} all-day files", flush=True)
elif not os.path.exists(f"{data}/stage2"):
    os.symlink(src, f"{data}/stage2")

if job.get("pip"):
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", *job["pip"]], check=True)
subprocess.run([sys.executable, "-c", "import sklearn, lightgbm, pandas, numpy, s3fs, xarray, h5netcdf; "
                "print('versions: sklearn', sklearn.__version__, 'lightgbm', lightgbm.__version__, "
                "'pandas', pandas.__version__, 'numpy', numpy.__version__)"])

for tag in job.get("link_whole", []):   # whole-image outputs of earlier factory runs (attached kernel outputs)
    dst = f"{data}/stage2/whole/{tag}"
    os.makedirs(dst, exist_ok=True)
    n = 0
    for f in glob.glob(f"/kaggle/input/**/whole/{tag}/*.parquet", recursive=True):
        if not os.path.exists(f"{dst}/{os.path.basename(f)}"):
            os.symlink(f, f"{dst}/{os.path.basename(f)}")
            n += 1
    print(f"linked {n} whole-image files for {tag}", flush=True)

subs = {"{models}": models_dir, "{tables_ref}": f"{src}/tables", "{out}": OUT}
steps = job.get("steps") or [{"script": job["script"], "args": job["args"]}]
env = dict(os.environ, FIRES_DATA_DIR=data, PYTHONUNBUFFERED="1")
codes = []
for st in steps:
    args = []
    for x in st["args"]:
        for k, v in subs.items():
            x = x.replace(k, v)
        args.append(x)
    print("step:", st["script"], *args, flush=True)
    codes.append(subprocess.run([sys.executable, "-X", "utf8", st["script"], *args], cwd=f"{W}/repo", env=env).returncode)
r = subprocess.CompletedProcess([], max(codes))

json.dump({"commit": commit, "job": JOB_FILE, "returncode": r.returncode, "steps": codes},
          open(f"{OUT}/run_info.json", "w"))
shutil.copytree(f"{W}/repo/results", f"{OUT}/results", dirs_exist_ok=True)
if job.get("data_mode") == "factory":
    for d in job.get("keep", ["tables", "whole"]):
        if os.path.isdir(f"{data}/stage2/{d}"):
            shutil.copytree(f"{data}/stage2/{d}", f"{OUT}/{d}", dirs_exist_ok=True)
    if os.path.exists(f"{data}/stage2/factory_log.jsonl"):
        shutil.copy(f"{data}/stage2/factory_log.jsonl", OUT)
shutil.rmtree(f"{W}/repo", ignore_errors=True)
shutil.rmtree(data, ignore_errors=True)
sys.exit(r.returncode)
