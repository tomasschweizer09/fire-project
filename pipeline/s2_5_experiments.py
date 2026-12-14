"""Stage 2.5: experiments for model v2, scored on validation only (rules: prompts/stage2_model_prompt.md).

Each experiment trains on the train split and is scored on the validation split with a cross-fitted threshold
(src/fires/modeling2.honest_val). Results are appended to results/model_v2/experiments.csv (failures stay).

Run:  uv run python -X utf8 pipeline/s2_5_experiments.py --exp E01 E02 ...   (or --list)
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import modeling2 as M  # noqa: E402
from fires.config import RESULTS  # noqa: E402
from fires.features2 import ALL, GROUPS  # noqa: E402
from fires.scoring2 import Scorer, bootstrap_diff  # noqa: E402

OUT = RESULTS / "model_v2"
G = GROUPS
B = G["base"]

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
    "E05": ("LightGBM, base + time + bands + context", "lgb", B + G["time"] + G["bands"] + G["context"], {}),
    "E06": ("LightGBM, all groups incl. NOAA as input", "lgb", ALL, {}),
    "E07": ("E05 + NOAA as input", "lgb", B + G["time"] + G["bands"] + G["context"] + G["noaa"], {}),
}
NEEDS = sorted({f for e in EXPS.values() for f in e[2]} | {"fdc_fire", "sza", "d_anom"})


def scores(kind, feats, opts, tr, va):
    """Train (if needed) and return the validation score vector (higher = more fire) and extras."""
    extra = {}
    if kind == "noaa_strict":
        return (va.fdc_fire.values >= 4).astype(float), extra
    if kind == "noaa_all":
        return (va.fdc_fire.values > 0).astype(float), extra
    if kind == "rule":
        return va.d_anom.values.astype(float), extra
    if kind == "v1":
        from sklearn.ensemble import RandomForestClassifier
        sub = tr.sample(n=min(len(tr), 1_500_000), weights=None, random_state=0)
        rf = RandomForestClassifier(n_estimators=300, min_samples_leaf=5, n_jobs=4, random_state=0)
        rf.fit(sub[feats].values, sub.label.values, sample_weight=sub.w.values)
        p = rf.predict_proba(va[feats].values)[:, 1]
        noaa = (va.fdc_fire.values >= 4).astype(float)
        night = va.sza.values >= 90
        return np.where(night, np.maximum(p, noaa), noaa), extra
    if kind == "lgb":
        model = M.lgb_train(tr, feats, opts.get("params"), opts.get("neg_weight", 1.0))
        imp = model.feature_importance("gain")
        extra["importance"] = {f: round(float(v / imp.sum()), 4) for f, v in sorted(zip(feats, imp), key=lambda x: -x[1])}
        extra["model"] = model
        return model.predict(va[feats].values), extra
    raise ValueError(kind)


def record(eid, desc, feats, t_all, m, sc, secs, ctx, extra):
    """Write one row of experiments.csv (unless smoke test) and print it."""
    row = {"id": eid, "run": ctx["run"], "what": desc, "features": ",".join(feats),
           "threshold_all_val": json.dumps(t_all) if isinstance(t_all, dict) else t_all,
           "train_passes": ctx["n_tr"], "val_passes": ctx["n_va"], "seconds": secs}
    for part in ("all", "day", "night"):
        for k in ("precision", "recall", "f1", "fire_recall", "big_fire_recall"):
            row[f"{part}_{k}"] = round(float(m[part][k]), 4)
    # intervals use the cross-fitted yes/no alarms (Scorer at 0.5), so they match the F1 reported above
    lo, hi = bootstrap_diff(sc, 0.5, ctx["noaa"], 0.5, ctx["days"], n=ctx["boot"])
    row["f1_minus_noaa_strict_ci"] = f"[{lo:+.3f}, {hi:+.3f}]"
    lo, hi = bootstrap_diff(sc, 0.5, ctx["noaa_all"], 0.5, ctx["days"], n=ctx["boot"], part="day")
    row["day_f1_minus_noaa_allcodes_ci"] = f"[{lo:+.3f}, {hi:+.3f}]"
    for ref in ("B04", "E01"):   # reference models of this run (criterion 7; one input group at a time)
        if ref in ctx["refs"] and eid not in (ref, ref + "dn"):
            lo, hi = bootstrap_diff(sc, 0.5, ctx["refs"][ref], 0.5, ctx["days"], n=ctx["boot"])
            row[f"f1_minus_{ref.lower()}_ci"] = f"[{lo:+.3f}, {hi:+.3f}]"
    row["importance_top5"] = json.dumps(dict(list(extra.get("importance", {}).items())[:5]))
    print(f"{eid} {desc}: F1 all {row['all_f1']} day {row['day_f1']} night {row['night_f1']} "
          f"P {row['all_precision']} R {row['all_recall']} fires {row['all_fire_recall']} "
          f"big {row['all_big_fire_recall']} | vs NOAA strict {row['f1_minus_noaa_strict_ci']} "
          f"day vs NOAA all {row['day_f1_minus_noaa_allcodes_ci']} vs B04 {row.get('f1_minus_b04_ci', '-')} "
          f"vs E01 {row.get('f1_minus_e01_ci', '-')} "
          f"({secs} s)", flush=True)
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
    print(f"loaded train {len(tr):,} rows / {tr.pass_id.nunique()} passes, val {len(va):,} rows / "
          f"{va.pass_id.nunique()} passes, fire px train {int(tr.label.sum())}, val {int(va.label.sum())} "
          f"({clock()} s)", flush=True)
    noaa = Scorer(va, (va.fdc_fire.values >= 4).astype(float))
    noaa_all = Scorer(va, (va.fdc_fire.values > 0).astype(float))
    days = pd.to_datetime(va.groupby("pass_id", observed=True).t_med.first()
                          .reindex(noaa.pass_names)).dt.strftime("%Y-%m-%d").values
    ctx = {"run": a.run, "n_tr": tr.pass_id.nunique(), "n_va": va.pass_id.nunique(), "noaa": noaa,
           "noaa_all": noaa_all, "days": days, "boot": a.boot, "dry": dry, "refs": {}}
    pred_dir = OUT / "preds"   # validation scores per experiment (gitignored), for later comparisons
    if not dry:
        pred_dir.mkdir(exist_ok=True)
        va[["pass_id", "row", "col", "label", "day"]].astype({"pass_id": str}).to_parquet(pred_dir / "index.parquet")
    for eid in a.exp:
        desc, kind, feats, opts = EXPS[eid]
        c = M.timer()
        s, extra = scores(kind, feats, opts, tr, va)
        t_train = c()
        m, t_all, sc, scs = M.honest_val(va, s, fixed=0.5 if kind.startswith("noaa") else None)
        record(eid, desc, feats, t_all, m, sc, c(), ctx, extra)
        if eid in ("B04", "E01"):
            ctx["refs"][eid] = sc
        if kind == "lgb":   # same model, separate day and night thresholds (no retraining)
            c2 = M.timer()
            m2, t2, sc2, _ = M.honest_val(va, s, day_night=True, scorers=scs)
            record(eid + "dn", desc + "; separate day / night thresholds", feats, t2, m2, sc2,
                   round(t_train + c2(), 1), ctx, extra)
        if not dry:
            np.save(pred_dir / f"{eid}.npy", np.asarray(s, "float32"))
            if "model" in extra:
                extra["model"].save_model(str(OUT / f"{eid}.lgb.txt"))


if __name__ == "__main__":
    main()
