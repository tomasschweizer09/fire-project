"""Stage 2.5b / 2.6: score saved models on EVERY pixel of each image (no sampling), from the cubes.

Why: the weighted tables over-estimate a trained model's precision by ~0.02 (round 2, Q1), because its false
alarms fall on sampled pixels. Here every observed pixel of a pass is scored. A pixel is written to the output if
it could matter for any threshold at or above the floors below: it is near a VIIRS fire (5x5), a NOAA alarm, or
any model's score is >= its floor. Each written row has weight w = 1, so src/fires/scoring2.Scorer gives exact
whole-image precision, recall and per-fire detection for every threshold >= the floor. Pixels not written score
below every floor and can't alarm there.

Same labels and inputs as the tables (pipeline/s2_4_tables.py build_table): same `use` mask, label, label_near,
clusters. Random forests are run only on pixels whose anomaly a = max(t7_anom, d_anom, dd_10_anom) >= RF_MIN_A
(or near a fire / NOAA alarm), to save time; elsewhere their score is set to 0. Round 3b checks on validation
that no forest alarm is lost by this (README, round 3b: 0 alarms lost at RF_MIN_A = 0.5).

Models (--models, comma list of name=kind:path):
  lgb:<file.lgb.txt>   LightGBM, raw score (log-odds), inputs = the model's own feature names
  rf:<file.joblib>     random forest on E05's inputs (R05 family), probability
  v1:<file.joblib>     model v1 recipe (B04): forest on base inputs at night, max with NOAA strict; NOAA strict by day

The test split is locked: --split test or corrientes only runs if results/model_v2/test_plan.md exists and
results/model_v2/test_openings.md has an entry for this opening (pass --opening "<text that is in that file>").

Run:  uv run python -X utf8 pipeline/s2_6_whole_image.py --split val --models E12=lgb:path,B04=v1:path [--workers 2]
Output: C:\\fires-data\\stage2\\whole\\<split>\\<pass_id>.parquet (resumable), then score with --score.
"""
import argparse
import json
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import binary_dilation, label as nd_label, maximum_filter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import features2, goes, labels2  # noqa: E402
from fires import modeling2 as M  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

S2 = DATA / "stage2"
FLOOR = {"lgb": -3.0, "rf": 0.02, "v1": 0.02}   # lgb raw -3 = probability 0.047
RF_MIN_A = 0.5   # checked 2026-12-14 on validation tables: B04's weakest night alarm has a = 0.99 K;
                 # 2.0 would have lost 2.4% of its alarms, 0.5 loses none (forest runs on 38% of night pixels)
NEW = features2.GROUPS["base"] + features2.GROUPS["time"] + features2.GROUPS["bands"] + features2.GROUPS["context"]
_c = {}


def parse_models(spec):
    out = []
    for item in spec.split(","):
        name, rest = item.split("=", 1)
        kind, path = rest.split(":", 1)   # path may contain a drive letter (C:/...): split at the first ":" only
        out.append((name, kind, path))
    return out


def _setup(models):
    if "models" in _c:   # set last, so a failed setup is retried, not half-used
        return
    gz = np.load(S2 / "grid.npz")
    _c["grid"] = goes.Grid.from_saved(*gz["proj"], gz["x"], gz["y"])
    _c["win"] = (tuple(int(v) for v in gz["rows"]), tuple(int(v) for v in gz["cols"]))
    _c["lat"], _c["lon"] = gz["lat"], gz["lon"]
    _c["keep"] = np.load(S2 / "keep_mask.npz")["keep"]
    _c["P"] = pd.read_parquet(S2 / "passes.parquet").set_index("pass_id")
    loaded = []
    for name, kind, path in models:
        if kind == "lgb":
            import lightgbm as lgb
            m = lgb.Booster(model_file=path)
            loaded.append((name, kind, m, m.feature_name()))
        else:
            import joblib
            m = joblib.load(path)
            m.set_params(n_jobs=1)
            loaded.append((name, kind, m, NEW if kind == "rf" else features2.GROUPS["base"]))
    _c["models"] = loaded


def score_pass(pid, pts, models, out_dir):
    _setup(models)
    lat, lon, keep = _c["lat"], _c["lon"], _c["keep"]
    p = _c["P"].loc[pid]
    meta = json.loads((S2 / "cubes" / f"{pid}.json").read_text())
    z = dict(np.load(S2 / "cubes" / f"{pid}.npz"))
    lab = labels2.pass_labels(pts, p, _c["grid"], _c["win"], lat, lon, keep, meta["scan_start"])
    obs_t = pd.Timestamp(meta["scan_start"]) + pd.Timedelta(minutes=7)
    sza = goes.solar_zenith(np.nan_to_num(lat), np.nan_to_num(lon), obs_t.to_pydatetime())
    f, valid = features2.compute(z, sza, keep)
    # labels exactly as in s2_4_tables.build_table
    label = lab["label"]
    ign = binary_dilation(lab["ignore"], np.ones((3, 3), bool)) & (label == 0)
    use = lab["observed"] & valid & ~ign
    label = label * use
    near = maximum_filter(label, size=3)
    near2 = maximum_filter(label, size=5) > 0
    cl, _ = nd_label(binary_dilation(label > 0, np.ones((3, 3), bool)), structure=np.ones((3, 3)))
    cl = np.where(label > 0, cl, 0)
    cl_frp = np.bincount(cl.ravel(), weights=lab["frp_viirs"].ravel())
    a = np.maximum(np.maximum(f["t7_anom"], f["d_anom"]), f["dd_10_anom"])
    noaa = f["fdc_fire"]
    keep_px = use & (near2 | (noaa > 0))
    rr, cc = np.nonzero(use)
    scores = {}
    for name, kind, m, feats in _c["models"]:
        s = np.zeros(len(rr), "float32")
        if kind == "lgb":
            X = np.stack([f[k][rr, cc] for k in feats], -1)
            s = m.predict(X, raw_score=True).astype("float32")
        else:
            todo = (a[rr, cc] >= RF_MIN_A) | keep_px[rr, cc]
            if kind == "v1":
                todo &= sza[rr, cc] >= 90
            if todo.any():
                X = np.stack([f[k][rr[todo], cc[todo]] for k in feats], -1)
                s[todo] = m.predict_proba(X)[:, 1]
            if kind == "v1":   # model v1 recipe: NOAA strict by day, max(forest, NOAA strict) at night
                ns = (noaa[rr, cc] >= 4).astype("float32")
                s = np.where(sza[rr, cc] >= 90, np.maximum(s, ns), ns)
        scores[name] = s
        keep_px[rr, cc] |= s >= FLOOR[kind]
    k = keep_px[rr, cc]
    r2, c2 = rr[k], cc[k]
    d = {"pass_id": pid, "row": r2.astype("int16"), "col": c2.astype("int16"), "lat": lat[r2, c2], "lon": lon[r2, c2],
         "label": label[r2, c2].astype("uint8"), "label_near": near[r2, c2].astype("uint8"),
         "cluster": np.where(cl[r2, c2] > 0, cl[r2, c2], -1).astype("int32"),
         "cluster_frp": cl_frp[cl[r2, c2]].astype("float32"), "w": np.float32(1.0), "day": bool(p.day),
         "fdc_fire": noaa[r2, c2], "a": a[r2, c2], "sza": sza[r2, c2]}
    for name, s in scores.items():
        d[name] = s[k]
    pd.DataFrame(d).to_parquet(out_dir / f"{pid}.parquet", index=False)
    return {"use_px": int(use.sum()), "rows": int(k.sum()), "fire_px": int(label.sum())}


def work(pid, pts, models, out_dir):
    t0 = time.time()
    try:
        info = {"status": "ok", **score_pass(pid, pts, models, out_dir)}
    except Exception as e:
        info = {"status": f"error: {e!r}", "trace": traceback.format_exc(limit=4)}
    info.update(pass_id=pid, seconds=round(time.time() - t0, 1))
    return info


def check_unlocked(split, opening):
    if split not in ("test", "corrientes"):
        return
    plan, log = RESULTS / "model_v2" / "test_plan.md", RESULTS / "model_v2" / "test_openings.md"
    if not plan.exists() or not log.exists() or not opening or opening not in log.read_text(encoding="utf-8"):
        sys.exit("test is locked: commit test_plan.md and log this opening in test_openings.md first (--opening)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True)
    ap.add_argument("--models", required=True)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--max_passes", type=int)
    ap.add_argument("--opening", default="")
    ap.add_argument("--tag", default="", help="output folder name (default: the split)")
    a = ap.parse_args()
    check_unlocked(a.split, a.opening)
    models = parse_models(a.models)
    out_dir = S2 / "whole" / (a.tag or a.split)
    out_dir.mkdir(parents=True, exist_ok=True)
    S = M.selected()
    ids = [p for p in S[S.split == a.split].pass_id if (S2 / "tables" / f"{p}.parquet").exists()][:a.max_passes]
    todo = [p for p in ids if not (out_dir / f"{p}.parquet").exists()]
    print(f"{len(ids)} passes, {len(todo)} to score; models {[m[0] for m in models]}", flush=True)
    pts = pd.read_parquet(S2 / "viirs_points.parquet", filters=[("pass_id", "in", todo)]) if todo else None
    groups = {k: g for k, g in pts.groupby("pass_id", observed=True)} if todo else {}
    empty = pts.iloc[:0] if todo else None
    log = open(out_dir / "log.jsonl", "a", encoding="utf-8")
    with ProcessPoolExecutor(a.workers) as ex:
        futs = [ex.submit(work, p, groups.get(p, empty), models, out_dir) for p in todo]
        for i, fu in enumerate(as_completed(futs), 1):
            info = fu.result()
            log.write(json.dumps(info) + "\n")
            log.flush()
            print(f"[{i}/{len(todo)}] {info['pass_id']} {info['status']} rows {info.get('rows')} "
                  f"({info['seconds']} s)", flush=True)


if __name__ == "__main__":
    main()
