"""Stage 7, step 2: pieces of GOES images with their answers, for the network detector (research/21_network_detector.md).

Per image: bands 7 and 14 now and 10, 20, 30 and 60 minutes before; bands 15, 6, 5, 3 and 2 now; what is usual there at that
month and hour (bands 7 and 7-14), the sun's height and the known static hot spots. All from NOAA's all-bands file (MCMIPF),
whose temperatures are those of the files used so far to 0.03 K (checked on three dates, 2019, 2022 and 2025).

The image is cut in squares of 96 pixels (about 200 km) that start at a random place, stored with 8 more on each side (112).
Kept: up to 5 squares with fire, and about 4 without, half at random and half where something looks hot. Each one keeps its
chance of being chosen, so that the easy ones can count for all those left out.

Answers: 1 fire, 0 no fire, 255 not used (no satellite looked, doubtful points, the ring of pixels around a fire, and lone "no fire"
pixels where NOAA's strict code says fire: seen one by one they are mostly real, research/18_next_steps.md section 5).

Out, stage2/tiles/: <part>.bin (uint16, n x 19 x 112 x 112), <part>.lab (uint8, n x 112 x 112), <part>.parquet (one row per square),
<part>.json (log, written last).
Run:  python -X utf8 pipeline/s7_2_tiles.py --part 0 --parts 5 [--first 2] [--workers 4]
"""
import argparse
import json
import os
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from scipy.ndimage import binary_dilation, uniform_filter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import s3_4_tables as T3  # noqa: E402
from fires import features2, features3, goes, goes2, labels2  # noqa: E402
from fires import modeling2 as M  # noqa: E402
from fires.cube import row_offset_s  # noqa: E402
from fires.config import DATA, REGION_BOX, RESULTS  # noqa: E402

S2 = DATA / "stage2"
OUT = S2 / "tiles"
AGO = (0, 10, 20, 30, 60)
NOW = ("C15", "C06", "C05", "C03", "C02")
CHANNELS = [f"{b}_{m}" for b in ("C07", "C14") for m in AGO] + list(NOW) + ["usual_t7", "usual_d", "sun", "static"]
STEP, EDGE = 96, 8
SIDE = STEP + 2 * EDGE
N_FIRE, N_REST, HOT = 5, 4, 6.0


def blocks(key, bands):
    """Bands of one all-bands file on our window. Looks up where each stored block is and asks for all of them at once: the same
    numbers as opening the file with xarray (checked), about 5 times faster."""
    (r0, r1), (c0, c1) = T3._c["cube"]["window"]
    fs, plan, out = goes2.fs(), [], {}
    with fs.open(key, "rb", cache_type="blockcache", block_size=2**18) as f, h5py.File(f, "r") as h:
        lon0 = float(np.ravel(h["goes_imager_projection"].attrs["longitude_of_projection_origin"])[0])
        for b in bands:
            d = h[f"CMI_{b}"]
            assert abs(lon0 - goes2.GRID_LON0) < 1e-6 and d.shape == (5424, 5424) and d.dtype == np.int16 and d.compression == "gzip", key
            n, of, fill = (np.ravel(d.attrs[k])[0] for k in ("scale_factor", "add_offset", "_FillValue"))
            k = d.chunks
            out[b] = np.full((r1 - r0, c1 - c0), np.nan, "float32")
            for r in range(r0 // k[0] * k[0], r1, k[0]):
                for c in range(c0 // k[1] * k[1], c1, k[1]):
                    q = d.id.get_chunk_info_by_coord((r, c))
                    if q.byte_offset is not None and q.size:
                        plan.append((b, r, c, k, q.byte_offset, q.size, q.filter_mask, bool(d.shuffle), float(n), float(of), int(fill)))
    raw = fs.cat_ranges([key] * len(plan), [p[4] for p in plan], [p[4] + p[5] for p in plan])
    for (b, r, c, k, _, size, mask, shuffle, n, of, fill), z in zip(plan, raw):
        assert mask == 0 and len(z) == size, key
        v = np.frombuffer(zlib.decompress(z), "u1")
        v = (v.reshape(2, -1).T.copy() if shuffle else v).view("<i2").reshape(k)
        a, e, g, w = max(r, r0), min(r + k[0], r1), max(c, c0), min(c + k[1], c1)
        v = v[a - r:e - r, g - c:w - c]
        out[b][a - r0:e - r0, g - c0:w - c0] = np.where(v == fill, np.nan, v.astype("uint16").astype("float32") * np.float32(n) + np.float32(of))
    return out


def read(t, bands, tries=3):
    """Bands of the all-bands file nearest to t, on our window, as stored numbers. None if NOAA doesn't have it."""
    for n in range(tries):
        try:
            hit = goes2.nearest_scan("ABI-L2-MCMIPF", t, None, max_gap_s=90)
            if hit is None:
                return None
            return {b: goes2.refl_to_u16(v) if int(b[1:]) < 7 else goes2.bt_to_u16(v) for b, v in blocks(hit[1], bands).items()}
        except Exception:  # noqa: BLE001
            if n == tries - 1:
                raise
            time.sleep(5 * (n + 1))


def fire_code(t, tries=3):
    for n in range(tries):
        try:
            hit = goes2.nearest_scan("ABI-L2-FDCF", t, None, max_gap_s=90)
            if hit is None:
                return None
            a = goes2.read_window(hit[1], REGION_BOX, "Mask", T3._c["cube"]["grid"])[0]
            return np.where(np.isfinite(a), a, -1).astype("int16")
        except Exception:  # noqa: BLE001
            if n == tries - 1:
                raise
            time.sleep(5 * (n + 1))


def usual(t):
    """Usual band 7 and band 7 - band 14 of this month and hour, stored as the temperatures (the difference + 150)."""
    t = pd.Timestamp(t)
    f = (t - t.floor("h")).total_seconds() / 3600
    a, b = features3._map(t.month, t.hour), features3._map(t.month, (t.hour + 1) % 24)
    return [goes2.bt_to_u16((1 - f) * x + f * y + k) for x, y, k in zip(a[:2], b[:2], (0, 150))]


def stack(frames, now, t):
    """The 19 layers of one image. frames: bands 7 and 14 of each of AGO; now: the other bands; t: when Argentina is scanned."""
    c = T3._c["cube"]
    if "sun_at" not in c:
        c["sun_at"] = (np.nan_to_num(T3._c["lat"]), np.nan_to_num(T3._c["lon"]))
    sun = np.round(goes.solar_zenith(*c["sun_at"], pd.Timestamp(t).to_pydatetime()) * 100).clip(0, 18000).astype("uint16")
    static = features3.static(slice(None), slice(None))["static_days"]
    return np.stack([*(f["C07"] for f in frames), *(f["C14"] for f in frames), *(now[b] for b in NOW), *usual(t), sun,
                     np.asarray(static).clip(0).astype("uint16")])


def answers(row, own, around, scan, code, seen):
    """255 not used, 0 no fire, 1 fire."""
    c = T3._c["cube"]
    if row["kind"] == "viirs":
        p = pd.Series({k: row[k] for k in ("t_node_s", "ltan", "day")})
        lab = labels2.pass_labels(own, p, c["grid"], c["window"], T3._c["lat"], T3._c["lon"], c["keep"], scan)
    else:
        lab = T3.labels(row, own, around, scan)
        if row["kind"] == "off":
            lab = T3.off_fires(row, around)(lab, {"fdc_fire": features2.fdc_level(code)})
    use = lab["observed"] & seen & c["keep"]
    fire = (lab["label"] > 0) & use
    ring = binary_dilation(fire, np.ones((3, 3), bool)) & ~fire
    doubt = binary_dilation(lab["ignore"], np.ones((3, 3), bool)) & ~fire
    lone = (features2.fdc_level(code) > T3.NOAA_STRICT) & ~fire
    if M.CORR_MASK[0] <= str(row["t_med"]) < M.CORR_MASK[1]:
        w, s, e, n = M.CORR_MASK_BOX
        use = use & ~((T3._c["lon"] >= w) & (T3._c["lon"] <= e) & (T3._c["lat"] >= s) & (T3._c["lat"] <= n))
    return np.where(~use | ring | doubt | lone, 255, fire).astype("uint8")


def choose(lab, hot, rng):
    """Corners of the squares that are kept, and the chance each had."""
    H, W = lab.shape
    got = []
    for r in range(int(rng.integers(EDGE, STEP)), H - STEP - EDGE + 1, STEP):
        for c in range(int(rng.integers(EDGE, STEP)), W - STEP - EDGE + 1, STEP):
            a = lab[r:r + STEP, c:c + STEP]
            if (a != 255).mean() >= .1:
                got.append((r, c, int((a == 1).sum()), int((hot[r:r + STEP, c:c + STEP] & (a == 0)).sum())))
    g = pd.DataFrame(got, columns=["r", "c", "fire", "hot"])
    f = g.fire > 0
    p = np.zeros(len(g))
    p[f] = min(1., N_FIRE / max(f.sum(), 1))
    h = g.hot[~f].clip(upper=30).values.astype(float)
    p[~f] = np.minimum(1, N_REST * (.5 / max((~f).sum(), 1) + .5 * (h / h.sum() if h.sum() else 1 / max(len(h), 1))))
    return g.assign(chance=p)[rng.random(len(g)) < p]


def image(row, own, around):
    t0, info = time.time(), {"pass_id": row["pass_id"], "kind": row["kind"]}
    try:
        T3._setup()
        c = T3._c["cube"]
        r, _ = c["grid"].rowcol([row["lon_med"]], [row["lat_med"]])
        want = pd.Timestamp(row["t_med"]).to_pydatetime() - pd.Timedelta(seconds=float(row_offset_s(r[0])))
        first = goes2.nearest_scan("ABI-L2-MCMIPF", want, None, max_gap_s=301)
        if first is None:
            return {**info, "status": "no image"}, None
        s0 = first[0]
        with ThreadPoolExecutor(6) as th:
            jobs = [th.submit(read, s0 - pd.Timedelta(minutes=m), ("C07", "C14") + (NOW if m == 0 else ())) for m in AGO]
            code = th.submit(fire_code, s0)
            frames, code = [j.result() for j in jobs], code.result()
        if code is None or any(f is None for f in frames):
            return {**info, "status": "file missing"}, None
        x = stack(frames, frames[0], pd.Timestamp(s0) + pd.Timedelta(minutes=7))
        seen = (x[:10] > 0).all(0)
        lab = answers(row, own, around, str(s0), code, seen)
        d = goes2.u16_to_bt(frames[0]["C07"]) - goes2.u16_to_bt(frames[0]["C14"])
        d = np.nan_to_num(d)
        g = choose(lab, d - uniform_filter(d, 15) >= HOT, np.random.default_rng([11, zlib.crc32(row["pass_id"].encode())]))
        cut = [(slice(r - EDGE, r + STEP + EDGE), slice(c - EDGE, c + STEP + EDGE)) for r, c in zip(g.r, g.c)]
        got = None
        if len(g):
            got = (np.stack([x[(slice(None), *k)] for k in cut]), np.stack([lab[k] for k in cut]),
                   g.assign(pass_id=row["pass_id"], kind=row["kind"], scan=pd.Timestamp(s0), watch=row["watch"]))
        info.update(status="ok", squares=len(g), fire_px=int((lab == 1).sum()), used_px=int((lab != 255).sum()))
        info["seconds"] = round(time.time() - t0, 1)
        return info, got
    except Exception as e:  # noqa: BLE001
        return {**info, "status": f"error: {e!r}"[:300], "seconds": round(time.time() - t0, 1)}, None


def points():
    """Every VIIRS and MODIS point of the training years, and those of each pass (as in stages 2 and 3)."""
    end = [("t", "<", pd.Timestamp("2024-01-05"))]
    Mo = pd.read_parquet(S2 / "modis_points.parquet", filters=end)
    Mo["confidence"] = np.where(Mo.confidence >= 30, "n", "l")
    V = pd.read_parquet(S2 / "viirs_points.parquet", filters=end)
    A = pd.concat([Mo[["lat", "lon", "t"]], V[["lat", "lon", "t"]]], ignore_index=True).sort_values("t", ignore_index=True)
    return V, Mo[Mo.sat == "Terra"], A


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", type=int, required=True)
    ap.add_argument("--parts", type=int, required=True)
    ap.add_argument("--first", type=int)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--hours", type=float, default=10.5, help="stop starting images after this long (Kaggle cuts at 12)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    S = pd.read_csv(RESULTS / "stage7" / "images.csv", parse_dates=["t_med"]).iloc[a.part::a.parts].head(a.first)
    V, Te, A = points()
    own = {k: g for k, g in V[V.pass_id.isin(S.pass_id)].groupby("pass_id", observed=True)}
    own |= {k: g for k, g in Te[Te.pass_id.isin(S.pass_id)].groupby("pass_id", observed=True)}
    del V, Te
    t, name, t0, rows, log, n = A.t.values, f"{a.part:02d}", time.time(), [], [], 0
    print(len(S), "images, cpu", os.cpu_count(), flush=True)
    with ProcessPoolExecutor(a.workers) as ex, open(OUT / f"{name}.bin", "wb") as fx, open(OUT / f"{name}.lab", "wb") as fl:
        todo, run = S.to_dict("records"), set()
        while todo or run:
            while todo and len(run) < 2 * a.workers and time.time() - t0 < a.hours * 3600:
                r = todo.pop(0)
                i, j = np.searchsorted(t, [np.datetime64(r["t_med"] - T3.H24), np.datetime64(r["t_med"] + T3.H24)])
                run.add(ex.submit(image, r, own.get(r["pass_id"]), A.iloc[i:j]))
            if not run:
                break
            fu = next(as_completed(run))
            run.discard(fu)
            info, got = fu.result()
            log.append(info)
            if got:
                fx.write(got[0].astype("<u2").tobytes())
                fl.write(got[1].tobytes())
                rows.append(got[2].assign(i=np.arange(n, n + len(got[2]))))
                n += len(got[2])
            if len(log) % 25 == 1 or info["status"] != "ok":
                print(f"[{len(log)}/{len(S)}] {info} squares so far {n}, {(time.time() - t0) / 60:.1f} min", flush=True)
    R = pd.concat(rows, ignore_index=True)
    R.to_parquet(OUT / f"{name}.parquet", index=False)
    bad = [x for x in log if x["status"] != "ok"]
    rep = {"images": len(S), "done": len(log), "ok": len(log) - len(bad), "squares": n, "with_fire": int((R.fire > 0).sum()), "fire_px": int(R.fire.sum()),
           "minutes": round((time.time() - t0) / 60, 1), "channels": CHANNELS, "side": SIDE, "not_ok": bad}
    (OUT / f"{name}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    (RESULTS / "stage7").mkdir(exist_ok=True)
    (RESULTS / "stage7" / f"tiles_{name}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k != "not_ok"}))
    if len(bad) > .05 * len(log):
        sys.exit("more than 5% of the images failed")


if __name__ == "__main__":
    main()
