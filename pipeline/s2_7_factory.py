"""Stage 2.7: the data factory. NOAA images -> pixel tables (and whole-image model scores), one pass at a time,
with no stored images. Runs on Kaggle (production) or the laptop (development); same code either way.

For each pass in the list:
  1. download its GOES "cube" from NOAA's public AWS buckets into a temporary folder (src/fires/cube.py, as in
     pipeline/s2_2_cubes.py);
  2. build its pixel table (pipeline/s2_4_tables.build_table, unchanged);
  3. optionally score every pixel with the given models (pipeline/s2_6_whole_image.score_pass, unchanged);
  4. delete the cube.
Optionally (--compare_dir) every new table is compared with a reference table of the same pass (the laptop-built
tables in the Kaggle dataset fires-tables-v2), and (--compare_whole_dir) every whole-image output with a
reference whole-image output.

Inputs (in FIRES_DATA_DIR/stage2): passes.parquet, viirs_points.parquet, grid.npz, keep_mask.npz. Pass list from
results/dataset_v2/passes_selected.csv. Locked passes (test, corrientes) are only scored with models if
results/model_v2/test_openings.md contains the text given in --opening.

Run:  python -X utf8 pipeline/s2_7_factory.py --ids A,B,C | --split val [--first N] | --sample 4,3,3
          [--models E13=lgb:path,B04=v1:path] [--whole_tag name] [--compare_dir dir] [--compare_whole_dir dir]
          [--workers 4] [--opening "text"] [--report out.json]
"""
import argparse
import json
import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
from fires import cube, goes  # noqa: E402
from fires import modeling2 as M  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402
import s2_4_tables as T  # noqa: E402
import s2_6_whole_image as W  # noqa: E402

S2 = DATA / "stage2"
LOCKED = ("test", "corrientes")
_c = {}


def _cube_cache():
    if not _c:
        gz = np.load(S2 / "grid.npz")
        _c["grid"] = goes.Grid.from_saved(*gz["proj"], gz["x"], gz["y"])
        _c["window"] = (tuple(int(v) for v in gz["rows"]), tuple(int(v) for v in gz["cols"]))
        _c["keep"] = np.load(S2 / "keep_mask.npz")["keep"]
    return _c


def work(row, pts, models, whole_dir):
    """One pass: cube -> table (-> whole-image scores) -> delete cube. Returns a log dict."""
    pid = row["pass_id"]
    t0 = time.time()
    info = {"pass_id": pid, "split": row["split"]}
    try:
        cdir = S2 / "cubes"
        c = cube.build(pid, row["t_med"], row["lat_med"], row["lon_med"], cdir, _cube_cache())
        info["cube"] = c.get("status")
        info["cube_mb"] = c.get("mb")
        info["t_cube"] = round(time.time() - t0, 1)
        if c.get("status") != "ok":
            info["status"] = f"cube {c.get('status')}"
            return info
        t1 = time.time()
        tb = T.build_table(pid, pts)
        info.update(rows=tb["rows"], fire_px=tb["fire_px"], t_table=round(time.time() - t1, 1))
        if models:
            t2 = time.time()
            wh = W.score_pass(pid, pts, models, whole_dir)
            info.update(whole_rows=wh["rows"], t_whole=round(time.time() - t2, 1))
        info["status"] = "ok"
    except Exception as e:
        info["status"] = f"error: {e!r}"
        info["trace"] = traceback.format_exc(limit=4)
    finally:
        for ext in (".npz", ".json"):
            (S2 / "cubes" / f"{pid}{ext}").unlink(missing_ok=True)
    info["seconds"] = round(time.time() - t0, 1)
    return info


def compare_tables(new, ref):
    """Same pass, two tables: same pixels and same values? Returns a small dict."""
    a = pd.read_parquet(new).sort_values(["row", "col"]).reset_index(drop=True)
    b = pd.read_parquet(ref).sort_values(["row", "col"]).reset_index(drop=True)
    out = {"rows_new": len(a), "rows_ref": len(b)}
    if len(a) != len(b) or not (a[["row", "col"]].values == b[["row", "col"]].values).all():
        out["same_pixels"] = False
        ka, kb = set(zip(a.row, a.col)), set(zip(b.row, b.col))
        out["only_new"], out["only_ref"] = len(ka - kb), len(kb - ka)
        return out
    out["same_pixels"] = True
    worst, cols_diff = 0.0, []
    for col in b.columns:
        if col not in a.columns:
            cols_diff.append(f"{col} missing")
            continue
        x, y = a[col].values, b[col].values
        if x.dtype.kind in "fc" or y.dtype.kind in "fc":
            x, y = x.astype("float64"), y.astype("float64")
            both_nan = np.isnan(x) & np.isnan(y)
            d = np.where(both_nan, 0.0, np.abs(x - y))
            d = np.nan_to_num(d, nan=np.inf)
            m = float(d.max()) if len(d) else 0.0
            worst = max(worst, m)
            if m > 1e-4:
                cols_diff.append(f"{col} max diff {m:.3g}")
        elif not (x == y).all():
            cols_diff.append(f"{col} differs in {int((x != y).sum())} rows")
    out["max_float_diff"] = worst
    out["cols_differ"] = cols_diff
    out["identical"] = not cols_diff
    return out


def pick(a):
    S = M.selected()
    if a.compare_dir:   # reproduction runs: only passes that have a reference table (17 passes never had one)
        S = S[[(Path(a.compare_dir) / f"{p}.parquet").exists() for p in S.pass_id]]
    if a.ids:
        return S[S.pass_id.isin(a.ids.split(","))]
    if a.split:
        sub = S[S.split.isin(a.split.split(","))]
        if a.batch:
            k, n = (int(v) for v in a.batch.split("/"))
            sub = sub.iloc[k::n]
        return sub.head(a.first) if a.first else sub
    if a.sample:   # deterministic trial sample: N train, N val, N test passes
        parts = []
        for split, n in zip(("train", "val", "test"), (int(v) for v in a.sample.split(","))):
            parts.append(S[S.split == split].sample(n, random_state=7))
        return pd.concat(parts)
    sys.exit("give --ids, --split or --sample")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids")
    ap.add_argument("--split")
    ap.add_argument("--batch", help="k/n: every n-th pass starting at k (split a list over several runs)")
    ap.add_argument("--first", type=int)
    ap.add_argument("--sample")
    ap.add_argument("--models", default="")
    ap.add_argument("--whole_tag", default="factory")
    ap.add_argument("--compare_dir")
    ap.add_argument("--compare_whole_dir")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--opening", default="")
    ap.add_argument("--report", default=str(RESULTS / "factory" / "report.json"))
    a = ap.parse_args()

    todo = pick(a)
    models = W.parse_models(a.models) if a.models else []
    if models and todo.split.isin(LOCKED).any():
        log = RESULTS / "model_v2" / "test_openings.md"
        if not a.opening or a.opening not in log.read_text(encoding="utf-8"):
            sys.exit("locked passes: log this run in test_openings.md and pass --opening")
    for d in ("cubes", "tables"):
        (S2 / d).mkdir(parents=True, exist_ok=True)
    whole_dir = S2 / "whole" / a.whole_tag
    whole_dir.mkdir(parents=True, exist_ok=True)
    done = {p.stem for p in (S2 / "tables").glob("*.parquet")}
    if models:
        done &= {p.stem for p in whole_dir.glob("*.parquet")}
    todo = todo[~todo.pass_id.isin(done)]
    print(f"{len(todo)} passes to build; models {[m[0] for m in models]}; cpu {os.cpu_count()}", flush=True)

    ids = list(todo.pass_id)
    pts = pd.read_parquet(S2 / "viirs_points.parquet", filters=[("pass_id", "in", ids)]) if ids else None
    groups = {k: g for k, g in pts.groupby("pass_id", observed=True)} if ids else {}
    empty = pts.iloc[:0] if ids else None
    rows = todo.to_dict("records")
    t_start = time.time()
    infos = []
    logf = open(S2 / "factory_log.jsonl", "a", encoding="utf-8")
    with ProcessPoolExecutor(a.workers) as ex:
        futs = [ex.submit(work, r, groups.get(r["pass_id"], empty), models, whole_dir) for r in rows]
        for i, fu in enumerate(as_completed(futs), 1):
            info = fu.result()
            infos.append(info)
            logf.write(json.dumps(info) + "\n")
            logf.flush()
            print(f"[{i}/{len(rows)}] {info['pass_id']} {info['status']} rows={info.get('rows')} "
                  f"cube {info.get('t_cube')} s, total {info.get('seconds')} s", flush=True)
    wall = time.time() - t_start

    report = {"passes": len(rows), "ok": sum(i["status"] == "ok" for i in infos),
              "failed": [(i["pass_id"], i["status"]) for i in infos if i["status"] != "ok"],
              "workers": a.workers, "cpu": os.cpu_count(), "wall_s": round(wall, 1),
              "passes_per_hour": round(len(rows) / wall * 3600, 1) if rows and wall else None,
              "median_s_per_pass": float(np.median([i["seconds"] for i in infos])) if infos else None}
    if a.compare_dir:
        cmp = {}
        for p in sorted((S2 / "tables").glob("*.parquet")):
            ref = Path(a.compare_dir) / p.name
            if ref.exists():
                cmp[p.stem] = compare_tables(p, ref)
        report["tables_compared"] = len(cmp)
        report["tables_identical"] = sum(bool(v.get("identical")) for v in cmp.values())
        report["tables_detail"] = cmp
    if a.compare_whole_dir:
        cmp = {}
        for p in sorted(whole_dir.glob("*.parquet")):
            for ref in Path(a.compare_whole_dir).rglob(p.name):
                cmp[p.stem] = compare_tables(p, ref)
                break
        report["whole_compared"] = len(cmp)
        report["whole_identical"] = sum(bool(v.get("identical")) for v in cmp.values())
        report["whole_detail"] = cmp
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if not k.endswith("_detail")}, indent=1, default=str))


if __name__ == "__main__":
    main()
