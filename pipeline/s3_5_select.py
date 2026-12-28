"""Stage 3.5: compare the v3 candidates on the development days and pick one, by the rule fixed in the plan:
fewest false alerts per day (fire season, doubtful ones counted as false) among the versions that still meet D1-D6.

For every experiment, alert rule (first / 2of3, with / without hot-spot mask) and threshold of a fixed grid it measures
fires found by size (D1-D5), whether NOAA strict is beaten in every size (D6), and new false alerts per day. If no
version meets D1-D6, that is the result ("none"), and the closest ones are listed. Argentina, 30 development days.

Run:  python -X utf8 pipeline/s3_5_select.py --exps E13,V01 --folder dev_v3 --out file.json [--workers 4]
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s3_3_scorecard as S  # noqa: E402

GRID = [-1.0, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0]
RULES = [("first", False), ("first", True), ("2of3", False), ("2of3", True)]
# round 2: finer thresholds around round 1's winner, and the "fast" rule (src/fires/alerts.py)
GRID2 = [1.6, 1.8, 2.0, 2.2, 2.4]
RULES2 = [("2of3", False), ("fast", False)]
NEED = {">=100 MW": .9, "50-100 MW": .75, "10-50 MW": .4, "5-10 MW": .15, "any": .3}
HOUR_MIN_NOAA = 5   # stage 3.8 hour check: in every local hour where NOAA strict has >= 5 real new events,
                    # the model must have at least as many real new events as NOAA strict


def quick(w, col, thr, rule, hot):
    r = S.run(w, col, thr, rule, hot, np.random.default_rng(0), speed_too=False)
    return count(r, w.D, col, thr, rule, hot)


def count(r, D, col, thr, rule, hot):
    """The quick numbers from the tables of S.run."""
    F, E = r["F"], r["E"]
    days = D[D.scored]
    season = set(days[days.season == "fire"].date)
    e = E[E.day.isin(season)]
    out = {"score": col, "thr": thr, "rule": rule + ("+mask" if hot else ""),
           "false_per_day": round(float((e.status == "false").sum() / len(season)), 2),
           "not_real_per_day": round(float((e.status != "real").sum() / len(season)), 2),
           "events": len(E), "real_share": round(float((E.status == "real").mean()), 4) if len(E) else None,
           "pixel_precision": round(float(r["pix"].tp.sum() / max(r["pix"].alarms.sum(), 1)), 4)}
    hr = ((E.start // 3600) - 3) % 24
    out["real_by_hour"] = {int(h): int(n) for h, n in E[E.status == "real"].groupby(hr[E.status == "real"]).size().items()}
    for lab, lo, hi in S.BINS + [("any", 0, 1e9)]:
        g = F[(F["max"] >= lo) & (F["max"] < hi)]
        out[lab] = round(float(g.found.mean()), 4) if len(g) else None
    return out


def one(args):
    exp, folder, r2, grid = args
    w = S.World("dev", "arg", exp, folder)
    res = []
    for rule, hot in RULES2 if r2 else RULES:
        noaa = quick(w, "fdc_fire", S.NOAA_STRICT, rule, hot)
        for thr in grid or (GRID2 if r2 else GRID):
            q = quick(w, exp, thr, rule, hot)
            q["D1_D5"] = all((q[b] or 0) >= t for b, t in NEED.items())
            q["D6"] = all((q[b[0]] or 0) > (noaa[b[0]] or 0) for b in S.BINS)
            q["hours_short"] = [h for h, n in noaa["real_by_hour"].items()
                                if n >= HOUR_MIN_NOAA and q["real_by_hour"].get(h, 0) < n]
            q["H"] = not q["hours_short"]
            res.append(q)
        res.append({**noaa, "score": "NOAA strict"})
    print(exp, "done", flush=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exps", default="")
    ap.add_argument("--merge", nargs="*", help="instead of computing: combine the 'all' lists of earlier outputs")
    ap.add_argument("--folder", default="dev_v3")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--round2", action="store_true", help="GRID2 and RULES2")
    ap.add_argument("--grid", help="comma-separated thresholds instead of GRID / GRID2")
    ap.add_argument("--out", required=True)
    ap.add_argument("--hour_check", action="store_true", help="stage 3.8: also require the hour check H")
    a = ap.parse_args()
    if a.merge:
        rows = [r for p in a.merge for r in json.loads(Path(p).read_text(encoding="utf-8"))["all"]]
    else:
        with ProcessPoolExecutor(a.workers) as ex:
            parts = list(ex.map(one, [(e, a.folder, a.round2, [float(v) for v in a.grid.split(",")] if a.grid else None)
                                for e in a.exps.split(",")]))
        rows = [r for p in parts for r in p]
    seen, uniq = set(), []
    for r in rows:
        k = (r["score"], r["thr"], r["rule"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    ok = sorted((r for r in uniq if r.get("D1_D5") and r.get("D6") and (r.get("H") or not a.hour_check)),
                key=lambda r: r["not_real_per_day"])
    best = {}
    for r in ok:
        best.setdefault(r["score"], r)
    rep = {"rule": "fewest not-real new events per fire-season day among versions meeting D1-D6", "chosen": ok[0] if ok else "none",
           "best_per_experiment": best, "all": uniq}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print("chosen:", rep["chosen"])
    for r in best.values():
        print(r)


if __name__ == "__main__":
    main()
