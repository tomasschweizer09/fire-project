"""Stage 3.8b: the fairer hour check H2 (approved by the owner 2026-12-21, written before running).

H (stage 3.8) compared counts of NEW events by start hour, which punishes a model that flagged a fire earlier than NOAA.
H2 asks instead: of NOAA strict's real fires that start at a given local hour, what share had the model already flagged
(an alert within 5 km, from 24 h before up to 10 minutes after NOAA's first alert)? Reference: E13 at its frozen setup,
which has no blind hours. A version passes H2 when, in every local hour where NOAA strict has at least 5 real new fires
on the development days, its share is at least E13's share minus 0.10.

Choice (same as before plus H2): among the settings that meet D1-D6 in the comparison files, the one with the fewest
false or doubtful new alerts a day that passes H2. Settings are checked from fewest alerts up; per experiment, the
first one passing is kept.

Run:  python -X utf8 pipeline/s3_8_hours.py --folder dev_v3c --select a.json b.json --exps W01,W02 --out file.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import s3_3_scorecard as S  # noqa: E402
from fires import alerts  # noqa: E402

E13_THR = 1.5903062739766605
MIN_NOAA, SLACK, BEFORE, AFTER = 5, 0.10, 24 * 3600, 600


def alert_near(w, col, thr, rule):
    parts = []
    for b, df in w.px.items():
        a = alerts.alert_pixels(df, col, thr, w.shape, rule)
        parts.append(a[["lat", "lon", "ts"]])
    a = pd.concat(parts, ignore_index=True)
    return S.Near(a.lat.values, a.lon.values, a.ts.values)


def coverage(w, noaa, col, thr, rule):
    near = alert_near(w, col, thr, rule)
    got = [S.any_in(t, s - BEFORE, s + AFTER) for t, s in zip(near.times(noaa.lat.values, noaa.lon.values), noaa.start)]
    g = noaa.assign(got=got).groupby("hour").got
    return {int(h): {"noaa_real": int(n), "share": round(float(m), 4)} for h, n, m in zip(g.size().index, g.size(), g.mean())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", required=True)
    ap.add_argument("--select", nargs="+", required=True, help="comparison outputs of s3_5_select.py")
    ap.add_argument("--exps", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    exps = a.exps.split(",")
    w = S.World("dev", "arg", ["E13", *exps], a.folder)
    E = S.run(w, "fdc_fire", S.NOAA_STRICT, "first", False, np.random.default_rng(0), speed_too=False)["E"]
    noaa = E[E.status == "real"].assign(hour=lambda d: ((d.start // 3600) - 3) % 24).reset_index(drop=True)
    hours = [h for h, n in noaa.groupby("hour").size().items() if n >= MIN_NOAA]
    ref = coverage(w, noaa, "E13", E13_THR, "first")
    print("E13 reference", {h: ref[h]["share"] for h in hours}, flush=True)
    rows = [r for p in a.select for r in json.loads(Path(p).read_text(encoding="utf-8"))["all"]]
    rows = sorted((r for r in rows if r["score"] in exps and r.get("D1_D5") and r.get("D6")), key=lambda r: r["not_real_per_day"])
    out, done = [], set()
    for r in rows:
        if r["score"] in done:
            continue
        cov = coverage(w, noaa, r["score"], r["thr"], r["rule"])
        short = [h for h in hours if cov.get(h, {"share": 0})["share"] < ref[h]["share"] - SLACK]
        r = {**r, "H2": not short, "H2_hours_short": short, "H2_share": {h: cov.get(h, {"share": 0})["share"] for h in hours}}
        out.append(r)
        print(r["score"], r["thr"], r["rule"], r["not_real_per_day"], "H2", r["H2"], short, flush=True)
        if r["H2"]:
            done.add(r["score"])
    ok = [r for r in out if r["H2"]]
    rep = {"rule": __doc__.split("Choice")[1].split("Run:")[0].strip(), "hours_checked": hours,
           "e13_reference": {h: ref[h] for h in hours}, "chosen": min(ok, key=lambda r: r["not_real_per_day"]) if ok else "none",
           "checked": out}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print("chosen:", rep["chosen"])


if __name__ == "__main__":
    main()
