"""Stage 2.2 trial: build 10 cubes and check them before the full run (research/12_stage2_plan.md).

Targets (fixed in the plan, before this run):
  C1  labels line up: VIIRS fire pixels are >= +1 K warmer than their 7x7 neighbours in band 7 (as in step 1.1)
  C2  time history (bands 7, 14 at -10 and -20 min) found for >= 95% of passes
  C3  measured MB and minutes per pass -> estimate for the full run
Extra checks set now (2026-12-13), before looking:
  C4  <= 0.5% of good VIIRS points fall on pixels the land mask drops (FDC code 150 also covers "bright desert")
  C5  >= 50% of the good VIIRS points of a pass fall on observed pixels (swath and +-5 min window), median over passes
  C6  the "time" inputs react to fire: median dd_10_anom at fire pixels > median at non-fire pixels

Run:  uv run python -X utf8 pipeline/s2_2_trial.py
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fires import features2, goes, labels2  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

S2 = DATA / "stage2"
RES = RESULTS / "dataset_v2_trial"
SEED = 0


def select(P, pts):
    P = P[(P.cover_arg >= 0.5) & (P.n_arg >= 20)].copy()
    P["grp"] = P.goes + "_" + np.where(P.day, "day", "night")
    want = {"G16_day": 3, "G16_night": 3, "G19_day": 2, "G19_night": 2}
    rng = np.random.default_rng(SEED)
    picks = []
    for g, k in want.items():
        sub = P[P.grp == g]
        if g.startswith("G19"):   # one FIRMS (2025) and one INPE (2026) pass each
            for src in ("FIRMS", "INPE"):
                s2 = sub[sub.source == src]
                picks.append(s2.index[rng.integers(len(s2))])
        else:
            years = rng.choice(sorted(sub.year.unique()), k, replace=False)
            for y in years:
                s2 = sub[sub.year == y]
                picks.append(s2.index[rng.integers(len(s2))])
    sel = P.loc[picks].copy()
    med = pts[pts.pass_id.isin(picks)].groupby("pass_id", observed=True)[["lat", "lon"]].median()
    sel = sel.join(med.rename(columns={"lat": "lat_med", "lon": "lon_med"}))
    return sel


def main():
    RES.mkdir(parents=True, exist_ok=True)
    P = pd.read_parquet(S2 / "passes.parquet").set_index("pass_id")
    pts = pd.read_parquet(S2 / "viirs_points.parquet")
    sel_path = RES / "trial_passes.csv"
    if not sel_path.exists():
        sel = select(P, pts)
        sel.reset_index()[["pass_id", "t_med", "lat_med", "lon_med", "sat", "goes", "day", "year", "source",
                           "n", "n_arg", "cover_arg"]].to_csv(sel_path, index=False)
    sel = pd.read_csv(sel_path)
    t0 = time.time()
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "pipeline" / "s2_2_cubes.py"),
                    "--passes", str(sel_path), "--workers", "4"], check=True)
    wall = time.time() - t0

    log = [json.loads(line) for line in open(S2 / "cube_log.jsonl", encoding="utf-8")]
    log = {d["pass_id"]: d for d in log if d["pass_id"] in set(sel.pass_id)}
    gz = np.load(S2 / "grid.npz")
    keep = np.load(S2 / "keep_mask.npz")["keep"]
    grid = goes.Grid.from_saved(*gz["proj"], gz["x"], gz["y"])
    win = (tuple(gz["rows"]), tuple(gz["cols"]))
    lat, lon = gz["lat"], gz["lon"]

    rows, fig_data = [], None
    for r in sel.itertuples():
        f = S2 / "cubes" / f"{r.pass_id}.npz"
        if not f.exists():
            rows.append({"pass_id": r.pass_id, "built": False, "status": log.get(r.pass_id, {}).get("status")})
            continue
        z = dict(np.load(f))
        meta = json.loads((S2 / "cubes" / f"{r.pass_id}.json").read_text())
        p = P.loc[r.pass_id]
        lab = labels2.pass_labels(pts[pts.pass_id == r.pass_id], p, grid, win, lat, lon, keep, meta["scan_start"])
        obs_t = pd.Timestamp(meta["scan_start"]) + pd.Timedelta(minutes=7)
        sza = goes.solar_zenith(np.nan_to_num(lat), np.nan_to_num(lon), obs_t.to_pydatetime())
        feats, valid = features2.compute(z, sza, keep)
        use = lab["observed"] & valid & ~lab["ignore"]
        fire = use & (lab["label"] == 1)
        nofire = use & (lab["label"] == 0)
        # good points on dropped (non-keep) land pixels, among all good points in the window
        pp = pts[pts.pass_id == r.pass_id]
        rr, cc = grid.rowcol(pp.lon.values, pp.lat.values)
        rr, cc = rr - win[0][0], cc - win[1][0]
        ins = (rr >= 0) & (rr < keep.shape[0]) & (cc >= 0) & (cc < keep.shape[1])
        goodp = ins & (pp.confidence.astype(str).values != "l") & (pp["type"].values == 0)
        rows.append({
            "pass_id": r.pass_id, "built": True, "goes": r.goes, "day": bool(r.day), "source": r.source,
            "seconds": log[r.pass_id]["seconds"], "mb": log[r.pass_id]["mb"],
            "fire_px": int(fire.sum()), "observed_px": int(use.sum()),
            "t7_anom_fire": float(np.median(feats["t7_anom"][fire])) if fire.any() else np.nan,
            "t7_anom_fire_mean": float(np.mean(feats["t7_anom"][fire])) if fire.any() else np.nan,
            "dd10a_fire": float(np.median(feats["dd_10_anom"][fire])) if fire.any() else np.nan,
            "dd10a_nofire": float(np.median(feats["dd_10_anom"][nofire])),
            "good_points": int(goodp.sum()),
            "good_points_dropped": int((~keep[rr[goodp], cc[goodp]]).sum()),
            "good_points_observed_share": lab["points_good_observed"] / max(lab["points_good"], 1),
            "fdc_alarms_observed": int((use & (feats["fdc_fire"] > 0)).sum()),
        })
        if fig_data is None or fire.sum() > fig_data[0]:
            fig_data = (int(fire.sum()), r.pass_id, feats["t7"], lab, use)
    df = pd.DataFrame(rows)
    df.to_csv(RES / "trial_results.csv", index=False)
    b = df[df.built]

    est_s_per_pass = wall / max(len(b), 1)
    checks = {
        "C1_fire_warmer_than_neighbours_K": {"value": round(float(b.t7_anom_fire_mean.mean()), 2),
                                             "pass": bool(b.t7_anom_fire_mean.mean() >= 1.0)},
        "C2_history_found_share": {"value": round(len(b) / len(df), 3), "pass": bool(len(b) / len(df) >= 0.95)},
        "C3_cost": {"mb_per_pass": round(float(b.mb.mean()), 1), "wall_s_per_pass_4_workers": round(est_s_per_pass, 1),
                    "hours_for_2000_passes": round(2000 * est_s_per_pass / 3600, 1),
                    "gb_for_2000_passes": round(2000 * float(b.mb.mean()) / 1000, 1)},
        "C4_points_on_dropped_land_share": {"value": round(b.good_points_dropped.sum() / max(b.good_points.sum(), 1), 5),
                                            "pass": bool(b.good_points_dropped.sum() / max(b.good_points.sum(), 1) <= 0.005)},
        "C5_points_observed_share_median": {"value": round(float(b.good_points_observed_share.median()), 3),
                                            "pass": bool(b.good_points_observed_share.median() >= 0.5)},
        "C6_time_inputs_react": {"fire": round(float(b.dd10a_fire.median()), 3), "nofire": round(float(b.dd10a_nofire.median()), 3),
                                 "pass": bool(b.dd10a_fire.median() > b.dd10a_nofire.median())},
    }
    (RES / "checks.json").write_text(json.dumps(checks, indent=1), encoding="utf-8")
    print(df.to_string())
    print(json.dumps(checks, indent=1))

    if fig_data:
        _, pid, t7, lab, use = fig_data
        fig, ax = plt.subplots(1, 3, figsize=(15, 5.5))
        ax[0].imshow(t7, cmap="inferno", vmin=270, vmax=330)
        ax[0].set_title(f"{pid}: band 7 temperature (K)")
        ax[1].imshow(np.where(use, 1, np.where(lab["observed"], 0.5, 0)), cmap="Greys_r")
        ax[1].set_title("white = used (VIIRS looked, ±5 min)")
        yy, xx = np.nonzero(lab["label"] & use)
        ax[2].imshow(t7, cmap="Greys_r", vmin=270, vmax=330)
        ax[2].scatter(xx, yy, s=2, c="red")
        ax[2].set_title(f"red = VIIRS fire pixels ({len(yy)})")
        for a in ax:
            a.set_xticks([])
            a.set_yticks([])
        fig.tight_layout()
        fig.savefig(RES / "trial_example.png", dpi=90)


if __name__ == "__main__":
    main()
