"""Stage 5.8: trial of new information (research/18_next_steps.md, section 4; rules written before any result). Nothing is put in use.

In the afternoon, do the 12 bands we don't use, at their own sharpness, tell a fire from hot ground beyond what the reviewer knows?

  list    1,000 real and 1,000 checked false first looks, 15:00-19:59, Argentina, training days -> results/new_bands/list.csv
  run     one part: 26 km around each alert, at the alert and 60 minutes before, bands 1-5, 8-13, 16 (and 14, only to check that the
          place is right) from NOAA's files (.github/workflows/new_bands.yml)
  judge   the same small model with and without the new numbers, five groups of days -> results/new_bands/result.json

Run:  python -X utf8 pipeline/s5_8_new_bands.py list --looks <looks_plus> --oof R01_train_oof.parquet
      ... run --part 0 --parts 12 --out part_0.npz      ... judge --got folder --looks <looks_plus> --oof R01_train_oof.parquet
"""
import argparse
import json
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
FOLDER = HERE.parent / "results" / "new_bands"
FINE = {"C01": 2, "C02": 4, "C03": 2, "C05": 2}     # pixels per 2 km
SUN = ["C01", "C02", "C03", "C04", "C05"]
HEAT = ["C08", "C09", "C10", "C11", "C12", "C13", "C16"]
BANDS = [*SUN, *HEAT, "C14"]
LAGS, H, N_EACH, KEEP = (0, 60), 6, 1000, .90
PARAMS = {"objective": "binary", "num_leaves": 15, "learning_rate": 0.03, "feature_fraction": 0.3, "bagging_fraction": 0.8, "bagging_freq": 1,
          "min_child_samples": 20, "lambda_l2": 5.0, "max_delta_step": 2.0, "verbose": -1, "num_threads": 4}
TREES, SEEDS, PARTS = 300, 5, 5
KEY = ["date", "ts", "row", "col"]


def first_looks(folder, cols):
    D = pd.concat([pd.read_parquet(f, columns=cols) for f in sorted(Path(folder).glob("*.parquet"))], ignore_index=True)
    D = D[D["arg"]].sort_values("ts").drop_duplicates(["date", "event"])
    assert (pd.to_datetime(D.date) < pd.Timestamp("2024-01-01")).all()
    return D[(D.kind == "new") & D.hour.between(15, 19)]


def make_list(looks, oof):
    from fires.config import DATA
    D = first_looks(looks, [*KEY, "event", "lat", "lon", "label", "kind", "hour", "arg", "x_before3", "x_gap_after_last_min", "t14", "sza"])
    real = (D.label == "real") | D.x_before3
    false = (D.label == "false") & ~D.x_before3 & (D.x_gap_after_last_min <= 60)
    A = pd.concat([D[real].sample(N_EACH, random_state=0).assign(real=1), D[false].sample(N_EACH, random_state=0).assign(real=0)])
    with np.load(DATA / "stage2" / "grid.npz") as z:
        A["full_row"], A["full_col"] = A.row.astype(int) + int(z["rows"][0]), A["col"].astype(int) + int(z["cols"][0])
    A = A[[*KEY, "full_row", "full_col", "lat", "lon", "hour", "t14", "sza", "real"]].sort_values(["ts", "row"]).reset_index(drop=True)
    FOLDER.mkdir(parents=True, exist_ok=True)
    A.round({"lat": 4, "lon": 4, "t14": 2, "sza": 2}).to_csv(FOLDER / "list.csv", index=False)
    print(len(A), "alerts,", A.date.nunique(), "days,", A.ts.nunique(), "images"); print(pd.crosstab(A.hour, A.real))


def windows(band, when, rows, cols):
    """The band around several places of one image, or None if NOAA doesn't have it."""
    import xarray as xr
    from fires import goes2
    k = FINE.get(band, 1)
    for n in range(3):
        try:
            hit = goes2.nearest_scan("ABI-L1b-RadF", when, band, max_gap_s=120)
            if hit is None:
                return None
            with goes2.fs().open(hit[1], "rb", cache_type="blockcache", block_size=2**19) as f:
                ds = xr.open_dataset(f, engine="h5netcdf")
                if ds.Rad.shape != (5424 * k, 5424 * k):
                    raise ValueError(f"{band}: size {ds.Rad.shape}")
                x = np.stack([ds.Rad.isel(y=slice((r - H) * k, (r + H + 1) * k), x=slice((c - H) * k, (c + H + 1) * k)).values for r, c in zip(rows, cols)]).astype("float64")
                if band in SUN:
                    return (x * float(ds.kappa0)).astype("float32")
                fk1, fk2, bc1, bc2 = (float(ds[v]) for v in ("planck_fk1", "planck_fk2", "planck_bc1", "planck_bc2"))
                with np.errstate(invalid="ignore", divide="ignore"):
                    return ((fk2 / np.log(fk1 / x + 1) - bc1) / bc2).astype("float32")
        except Exception:  # noqa: BLE001
            if n == 2:
                raise
    return None


def run(part, parts, out):
    A = pd.read_csv(FOLDER / "list.csv")
    times = np.array_split(np.sort(A.ts.unique()), parts)[part]
    idx = np.nonzero(A.ts.isin(times).values)[0]
    pos = {i: n for n, i in enumerate(idx)}
    X = {b: np.full((len(idx), 2, (2 * H + 1) * FINE.get(b, 1), (2 * H + 1) * FINE.get(b, 1)), np.nan, "float32") for b in BANDS}
    jobs, bad = [], []
    with ThreadPoolExecutor(24) as th:
        for t in times:
            i = np.nonzero(A.ts.values == t)[0]
            for j, lag in enumerate(LAGS):
                for b in BANDS if j == 0 else BANDS[:-1]:
                    when = (pd.Timestamp(t, unit="s") - pd.Timedelta(minutes=lag)).to_pydatetime()
                    jobs.append((i, j, b, th.submit(windows, b, when, A.full_row.values[i], A.full_col.values[i])))
        for i, j, b, f in jobs:
            try:
                v = f.result()
                if v is not None:
                    X[b][[pos[k] for k in i], j] = v
                else:
                    bad.append(f"{b} missing")
            except Exception as e:  # noqa: BLE001
                bad.append(f"{b} {e!r}"[:90])
    off = np.abs(X["C14"][:, 0, H, H] - A.t14.values[idx])
    print(len(idx), "alerts,", len(jobs), "files,", len(bad), "without data", pd.Series(bad).value_counts().head(5).to_dict() if bad else "")
    print("band 14 at the centre against the stored value, K: median", np.nanmedian(off), "max", np.nanmax(off))
    np.savez_compressed(out, idx=idx, **{b: X[b].astype("float32") for b in BANDS})
    if len(bad) > .05 * len(jobs) or np.nanmax(off) > .1:
        sys.exit("too many files missing, or the place is wrong")


def numbers(X, sza):
    """Simple numbers per alert: the 3 x 3 pixels (2 km) at the centre against the ring outside the inner 5 x 5, in each band."""
    f = {}
    cos = np.maximum(np.cos(np.radians(sza)), .1)[:, None, None, None]
    X = {b: v / cos if b in SUN else v for b, v in X.items()}

    def parts(v):
        k = v.shape[-1] // (2 * H + 1)
        yy = np.arange(v.shape[-1]) // k - H
        d = np.maximum(np.abs(yy)[:, None], np.abs(yy)[None])
        return v[:, d <= 1], v[:, d >= 3], v[:, d == 0]

    def add(name, v):
        now, was = v[:, 0], v[:, 1]
        c, r, m = parts(now)
        med = np.nanmedian(r, 1)
        sd = np.nanstd(r, 1) + 1e-6
        f[f"{name}_ring"], f[f"{name}_ring_sd"] = med, sd
        f[f"{name}_c"], f[f"{name}_max"], f[f"{name}_min"] = np.nanmean(c, 1) - med, np.nanmax(c, 1) - med, np.nanmin(c, 1) - med
        f[f"{name}_z"], f[f"{name}_c_sd"], f[f"{name}_mid"] = (np.nanmean(c, 1) - med) / sd, np.nanstd(c, 1), np.nanmean(m, 1) - med
        f[f"{name}_p95"] = np.nanpercentile(r, 95, 1) - med         # smoke or cloud nearby
        c0, r0, _ = parts(was)
        f[f"{name}_ring_up"] = med - np.nanmedian(r0, 1)
        f[f"{name}_c_up"] = f[f"{name}_c"] - (np.nanmean(c0, 1) - np.nanmedian(r0, 1))

    def coarse(v, k):
        n, t, a, b = v.shape
        return v.reshape(n, t, a // k, k, b // k, k).mean((3, 5))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for b in (*SUN, *HEAT):
            add(b, X[b])
        red, blue, nir, sw = coarse(X["C02"], 2), X["C01"], X["C03"], X["C05"]
        add("green", (nir - red) / (nir + red + 1e-3))              # vegetation
        add("wet", (nir - sw) / (nir + sw + 1e-3))                  # moisture; burned and bare ground are low
        add("haze", blue - red)                                     # smoke scatters blue
        add("dry", (sw - blue) / (sw + blue + 1e-3))                # bare soil
        add("d11_13", X["C11"] - X["C13"])
        add("d16_13", X["C16"] - X["C13"])
    return pd.DataFrame(f).astype("float32").add_prefix("n_")


def left(y, s, keep=KEEP):
    """Share of the false ones left when that share of the real ones is kept."""
    return float((s[y == 0] >= np.quantile(s[y == 1], 1 - keep, method="lower")).mean())


def judge(got, looks, oof):
    import lightgbm as lgb
    from sklearn.metrics import roc_auc_score
    import s4_3_baseline as B
    from s4_6_looks import NOT_INPUTS
    A = pd.read_csv(FOLDER / "list.csv")
    P = [np.load(f) for f in sorted(Path(got).glob("**/*.npz"))]
    order = np.argsort(np.concatenate([p["idx"] for p in P]))
    assert len(order) == len(A)
    X = {b: np.concatenate([p[b] for p in P])[order] for b in BANDS[:-1]}
    new = numbers(X, A.sza.values)
    cols = [c for c in pd.read_parquet(sorted(Path(looks).glob("*.parquet"))[0]).columns if c not in NOT_INPUTS and not c.startswith("x_")]
    D = first_looks(looks, [*KEY, "event", "kind", "arg", *cols])
    o = pd.read_parquet(oof).assign(date=lambda d: d.date.astype(str), ts=lambda d: d.start)[[*KEY, "score"]]
    M = A[[*KEY, "real"]].merge(D[[*KEY, *cols]], on=KEY, how="left", validate="one_to_one").merge(o, on=KEY, how="left", validate="one_to_one")
    assert M.score.notna().all() and len(cols) == 122, len(cols)
    p = np.clip(M.score.values, 1e-6, 1 - 1e-6)
    old = M[cols].astype("float32").assign(r01=np.log(p / (1 - p)))
    y = M.real.values
    part, k = B.day_parts(M.date, PARTS)
    g = M.date.map(part).values

    def answers(Z):
        s = np.zeros(len(y))
        for i in range(k):
            for seed in range(SEEDS):
                m = lgb.train({**PARAMS, "seed": seed}, lgb.Dataset(Z[g != i], y[g != i]), TREES)
                s[g == i] += m.predict(Z[g == i], raw_score=True) / SEEDS
        return s
    sets = {"without": old, "with": pd.concat([old, new], axis=1)}
    S = {"R01 alone": p, **{n: answers(z) for n, z in sets.items()}}
    days = {d: np.nonzero(M.date.values == d)[0] for d in M.date.unique()}
    names, rng, boot = list(days), np.random.default_rng(0), []
    for _ in range(2000):
        i = np.concatenate([days[names[j]] for j in rng.integers(0, len(names), len(names))])
        boot.append(1 - left(y[i], S["with"][i]) / left(y[i], S["without"][i]))
    fewer = 1 - left(y, S["with"]) / left(y, S["without"])
    lo, hi = np.percentile(boot, [2.5, 97.5])
    rep = {"alerts": len(y), "real": int(y.sum()), "days": len(days), "groups": k, "inputs_without": old.shape[1], "inputs_new": new.shape[1],
           "auc": {n: round(float(roc_auc_score(y, s)), 4) for n, s in S.items()},
           "false_left_keeping_90": {n: round(left(y, s), 4) for n, s in S.items()},
           "fewer_false": round(fewer, 4), "interval_95": [round(float(lo), 4), round(float(hi), 4)],
           "verdict": "worth it" if fewer >= .20 and lo > 0 else "not worth it" if fewer < .10 else "in between: the owner chooses"}
    # looked at afterwards, decides nothing
    after = {}
    for n, m in (("fine daylight bands only", [c for c in new if c[2:5] in FINE or c[2:].split("_")[0] in ("green", "wet", "haze", "dry")]),
                 ("infrared bands only", [c for c in new if c[2:5] in HEAT or c.startswith(("n_d11", "n_d16"))])):
        s = answers(pd.concat([old, new[m]], axis=1))
        after[n] = {"inputs": len(m), "auc": round(float(roc_auc_score(y, s)), 4), "fewer_false": round(1 - left(y, s) / left(y, S["without"]), 4)}
    s = answers(new)
    after["new numbers alone"] = {"auc": round(float(roc_auc_score(y, s)), 4), "false_left_keeping_90": round(left(y, s), 4)}
    one = {c: max(a := roc_auc_score(y, new[c].fillna(new[c].median())), 1 - a) for c in new}
    after["best single new numbers"] = {c: round(float(v), 3) for c, v in sorted(one.items(), key=lambda t: -t[1])[:10]}
    rep["afterwards"] = after
    (FOLDER / "result.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["list", "run", "judge"])
    for n in ("looks", "oof", "out", "got"):
        ap.add_argument(f"--{n}", default="")
    ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--parts", type=int, default=12)
    a = ap.parse_args()
    {"list": lambda: make_list(a.looks, a.oof), "run": lambda: run(a.part, a.parts, a.out), "judge": lambda: judge(a.got, a.looks, a.oof)}[a.what]()
