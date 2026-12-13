"""Stage 2.1: labels and overpass catalogue (research/12_stage2_plan.md).

1. Load VIIRS fire points (S-NPP + NOAA-20) for the region 15-55°S, 75-44°W:
   NASA FIRMS yearly archive for 2019-2025, INPE monthly files for Jan-Nov 2026.
2. Group them into overpasses and fit a simple orbit to each (src/fires/orbit.py), so we know which
   area VIIRS observed and when it saw each place.
3. Compare FIRMS with INPE on four months of 2025, where both exist.

Targets (written before the first full run, 2026-12-13):
  T1  passes in the catalogue: every year 2019-2026 has >= 1,000 passes per satellite (2019: from April)
  T2  orbit fit: >= 99% of fire points inside the modelled swath (|cross-track| <= 1,520 km)
  T3  orbit fit: >= 99% of points within ±90 s of the modelled time (FIRMS rounds times to the minute)
  T4  FIRMS vs INPE, NOAA-20, 2025: >= 90% of FIRMS points have an INPE point within 1 km and 2 min
      (and the other way round)

Run:  uv run python -X utf8 pipeline/s2_1_catalogue.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import firms, orbit  # noqa: E402
from fires.config import ARG_BOX, DATA, REGION_BOX, RESULTS  # noqa: E402

YEARS = range(2019, 2026)
INPE_2026 = [f"2026{m:02d}" for m in range(1, 12)]
COMPARE_2025 = ["202501", "202504", "202508", "202509"]
START = pd.Timestamp("2019-04-02")   # ABI Mode 6 (10-min Full Disk) default from 2 Apr 2019
OUT = DATA / "stage2"
RES = RESULTS / "catalogue_v2"
SEED = 0


CATS = {"sat": ["SNPP", "N20"], "confidence": ["l", "n", "h", "?"], "daynight": ["D", "N", "?"],
        "source": ["FIRMS", "INPE"]}


def compact(df):
    """Small dtypes so ~20 million points fit in 8 GB of RAM."""
    df = df.copy()
    df["arg"] = df.country.astype(str).eq("Argentina")
    df = df.drop(columns="country")
    for c, cats in CATS.items():
        df[c] = pd.Categorical(df[c].astype(str), categories=cats)
    return df


def assign_passes(df, gap_min=20):
    df = df.sort_values(["sat", "t"]).reset_index(drop=True)
    new = (df.sat != df.sat.shift()) | (df.t.diff() > pd.Timedelta(minutes=gap_min))
    first = df.t.where(new).ffill()
    df["pass_id"] = (df.sat.astype(str) + "_" + first.dt.strftime("%Y%m%dT%H%M")).astype("category")
    return df


def is_day(g):
    if (g.daynight != "?").any():
        return (g.daynight == "D").mean() > 0.5
    return 12 <= g.t.median().hour <= 22     # INPE: Argentina day passes are 15-20 UTC, night 02-07 UTC


def coverage_grids():
    w, s, e, n = REGION_BOX
    la, lo = np.meshgrid(np.arange(s + 0.25, n, 0.5), np.arange(w + 0.25, e, 0.5), indexing="ij")
    aw, as_, ae, an = ARG_BOX
    arg = (lo >= aw) & (lo <= ae) & (la >= as_) & (la <= an) & ~((la > -35) & (lo > -57)) & ~((la > -28) & (lo > -55))
    return la.ravel(), lo.ravel(), arg.ravel()  # Argentina mask is a rough shape (box minus Uruguay/Brazil corner)


def compare_sources(fp, ip):
    """Share of points in one source with a partner in the other (same sat, <= 1 km, <= 2 min)."""
    out = {}
    for sat in ("N20", "SNPP"):
        a, b = fp[fp.sat == sat], ip[ip.sat == sat]
        if not len(a) or not len(b):
            continue

        def xyz(d):
            u = orbit._unit(d.lat.values.astype(float), d.lon.values.astype(float)) * orbit.R_EARTH
            tmin = (d.t.values.astype("datetime64[s]").astype("int64") / 60.0)[:, None] * 2.0  # 1 min -> 2 "km"
            return np.hstack([u, tmin])

        A, B = xyz(a), xyz(b)
        # nearest neighbour in (space km, time x2) and then an exact check: <= 1 km AND <= 2 min
        ta, ia = cKDTree(B).query(A, k=1)
        ok_a = (np.linalg.norm(A[:, :3] - B[ia, :3], axis=1) <= 1.0) & (np.abs(A[:, 3] - B[ia, 3]) <= 4.0)
        tb, ib = cKDTree(A).query(B, k=1)
        ok_b = (np.linalg.norm(B[:, :3] - A[ib, :3], axis=1) <= 1.0) & (np.abs(B[:, 3] - A[ib, 3]) <= 4.0)
        out[sat] = {"firms_points": len(a), "inpe_points": len(b),
                    "firms_matched": round(float(ok_a.mean()), 4), "inpe_matched": round(float(ok_b.mean()), 4)}
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    checks = {}

    # --- 1. points
    frames = []
    for y in YEARS:
        print(f"FIRMS {y}...", flush=True)
        frames.append(compact(firms.year_points(y)))
    print("INPE 2026...", flush=True)
    frames.append(compact(firms.inpe_points(INPE_2026)))
    pts = pd.concat(frames, ignore_index=True)
    pts = pts[pts.t >= START]
    pts = assign_passes(pts)
    pts["year"] = pts.t.dt.year

    # --- 2. passes and orbit fits
    pts["is_type0"] = pts["type"] == 0
    P = pts.groupby("pass_id", observed=True).agg(sat=("sat", "first"), t_first=("t", "min"), t_last=("t", "max"),
                                   t_med=("t", "median"), n=("lat", "size"),
                                   n_arg=("arg", "sum"),
                                   n_type0=("is_type0", "sum"), frp_sum=("frp", "sum"),
                                   source=("source", "first"), year=("year", "first"))
    P["sat"] = P.sat.astype(str)
    P["source"] = P.source.astype(str)
    P["day"] = pts.groupby("pass_id", observed=True)[["daynight", "t"]].apply(is_day)
    rng = np.random.default_rng(SEED)
    ltan = {}
    for (sat, year), g in P.groupby(["sat", "year"]):
        cand = g[g.n >= 200].index.values
        pick = rng.choice(cand, min(120, len(cand)), replace=False)
        L, share = orbit.calibrate_ltan(pts[pts.pass_id.isin(pick)], P, grid=np.arange(13.0, 14.0, 1 / 60))
        ltan[f"{sat}_{year}"] = (round(L, 4), round(share, 4))
        print(f"LTAN {sat} {year}: {L:.3f} h ({share:.4f} of points in swath)", flush=True)

    la, lo, arg = coverage_grids()
    rows, xt_all, dt_all = [], [], []
    for k, (pid, g) in enumerate(pts.groupby("pass_id", sort=False, observed=True)):
        p = P.loc[pid]
        L = ltan[f"{p.sat}_{p.year}"][0]
        t_node, xt, dt = orbit.fit_pass(g.lat.values, g.lon.values, g.t, L, bool(p.day))
        xt_all.append(xt)
        dt_all.append(dt)
        gx, _ = orbit.view_grid(la, lo, t_node, L, bool(p.day))
        cov = np.abs(gx) <= orbit.SWATH_HALF_KM
        rows.append({"pass_id": pid, "ltan": L, "t_node_s": t_node,
                     "in_swath": float((np.abs(xt) <= orbit.SWATH_HALF_KM).mean()),
                     "max_abs_xtrack_km": float(np.abs(xt).max()), "max_abs_dt_s": float(np.abs(dt).max()),
                     "cover_region": float(cov.mean()), "cover_arg": float(cov[arg].mean())})
        if k % 2000 == 0:
            print(f"  fitted {k}/{len(P)} passes", flush=True)
    P = P.join(pd.DataFrame(rows).set_index("pass_id"))
    P["goes"] = np.where(P.t_med < pd.Timestamp("2025-04-07"), "G16", "G19")
    xt_all, dt_all = np.concatenate(xt_all), np.concatenate(dt_all)

    pts.to_parquet(OUT / "viirs_points.parquet", index=False)
    P.reset_index().to_parquet(OUT / "passes.parquet", index=False)

    per = P.groupby(["year", "sat"]).size().unstack()
    checks["T1_passes_per_year_sat"] = {"min": int(per.values.min()), "table": per.to_dict(),
                                        "pass": bool(per.values.min() >= 1000)}
    checks["T2_points_in_swath"] = {"share": round(float((np.abs(xt_all) <= orbit.SWATH_HALF_KM).mean()), 5),
                                    "pass": bool((np.abs(xt_all) <= orbit.SWATH_HALF_KM).mean() >= 0.99)}
    checks["T3_points_within_90s"] = {"share": round(float((np.abs(dt_all) <= 90).mean()), 5),
                                      "pass": bool((np.abs(dt_all) <= 90).mean() >= 0.99)}

    # --- 3. FIRMS vs INPE, 2025
    print("Comparing FIRMS and INPE on 2025 months...", flush=True)
    f25 = firms.year_points(2025)
    i25 = firms.inpe_points(COMPARE_2025)
    months = pd.PeriodIndex(i25.t.dt.to_period("M").unique())
    f25 = f25[f25.t.dt.to_period("M").isin(months)]
    cmp_ = compare_sources(f25, i25)
    n20 = cmp_.get("N20", {})
    checks["T4_firms_vs_inpe"] = {**cmp_, "pass": bool(n20 and min(n20["firms_matched"], n20["inpe_matched"]) >= 0.90)}
    checks["ltan"] = ltan
    checks["summary"] = {"points": int(len(pts)), "passes": int(len(P)),
                         "points_type0": round(float((pts.type == 0).mean()), 4),
                         "median_cover_arg": round(float(P.cover_arg.median()), 3),
                         "passes_cover_arg_ge_50pct": int((P.cover_arg >= 0.5).sum())}
    (RES / "checks.json").write_text(json.dumps(checks, indent=1, default=str), encoding="utf-8")
    for k, v in checks.items():
        if k.startswith("T"):
            print(k, "PASS" if v["pass"] else "FAIL", {kk: vv for kk, vv in v.items() if kk not in ("table",)})
    print(json.dumps(checks["summary"]))


if __name__ == "__main__":
    main()
