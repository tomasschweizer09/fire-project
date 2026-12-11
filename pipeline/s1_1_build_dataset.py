"""Stage 1.1: build training dataset v1 (research/11_model_plan.md).

For ~60 VIIRS overpasses of Argentina in 2026:
  1. download the matching GOES-19 Full Disk scan (band 7, band 14, NOAA fire product FDC);
  2. cut out Argentina, compute brightness temperatures and features;
  3. label each GOES pixel with the VIIRS fire points of that overpass;
  4. keep 64x64-pixel tiles: tiles with VIIRS fire, tiles where only NOAA's product saw fire,
     and random fire-free tiles near the overpass;
  5. save one Parquet file per overpass, then delete the raw GOES files.

Run:  uv run python -I -X utf8 pipeline/s1_1_build_dataset.py [--limit N]
It can be stopped and restarted: finished overpasses are skipped.
"""
import argparse
import json
import sys
import time
import traceback
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import maximum_filter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import goes, viirs  # noqa: E402
from fires.config import ARG_BOX, DATA, FDC_FIRE_CODES, RESULTS  # noqa: E402
from fires.features import FEATURES, compute  # noqa: E402

MONTHS = ["202601", "202602", "202608", "202609", "202610"]
PER_GROUP = 6            # overpasses per (month, day/night) -> 5 x 2 x 6 = 60
TILE = 64
MAX_FIRE_TILES = 12
MAX_FDC_ONLY_TILES = 3
N_RANDOM_TILES = 4
RANDOM_MAX_KM = 300      # random tiles must be this close to a VIIRS point of the same overpass,
                         # so we know VIIRS was looking there (it only reports fires, not coverage)
SEED = 0

OUT = DATA / "dataset_v1"
RAW = DATA / "raw" / "goes"
RES = RESULTS / "dataset_v1"


def select_passes(pts):
    """Pick overpasses spread over months, day/night and size (small to large)."""
    arg = pts[pts.pais.astype(str).str.contains("Argentina", case=False)]
    p = (arg.groupby("pass_id")
            .agg(sat=("satelite", "first"), t_med=("t", "median"), n_arg=("lat", "size"),
                 frp_arg=("frp", "sum"), top_province=("estado", lambda s: s.value_counts().index[0]))
            .reset_index())
    p = p[p.n_arg >= 3]
    p["month"] = p.t_med.dt.strftime("%Y%m")
    p["daynight"] = np.where(p.t_med.dt.hour.between(12, 22), "day", "night")
    chosen = []
    for (_, _), g in p.groupby(["month", "daynight"]):
        g = g.sort_values("n_arg").reset_index(drop=True)
        used_dates = set()
        for q in np.linspace(0, 1, PER_GROUP):
            idx = int(round(q * (len(g) - 1)))
            # walk outwards from the quantile to find an unused date (more variety)
            for k in sorted(range(len(g)), key=lambda i: abs(i - idx)):
                d = g.loc[k, "t_med"].date()
                if d not in used_dates:
                    used_dates.add(d)
                    chosen.append(g.loc[k])
                    break
    return pd.DataFrame(chosen).sort_values("t_med").reset_index(drop=True)


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def build_pass(row, pts):
    pid, t = row.pass_id, row.t_med.to_pydatetime()
    picks = {
        "c07": goes.pick_scan("ABI-L1b-RadF", t, "C07"),
        "c14": goes.pick_scan("ABI-L1b-RadF", t, "C14"),
        "fdc": goes.pick_scan("ABI-L2-FDCF", t),
    }
    if any(v is None for v in picks.values()):
        return {"status": "no matching GOES scan", **{k: str(v) for k, v in picks.items()}}
    starts = {v[0] for v in picks.values()}
    if len(starts) != 1:
        return {"status": "band/product scan times differ", "starts": sorted(map(str, starts))}
    scan_start = starts.pop()
    files = {k: goes.fetch(v[1], RAW) for k, v in picks.items()}
    try:
        d7, d14, dfd = (goes.open_nc(files[k]) for k in ("c07", "c14", "fdc"))
        grid = goes.Grid(d7)
        rs, cs = grid.window(ARG_BOX)
        t7 = goes.brightness_temperature(d7, rs, cs)
        t14 = goes.brightness_temperature(d14, rs, cs)
        fdc = dfd.Mask.isel(y=rs, x=cs).values
        fdc = np.where(np.isfinite(fdc), fdc, -1).astype("int16")
        for ds in (d7, d14, dfd):
            ds.close()
    finally:
        for f in files.values():
            f.unlink(missing_ok=True)

    lon, lat = grid.lonlat(rs, cs)
    vza = grid.view_zenith(rs, cs)
    obs_time = scan_start + pd.Timedelta(minutes=7).to_pytimedelta()
    sza = goes.solar_zenith(np.nan_to_num(lat), np.nan_to_num(lon), obs_time)
    feats, valid = compute(t7, t14, vza, sza)
    H, W = t7.shape

    # Labels: VIIRS points of this overpass -> GOES pixel that contains them
    v = pts[pts.pass_id == pid]
    r, c = grid.rowcol(v.lon.values, v.lat.values)
    r, c = r - rs.start, c - cs.start
    inside = (r >= 0) & (r < H) & (c >= 0) & (c < W)
    n_viirs = np.zeros((H, W), "int16")
    frp = np.zeros((H, W), "float32")
    np.add.at(n_viirs, (r[inside], c[inside]), 1)
    np.add.at(frp, (r[inside], c[inside]), np.nan_to_num(v.frp.values[inside]))
    label = (n_viirs > 0).astype("uint8")
    label_near = maximum_filter(label, size=3)  # fire within 1 pixel: used for tolerant scoring
    fdc_fire = np.isin(fdc, FDC_FIRE_CODES).astype("uint8")

    # Tiles
    rng = np.random.default_rng(SEED + int(pd.Timestamp(t).timestamp()) % 100000)
    tiles = []
    for i0 in range(0, H - TILE + 1, TILE):
        for j0 in range(0, W - TILE + 1, TILE):
            sl = (slice(i0, i0 + TILE), slice(j0, j0 + TILE))
            tiles.append({"i0": i0, "j0": j0, "n_label": int(label[sl].sum()), "n_fdc": int(fdc_fire[sl].sum()),
                          "valid": float(valid[sl].mean()),
                          "lat": float(np.nanmean(lat[sl])), "lon": float(np.nanmean(lon[sl]))})
    tiles = pd.DataFrame(tiles)
    tiles = tiles[(tiles.valid > 0.98) & tiles.lat.notna()]
    fire = tiles[tiles.n_label > 0]
    fire = fire.sample(min(len(fire), MAX_FIRE_TILES), random_state=SEED)
    fdc_only = tiles[(tiles.n_label == 0) & (tiles.n_fdc > 0)]
    fdc_only = fdc_only.sample(min(len(fdc_only), MAX_FDC_ONLY_TILES), random_state=SEED)
    quiet = tiles[(tiles.n_label == 0) & (tiles.n_fdc == 0)].copy()
    if len(v):
        dmin = np.min(haversine_km(quiet.lat.values[:, None], quiet.lon.values[:, None],
                                   v.lat.values[None, :], v.lon.values[None, :]), axis=1)
        quiet = quiet[dmin <= RANDOM_MAX_KM]
    quiet = quiet.sample(min(len(quiet), N_RANDOM_TILES), random_state=SEED)
    chosen = pd.concat([fire.assign(kind="fire"), fdc_only.assign(kind="fdc_only"), quiet.assign(kind="random")])

    parts = []
    for k, tl in enumerate(chosen.itertuples()):
        sl = (slice(tl.i0, tl.i0 + TILE), slice(tl.j0, tl.j0 + TILE))
        ii, jj = np.mgrid[sl]
        d = {"pass_id": pid, "tile": k, "tile_kind": tl.kind,
             "row": (ii + rs.start).ravel().astype("int16"), "col": (jj + cs.start).ravel().astype("int16"),
             "lat": lat[sl].ravel(), "lon": lon[sl].ravel()}
        for f in FEATURES:
            d[f] = feats[f][sl].ravel()
        d.update(valid=valid[sl].ravel(), label=label[sl].ravel(), label_near=label_near[sl].ravel(),
                 n_viirs=n_viirs[sl].ravel(), frp_viirs=frp[sl].ravel(),
                 fdc_code=fdc[sl].ravel(), fdc_fire=fdc_fire[sl].ravel())
        parts.append(pd.DataFrame(d))
    df = pd.concat(parts, ignore_index=True)
    df["scan_start"] = pd.Timestamp(scan_start)
    df["sat"] = row.sat
    df.to_parquet(OUT / "passes" / f"{pid}.parquet", index=False)

    # Small picture material for the quality report: the fire tile with most labels
    if len(fire):
        best = fire.sort_values("n_label").iloc[-1]
        sl = (slice(int(best.i0), int(best.i0) + TILE), slice(int(best.j0), int(best.j0) + TILE))
        np.savez_compressed(OUT / "qa" / f"{pid}.npz", t7=t7[sl], d=feats["d"][sl], label=label[sl],
                            fdc=fdc_fire[sl], lat=float(best.lat), lon=float(best.lon))
    return {"status": "ok", "scan_start": str(scan_start), "viirs_points_in_window": int(inside.sum()),
            "label_pixels_window": int(label.sum()), "fdc_pixels_window": int(fdc_fire.sum()),
            "tiles_fire": len(fire), "tiles_fdc_only": len(fdc_only), "tiles_random": len(quiet),
            "rows": len(df), "rows_label1": int(df.label.sum())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="process only the first N overpasses (for a trial)")
    args = ap.parse_args()
    for d in (OUT / "passes", OUT / "qa", RAW, RES):
        d.mkdir(parents=True, exist_ok=True)

    print("Loading VIIRS points (downloads INPE monthly files the first time)...", flush=True)
    pts = viirs.assign_passes(viirs.load_points(MONTHS, ARG_BOX))
    sel_path = RES / "passes_selected.csv"
    if sel_path.exists():
        sel = pd.read_csv(sel_path, parse_dates=["t_med"])
    else:
        sel = select_passes(pts)
        sel.to_csv(sel_path, index=False)
    print(f"{len(sel)} overpasses selected; {len(pts):,} VIIRS points loaded", flush=True)

    log_path = OUT / "build_log.jsonl"
    todo = sel if args.limit is None else sel.head(args.limit)
    for n, row in enumerate(todo.itertuples(), 1):
        if (OUT / "passes" / f"{row.pass_id}.parquet").exists():
            continue
        t0 = time.time()
        try:
            info = build_pass(row, pts)
        except Exception as e:  # keep going; the error is logged
            info = {"status": f"error: {e!r}", "trace": traceback.format_exc(limit=3)}
        info.update(pass_id=row.pass_id, seconds=round(time.time() - t0, 1))
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(info) + "\n")
        print(f"[{n}/{len(todo)}] {row.pass_id}: {info['status']} "
              f"({info.get('rows_label1', '-')} fire pixels, {info['seconds']} s)", flush=True)


if __name__ == "__main__":
    main()
