"""Stage 7, step 5: the exam of the network on the 30 development days (rules: research/21_network_detector.md, section 4, written before).

  join   pixels scored by the networks with those of W02, and the average of both (names F.. -> A..)          -> stage2/dev_n01/
  run    the scorecard of stage 3 (s3_9_compare.one) for every network and average, at thresholds that send as many pixels as W02's own
  judge  against the three W02 (same recipe, other seeds) already scored for W04: unconfirmed alerts at the same share of fires, big fires,
         hours (H2), and whether it reaches 40% of the fires with 38 unconfirmed alerts a day

Run:  python -X utf8 pipeline/s7_5_exam.py join --net folder --w02 folder
      python -X utf8 pipeline/s7_5_exam.py run --out folder [--workers 4]
      python -X utf8 pipeline/s7_5_exam.py judge --got folder --w02_got folder --out folder
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import s3_9_compare as C  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

S2, FOLDER, NONE = DATA / "stage2", "dev_n01", -6.0     # a pixel one of the two did not keep was below -2
EXTRA = {"2of3": (.7, 1.3), "fast": (.7, 1.4)}           # a bit beyond W02's range of pixels, so the curves overlap
KEY = ["scan", "row", "col"]


def join(a):
    out = S2 / FOLDER
    out.mkdir(parents=True, exist_ok=True)
    net = {p.name: p for p in Path(a.net).glob("**/dev_net/*.parquet")}
    w02 = {p.name: p for p in Path(a.w02).glob("**/*.parquet") if p.name in net}
    assert set(net) == set(w02) and len({n[:10] for n in net}) == 40, (len(net), len(w02))
    for n in sorted(net):
        x, w = pd.read_parquet(net[n]), pd.read_parquet(w02[n], columns=[*KEY, "lat", "lon", "fdc_fire", "W02"])
        names = [c for c in x if c not in (*KEY, "lat", "lon", "fdc_fire")]
        m = x.merge(w, on=KEY, how="outer", suffixes=("", "_w"))
        for c in ("lat", "lon", "fdc_fire"):
            m[c] = m[c].fillna(m.pop(c + "_w"))
        for c in (*names, "W02"):
            m[c] = m[c].fillna(NONE).clip(lower=NONE).astype("float32")
        for c in names:
            m["A_" + c] = (m[c] + m.W02) / 2
        m.to_parquet(out / n, index=False)
    print(len(net), "files joined, networks:", names)


def grids(names):
    """Thresholds that send as many pixels as W02's: fixed without looking at any fire."""
    X = pd.concat([pd.read_parquet(p, columns=[*names, "W02"]) for p in sorted((S2 / FOLDER).glob("*.parquet"))], ignore_index=True)
    w, out = np.sort(X.W02.values), {}
    for rule, g in C.SETTINGS.items():
        n = [len(w) - np.searchsorted(w, t, "right") for t in g]
        n = sorted({int(max(n) * EXTRA[rule][1]), *n, int(min(n) * EXTRA[rule][0])}, reverse=True)
        for e in names:
            s = np.sort(X[e].values)[::-1]
            out.setdefault(e, {})[rule] = [round(float(s[min(k, len(s) - 1)]), 3) for k in n]
    return out


def one(job):
    exp, grid, out, block = job
    C.SETTINGS = grid
    C.one((exp, FOLDER, out, False, block))


def run(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    f = next((S2 / FOLDER).glob("*.parquet"))
    names = [c for c in pd.read_parquet(f).columns if c not in (*KEY, "lat", "lon", "fdc_fire", "W02")]
    G = grids(names)
    (out / "grids.json").write_text(json.dumps(G, indent=1), encoding="utf-8")
    D = pd.read_csv(RESULTS / "stage3" / "days.csv")
    with ProcessPoolExecutor(a.workers) as ex:
        list(ex.map(one, [(e, G[e], str(out), b) for e in names for b in sorted(D[D.set == "dev"].block.unique())]))


def judge(a):
    got, ref = Path(a.got), Path(a.w02_got)
    read = lambda d, k: pd.concat([pd.read_parquet(p) for p in d.glob(f"**/{k}_*.parquet")], ignore_index=True)  # noqa: E731
    G = json.loads(next(got.glob("**/grids.json")).read_text())
    E, F = (pd.concat([read(ref, k).query("exp in @C.OLD"), read(got, k)], ignore_index=True) for k in ("events", "fires"))
    D = pd.concat([pd.read_csv(p) for p in got.glob("**/days_*.csv")]).drop_duplicates("date").sort_values("date")
    days, season = D.date.values, (D.season == "fire").values
    assert set(E.day) <= set(days) and set(F.day) <= set(days) and set(C.OLD) <= set(E.exp), "days or models missing"
    ix, T = pd.Index(days), {}
    for k, f in F.groupby(["exp", "rule", "thr"]):
        e = E[(E.exp == k[0]) & (E.rule == k[1]) & (E.thr == k[2])]
        by = lambda d: np.bincount(ix.get_indexer(d.day), minlength=len(days)).astype(float)  # noqa: E731
        mid = f["max"].between(50, 100, inclusive="left")
        T[k] = {"bad": by(e[e.status != "real"]), "real": by(e[e.status == "real"]), "n": by(f), "found": by(f[f.found]), "n100": by(f[f["max"] >= 100]),
                "f100": by(f[(f["max"] >= 100) & f.found]), "n50": by(f[mid]), "f50": by(f[mid & f.found])}

    def at(exp, rule, share, c):
        X = []
        for t in sorted({k[2] for k in T if k[:2] == (exp, rule)}, reverse=True):
            s = lambda k: (T[(exp, rule, t)][k] * c).sum()  # noqa: E731, B023
            X.append([s("found") / s("n"), (T[(exp, rule, t)]["bad"] * c * season).sum() / (c * season).sum(), s("f100") / s("n100"), s("f50") / s("n50"), s("real") / c.sum()])
        X = np.array(X)
        return np.array([np.interp(share, X[:, 0], X[:, i]) for i in range(1, 5)]), bool(X[0, 0] <= share <= X[-1, 0])

    def compare(new, rule, c):
        z = T[("W02", rule, C.AT[rule])]
        share = (z["found"] * c).sum() / (z["n"] * c).sum()
        x, y = ([at(e, rule, share, c) for e in g] for g in (C.OLD, new))
        return share, np.array([v[0] for v in x]), np.array([v[0] for v in y]), all(v[1] for v in x + y)
    rng, ones = np.random.default_rng(0), np.ones(len(days))
    draws = [np.bincount(rng.integers(0, len(days), len(days)), minlength=len(days)).astype(float) for _ in range(1000)]
    rep = {}
    for entry, new in (("network", sorted(e for e in G if not e.startswith("A_"))), ("average with W02", sorted(e for e in G if e.startswith("A_")))):
        assert len(new) == 3, new
        r = {"models": new}
        for rule in C.SETTINGS:
            share, x, y, ok = compare(new, rule, ones)
            boot = [1 - q[2][:, 0].mean() / q[1][:, 0].mean() for q in (compare(new, rule, c) for c in draws if (c * season).sum())]
            r[rule] = {"fires_found": round(float(share), 4), "inside_the_thresholds": ok, "unconfirmed_W02": np.round(x[:, 0], 1).tolist(), "unconfirmed_new": np.round(y[:, 0], 1).tolist(),
                       "fewer_unconfirmed": round(float(1 - y[:, 0].mean() / x[:, 0].mean()), 4), "interval_95": np.round(np.percentile(boot, [2.5, 97.5]), 3).tolist(),
                       "found_100MW": [round(float(v[:, 1].mean()), 3) for v in (x, y)], "found_50_100MW": [round(float(v[:, 2].mean()), 3) for v in (x, y)],
                       "big_kept": bool((y[:, 1:3].mean(0) >= x[:, 1:3].mean(0) - .03).all())}
            best = [at(e, rule, .40, ones) for e in new]
            r[rule]["unconfirmed_at_40_percent"] = [round(float(v[0][0]), 1) if v[1] else None for v in best]
        win = [q for q in C.SETTINGS if r[q]["fewer_unconfirmed"] >= .10 and r[q]["interval_95"][0] > 0]
        r["better_than_v1_before_hours"] = bool(win and all(r[q]["fewer_unconfirmed"] > -.05 and r[q]["big_kept"] and r[q]["inside_the_thresholds"] for q in C.SETTINGS))
        r["can_compete_with_v2"] = any(None not in r[q]["unconfirmed_at_40_percent"] and np.mean(r[q]["unconfirmed_at_40_percent"]) <= 38 for q in C.SETTINGS)
        rep[entry] = r
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "exam.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["join", "run", "judge"])
    for k in ("net", "w02", "out", "got", "w02_got"):
        ap.add_argument(f"--{k}")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    {"join": join, "run": run, "judge": judge}[a.what](a)
