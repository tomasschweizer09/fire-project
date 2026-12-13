"""Stage 2.2/2.3: download one GOES cube per selected VIIRS overpass (src/fires/cube.py).

Input: a CSV with columns pass_id, t_med, lat_med, lon_med (made by s2_2_trial.py or s2_3_select.py).
Output: C:\\fires-data\\stage2\\cubes\\<pass_id>.npz + .json, a build log, and grid.npz (lat, lon, view angle).
Resumable: finished passes are skipped. Runs several passes in parallel processes (HDF5 reads hold a lock, so
threads would not help).

Run:  uv run python -X utf8 pipeline/s2_2_cubes.py --passes <csv> [--workers 4] [--limit N]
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

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import cube  # noqa: E402
from fires.config import DATA  # noqa: E402

OUT = DATA / "stage2" / "cubes"
_cache = {}


def work(row):
    t0 = time.time()
    if "keep" not in _cache and (OUT.parent / "keep_mask.npz").exists():
        _cache["keep"] = np.load(OUT.parent / "keep_mask.npz")["keep"]
    try:
        info = cube.build(row["pass_id"], row["t_med"], row["lat_med"], row["lon_med"], OUT, _cache)
    except Exception as e:
        info = {"status": f"error: {e!r}", "trace": traceback.format_exc(limit=4)}
    info.update(pass_id=row["pass_id"], seconds=round(time.time() - t0, 1))
    if "grid" in _cache and not (OUT.parent / "grid.npz").exists():
        g = _cache["grid"]
        (r0, r1), (c0, c1) = _cache["window"]
        rs, cs = slice(r0, r1), slice(c0, c1)
        lon, lat = g.lonlat(rs, cs)
        np.savez_compressed(OUT.parent / "grid.npz", lat=lat, lon=lon, vza=g.view_zenith(rs, cs),
                            rows=np.array([r0, r1]), cols=np.array([c0, c1]), x=g.x, y=g.y,
                            proj=np.array([g.h, g.a, g.b, g.lon0]))
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    todo = pd.read_csv(a.passes)
    todo = todo[[not (OUT / f"{p}.json").exists() for p in todo.pass_id]]  # .json is written last
    if a.limit:
        todo = todo.head(a.limit)
    log = OUT.parent / "cube_log.jsonl"
    print(f"{len(todo)} passes to build with {a.workers} workers", flush=True)
    t0, done = time.time(), 0
    with ProcessPoolExecutor(a.workers) as ex:
        futs = [ex.submit(work, r) for r in todo.to_dict("records")]
        for f in as_completed(futs):
            info = f.result()
            done += 1
            with open(log, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(info) + "\n")
            el = time.time() - t0
            print(f"[{done}/{len(todo)}] {info['pass_id']}: {info['status']} {info.get('mb', '')} MB, "
                  f"{info['seconds']} s (avg {el / done:.1f} s/pass overall)", flush=True)


if __name__ == "__main__":
    main()
