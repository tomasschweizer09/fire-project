"""Stage 2.7: start a job on Kaggle from the laptop, wait for it, and fetch its output.

Makes a kernel folder (C:\\fires-data\\kaggle\\kernels\\<name>) from kaggle/kernel/run_job.py with JOB_FILE set
to the given job, attaches the datasets fires-tables-v2 and fires-models, pushes it (Kaggle clones the code from
GitHub, so push the code first), then optionally waits and downloads the output.

Run:  uv run python -X utf8 pipeline/s2_7_launch.py --name fires-factory-trial --job kaggle/jobs/factory_trial.json
          [--wait] [--fetch]
      uv run python -X utf8 pipeline/s2_7_launch.py --name fires-factory-trial --wait --fetch   (no push)
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fires.config import DATA  # noqa: E402

USER = "tomasschweizer09"
KAGGLE = str(Path(sys.executable).with_name("kaggle"))
DATASETS = [f"{USER}/fires-tables-v2", f"{USER}/fires-models", f"{USER}/fires-stage3-inputs",
            f"{USER}/fires-models-v3-r1",
            f"{USER}/fires-models-v3"]


def status(name):
    r = subprocess.run([KAGGLE, "kernels", "status", f"{USER}/{name}"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")   # Kaggle's messages aren't always valid UTF-8
    return (r.stdout + r.stderr).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--job")
    ap.add_argument("--wait", action="store_true")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--gpu", action="store_true")
    ap.add_argument("--kernels", default="", help="comma list of kernel names whose outputs are attached")
    a = ap.parse_args()
    kdir = DATA / "kaggle" / "kernels" / a.name
    if a.job:
        kdir.mkdir(parents=True, exist_ok=True)
        code = (ROOT / "kaggle" / "kernel" / "run_job.py").read_text(encoding="utf-8")
        code = code.replace('JOB_FILE = "kaggle/job.json"', f'JOB_FILE = "{a.job}"')
        (kdir / "run_job.py").write_text(code, encoding="utf-8")
        meta = {"id": f"{USER}/{a.name}", "title": a.name, "code_file": "run_job.py", "language": "python",
                "kernel_type": "script", "is_private": True, "enable_gpu": a.gpu, "enable_internet": True,
                "dataset_sources": DATASETS, "competition_sources": [],
                "kernel_sources": [f"{USER}/{k}" for k in a.kernels.split(",") if k]}
        (kdir / "kernel-metadata.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        # the old default GPU (P100) is retired: ask for the T4
        subprocess.run([KAGGLE, "kernels", "push", "-p", ".", *(["--accelerator", "NvidiaTeslaT4"] if a.gpu else [])],
                       cwd=kdir, check=True)
    if a.wait:
        time.sleep(60)
        while True:
            s = status(a.name)
            print(time.strftime("%H:%M"), s, flush=True)
            if any(w in s.lower() for w in ("complete", "error", "cancel")):
                break
            time.sleep(300)
    if a.fetch:
        out = DATA / "kaggle" / "runs" / a.name
        out.mkdir(parents=True, exist_ok=True)
        subprocess.run([KAGGLE, "kernels", "output", f"{USER}/{a.name}", "-p", ".", "-o"], cwd=out, check=True)
        print("output in", out)


if __name__ == "__main__":
    main()
