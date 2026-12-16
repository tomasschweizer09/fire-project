"""Stage 2.6b: descriptive breakdowns of the test result for the model card (test_plan.md step 2: "Further
breakdowns for the model card, descriptive only: day / night, fire size, Argentina").

Uses the same whole-image outputs, labels, pooling (test + Corrientes inside its box) and frozen thresholds as
s2_6_score_whole.py. Nothing is tuned; the criteria are not re-read here.

Writes results/model_v2/model_card_breakdowns.json:
- per-fire detection by VIIRS fire power (FRP) band, for E13, NOAA strict, NOAA all codes and B04;
- the same scores inside the Argentina bounding box (config.ARG_BOX; a box, so it also holds bits of Chile,
  Uruguay, Paraguay and Brazil);
- alarms and unconfirmed alarms per image (alarms with no VIIRS fire within 3x3), at VIIRS overpass times only.

Run:  uv run python -X utf8 pipeline/s2_6_model_card.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fires import modeling2 as M  # noqa: E402
from fires.config import ARG_BOX, RESULTS  # noqa: E402
from fires.scoring2 import Scorer  # noqa: E402
from s2_6_score_whole import load, summary  # noqa: E402

OUT = RESULTS / "model_v2"
FRP_BANDS = [(0, 5), (5, 10), (10, 50), (50, 100), (100, np.inf)]


def by_frp(sc):
    cl = sc.cl
    out = {}
    for lo, hi in FRP_BANDS:
        m = (cl.frp.values >= lo) & (cl.frp.values < hi)
        name = f"{lo}-{hi:g} MW" if np.isfinite(hi) else f">={lo} MW"
        out[name] = {"fires": int(m.sum()), "found": round(float((cl.nmax.values[m] > 0.5).mean()), 4) if m.any() else None}
    return out


def per_image(df, a):
    w = df.w.values
    n = df.pass_id.nunique()
    alarms = float((w * a).sum())
    unconfirmed = float((w * (a.astype(bool) & (df.label_near.values != 1))).sum())
    return {"images": int(n), "alarm_pixels_per_image": round(alarms / n, 2),
            "unconfirmed_alarm_pixels_per_image": round(unconfirmed / n, 2)}


def main():
    model = "E13"
    df = load("test_v2", model)
    co = load("corrientes_v2", model, box=M.CORR_BOX)
    df = pd.concat([df, co], ignore_index=True)
    df["pass_id"] = df.pass_id.astype(str).astype("category")
    t_model = json.loads((OUT / "frozen_threshold.json").read_text())["threshold"]
    ex = pd.read_csv(OUT / "experiments.csv")
    t_b04 = float(ex[(ex.id == "B04") & (ex.run == "r3")].threshold_all_val.iloc[0])
    alarms = {"E13": (df[model].values > t_model).astype(float),
              "noaa_strict": (df.fdc_fire.values >= 4).astype(float),
              "noaa_all": (df.fdc_fire.values > 0).astype(float),
              "B04": (df.B04.values > t_b04).astype(float)}
    print(f"{df.pass_id.nunique()} passes, {len(df):,} rows", flush=True)
    res = {"set": "test_v2 + corrientes_v2 (inside box)", "threshold": t_model, "b04_threshold": t_b04,
           "fire_size": {}, "per_image": {}, "argentina_box": {"box": ARG_BOX}}
    w, s, e, n = ARG_BOX
    arg = (df.lon.between(w, e) & df.lat.between(s, n)).values
    sub = df[arg].copy()
    sub["pass_id"] = sub.pass_id.cat.remove_unused_categories()
    res["argentina_box"]["passes"] = int(sub.pass_id.nunique())
    for k, a in alarms.items():
        sc = Scorer(df, a)
        res["fire_size"][k] = by_frp(sc)
        res["per_image"][k] = per_image(df, a)
        res["argentina_box"][k] = summary(Scorer(sub, a[arg]))
        print(k, "done", flush=True)
    (OUT / "model_card_breakdowns.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
