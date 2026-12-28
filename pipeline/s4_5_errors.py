"""Stage 4: what the reviewers get wrong on the 30 development days. Nothing is trained and no version is spent.

Step 1 (this program, --blocks): for R01 and R02 at two fixed settings (A_0.7, the fewest alerts; B_0.75_0, the fewest
that met D1-D6 in the first scorecard), one pickle per block with
  fires    every VIIRS fire of the scorecard: place, size, who found it, and for the detector's finds that a reviewer lost,
           why: "said no" (its own spot was refused), "near a no" (silenced by a refused spot within 5 km), "day before"
           (already burning at 03:00 UTC and silent the day before), "late" (yes, but after the overpass)
  events   the new alerts that go out, with their label (the scorecard's)
Step 2 reads them: --report.

Run:  python -X utf8 pipeline/s4_5_errors.py --blocks dev00,dev01 --out folder [--workers 2]
"""
import argparse
import multiprocessing as mp
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s4_scorecard as C  # noqa: E402
from s4_scorecard import H, S  # noqa: E402
from fires.config import DATA  # noqa: E402

RUNS = DATA / "kaggle" / "runs"
SCORES = {"R01": RUNS / "fires-baseline/out/baseline/R01_dev.parquet",
          "R02": RUNS / "fires-reviewer-r02/out/deep/R02_dev.parquet"}
POINTS = ("always_yes", "A_0.7", "B_0.75_0")


def why(day, ok, ts, fr, fc):
    """Reason and details for one fire: the detector's spots within 3 x 3 of its pixels in the overpass image."""
    q = day.px[day.px.ts == ts]
    if not len(q):
        return "W02 did not see it", []
    hit = (np.abs(q.row.values[:, None] - fr) <= 1) & (np.abs(q["col"].values[:, None] - fc) <= 1)
    I = np.unique(q.i.values[hit.any(1)])
    if not len(I):
        return "W02 did not see it", []
    det = [{"kind": day.kind[i], "start": int(day.start[i]), "scores": [round(float(x), 3) for x in day.s[i]],
            "ok": int(ok[i]), "links": [{"kind": day.kind[j], "start": int(day.start[j]), "ok": int(ok[j]),
                                         "scores": [round(float(x), 3) for x in day.s[j]]} for j in day.links.get(i, [])]}
           for i in I]
    if (ok[I] <= ts).any():
        return "found", det
    if (ok[I] < C.NEVER).any():
        return "late", det
    k = set(day.kind[I])
    return "said no" if "new" in k else "near a no" if "near" in k else "day before", det


def block(job):
    b, out = job
    t = time.time()
    R = {k: pd.read_parquet(p).assign(date=lambda d: d.date.astype(str)) for k, p in SCORES.items()}
    w, days = C.load_block(b, "W02", "dev_v3c", R["R01"])
    full = w.px[b]
    rng = np.random.default_rng(0)
    ev, F = {}, []
    for p in w.passes:
        for c in range(1, p["n"] + 1):
            m = p["fcl"] == c
            r, k = p["fr"][m], p["fc"][m]
            F.append({"block": b, "day": p["day"], "ts": p["ts"], "lat": float(w.lat[r, k].mean()),
                      "lon": float(w.lon[r, k].mean()), "px": int(m.sum()), "mw": float(p["max"][c - 1]), "fr": r, "fc": k})
    F = pd.DataFrame(F)
    # the strongest W02 score in the 3 x 3 around each fire, at the overpass and in the 3 hours before
    raw = []
    for d in w.D.date:
        for f in sorted((S.S2 / "dev_v3c").glob(f"{d}_*.parquet")):
            raw.append(pd.read_parquet(f, columns=["scan", "row", "col", "W02", "fdc_fire"], filters=[("W02", ">", -6)]))
    raw = pd.concat(raw)
    raw["ts"] = raw.scan.values.astype("datetime64[s]").astype("int64")
    by = dict(tuple(raw.groupby("ts")))
    F["w02_max"] = [max((g.W02.values[((np.abs(g.row.values[:, None] - f.fr) <= 1) & (np.abs(g["col"].values[:, None] - f.fc) <= 1)).any(1)]
                         .max(initial=-99) for g in [by.get(f.ts)] if g is not None), default=np.nan) for f in F.itertuples()]
    del raw, by

    def take(name, col, thr, rule):
        r = S.run(w, col, thr, rule, False, rng, speed_too=False)
        ev[name] = r["E"]
        F["found_" + name] = r["F"].found.values
    take("noaa", "fdc_fire", S.NOAA_STRICT, C.RULE)
    take("w02_live", "W02", C.TREE["threshold_raw"], C.TREE["rule"])
    take("detector", "W02", C.THR, C.RULE)
    for m in R:
        if m != "R01":
            days = [C.Day(full, "W02", d.date, d.a, w.shape, R[m], warm=not d.scored) for d in w.D.itertuples()]
        for v in C.variants(R[m], ["match"]):
            if v["name"] not in POINTS or (v["name"] == "always_yes" and m != "R01"):
                continue
            key = f"{m}_{v['name']}"
            w.px[b] = C.stream(days, v)
            take(key, "REV", 0.5, "first")
            w.px[b] = full
            sent, oks = None, {}
            for d in days:
                oks[d.date] = d.decide(v, d.tree if sent is None else sent)
                q = d.send(v, sent)
                sent = set(zip(q.ts, q.row, q["col"]))
            D = {d.date: d for d in days}
            x = [why(D[f.day], oks[f.day], f.ts, f.fr, f.fc) for f in F.itertuples()]
            F["why_" + key], F["det_" + key] = [a for a, _ in x], [a for _, a in x]
    Path(out).mkdir(parents=True, exist_ok=True)
    with open(Path(out) / f"{b}.pkl", "wb") as f:
        pickle.dump({"fires": F, "events": ev, "days": w.D}, f)
    print(b, f"{time.time() - t:.0f} s", len(F), {k: len(e) for k, e in ev.items()}, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks", default=",".join(f"dev{i:02d}" for i in range(10)))
    ap.add_argument("--out", default=str(DATA / "stage4_errors"))
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    with mp.Pool(a.workers, maxtasksperchild=1) as p:
        for _ in p.imap_unordered(block, [(b, a.out) for b in a.blocks.split(",")], chunksize=1):
            pass


if __name__ == "__main__":
    main()
