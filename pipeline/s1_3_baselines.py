"""Stage 1.3: score two simple methods on the test set. Any model (step 1.4) must beat these.

1. NOAA FDC: NOAA's own GOES fire product (codes in fires.config.FDC_FIRE_CODES).
2. Threshold rule: alarm if d_anom (how much more the 3.9-11 µm difference is than in the 7×7 neighbourhood)
   is above a threshold; one threshold for day, one for night, both picked on the TRAINING set only (best F1).

Scoring: 3×3-pixel tolerance (src/fires/scoring.py), on the test tiles of results/split_v1/tiles.csv.
Sanity target (set in advance): FDC precision against VIIRS >= 0.7 (literature 0.85-0.95 with a 3×3 buffer,
research/05_datasets.md [S12]). Much lower would point to misaligned labels.

Note: the dataset is tiles around fires plus some fire-free tiles, not the whole country, so the absolute
precision is higher than it would be on whole images. Comparing methods on the same tiles is fair.

Run:  uv run python -I -X utf8 pipeline/s1_3_baselines.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires.config import DATA, RESULTS  # noqa: E402
from fires.scoring import best_threshold, score  # noqa: E402

RES = RESULTS / "baselines_v1"
FRP_BINS = [(0, 10, "small (< 10 MW)"), (10, 50, "medium (10-50 MW)"), (50, np.inf, "large (≥ 50 MW)")]


def load():
    cols = ["pass_id", "tile", "row", "col", "label", "label_near", "d_anom", "sza", "fdc_fire", "frp_viirs"]
    df = pd.read_parquet(DATA / "dataset_v1" / "dataset_v1.parquet", columns=cols)
    tiles = pd.read_csv(RESULTS / "split_v1" / "tiles.csv")
    df = df.merge(tiles[tiles.kept][["pass_id", "tile", "side"]], on=["pass_id", "tile"])
    df["night"] = df.sza > 90
    return df


def main():
    RES.mkdir(parents=True, exist_ok=True)
    df = load()
    train = df[df.side == "train"].reset_index(drop=True)
    test = df[df.side == "test"].reset_index(drop=True)

    # pick the rule's thresholds on TRAIN only
    thr = {}
    for night in (False, True):
        part = train[train.night == night].reset_index(drop=True)
        t, s = best_threshold(part, part.d_anom.values)
        thr[night] = t
        print(f"train {'night' if night else 'day'}: d_anom > {t:.2f} K  (train F1 {s['f1']:.3f})")
    rule = test.d_anom.values > np.where(test.night, thr[True], thr[False])
    methods = {"NOAA FDC": test.fdc_fire.values == 1, "Threshold rule": rule}

    rows = []
    for name, alarm in methods.items():
        for subset, m in [("all", np.ones(len(test), bool)), ("day", ~test.night.values), ("night", test.night.values)]:
            sub = test[m].reset_index(drop=True)
            rows.append({"method": name, "subset": subset, **score(sub, alarm[m])})
    tab = pd.DataFrame(rows)
    tab.to_csv(RES / "scores.csv", index=False)

    # recall by fire size (VIIRS fire power); only recall, since alarms have no size
    from fires.scoring import neighbour_max
    fire = test.label.values == 1
    rec = []
    for name, alarm in methods.items():
        found = neighbour_max(test, alarm.astype(float))[fire] > 0
        frp = test.frp_viirs.values[fire]
        for lo, hi, lab in FRP_BINS:
            m = (frp >= lo) & (frp < hi)
            rec.append({"method": name, "fire size": lab, "fire pixels": int(m.sum()), "recall": found[m].mean()})
    rec = pd.DataFrame(rec)
    rec.to_csv(RES / "recall_by_size.csv", index=False)

    fdc_p = tab[(tab.method == "NOAA FDC") & (tab.subset == "all")].precision.iloc[0]
    f = lambda x: f"{x:.2f}"  # noqa: E731
    lines = [
        "# Baselines v1: the scores to beat",
        "",
        "Made by `pipeline/s1_3_baselines.py`. Stage 1.3 of `research/11_model_plan.md`. Test set = February and",
        "October 2026 (`results/split_v1/README.md`). Scored with a 3×3-pixel tolerance.",
        "",
        "## Methods",
        "",
        "- **NOAA FDC**: NOAA's own fire product for GOES (codes 10, 11, 30, 31).",
        f"- **Threshold rule**: alarm if `d_anom` > {thr[False]:.1f} K by day or > {thr[True]:.1f} K at night."
        " Thresholds picked on the training set only.",
        "",
        "## Scores on the test set",
        "",
        "| Method | Subset | Alarms | Correct alarms | Precision | VIIRS fire pixels | Found | Recall | F1 |",
        "|---|---|---|---|---|---|---|---|---|",
        *[f"| {r.method} | {r.subset} | {r.alarms} | {r.alarms_correct} | {f(r.precision)} | {r.fire_pixels} | "
          f"{r.fire_found} | {f(r.recall)} | **{f(r.f1)}** |" for r in tab.itertuples()],
        "",
        "## Recall by fire size (VIIRS fire power, FRP)",
        "",
        "| Method | Fire size | VIIRS fire pixels | Recall |",
        "|---|---|---|---|",
        *[f"| {r.method} | {r._2} | {r._3} | {f(r.recall)} |" for r in rec.itertuples()],
        "",
        "## Sanity check",
        "",
        f"- NOAA FDC precision against VIIRS: **{f(fdc_p)}** (target ≥ 0.70; literature 0.85–0.95 with 3×3) "
        f"{'✅' if fdc_p >= 0.7 else '❌'}",
        "",
        "## How to read this",
        "",
        "- Precision: of the alarms, the share that were real (VIIRS) fires. Recall: of the VIIRS fire pixels, the",
        "  share that got an alarm. F1 combines both.",
        "- The dataset is tiles around fires plus some fire-free tiles, not whole images, so precision here is",
        "  higher than it would be over all of Argentina. Comparing methods on the same tiles is still fair.",
        "- Most VIIRS fires are small (median about 7 MW); a 2 km GOES pixel often can't see them. That's why recall",
        "  is low for every method, and why recall on large fires matters most.",
        "",
    ]
    (RES / "README.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
