"""Stage 2.5: experiments for model v2, scored on validation only (rules: prompts/stage2_model_prompt.md).

Each experiment trains on the train split and is scored on the validation split with a cross-fitted threshold
(src/fires/modeling2.honest_val). Results are appended to results/model_v2/experiments.csv (failures stay).
Rows ending in "dn" use separate day and night thresholds (same model). Hybrids (H..) take day scores from one
experiment and night scores from another, run earlier in the same job.

Run:  uv run python -X utf8 pipeline/s2_5_experiments.py --exp E01 E02 ...   (or --list)
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fires import modeling2 as M  # noqa: E402
from fires.config import RESULTS  # noqa: E402
from fires.features2 import ALL, GROUPS  # noqa: E402
from fires.scoring2 import Scorer, bootstrap_diff  # noqa: E402

OUT = RESULTS / "model_v2"
G = GROUPS
B = G["base"]
NEW = B + G["time"] + G["bands"] + G["context"]   # E05's inputs
RF_ROWS = 1_500_000                               # rows the random forest trains on (model v1 recipe)

# id: (description, kind, features, options)
EXPS = {
    "B01": ("NOAA FDC, strict codes (10/11/30/31)", "noaa_strict", [], {}),
    "B02": ("NOAA FDC, all fire codes (10-15, 30-35)", "noaa_all", [], {}),
    "B03": ("Threshold rule on d_anom", "rule", ["d_anom"], {}),
    "B04": ("Model v1 recipe: random forest on base features, NOAA strict by day", "v1", B, {}),
    "E01": ("LightGBM, base features", "lgb", B, {}),
    "E02": ("LightGBM, base + time", "lgb", B + G["time"], {}),
    "E03": ("LightGBM, base + bands", "lgb", B + G["bands"], {}),
    "E04": ("LightGBM, base + context", "lgb", B + G["context"], {}),
    "E05": ("LightGBM, base + time + bands + context", "lgb", NEW, {}),
    "E06": ("LightGBM, all groups incl. NOAA as input", "lgb", ALL, {}),
    "E07": ("E05 + NOAA as input", "lgb", NEW + G["noaa"], {}),
    # round 2 (2026-12-14): seeds, model type vs inputs, night fixes, hybrids
    "B04s1": ("B04 with seed 1 (training noise)", "v1", B, {"seed": 1}),
    "E05s1": ("E05 with seed 1 (training noise)", "lgb", NEW, {"seed": 1}),
    "E05s2": ("E05 with seed 2 (training noise)", "lgb", NEW, {"seed": 2}),
    "R05": ("Random forest on E05's inputs (same rows and settings as B04, no NOAA)", "rf", NEW, {}),
    "E08": ("E05, the 8 pixels around a fire left out of training (scoring counts them as correct alarms)",
            "lgb", NEW, {"drop_near": True}),
    "E09": ("E05 trained on the forest's 1.5 M rows (same rows as B04 / R05)", "lgb", NEW, {"sub": True}),
    "E10": ("E05, more regularised: 31 leaves, >= 500 rows per leaf, L2 10, 800 rounds", "lgb", NEW,
            {"params": {"num_leaves": 31, "min_data_in_leaf": 500, "lambda_l2": 10.0, "n_rounds": 800}}),
    "E11": ("Separate LightGBM models for day and night, E05's inputs and settings", "lgb_split", NEW, {}),
    "E12": ("E05 with non-fire rows weighted x 0.1", "lgb", NEW, {"neg_weight": 0.1}),
    # round 3 (2026-12-14): finalists with seeds 0-2; E13/E14 variants of E12 (judge round 2)
    "E12s1": ("E12 with seed 1", "lgb", NEW, {"neg_weight": 0.1, "seed": 1}),
    "E12s2": ("E12 with seed 2", "lgb", NEW, {"neg_weight": 0.1, "seed": 2}),
    "R05s1": ("R05 with seed 1", "rf", NEW, {"seed": 1}),
    "R05s2": ("R05 with seed 2", "rf", NEW, {"seed": 2}),
    "E13": ("E12 + max_delta_step 2 (caps each leaf's step)", "lgb", NEW,
            {"neg_weight": 0.1, "params": {"max_delta_step": 2.0}}),
    "E13s1": ("E13 with seed 1", "lgb", NEW, {"neg_weight": 0.1, "params": {"max_delta_step": 2.0}, "seed": 1}),
    "E13s2": ("E13 with seed 2", "lgb", NEW, {"neg_weight": 0.1, "params": {"max_delta_step": 2.0}, "seed": 2}),
    "E14": ("E12, the 8 pixels around a fire left out of training", "lgb", NEW, {"neg_weight": 0.1, "drop_near": True}),
    "E14s1": ("E14 with seed 1", "lgb", NEW, {"neg_weight": 0.1, "drop_near": True, "seed": 1}),
    "E14s2": ("E14 with seed 2", "lgb", NEW, {"neg_weight": 0.1, "drop_near": True, "seed": 2}),
    "H01": ("Hybrid: E05 by day, B04 (forest + NOAA strict) at night", "hybrid", [], {"day": "E05", "night": "B04"}),
    "H02": ("Hybrid: E05 by day, R05 (forest, new inputs) at night", "hybrid", [], {"day": "E05", "night": "R05"}),
}
NEEDS = sorted({f for e in EXPS.values() for f in e[2]} | {"fdc_fire", "sza", "d_anom"})
SLIM = ["pass_id", "row", "col", "label", "label_near", "w", "cluster", "cluster_frp", "day"]


def git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True).stdout.strip()
    except OSError:
        return ""


def lgb_fit_predict(tr, va, feats, opts, extra):
    t = tr
    if opts.get("drop_near"):
        t = t[~((t.label.values == 0) & (t.label_near.values == 1))]
    if opts.get("sub"):
        t = t.sample(n=min(len(t), RF_ROWS), weights=None, random_state=0)
    model = M.lgb_train(t, feats, opts.get("params"), opts.get("neg_weight", 1.0), seed=opts.get("seed", 0))
    imp = model.feature_importance("gain")
    extra["importance"] = {f: round(float(v / imp.sum()), 4) for f, v in sorted(zip(feats, imp), key=lambda x: -x[1])}
    extra.setdefault("models", []).append(model)
    return model.predict(va[feats].values, raw_score=True)   # log-odds: thresholds don't saturate near 1


def scores(kind, feats, opts, tr, va, cache):
    """Train (if needed) and return the validation score vector (higher = more fire) and extras."""
    extra = {}
    if kind == "noaa_strict":
        return (va.fdc_fire.values >= 4).astype(float), extra
    if kind == "noaa_all":
        return (va.fdc_fire.values > 0).astype(float), extra
    if kind == "rule":
        return va.d_anom.values.astype(float), extra
    if kind in ("v1", "rf"):
        from sklearn.ensemble import RandomForestClassifier
        seed = opts.get("seed", 0)
        sub = tr.sample(n=min(len(tr), RF_ROWS), weights=None, random_state=seed)
        rf = RandomForestClassifier(n_estimators=300, min_samples_leaf=5, n_jobs=4, random_state=seed)
        rf.fit(sub[feats].values, sub.label.values, sample_weight=sub.w.values)
        p = rf.predict_proba(va[feats].values)[:, 1]
        extra["rf"] = rf
        imp = rf.feature_importances_
        extra["importance"] = {f: round(float(v), 4) for f, v in sorted(zip(feats, imp), key=lambda x: -x[1])}
        if kind == "rf":
            return p, extra
        noaa = (va.fdc_fire.values >= 4).astype(float)
        night = va.sza.values >= 90
        return np.where(night, np.maximum(p, noaa), noaa), extra
    if kind == "lgb":
        return lgb_fit_predict(tr, va, feats, opts, extra), extra
    if kind == "lgb_split":
        s = np.zeros(len(va))
        dtr, dva = tr.day.values.astype(bool), va.day.values.astype(bool)
        for m_tr, m_va in ((dtr, dva), (~dtr, ~dva)):
            s[m_va] = lgb_fit_predict(tr[m_tr], va[m_va], feats, opts, extra)
        return s, extra
    if kind == "hybrid":
        for k in ("day", "night"):
            if opts[k] not in cache:
                raise ValueError(f"hybrid needs {opts[k]} earlier in the same run")
        return np.where(va.day.values.astype(bool), cache[opts["day"]], cache[opts["night"]]), extra
    raise ValueError(kind)


def ci(a, b, ctx, **kw):
    lo, hi = bootstrap_diff(a, 0.5, b, 0.5, ctx["days"], n=ctx["boot"], **kw)
    return f"[{lo:+.3f}, {hi:+.3f}]"


def record(eid, desc, feats, t_all, m, sc, secs, ctx, extra):
    """Write one row of experiments.csv (unless smoke test) and print it.
    All intervals use the cross-fitted yes/no alarms (Scorer at 0.5), so they match the scores in the row.
    seconds = training + threshold search + scoring of this row (dn rows: training + their own search)."""
    row = {"id": eid, "run": ctx["run"], "commit": ctx["commit"], "what": desc, "features": ",".join(feats),
           "threshold_all_val": json.dumps(t_all) if isinstance(t_all, dict) else t_all,
           "train_passes": ctx["n_tr"], "val_passes": ctx["n_va"], "seconds": secs}
    for part in ("all", "day", "night"):
        for k in ("precision", "recall", "f1", "fire_recall", "big_fire_recall"):
            row[f"{part}_{k}"] = round(float(m[part][k]), 4)
    row["f1_minus_noaa_strict_ci"] = ci(sc, ctx["noaa"], ctx)
    row["day_f1_minus_noaa_allcodes_ci"] = ci(sc, ctx["noaa_all"], ctx, part="day")
    row["big_fire_recall_minus_noaa_allcodes_ci"] = ci(sc, ctx["noaa_all"], ctx, metric="big_fire_recall")
    for ref in ("B04", "E05"):   # reference models of this run (test criterion 7; one change at a time)
        if ref in ctx["refs"] and eid not in (ref, ref + "dn"):
            r = ctx["refs"][ref]
            row[f"f1_minus_{ref.lower()}_ci"] = ci(sc, r, ctx)
            if ref == "B04":
                row["day_f1_minus_b04_ci"] = ci(sc, r, ctx, part="day")
                row["night_f1_minus_b04_ci"] = ci(sc, r, ctx, part="night")
    for sat, (mask, slim, noaa_sat, days_sat) in ctx["sats"].items():   # GOES-16 vs GOES-19 (criterion 6)
        s_sat = Scorer(slim, sc.s[mask])
        mm = s_sat.score(0.5)["all"]
        row[f"{sat}_f1"], row[f"{sat}_precision"], row[f"{sat}_recall"] = (
            round(float(mm[k]), 4) for k in ("f1", "precision", "recall"))
        lo, hi = bootstrap_diff(s_sat, 0.5, noaa_sat, 0.5, days_sat, n=ctx["boot"])
        row[f"{sat}_f1_minus_noaa_strict_ci"] = f"[{lo:+.3f}, {hi:+.3f}]"
    row["importance_top5"] = json.dumps(dict(list(extra.get("importance", {}).items())[:5]))
    print(f"{eid} {desc}: F1 all {row['all_f1']} day {row['day_f1']} night {row['night_f1']} "
          f"P {row['all_precision']} R {row['all_recall']} fires {row['all_fire_recall']} "
          f"big {row['all_big_fire_recall']} G19 F1 {row.get('G19_f1')} | vs NOAA strict "
          f"{row['f1_minus_noaa_strict_ci']} day vs NOAA all {row['day_f1_minus_noaa_allcodes_ci']} "
          f"vs B04 {row.get('f1_minus_b04_ci', '-')} (night {row.get('night_f1_minus_b04_ci', '-')}) "
          f"vs E05 {row.get('f1_minus_e05_ci', '-')} ({secs} s)", flush=True)
    if not ctx["dry"]:
        path = OUT / "experiments.csv"
        old = pd.read_csv(path) if path.exists() else pd.DataFrame()
        pd.concat([old, pd.DataFrame([row])], ignore_index=True).to_csv(path, index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", nargs="*", default=[])
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--rest_frac", type=float, default=0.3)
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--run", default="", help="label for the run column of experiments.csv, e.g. r1")
    ap.add_argument("--max_passes", type=int, default=None, help="smoke test: only this many passes, nothing saved")
    a = ap.parse_args()
    if a.list:
        for k, v in EXPS.items():
            print(k, v[0])
        return
    dry = a.max_passes is not None
    OUT.mkdir(parents=True, exist_ok=True)
    clock = M.timer()
    tr = M.load("train", NEEDS, rest_frac=a.rest_frac, max_passes=a.max_passes)
    va = M.load("val", NEEDS, max_passes=a.max_passes)
    commit = git_commit()
    print(f"commit {commit}; loaded train {len(tr):,} rows / {tr.pass_id.nunique()} passes, val {len(va):,} rows / "
          f"{va.pass_id.nunique()} passes, fire px train {int(tr.label.sum())}, val {int(va.label.sum())} "
          f"({clock()} s)", flush=True)

    def day_labels(df, sc):
        return pd.to_datetime(df.groupby("pass_id", observed=True).t_med.first()
                              .reindex(sc.pass_names)).dt.strftime("%Y-%m-%d").values

    noaa = Scorer(va, (va.fdc_fire.values >= 4).astype(float))
    noaa_all = Scorer(va, (va.fdc_fire.values > 0).astype(float))
    sats = {}
    for sat in ("G16", "G19"):
        mask = (va.goes == sat).values
        if mask.sum() == 0:
            continue
        slim = va.loc[mask, SLIM + ["t_med"]].copy()
        slim["pass_id"] = slim.pass_id.cat.remove_unused_categories()
        ns = Scorer(slim, (va.fdc_fire.values[mask] >= 4).astype(float))
        sats[sat] = (mask, slim, ns, day_labels(slim, ns))
        print(f"{sat}: {slim.pass_id.nunique()} validation passes", flush=True)
    ctx = {"run": a.run, "commit": commit, "n_tr": tr.pass_id.nunique(), "n_va": va.pass_id.nunique(),
           "noaa": noaa, "noaa_all": noaa_all, "days": day_labels(va, noaa), "boot": a.boot, "dry": dry,
           "refs": {}, "sats": sats}
    pred_dir = OUT / "preds"   # validation scores per experiment (gitignored), for later comparisons
    if not dry:
        pred_dir.mkdir(exist_ok=True)
        va[["pass_id", "row", "col", "label", "day"]].astype({"pass_id": str}).to_parquet(pred_dir / "index.parquet")
    cache = {}
    for eid in a.exp:
        desc, kind, feats, opts = EXPS[eid]
        c = M.timer()
        s, extra = scores(kind, feats, opts, tr, va, cache)
        cache[eid] = s
        t_train = c()
        scs = None
        if kind != "hybrid":
            m, t_all, sc, scs = M.honest_val(va, s, fixed=0.5 if kind.startswith("noaa") else None)
            record(eid, desc, feats, t_all, m, sc, c(), ctx, extra)
            if eid in ("B04", "E05"):
                ctx["refs"][eid] = sc
        if kind in ("lgb", "rf", "lgb_split", "hybrid"):   # separate day and night thresholds, no retraining
            c2 = M.timer()
            m2, t2, sc2, _ = M.honest_val(va, s, day_night=True, scorers=scs)
            rid = eid if kind == "hybrid" else eid + "dn"
            record(rid, desc + "; separate day / night thresholds", feats, t2, m2, sc2, round(t_train + c2(), 1),
                   ctx, extra)
        if not dry:
            np.save(pred_dir / f"{eid}.npy", np.asarray(s, "float32"))
            if "rf" in extra:   # forests are saved too (round 3: needed for whole-image scoring)
                import joblib
                joblib.dump(extra.pop("rf"), OUT / f"{eid}.rf.joblib", compress=3)
            for i, mod in enumerate(extra.get("models", [])):
                mod.save_model(str(OUT / f"{eid}{'' if i == 0 else f'_{i}'}.lgb.txt"))


if __name__ == "__main__":
    main()
