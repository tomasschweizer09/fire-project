"""Stage 3.4: choose the new training images, at hours VIIRS never sees (training years only, Apr 2019 - Dec 2023).

1. Terra passes: every Terra overpass with fire points is fitted to its orbit (src/fires/orbit.py, TERRA), as VIIRS
   passes were. Of those seeing >= 30% of Argentina: 200 day and 200 night passes, half at random and half weighted
   towards passes with many fire points in Argentina (the stage 2 rule).
2. "Off-hour" images: 300 random GOES images between 04:00-09:59 and 17:00-20:59 Argentine time, where no satellite
   gives labels. They only teach what is NOT fire (pipeline/s3_4_tables.py).
The Corrientes hold-out window (18 Dec 2021 - 30 Mar 2022) is left out completely.

Run:  uv run python -X utf8 pipeline/s3_4_select.py    -> results/stage3/train_images.csv, stage2/terra_passes.parquet
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import goes, orbit  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

S2 = DATA / "stage2"
SEED = 4
TRAIN = (pd.Timestamp("2019-04-03"), pd.Timestamp("2023-12-31"))
HOLD = (pd.Timestamp("2021-12-18"), pd.Timestamp("2022-03-30"))
OFF_HOURS = [4, 5, 6, 7, 8, 9, 17, 18, 19, 20]


def more_off(n, seed, out):
    """Round 2 (2026-12-18): n more off-hour images, same rule, new seed, none already chosen."""
    rng = np.random.default_rng(seed)
    old = set(pd.read_csv(RESULTS / "stage3" / "train_images.csv").pass_id)
    days = pd.date_range(TRAIN[0], TRAIN[1] - pd.Timedelta(days=1))
    days = days[~((days >= HOLD[0]) & (days <= HOLD[1]))]
    t = pd.DatetimeIndex(rng.choice(days.values, n)) + pd.to_timedelta(rng.choice(OFF_HOURS, n) + 3, "h") \
        + pd.to_timedelta(rng.integers(0, 6, n) * 10, "min")
    O = pd.DataFrame({"pass_id": "OFF_" + t.strftime("%Y%m%dT%H%M"), "sat": "none", "t_med": t, "lat_med": -35.0,
                      "lon_med": -64.0, "how": "random", "kind": "off2", "split": "train"}).drop_duplicates("pass_id")
    O = O[~O.pass_id.isin(old)]
    O.to_csv(out, index=False)
    print(len(O), "more off-hour images ->", out)


def main():
    if "--more_off" in sys.argv:
        more_off(int(sys.argv[sys.argv.index("--more_off") + 1]), 6, RESULTS / "stage3" / "train_images_r2.csv")
        return
    rng = np.random.default_rng(SEED)
    gz = np.load(S2 / "grid.npz")
    grid = goes.Grid.from_saved(*gz["proj"], gz["x"], gz["y"])
    arg = np.load(S2 / "masks_s3.npz")["arg"]
    ar, ac = np.nonzero(arg)
    k = rng.choice(len(ar), 1500, replace=False)
    glat, glon = gz["lat"][ar[k], ac[k]], gz["lon"][ar[k], ac[k]]

    M = pd.read_parquet(S2 / "modis_points.parquet", filters=[("sat", "==", "Terra")])
    M = M[(M.t >= TRAIN[0]) & (M.t < TRAIN[1]) & ~M.t.between(*HOLD)]
    r, c = grid.rowcol(M.lon.values, M.lat.values)
    r, c = r - int(gz["rows"][0]), c - int(gz["cols"][0])
    ok = (r >= 0) & (r < arg.shape[0]) & (c >= 0) & (c < arg.shape[1])
    M["arg"] = False
    M.loc[ok, "arg"] = arg[r[ok], c[ok]]
    h = (M.groupby("pass_id").t.median() - pd.Timedelta(hours=3)).dt.hour
    day = pd.DataFrame({"day": (h > 6) & (h < 18)})
    rows = []
    for y, my in M.groupby(M.t.dt.year):
        n = my.groupby("pass_id").size()
        ids = rng.choice(n[n >= 30].index, 80, replace=False)
        ltan, share = orbit.calibrate_ltan(my[my.pass_id.isin(ids)], day, np.arange(21.5, 23.0, 1 / 60), orbit.TERRA)
        print(y, "LTAN", round(ltan, 3), "points in swath", round(share, 4), flush=True)
        for pid, g in my.groupby("pass_id"):
            d = bool(day.day[pid])
            node, xt, dt = orbit.fit_pass(g.lat.values, g.lon.values, g.t, ltan, d, o=orbit.TERRA)
            gx, _ = orbit.view_grid(glat, glon, node, ltan, d, o=orbit.TERRA)
            rows.append({"pass_id": pid, "sat": "TERRA", "t_med": g.t.median(), "n": len(g), "n_arg": int(g["arg"].sum()),
                         "day": d, "ltan": ltan, "t_node_s": node, "lat_med": float(g.lat.median()),
                         "lon_med": float(g.lon.median()), "max_abs_dt_s": float(np.abs(dt).max()),
                         "cover_arg": float((np.abs(gx) <= orbit.TERRA.half).mean())})
    P = pd.DataFrame(rows)
    P.to_parquet(S2 / "terra_passes.parquet", index=False)
    C = P[(P.cover_arg >= 0.3) & (P.max_abs_dt_s <= 120)]
    print(len(P), "Terra passes,", len(C), "eligible")
    out = []
    for d in (True, False):
        c = C[C.day == d]
        a = rng.choice(c.index, 100, replace=False)
        rest = c.drop(a)
        w = np.sqrt(rest.n_arg + 1.0)
        b = rng.choice(rest.index, 100, replace=False, p=w / w.sum())
        out += [C.loc[a].assign(how="random"), C.loc[b].assign(how="fire-weighted")]
    T = pd.concat(out).assign(kind="terra")
    days = pd.date_range(TRAIN[0], TRAIN[1] - pd.Timedelta(days=1))
    days = days[~((days >= HOLD[0]) & (days <= HOLD[1]))]
    t = pd.DatetimeIndex(rng.choice(days.values, 300)) + pd.to_timedelta(rng.choice(OFF_HOURS, 300) + 3, "h") \
        + pd.to_timedelta(rng.integers(0, 6, 300) * 10, "min")
    O = pd.DataFrame({"pass_id": "OFF_" + t.strftime("%Y%m%dT%H%M"), "sat": "none", "t_med": t, "lat_med": -35.0,
                      "lon_med": -64.0, "how": "random", "kind": "off"}).drop_duplicates("pass_id")
    S = pd.concat([T, O], ignore_index=True).sample(frac=1, random_state=SEED)
    S["split"] = "train"
    S.to_csv(RESULTS / "stage3" / "train_images.csv", index=False)
    S["local_hour"] = (S.t_med - pd.Timedelta(hours=3)).dt.hour
    print(S.groupby(["kind", "local_hour"]).size().to_string())
    print(S[S.kind == "terra"].groupby(["day", "how"]).n_arg.describe()[["count", "50%", "max"]].to_string())


if __name__ == "__main__":
    main()
