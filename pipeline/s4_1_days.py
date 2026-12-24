"""Stage 4.1: pick the days for the deep learning reviewer (research/14_stage4_plan.md, step 4.1).

Training: 120 Argentine days (03:00 to 03:00 UTC) in 2019-2023, none on a day the tree model W02 saw in training
(stage 2 VIIRS passes and stage 3 Terra / unlabelled-hour images). Fire season weighted, every month represented:
11 days in each month from July to March (12 in August), 7 in April, 7 in May, 6 in June. Within a month the days are
drawn at random from the allowed ones. Only dates are used here: no fire, image or alert is looked at.

Fixed on 2026-12-23, before any training day was harvested: 11 of the drawn days were before 3 April 2019, when GOES-16
took a full image every 15 minutes, not 10 (ABI mode 3). The pipeline can't use those, so each is replaced by another
random allowed day of the same month. The other 109 days stay.

Development: the 30 scored days of results/stage3/days.csv (to judge the reviewer with the same scorecard).
The days are cut into runs of RUN days (one Kaggle run each, one day per worker).

Run:  uv run python -X utf8 pipeline/s4_1_days.py
Out:  results/stage4/harvest_days.csv, kaggle/jobs/harvest_<run>.json (one per run), and the queue for
      pipeline/s3_queue.py in FIRES_DATA_DIR/kaggle/queue_harvest.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fires.config import DATA, RESULTS  # noqa: E402

SEED = 4
RUN = 6
REDO = [f"train{i:02d}" for i in range(6)]   # harvested before the "after" images existed: run again as fires-harvest2-<run>
MODE6 = pd.Timestamp("2019-04-03")   # first full day with an image every 10 minutes
PER_MONTH = {m: 11 for m in (1, 2, 3, 7, 8, 9, 10, 11, 12)} | {8: 12, 4: 7, 5: 7, 6: 6}


def seen_by_w02():
    """Argentine dates of every image the tree model W02 was trained on."""
    t = [pd.read_csv(RESULTS / "dataset_v2" / "passes_selected.csv").query("split == 'train'").t_med]
    for f in ("train_images.csv", "train_images_off.csv", "train_images_r2.csv"):
        t.append(pd.read_csv(RESULTS / "stage3" / f).t_med)
    t = pd.to_datetime(pd.concat(t), utc=True).dt.tz_localize(None) - pd.Timedelta(hours=3)
    return set(t.dt.date)


def write_jobs(runs):
    """One Kaggle job per run, and the queue. Development runs also attach the Stage 3 scores (W02 check)."""
    queue = []
    for run in runs:
        job = {"script": "pipeline/s4_1_harvest.py", "data_mode": "factory", "keep": ["harvest"], "link_dirs": ["normal"],
               "args": ["--run", run, "--e13", "{models}/E13.lgb.txt", "--w02", "/kaggle/input/**/W02.lgb.txt",
                        "--workers", "6", "--report", "{out}/harvest_report.json"],
               "note": f"Stage 4.1: the days of {run} in results/stage4/harvest_days.csv"}
        path = f"kaggle/jobs/harvest_{run}.json"
        (ROOT / path).write_text(json.dumps(job, indent=1) + "\n", encoding="utf-8")
        kernels = ["fires-normal-0", "fires-normal-1"]
        if run.startswith("dev"):
            kernels += [f"fires-score-v3-r3-{i}" for i in range(4)]
        queue.append({"name": f"fires-harvest-{run}", "job": path, "kernels": kernels})
    queue += [{**q, "name": q["name"].replace("harvest-", "harvest2-")} for q in queue if q["name"][-7:] in REDO]
    qf = DATA / "kaggle" / "queue_harvest.json"
    qf.write_text(json.dumps(queue, indent=1), encoding="utf-8")
    print(f"{len(runs)} jobs in kaggle/jobs, {len(queue)} runs in the queue {qf}")


def main():
    rng = np.random.default_rng(SEED)
    seen = seen_by_w02()
    allowed = pd.DatetimeIndex([d for d in pd.date_range("2019-01-01", "2023-12-31") if d.date() not in seen])
    pick = []
    for m, n in PER_MONTH.items():
        pick += list(rng.choice(allowed[allowed.month == m].values, n, replace=False))
    late = [d for d in pick if d >= MODE6]
    for m in sorted(PER_MONTH):
        pool = allowed[(allowed.month == m) & (allowed >= MODE6) & ~allowed.isin(late)]
        n = sum(1 for d in pick if d < MODE6 and pd.Timestamp(d).month == m)
        late += list(rng.choice(pool.values, n, replace=False)) if n else []
    print(f"{sum(d < MODE6 for d in pick)} days before {MODE6.date()} replaced")
    pick = late
    tr = pd.DataFrame({"set": "train", "date": pd.DatetimeIndex(pick).sort_values().date})
    D = pd.read_csv(RESULTS / "stage3" / "days.csv")
    dv = pd.DataFrame({"set": "dev", "date": pd.to_datetime(D[(D.set == "dev") & D.scored].date).dt.date})
    rows = []
    for s, g in (("train", tr), ("dev", dv)):
        g = g.reset_index(drop=True)
        g["run"] = [f"{s}{i // RUN:02d}" for i in range(len(g))]
        rows.append(g)
    out = pd.concat(rows, ignore_index=True)
    out["month"] = pd.to_datetime(out.date).dt.month
    out["goes"] = np.where(pd.to_datetime(out.date) < pd.Timestamp("2025-04-07"), "G16", "G19")
    assert not set(out[out.set == "train"].date) & seen and len(out[out.set == "train"]) == 120
    dst = RESULTS / "stage4" / "harvest_days.csv"
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(dst, index=False)
    write_jobs(out.run.unique())
    print(f"allowed days {len(allowed)}; picked {len(tr)} training days, {len(dv)} development days, "
          f"{out.run.nunique()} runs")
    print(out.groupby(["set", "month"]).size().unstack(0).to_string())
    print(pd.to_datetime(tr.date).dt.year.value_counts().sort_index().to_string())


if __name__ == "__main__":
    main()
