"""W02 against the same model with corrected labels (W04), research/18_next_steps.md, section 5. Rule written before any result.

  run    one or more models on the 30 development days, two alert settings, a few thresholds each. Same scorecard as always
         (pipeline/s3_3_scorecard.py); writes every new event and every VIIRS fire, so the judging needs no second run
  judge  all of them together: unconfirmed alerts a day at the same share of fires found, average of the seeds

Run:  python -X utf8 pipeline/s3_9_compare.py run --exps W04,W04s1 --folder dev_w04 --out folder [--workers 2] [--quick]
      python -X utf8 pipeline/s3_9_compare.py judge --got folder
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE.parent / "results" / "stage3" / "labels_fix"
SETTINGS = {"2of3": [1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6], "fast": [.1, .3, .5, .7, .9, 1.1]}
AT = {"2of3": 2.0, "fast": .5}                      # W02's two settings in use: v1, and the detector of v2
OLD, NEW = ["W02", "W02s1", "W02s2"], ["W04", "W04s1", "W04s2"]


def one(args):
    import s3_3_scorecard as S
    exp, folder, out, quick, block = args
    w = S.World("dev", "arg", exp, folder, block)
    assert len(w.D), f"no days of {block} in {folder}"
    w.D[w.D.scored][["date", "season"]].to_csv(Path(out) / f"days_{block}.csv", index=False)
    noaa = pd.concat([d[d.fdc_fire > S.NOAA_STRICT] for d in w.px.values()])
    noaa = S.Near(noaa.lat, noaa.lon, S.secs(noaa.scan))
    for rule, grid in SETTINGS.items():
        for thr in grid[:1] if quick else grid:
            r = S.run(w, exp, thr, rule, False, np.random.default_rng(0), speed_too=False)
            E = r["E"]
            E["noaa"] = [S.any_in(t, s - 600, s + 3600) for t, s in zip(noaa.times(E.lat, E.lon), E.start)]
            for k, d in (("events", E[["day", "start", "lat", "lon", "status", "noaa"]]), ("fires", r["F"][["day", "max", "found"]])):
                d.assign(exp=exp, rule=rule, thr=thr).to_parquet(Path(out) / f"{k}_{exp}_{rule}_{thr}_{block}.parquet", index=False)
            print(exp, block, rule, thr, len(E), round(float(r["F"].found.mean()), 4), flush=True)


def run(a):
    Path(a.out).mkdir(parents=True, exist_ok=True)
    D = pd.read_csv(HERE.parent / "results" / "stage3" / "days.csv")
    blocks = a.blocks.split(",") if a.blocks else sorted(D[D.set == "dev"].block.unique())     # each group of days apart, as the scorecard does inside
    with ProcessPoolExecutor(a.workers) as ex:
        list(ex.map(one, [(e, a.folder, a.out, a.quick, b) for e in a.exps.split(",") for b in blocks]))


def judge(got):
    got = Path(got)
    E, F = (pd.concat([pd.read_parquet(p) for p in got.glob(f"**/{k}_*.parquet")], ignore_index=True) for k in ("events", "fires"))
    D = pd.concat([pd.read_csv(p) for p in got.glob("**/days_*.csv")]).drop_duplicates("date").sort_values("date")
    assert len(D) == 30 and set(E.exp) == set(OLD + NEW), "days or models missing"
    days, season = D.date.values, (D.season == "fire").values
    ix = pd.Index(days)
    T = {}      # per model, setting and threshold: what each day adds
    for k, f in F.groupby(["exp", "rule", "thr"]):
        e = E[(E.exp == k[0]) & (E.rule == k[1]) & (E.thr == k[2])]
        by = lambda d: np.bincount(ix.get_indexer(d.day), minlength=len(days)).astype(float)  # noqa: E731
        T[k] = {"bad": by(e[e.status != "real"]), "bad_no_noaa": by(e[(e.status != "real") & ~e.noaa]), "real": by(e[e.status == "real"]),
                "n": by(f), "found": by(f[f.found]), "n100": by(f[f["max"] >= 100]), "f100": by(f[(f["max"] >= 100) & f.found]),
                "n50": by(f[(f["max"] >= 50) & (f["max"] < 100)]), "f50": by(f[(f["max"] >= 50) & (f["max"] < 100) & f.found])}

    def at(exp, rule, share, c):
        """The model's numbers where it finds `share` of the fires (straight line between thresholds). c: how often each day counts."""
        X = []
        for t in SETTINGS[rule]:
            z = T[(exp, rule, t)]
            s = lambda k: (z[k] * c).sum()  # noqa: E731
            X.append([s("found") / s("n"), *((z[k] * c * season).sum() / (c * season).sum() for k in ("bad", "bad_no_noaa")), s("f100") / s("n100"), s("f50") / s("n50"),
                      s("real") / c.sum()])
        X = np.array(X)[::-1]                      # share of fires growing
        ok = X[0, 0] <= share <= X[-1, 0]
        return np.array([np.interp(share, X[:, 0], X[:, i]) for i in range(1, X.shape[1])]), ok

    def compare(rule, c):
        z = T[("W02", rule, AT[rule])]
        share = (z["found"] * c).sum() / (z["n"] * c).sum()
        a, b = ([at(e, rule, share, c) for e in g] for g in (OLD, NEW))
        return share, np.array([x[0] for x in a]), np.array([x[0] for x in b]), all(x[1] for x in a + b)
    rng, rep, ones = np.random.default_rng(0), {}, np.ones(len(days))
    names = ["unconfirmed_a_day", "unconfirmed_without_noaa_a_day", "found_100MW", "found_50_100MW", "confirmed_a_day"]
    draws = [np.bincount(rng.integers(0, len(days), len(days)), minlength=len(days)).astype(float) for _ in range(1000)]
    for rule in SETTINGS:
        share, a, b, ok = compare(rule, ones)
        boot = np.array([(lambda r: 1 - r[2].mean(0)[:2] / r[1].mean(0)[:2])(compare(rule, c)) for c in draws if (c * season).sum()])
        rep[rule] = {"fires_found": round(float(share), 4), "inside_the_thresholds": ok,
                     "old": {k: np.round(a[:, i], 3).tolist() for i, k in enumerate(names)}, "new": {k: np.round(b[:, i], 3).tolist() for i, k in enumerate(names)},
                     "fewer_unconfirmed": round(float(1 - b[:, 0].mean() / a[:, 0].mean()), 4), "interval_95": np.round(np.percentile(boot[:, 0], [2.5, 97.5]), 3).tolist(),
                     "fewer_without_noaa": round(float(1 - b[:, 1].mean() / a[:, 1].mean()), 4), "interval_95_without_noaa": np.round(np.percentile(boot[:, 1], [2.5, 97.5]), 3).tolist(),
                     "big_kept": bool((b[:, 2:4].mean(0) >= a[:, 2:4].mean(0) - .03).all())}

    def verdict(k, i):
        win = [r for r in rep if rep[r][k] >= .10 and rep[r][i][0] > 0]
        return bool(win and all(rep[r][k] > -.05 and rep[r]["big_kept"] and rep[r]["inside_the_thresholds"] for r in SETTINGS))
    a, b = verdict("fewer_unconfirmed", "interval_95"), verdict("fewer_without_noaa", "interval_95_without_noaa")
    rep["verdict"] = "better" if a else "in between: only without NOAA's alerts, the owner chooses" if b else "not better"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "result.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["run", "judge"])
    ap.add_argument("--exps")
    ap.add_argument("--folder")
    ap.add_argument("--out")
    ap.add_argument("--got")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--blocks", help="only these groups of days")
    ap.add_argument("--quick", action="store_true", help="only the first threshold of each setting")
    a = ap.parse_args()
    run(a) if a.what == "run" else judge(a.got)
