"""Stage 4.7: the hybrid candidate, joining models that already exist (research/15_reviewer_next.md). Nothing is trained.

One after the other: W02 at raw 0.5 "fast" marks every suspicious spot, and a spot goes out at the first image where
  - the reviewers say yes: the average of R03's and R04's log-odds reaches the frozen threshold, asked at every image; or
  - from 15:00 to 23:59 local time, the tree alone would alert today (W02 raw 2.0, 2 of 3 images).
A spot within 5 km of one already sent, or burning since the day before and already sent, follows it, as in option C.
Frozen in results/stage4/combine/candidate.json. Measured with the unchanged scorecard, pipeline/s4_scorecard.py.

Run:  python -X utf8 pipeline/s4_7_combine.py --r03 R03_dev.parquet --r04 R04_dev.parquet --out folder [--blocks dev06] [--workers 1]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s4_scorecard as C  # noqa: E402

FROZEN = json.loads((C.RESULTS / "stage4" / "combine" / "candidate.json").read_text(encoding="utf-8"))
KEY = ["date", "ts", "row", "col"]


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def join(r03, r04):
    """R04's table with the average of both reviewers as its score."""
    a, b = pd.read_parquet(r04), pd.read_parquet(r03, columns=[*KEY, "score"]).rename(columns={"score": "other"})
    m = a.merge(b, on=KEY, validate="one_to_one")
    assert len(m) == len(a) == len(b), "R03 and R04 were not asked the same questions"
    x = (logit(m.score.values) + logit(m.other.values)) / 2
    return m.drop(columns="other").assign(score=1 / (1 + np.exp(-x)))


class Day(C.Day):
    def __init__(self, df, det, date, a0, shape, R, warm=False):
        super().__init__(df, det, date, a0, shape, R, warm)
        ts = df.scan.values.astype("datetime64[s]").astype("int64")
        t = C.alerts.alert_pixels(df[ts >= a0 - 3600], det, C.TREE["threshold_raw"], shape, C.TREE["rule"])
        t = t[np.isin((t.ts // 3600 - 3) % 24, FROZEN["tree_hours"])]
        self.tree_yes = self.px[["ts", "row", "col", "i"]].merge(t[["ts", "row", "col"]]).groupby("i").ts.min().to_dict()

    def decide(self, v, sent_before):
        if v["name"] != "HYBRID":
            return super().decide(v, sent_before)
        ok = np.full(len(self.start), C.NEVER)
        old = self.px[self.px.ts < self.a0]
        before = {i for i, t, r, c in zip(old.i, old.ts, old.row, old["col"]) if (t, r, c) in sent_before}
        for i in range(len(ok)):            # in time order
            if i in before:
                ok[i] = self.start[i]
                continue
            if i in self.asked:
                t, p = self.asked[i]
                yes = p >= v["t0"]
                if yes.any():
                    ok[i] = t[np.argmax(yes)] if np.argmax(yes) else self.start[i]
            ok[i] = min(ok[i], self.tree_yes.get(i, C.NEVER))
            near = min((ok[j] for j in self.links.get(i, [])), default=C.NEVER)
            if near < C.NEVER:
                ok[i] = min(ok[i], max(near, self.start[i]))
        return ok


def variants(R, *_):
    t = float(1 / (1 + np.exp(-FROZEN["threshold_log_odds"])))
    return [{"option": "C", "keep": None, "t0": -1.0, "t1": -1.0, "name": "always_yes", "warmup": "own", "id": "always_yes|own"},
            {"option": "C", "keep": 0.4, "later": 0.0, "t0": t, "t1": t, "name": "HYBRID", "warmup": "own", "id": "HYBRID|own"}]


C.Day, C.variants = Day, variants       # also in the worker processes, which import this file again

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k in ("r03", "r04", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--blocks", default="")
    ap.add_argument("--workers", default="1")
    a = ap.parse_args()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    f = Path(a.out) / "joined_dev.parquet"
    join(a.r03, a.r04).to_parquet(f, index=False)
    sys.argv = ["", "--scores", str(f), "--name", "HYBRID", "--out", a.out, "--workers", a.workers, "--blocks", a.blocks]
    C.main()
