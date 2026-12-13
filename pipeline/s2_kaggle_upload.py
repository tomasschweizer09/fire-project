"""Back up dataset v2 to a private Kaggle dataset (so it can be used from any computer or a Kaggle notebook).

Uploads: every finished pixel table (stage2/tables/*.parquet, ~3 GB when complete), plus the small files needed
to use or rebuild them: passes.parquet (catalogue), viirs_points.parquet (labels), grid.npz, keep_mask.npz and
results/dataset_v2/passes_selected.csv. The image cubes (~31 GB) are NOT uploaded: they can be re-downloaded
from NOAA with pipeline/s2_2_cubes.py.

Files are hard-linked (no extra disk space) into C:\\fires-data\\kaggle\\fires-tables-v2, then sent with the
official Kaggle command-line tool. Login: token in %USERPROFILE%\\.kaggle\\access_token (never in the repo).
First run creates the dataset (private); later runs add a new version with all current files.

Run:  uv run python -X utf8 pipeline/s2_kaggle_upload.py [--message "text"]
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fires.config import DATA  # noqa: E402

USER = "tomasschweizer09"
SLUG = "fires-tables-v2"
S2 = DATA / "stage2"
STAGE = DATA / "kaggle" / SLUG
KAGGLE = str(Path(sys.executable).with_name("kaggle"))


def link(src: Path, dst: Path):
    if dst.exists():
        return
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--message", default="update")
    a = ap.parse_args()
    (STAGE / "tables").mkdir(parents=True, exist_ok=True)
    n = 0
    for f in (S2 / "tables").glob("*.parquet"):
        link(f, STAGE / "tables" / f.name)
        n += 1
    for f in ("passes.parquet", "viirs_points.parquet", "grid.npz", "keep_mask.npz"):
        link(S2 / f, STAGE / f)
    shutil.copy2(ROOT / "results" / "dataset_v2" / "passes_selected.csv", STAGE / "passes_selected.csv")
    meta = {"title": "Fires project: dataset v2 pixel tables", "id": f"{USER}/{SLUG}",
            "licenses": [{"name": "other"}],
            "description": "GOES-16/19 pixel tables with VIIRS labels for southern South America, 2019-2026. "
                           "Built by https://github.com/tomasschweizer09/fire-project (pipeline/s2_4_tables.py)."}
    (STAGE / "dataset-metadata.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    # Add a new version; if the dataset doesn't exist yet, create it (private by default).
    # ("datasets status" / "list --mine" are unreliable with this token type, so we just try.)
    print(f"uploading {n} tables ...", flush=True)
    r = subprocess.run([KAGGLE, "datasets", "version", "-p", str(STAGE), "-m", f"{a.message} ({n} tables)",
                        "-r", "zip"])
    if r.returncode != 0:
        subprocess.run([KAGGLE, "datasets", "create", "-p", str(STAGE), "-r", "zip"], check=True)


if __name__ == "__main__":
    main()
