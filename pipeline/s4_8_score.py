"""Stage 4.8, step 3: R05 joined to the hybrid candidate, on the unchanged scorecard (research/14_stage4_plan.md, section 13).
Only runs if the gate of s4_8_train.py passed (it reads the report).

Score = average of the log-odds of the candidate (mean of R03 and R04) and of R05. The rest is pipeline/s4_7_combine.py: the
tree's own yes counts from 15 h, near and continuing spots follow. Thresholds: the scorecard's fixed list, same for later looks.
Chosen: fewest false or doubtful a day with D1-D6 and no hour of 7-22 h where it finds fewer of NOAA's fires than the live tree.

Run:  python -X utf8 pipeline/s4_8_score.py --r03 .. --r04 .. --r05 .. --report R05_report.json --out folder [--workers 4] [--blocks dev06]
"""
import argparse
import glob
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s4_7_combine as J  # noqa: E402

C, CANDIDATE = J.C, 50.6
ORIGINAL = C.variants_c


class Day(J.Day):
    def decide(self, v, sent_before):
        return super().decide({**v, "name": "HYBRID"} if v["name"].startswith("J") else v, sent_before)


def variants(R, *_):
    return [{**v, "name": v["name"].replace("C_", "J_"), "id": v["id"].replace("C_", "J_")} for v in ORIGINAL(R) if v.get("later", 0) == 0]


C.Day, C.variants = Day, variants       # also in the worker processes


def main():
    ap = argparse.ArgumentParser()
    for k in ("r03", "r04", "r05", "report", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--version", default="R05")
    ap.add_argument("--sha256", default="", help="fingerprint R05 must have; also looks for its report next to the model, not in a copy of the repo")
    ap.add_argument("--blocks", default="")
    ap.add_argument("--workers", default="4")
    a = ap.parse_args()
    find = lambda x: x if Path(x).exists() else str(C.S.S2 / x)  # noqa: E731
    if a.sha256:            # every run's output also holds a copy of results/, with the report of the first try
        nets = [Path(f) for f in glob.glob(f"/kaggle/input/**/{a.version}.pt", recursive=True)]
        nets = [f for f in nets if hashlib.sha256(f.read_bytes()).hexdigest() == a.sha256]
        assert len(nets) == 1, nets
        a.report, a.r05 = str(nets[0].parent / f"{a.version}_report.json"), str(nets[0].parent / f"{a.version}_dev.parquet")
    rep = json.loads(Path(find(a.report)).read_text(encoding="utf-8"))
    assert not a.sha256 or rep["sha256"] == a.sha256
    print(a.version, rep.get("sha256"), "gate", rep["gate"], flush=True)
    if not rep["gate"]["pass"] and not a.blocks:
        sys.exit("the gate did not pass: no scorecard")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    m = J.join(find(a.r03), find(a.r04))
    n = m.merge(pd.read_parquet(find(a.r05), columns=[*J.KEY, "score"]).rename(columns={"score": "deep"}), on=J.KEY, validate="one_to_one")
    assert len(n) == len(m)
    x = (J.logit(n.score.values) + J.logit(n.deep.values)) / 2
    f = out / "joined_dev.parquet"
    n.drop(columns="deep").assign(score=1 / (1 + np.exp(-x))).to_parquet(f, index=False)
    sys.argv = ["", "--scores", str(f), "--name", "JOINED", "--out", a.out, "--workers", a.workers, "--blocks", a.blocks]
    C.main()
    card = json.loads((out / "JOINED_scorecard.json").read_text(encoding="utf-8"))
    n_of = lambda q: {h: int(s.split("/")[0]) for h, s in q["H2_found"].items()}  # noqa: E731
    live, rows = n_of(card["references"]["w02_alone"]), [r for r in card["all"] if r["keep"] is not None]
    for r in rows:
        r["worse_hours"] = [h for h in live if 7 <= int(h) <= 22 and n_of(r)[h] < live[h]]
    good = [r for r in rows if r["D1_D5"] and r["D6"] and not r["worse_hours"]]
    best = min(good, key=lambda r: r["not_real_per_day"]) if good else None
    res = {"chosen": best, "candidate_per_day": CANDIDATE, "better": bool(best and best["not_real_per_day"] <= 0.9 * CANDIDATE),
           "all": [{k: r[k] for k in ("name", "not_real_per_day", "false_per_day", "any", ">=100 MW", "D1_D5", "D6", "H2", "H2_hours_short", "worse_hours")} for r in rows]}
    (out / "joined_result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res["all"], indent=None).replace("}, ", "},\n"))
    print({"chosen": best and best["name"], "a_day": best and best["not_real_per_day"], "better": res["better"]})


if __name__ == "__main__":
    main()
