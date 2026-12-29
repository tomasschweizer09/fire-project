"""Stage 4.8, step 1: burn scars around the afternoon alerts of the TRAINING days (research/14_stage4_plan.md, section 13).

An afternoon "false" is often one that nobody could check. A new burn scar in Sentinel-2 makes a fire more likely, but 1 of 4 spots
that were not fires has one nearby too, so it becomes a probability (pipeline/s4_8_labels.py), never a proof.

  list    spots to look at -> results/stage4/scars_train/list.csv. Three groups, 2019-2023 only, whole region:
            unproven  every "false" spot of 15:00-19:59 local that no pass checked while it alarmed or up to 1 h after, and that was
                      not seen burning in the 3 h before
            refuted   a sample of "false" spots of 12:00-19:59 that a pass did check in time: how often a scar appears by chance
            real      a sample of confirmed spots of 15:00-19:59: how often a fire leaves a scar we can see
  run     looks at one part of the list, same method and limits as pipeline/s4_5_scars.py (.github/workflows/scars.yml)

Run:  python -X utf8 pipeline/s4_8_scars.py list --looks <looks_plus folder> | run --part 0 --parts 8 --out part_0.parquet
"""
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
FOLDER = Path(__file__).resolve().parents[1] / "results" / "stage4" / "scars_train"
SAMPLE = {"refuted": 3000, "real": 2500}


def make_list(looks):
    c = ["date", "event", "ts", "lat", "lon", "label", "hour", "arg", "x_before3", "x_gap_after_last_min"]
    D = pd.concat([pd.read_parquet(f, columns=c) for f in sorted(Path(looks).glob("*.parquet"))], ignore_index=True)
    assert (pd.to_datetime(D.date) < pd.Timestamp("2024-01-01")).all()
    false, checked = (D.label == "false") & ~D.x_before3, D.x_gap_after_last_min <= 60
    late = D.hour.between(15, 19)
    out = []
    for g, m in (("unproven", false & ~checked & late), ("refuted", false & checked & D.hour.between(12, 19)), ("real", (D.label == "real") & late)):
        x = D[m].sort_values("ts").drop_duplicates(["date", "event"])
        out.append((x.sample(min(SAMPLE[g], len(x)), random_state=0) if g in SAMPLE else x).assign(group=g))
    A = pd.concat(out, ignore_index=True).rename(columns={"ts": "start"})
    A = A[["group", "date", "event", "start", "lat", "lon", "arg"]].sample(frac=1, random_state=0).reset_index(drop=True)   # mixed: equal parts
    A[["lat", "lon"]] = A[["lat", "lon"]].astype(float).round(4)
    A["event"] = A.event.astype(int)
    FOLDER.mkdir(parents=True, exist_ok=True)
    A.to_csv(FOLDER / "list.csv", index=False)
    print(A.groupby(["group", "arg"]).size())


def run(part, parts, out):
    import s4_5_scars as SCARS
    A = pd.read_csv(FOLDER / "list.csv").iloc[part::parts].reset_index(drop=True)
    A["pts"] = [pd.Series([], dtype="int64").values] * len(A)       # other fires nearby are counted later, on the laptop
    with ThreadPoolExecutor(16) as ex:
        R = pd.DataFrame(ex.map(SCARS.one, A.itertuples()))
    bad = R.state.str.startswith("error")
    if bad.any():                   # a second try, gently
        with ThreadPoolExecutor(4) as ex:
            R = pd.concat([R[~bad], pd.DataFrame(ex.map(SCARS.one, A[bad.values].itertuples()), index=R.index[bad])]).sort_index()
    R = R.drop(columns=["other_points", "start", "lat", "lon", "group"], errors="ignore")
    pd.concat([A.drop(columns="pts"), R], axis=1).to_parquet(out, index=False)
    print(pd.crosstab(A.group, R.state.str[:60]))
    if R.state.str.startswith("error").mean() > .05:
        sys.exit("more than 5% errors")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["list", "run"])
    ap.add_argument("--looks", default="")
    ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--parts", type=int, default=8)
    ap.add_argument("--out", default="part.parquet")
    a = ap.parse_args()
    make_list(a.looks) if a.what == "list" else run(a.part, a.parts, a.out)
