"""Stage 4.8, step 1b: from burn scars to a probability of fire for each unproven afternoon spot (plan, section 13).

In: the parts written by s4_8_scars.py. Out, in results/stage4/scars_train/: soft.csv (date, event, p) and soft.json (the sums).
Run:  python -X utf8 pipeline/s4_8_labels.py --parts <folder with part_*.parquet>
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s3_3_scorecard as S  # noqa: E402
from s4_8_scars import FOLDER  # noqa: E402

HA, LOW, HIGH, MIN_GAP = 5, .02, .6, .10
BANDS = [-90, -28, -20, 90]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts", required=True)
    R = pd.concat([pd.read_parquet(f) for f in sorted(Path(ap.parse_args().parts).rglob("part_*.parquet"))], ignore_index=True)
    assert len(R) == len(pd.read_csv(FOLDER / "list.csv")) and not R.duplicated(["date", "event", "group"]).any()
    V = pd.read_parquet(S.S2 / "viirs_points.parquet", columns=["lat", "lon", "t", "type"],
                        filters=[("t", ">=", pd.Timestamp("2019-01-01")), ("t", "<=", pd.Timestamp("2024-03-01"))])
    V = V[V.type == 0]
    ok = (R.state == "ok").values
    near = S.Near(V.lat.values, V.lon.values, S.secs(V.t)).times(R.lat.values[ok], R.lon.values[ok])
    a, b = (S.secs(R.loc[ok, k]) for k in ("before", "after"))
    other = np.zeros(len(R), int)
    other[ok] = [int(((t >= x) & (t <= y)).sum()) for t, x, y in zip(near, a, b)]
    R["use"] = ok & ((R.group == "real") | (other == 0))
    R["scar"] = R.scar_ha.fillna(0) >= HA
    R["band"] = pd.cut(R.lat, BANDS, labels=["south of 28S", "20-28S", "north of 20S"]).astype(str)
    rep, U = {}, R[R.group == "unproven"].copy()
    U["p"] = np.nan
    for z in sorted(R.band.unique()):
        g = R[R.use & (R.band == z)].groupby("group").scar.agg(["mean", "size"])
        r, c, u = (float(g["mean"][k]) for k in ("real", "refuted", "unproven"))
        rep[z] = {"with_scar": {"real": round(r, 3), "refuted": round(c, 3), "unproven": round(u, 3)}, "n": g["size"].to_dict()}
        if r - c < MIN_GAP:
            rep[z]["result"] = "scars say nothing here: R04's labels stay"
            continue
        pi = float(np.clip((u - c) / (r - c), LOW, HIGH))
        yes, no = pi * r / (pi * r + (1 - pi) * c), pi * (1 - r) / (pi * (1 - r) + (1 - pi) * (1 - c))
        m = U.band == z
        U.loc[m, "p"] = np.where(~U.use[m], pi, np.where(U.scar[m], yes, no))
        rep[z].update(raw_share=round((u - c) / (r - c), 3), share_of_fires=round(pi, 3), p_with_scar=round(yes, 3), p_without=round(no, 3))
    rep["spots"], rep["with_answer"], rep["mean_p"] = len(U), int(U.p.notna().sum()), round(float(U.p.mean()), 3)
    rep["states"] = R.state.str[:30].value_counts().head(6).to_dict()
    U[U.p.notna()][["date", "event", "p"]].round(4).to_csv(FOLDER / "soft.csv", index=False)
    (FOLDER / "soft.json").write_text(json.dumps(rep, indent=1, default=int), encoding="utf-8")
    print(json.dumps(rep, indent=1, default=int))


if __name__ == "__main__":
    main()
