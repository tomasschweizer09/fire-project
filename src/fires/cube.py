"""Build one GOES "cube" per VIIRS overpass (Stage 2.2).

A cube is every channel we may want as input, on the region's 2 km grid window, saved compactly so features can
be recomputed later without downloading again:

  c06            band 6 (2.2 µm) reflectance at the matching scan (daytime fire / hot-surface signal)
  c07, c14, c15  bands 7 (3.9 µm), 14 (11.2 µm), 15 (12.3 µm) brightness temperature at the matching scan
  c07_m10, c14_m10, c07_m20, c14_m20   bands 7 and 14 at the scans 10 and 20 minutes earlier (time history)
  fdc, fdc_power NOAA's fire product: mask codes and fire power (MW) at the matching scan

The matching scan: the 10-minute Full Disk scan whose time over the pass's median fire point is closest to the
VIIRS time there. The scan goes north to south; we model the time a row is scanned as
start + 0.5 min + 9.0 min x row / 5424 (Argentina ≈ start + 6-9 min, research/05_datasets.md §4.2).
"""
import json
from datetime import timedelta

import numpy as np
import pandas as pd

from . import goes2
from .config import REGION_BOX

FD_ROWS = 5424
KEEP_MARGIN_PX = 10      # keep this many pixels of sea along coasts (neighbourhood features need context)


def make_keep_mask(fdc_list, lat, lon, box=REGION_BOX):
    """Static mask of pixels worth storing: inside the region box and not FDC code 150 (sea water, or bright desert
    per the FDCF flag_meanings; how much land this drops is checked in step 2.2)
    in every given scan), widened by KEEP_MARGIN_PX. Everything else is stored as 0 (compresses to ~nothing)."""
    from scipy.ndimage import binary_dilation
    w, s, e, n = box
    sea = np.logical_and.reduce([f == 150 for f in fdc_list])
    inbox = (lat >= s) & (lat <= n) & (lon >= w) & (lon <= e)
    land = inbox & ~sea
    return binary_dilation(land, iterations=KEEP_MARGIN_PX) & np.isfinite(lat)
BANDS_NOW = ("C06", "C07", "C14", "C15")
BANDS_HIST = ("C07", "C14")


def row_offset_s(row):
    return 30.0 + 540.0 * np.asarray(row, float) / FD_ROWS


def build(pass_id, t_med, lat_med, lon_med, out_dir, grid_cache):
    """Download and save the cube of one pass. Returns a dict for the build log."""
    t_med = pd.Timestamp(t_med).to_pydatetime()
    grid = grid_cache.get("grid")
    if grid is not None:
        r, _ = grid.rowcol([lon_med], [lat_med])
        off = float(row_offset_s(r[0]))
    else:
        off = 420.0
    target = t_med - timedelta(seconds=off)
    first = goes2.nearest_scan("ABI-L1b-RadF", target, "C07", max_gap_s=301)  # scans are 10 min apart
    if first is None:
        return {"status": "no scan"}
    s0 = first[0]
    plan = {}
    for b in BANDS_NOW:
        plan[b.lower()] = ("ABI-L1b-RadF", s0, b)
    for m in (10, 20):
        for b in BANDS_HIST:
            plan[f"{b.lower()}_m{m}"] = ("ABI-L1b-RadF", s0 - timedelta(minutes=m), b)
    plan["fdc"] = ("ABI-L2-FDCF", s0, None)

    arrays, meta = {}, {"scan_start": str(s0), "files": {}}
    for name, (prod, t, band) in plan.items():
        hit = goes2.nearest_scan(prod, t, band, max_gap_s=90)
        if hit is None:
            return {"status": f"missing {name}", "scan_start": str(s0)}
        arr, g, info = goes2.read_window(hit[1], REGION_BOX, "Rad" if band else "Mask", grid_cache.get("grid"))
        if "grid" not in grid_cache:
            grid_cache["grid"] = g
            grid_cache["window"] = (info["rows"], info["cols"])
        elif (info["rows"], info["cols"]) != grid_cache["window"]:
            return {"status": f"window differs in {name}"}
        meta["files"][name] = {"key": hit[1].split("/")[-1], "start": str(hit[0]), "dqf_bad": info.get("dqf_bad")}
        if band == "C06":
            arrays[name] = goes2.refl_to_u16(arr)
        elif band:
            arrays[name] = goes2.bt_to_u16(arr)
        else:
            arrays["fdc"] = np.where(np.isfinite(arr), arr, -1).astype("int16")
            arrays["fdc_power"] = np.nan_to_num(info["power"], nan=0.0).astype("float16")
    meta["window"] = grid_cache["window"]
    keep = grid_cache.get("keep")
    if keep is not None:
        for k in arrays:
            arrays[k] = np.where(keep, arrays[k], 0).astype(arrays[k].dtype)
    np.savez_compressed(out_dir / f"{pass_id}.npz", **arrays)
    (out_dir / f"{pass_id}.json").write_text(json.dumps(meta), encoding="utf-8")  # written last = "finished"
    size = (out_dir / f"{pass_id}.npz").stat().st_size
    return {"status": "ok", "scan_start": str(s0), "mb": round(size / 1e6, 1)}
