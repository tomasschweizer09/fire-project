"""Stage 3.5: train the candidates for model v3 and score them on every image of the development days.

Training data: stage 2 tables (VIIRS hours, 2019-2023) plus the new-hour tables of step 3.4. The recipe is E13's
(LightGBM, non-fire weight x 0.1, max_delta_step 2) unless the experiment says otherwise. At most 12 experiments in
total (research/13_stage3_plan.md); the list below is round 1, written before any development score was seen.

Output (results folder `--out`): <exp>.lgb.txt, train_report.json (inputs, importance, F1 at the VIIRS passes of the
validation set, for comparison with stage 2). stage2/dev_v3/<date>_<k>.parquet: the candidate pixels of the all-day
files with one score per experiment (rows where no score is above -2 and NOAA sees nothing are dropped).

Run:  python -X utf8 pipeline/s3_5_train.py --exps V01,V02 --out folder [--smoke]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import features2, features3  # noqa: E402
from fires import modeling2 as M  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

S2 = DATA / "stage2"
E13_FEATS = features2.GROUPS["base"] + features2.GROUPS["time"] + features2.GROUPS["bands"] + features2.GROUPS["context"]
SUN, NORMAL, STATIC = (features3.GROUPS[g] for g in ("sun", "normal", "static"))
# name: (what changes, data kinds, extra inputs, options)
EXPS = {
    "V01": ("E13 recipe + Terra passes", ("viirs", "terra"), [], {}),
    "V02": ("V01 + images from unlabelled hours", ("viirs", "terra", "off"), [], {}),
    "V03": ("V02 + normal for this hour", ("viirs", "terra", "off"), NORMAL, {}),
    "V04": ("V02 + sun position (solar hour, rising / setting, glint)", ("viirs", "terra", "off"), SUN, {}),
    "V05": ("V02 + known static hot spots", ("viirs", "terra", "off"), STATIC, {}),
    "V06": ("V02 + all three input groups", ("viirs", "terra", "off"), NORMAL + SUN + STATIC, {}),
    "V07": ("V06, non-fire rows at full weight", ("viirs", "terra", "off"), NORMAL + SUN + STATIC, {"neg_weight": 1.0}),
    "V08": ("V06, bigger model: 800 trees, 127 leaves", ("viirs", "terra", "off"), NORMAL + SUN + STATIC,
            {"params": {"n_rounds": 800, "num_leaves": 127}}),
    # round 2 (2026-12-18, after round 1's comparison: V08 best; unlabelled-hour images gave the biggest single drop)
    "V09": ("V08 + 600 more images from unlabelled hours", ("viirs", "terra", "off", "off2"), NORMAL + SUN + STATIC,
            {"params": {"n_rounds": 800, "num_leaves": 127}}),
    "V10": ("V09, non-fire rows weighted x 0.3", ("viirs", "terra", "off", "off2"), NORMAL + SUN + STATIC,
            {"params": {"n_rounds": 800, "num_leaves": 127}, "neg_weight": 0.3}),
    # Stage 3.8 (2026-12-19, owner-approved fix of v3's blind hours): unlabelled-hour images now carry fires
    # (NOAA strict confirmed by VIIRS/MODIS within 12 h; tables_s3c, pipeline/s3_4_tables.py --off_pos)
    "W01": ("V09 with fires in the unlabelled-hour images", ("viirs", "terra", "off", "off2"), NORMAL + SUN + STATIC,
            {"params": {"n_rounds": 800, "num_leaves": 127}, "off_dir": "tables_s3c"}),
    "W02": ("W01 without the sun-position inputs (solar hour, rising / setting, glint)", ("viirs", "terra", "off", "off2"),
            NORMAL + STATIC, {"params": {"n_rounds": 800, "num_leaves": 127}, "off_dir": "tables_s3c"}),
    "W03": ("W02 without the normal-for-this-hour inputs", ("viirs", "terra", "off", "off2"),
            STATIC, {"params": {"n_rounds": 800, "num_leaves": 127}, "off_dir": "tables_s3c"}),
}
# 2026-12-31, owner-approved (research/18_next_steps.md, section 5): W02 with one kind of wrong label corrected, and both with other seeds
_O = EXPS["W02"][3]
for _s in (1, 2):
    EXPS[f"W02s{_s}"] = (f"W02 with seed {_s}", *EXPS["W02"][1:3], {**_O, "seed": _s})
for _s in (0, 1, 2):
    EXPS["W04" + (f"s{_s}" if _s else "")] = (f"W02, stand-alone 'no fire' pixels with NOAA's strict code at the VIIRS passes taught as fire, seed {_s}",
                                             *EXPS["W02"][1:3], {**_O, "seed": _s, "noaa_fix": True})
BASE = {"max_delta_step": 2.0}
KEEP = ["pass_id", "label", "w", "cand"]


def load_rows(paths, rest_frac, groups, feats, keep):
    """paths: list of (pass_id, file, time, kind). Adds the v3 inputs per image; thins easy non-fire rows."""
    paths = sorted(paths, key=lambda p: (p[2].month, p[2].hour))      # neighbours share the same "normal" maps
    parts = []
    need = list(dict.fromkeys(keep + ["row", "col", "lat", "lon"] + E13_FEATS))
    for i, (pid, path, t, kind) in enumerate(paths):
        d = pd.read_parquet(path, columns=need)
        if kind == "viirs" and rest_frac < 1 and M.CORR_MASK[0] <= str(t) < M.CORR_MASK[1]:
            w, s, e, n = M.CORR_MASK_BOX
            d = d[~(d.lon.between(w, e) & d.lat.between(s, n))]
        if rest_frac < 1:
            k = d.cand.values | (np.random.default_rng([0, i]).random(len(d)) < rest_frac)
            d = d[k].copy()
            d["w"] = np.where(d.cand, d.w, d.w / rest_frac).astype("float32")
        if not len(d):
            continue
        d = features3.add(d, t, groups)
        out = d[list(dict.fromkeys(keep + feats))].assign(kind=kind, t_med=t)
        for c in feats:
            out[c] = out[c].astype("float32")
        parts.append(out)
        if i % 200 == 0:
            print("  loaded", i, "of", len(paths), flush=True)
    df = pd.concat(parts, ignore_index=True)
    df["pass_id"], df["kind"] = df.pass_id.astype("category"), df.kind.astype("category")
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exps", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rest_frac", type=float, default=0.3)
    ap.add_argument("--skip_dev", action="store_true", help="train and save models only (score in separate runs)")
    ap.add_argument("--smoke", type=int, help="only this many passes per kind and 1 all-day file (laptop test)")
    a = ap.parse_args()
    exps = a.exps.split(",")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    clock = M.timer()
    groups = [g for g, f in features3.GROUPS.items() if any(set(f) & set(EXPS[e][2]) for e in exps)]
    feats = E13_FEATS + [f for g in groups for f in features3.GROUPS[g]]

    S = M.selected()
    vi = [(r.pass_id, S2 / "tables" / f"{r.pass_id}.parquet", r.t_med, "viirs") for r in S[S.split == "train"].itertuples()]
    N = pd.read_csv(RESULTS / "stage3" / "train_images.csv", parse_dates=["t_med"])
    if any("off2" in EXPS[e][1] for e in exps):
        N = pd.concat([N, pd.read_csv(RESULTS / "stage3" / "train_images_r2.csv", parse_dates=["t_med"])])
    off_dir = {EXPS[e][3].get("off_dir", "tables_s3") for e in exps}
    assert len(off_dir) == 1, "one folder of unlabelled-hour tables per run"
    off_dir = off_dir.pop()
    ne = [(r.pass_id, S2 / (off_dir if r.kind.startswith("off") else "tables_s3") / f"{r.pass_id}.parquet", r.t_med, r.kind)
          for r in N.itertuples()]
    va = [(r.pass_id, S2 / "tables" / f"{r.pass_id}.parquet", r.t_med, "viirs") for r in S[S.split == "val"].itertuples()]
    vi, ne, va = ([p for p in x if p[1].exists()][:a.smoke] for x in (vi, ne, va))
    if a.skip_dev:
        va = []
    fix = any(EXPS[e][3].get("noaa_fix") for e in exps)
    tr = load_rows(vi + ne, a.rest_frac, groups, feats, KEEP + (["label_near", "fdc_fire"] if fix else []))
    if fix:
        tr["noaa_alone"] = (tr.kind == "viirs") & (tr.label == 0) & (tr.label_near == 0) & (tr.fdc_fire > 3.5)
        assert "fdc_fire" not in feats and "label_near" not in feats
        tr = tr.drop(columns=["label_near", "fdc_fire"])
        print(f"'no fire' pixels to teach as fire: {int(tr.noaa_alone.sum()):,}", flush=True)
    print(f"train {len(tr):,} rows, passes {tr.groupby('kind', observed=True).pass_id.nunique().to_dict()}, fire pixels "
          f"{tr.groupby('kind', observed=True).label.sum().to_dict()} ({clock()} s)", flush=True)

    models, rep = {}, {"exps": {}, "train_passes": {k: int(v) for k, v in tr.groupby("kind", observed=True).pass_id.nunique().items()}}
    for e in exps:
        what, kinds, extra, opt = EXPS[e]
        t = M.timer()
        f = E13_FEATS + extra
        d = tr[tr.kind.isin(kinds)]
        if opt.get("noaa_fix"):
            d = d.assign(label=np.where(d.noaa_alone, 1, d.label).astype("uint8"))
        m = M.lgb_train(d, f, {**BASE, **opt.get("params", {})}, opt.get("neg_weight", 0.1), seed=opt.get("seed", 0))
        m.save_model(str(out / f"{e}.lgb.txt"))
        imp = m.feature_importance("gain")
        models[e] = (m, f)
        rep["exps"][e] = {"what": what, "rows": len(d), "fire_rows": int(d.label.sum()), "seconds": t(),
                          "importance": {k: round(float(v / imp.sum()), 4) for k, v in sorted(zip(f, imp), key=lambda x: -x[1])[:12]}}
        print(e, what, rep["exps"][e], flush=True)
    del tr

    (out / "train_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    if a.skip_dev:
        print("models saved; scoring left to --score_only runs", clock(), "s")
        return
    va = load_rows(va, 1.0, groups, feats, ["pass_id", "row", "col", "label", "label_near", "w", "cluster", "cluster_frp", "day"])
    for e, (m, f) in models.items():
        s, thr, _, _ = M.honest_val(va, m.predict(va[f].values, raw_score=True))
        rep["exps"][e]["viirs_hours_val"] = {"threshold": thr, **{k: {q: round(float(x), 4) for q, x in v.items()} for k, v in s.items()}}
        print(e, "F1 at VIIRS hours", rep["exps"][e]["viirs_hours_val"]["all"]["f1"], flush=True)
    (out / "train_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    del va

    score_days(models, groups, sorted((S2 / "allday").glob("*.parquet"))[:1 if a.smoke else None], clock)


def score_days(models, groups, files, clock, dst=S2 / "dev_v3", skip=()):
    """Scores every candidate pixel of the given all-day files with every model; skips file names in `skip`."""
    dst.mkdir(exist_ok=True)
    files = [p for p in files if p.name not in skip]
    for i, p in enumerate(files, 1):
        d = pd.read_parquet(p)
        parts = []
        for scan, g in d.groupby("scan", sort=True):
            g = features3.add(g, pd.Timestamp(scan) + pd.Timedelta(minutes=7), groups)
            o = g[["scan", "row", "col", "lat", "lon", "fdc_fire", "E13"]].copy()
            for e, (m, f) in models.items():
                o[e] = m.predict(g[f].values.astype("float32"), raw_score=True).astype("float32")
            parts.append(o[(o[[*models, "E13"]] > -2).any(axis=1) | (o.fdc_fire > 0)])
        pd.concat(parts, ignore_index=True).to_parquet(dst / p.name, index=False)
        if i % 20 == 1:
            print(f"scored {i} / {len(files)} files ({clock()} s)", flush=True)
    print("done", clock(), "s")


def main_score():
    """Score only: models from --models_dir (a cut-off training run), files not yet scored by an attached run."""
    import glob
    import lightgbm as lgb
    ap = argparse.ArgumentParser()
    ap.add_argument("--score_only", action="store_true")
    ap.add_argument("--exps", required=True)
    ap.add_argument("--models_dir", required=True)
    ap.add_argument("--batch", default="0/1")
    ap.add_argument("--dst", default="dev_v3", help="output folder in stage2 (round 2: dev_v3b, so names don't clash)")
    a = ap.parse_args()
    models = {}
    for e in a.exps.split(","):
        m = lgb.Booster(model_file=glob.glob(f"{a.models_dir}/**/{e}.lgb.txt", recursive=True)[0])
        models[e] = (m, m.feature_name())
    feats = {f for _, f in models.values() for f in f}
    groups = [g for g, f in features3.GROUPS.items() if feats & set(f)]
    done = {Path(p).name for p in glob.glob(f"/kaggle/input/**/{a.dst}/*.parquet", recursive=True)}
    files = [p for p in sorted((S2 / "allday").glob("*.parquet")) if p.name not in done]
    k, n = (int(v) for v in a.batch.split("/"))
    print(f"{len(done)} files already scored, {len(files)} to do, this run takes {len(files[k::n])}", flush=True)
    score_days(models, groups, files[k::n], M.timer(), S2 / a.dst)
    print("done")


if __name__ == "__main__":
    main_score() if "--score_only" in sys.argv else main()
