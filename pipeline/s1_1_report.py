"""Stage 1.1 quality report: checks dataset v1 against the criteria in research/11_model_plan.md and writes
results/dataset_v1/README.md (+ pictures, summary.csv). Also joins the per-overpass files into one table.

Run:  uv run python -I -X utf8 pipeline/s1_1_report.py
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires.config import DATA, RESULTS  # noqa: E402
from fires.features import DESCRIPTIONS, FEATURES  # noqa: E402

OUT = DATA / "dataset_v1"
RES = RESULTS / "dataset_v1"


def folder_gb(p: Path):
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / 1e9 if p.exists() else 0.0


def count_events(fire_px, cell_deg=1.0, gap_days=14):
    """Separate fires ≈ grid cells with fire, where a cell seen again within gap_days is the same fire.
    Default is the strict version (1° ≈ 100 km cells, 14 days), so the count is not overstated."""
    if fire_px.empty:
        return 0
    f = fire_px.assign(cell=(fire_px.lat / cell_deg).round().astype(int).astype(str) + "_" +
                       (fire_px.lon / cell_deg).round().astype(int).astype(str),
                       date=fire_px.scan_start.dt.normalize())
    f = f[["cell", "date"]].drop_duplicates().sort_values(["cell", "date"])
    new = (f.cell != f.cell.shift()) | (f.date.diff() > pd.Timedelta(days=gap_days))
    return int(new.sum())


def main():
    sel = pd.read_csv(RES / "passes_selected.csv", parse_dates=["t_med"])
    log = [json.loads(line) for line in open(OUT / "build_log.jsonl", encoding="utf-8")]
    log = pd.DataFrame(log).drop_duplicates("pass_id", keep="last")
    files = sorted((OUT / "passes").glob("*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df.to_parquet(OUT / "dataset_v1.parquet", index=False)

    ok = sel.merge(log, on="pass_id", how="left")
    ok_passes = ok[ok.status == "ok"]
    summary = ok[["pass_id", "sat", "t_med", "daynight", "top_province", "n_arg", "status", "scan_start",
                  "label_pixels_window", "fdc_pixels_window", "tiles_fire", "tiles_fdc_only", "tiles_random",
                  "rows", "rows_label1", "seconds"]]
    summary.to_csv(RES / "summary.csv", index=False)

    fire_px = df[df.label == 1]
    n_events = count_events(fire_px)
    n_events_loose = count_events(fire_px, 0.25, 3)
    n_fdc = int(df.fdc_fire.sum())
    n_fdc_near = int((df.fdc_fire & df.label_near).sum())
    med = df.groupby("label").d_anom.median()
    signal = float(med.get(1, np.nan) - med.get(0, np.nan))
    neg_share = ok_passes.apply(lambda r: (r.tiles_random + r.tiles_fdc_only) > 0, axis=1).mean()
    missing = float(1 - df.valid.mean())
    mem_gb = df.memory_usage(deep=True).sum() / 1e9
    raw_gb = folder_gb(DATA / "raw" / "goes")
    ds_gb = (OUT / "dataset_v1.parquet").stat().st_size / 1e9
    n_day = int((ok_passes.daynight == "day").sum())
    n_night = int((ok_passes.daynight == "night").sum())
    n_prov = ok_passes.top_province.nunique()

    checks = [
        ("Overpasses built without errors", f"{len(ok_passes)} of {len(sel)}", len(ok_passes) >= 50, "at least 50",
         "Enough separate moments in time to learn from and to test on."),
        ("Separate fires in the data", f"{n_events} strict count ({n_events_loose} loose)", n_events >= 50, "at least 50",
         "200 pixels of one fire teach about one fire. Variety of fires matters more than pixel count."),
        ("Day and night both covered", f"{n_day} day / {n_night} night", min(n_day, n_night) >= 20, "at least 20 each",
         "Fires look different by day (sun-heated ground) and by night (cold background)."),
        ("Regions covered", f"{n_prov} provinces (main province per overpass)", n_prov >= 6, "at least 6",
         "Chaco forest, Patagonian Andes, pampas grassland... the model must see them all."),
        ("Labels line up with the GOES image", f"fire pixels are {signal:+.1f} K warmer than neighbours vs non-fire",
         signal >= 1.0, "at least +1 K",
         "If VIIRS points were put on the wrong GOES pixels, there would be no difference here."),
        ("Fire-free examples present", f"{neg_share:.0%} of overpasses", neg_share >= 0.8, "at least 80%",
         "A model only shown fires would call everything fire. It needs 'no fire' examples, including hard ones."),
        ("Missing pixels", f"{missing:.2%}", missing < 0.01, "under 1%", "Gaps in the satellite data."),
        ("Fits in laptop memory", f"{mem_gb:.2f} GB in RAM", mem_gb < 3, "under 3 GB (laptop has 8)", "So training can run locally."),
        ("Raw downloads cleaned up", f"{raw_gb:.2f} GB left; dataset file {ds_gb:.2f} GB", raw_gb < 5, "under 5 GB",
         "Satellite files are deleted after cutting out what we need."),
    ]

    # ---- pictures ----
    qa = sorted((OUT / "qa").glob("*.npz"))
    pick = [qa[i] for i in np.linspace(0, len(qa) - 1, min(12, len(qa))).astype(int)] if qa else []
    if pick:
        fig, axes = plt.subplots(3, 4, figsize=(13, 10), constrained_layout=True)
        for ax in axes.ravel():
            ax.axis("off")
        for ax, f in zip(axes.ravel(), pick):
            z = np.load(f)
            ax.imshow(z["t7"], cmap="gray", vmin=np.nanpercentile(z["t7"], 1), vmax=np.nanpercentile(z["t7"], 99.5))
            fy, fx = np.where(z["fdc"] == 1)
            ax.scatter(fx, fy, s=40, facecolors="none", edgecolors="cyan", linewidths=1)
            ly, lx = np.where(z["label"] == 1)
            ax.scatter(lx, ly, s=8, c="red")
            ax.set_title(f"{f.stem}\n{float(z['lat']):.1f}°, {float(z['lon']):.1f}°", fontsize=9)
        fig.suptitle("Example fire tiles (64 × 64 GOES pixels ≈ 130 km). Grey = band 7 (3.9 µm). "
                     "Red = VIIRS label, cyan circle = NOAA's own product.", fontsize=11)
        fig.savefig(RES / "example_tiles.png", dpi=80)
        plt.close(fig)

    tiles = df.groupby(["pass_id", "tile"]).agg(lat=("lat", "mean"), lon=("lon", "mean"), kind=("tile_kind", "first"))
    fig, ax = plt.subplots(figsize=(6, 9), constrained_layout=True)
    for kind, col in [("random", "#9aa5b1"), ("fdc_only", "#1c7ed6"), ("fire", "#d9480f")]:
        t = tiles[tiles.kind == kind]
        ax.scatter(t.lon, t.lat, s=12, c=col, label=f"{kind} tiles ({len(t)})", alpha=0.7)
    ax.set_xlabel("longitude"); ax.set_ylabel("latitude"); ax.set_aspect(1.2)
    ax.legend(fontsize=9); ax.grid(alpha=0.3)
    ax.set_title("Where the dataset's tiles are (Argentina and neighbours)", fontsize=10)
    fig.savefig(RES / "tile_map.png", dpi=80)
    plt.close(fig)

    fig, ax = plt.subplots(1, 2, figsize=(12, 4.2), constrained_layout=True)
    for lab, col, name in [(0, "#9aa5b1", "no fire"), (1, "#d9480f", "fire (VIIRS)")]:
        s = df[df.label == lab]
        ax[0].hist(s.d_anom.clip(-10, 30), bins=80, density=True, alpha=0.6, color=col, label=name)
        ax[1].hist(s.t7_anom.clip(-10, 30), bins=80, density=True, alpha=0.6, color=col, label=name)
    ax[0].set_xlabel("d_anom: (T7−T14) minus neighbours (K)"); ax[1].set_xlabel("t7_anom: T7 minus neighbours (K)")
    for a in ax:
        a.set_yscale("log"); a.legend(); a.set_ylabel("share of pixels (log scale)")
    fig.suptitle("Do fire pixels look different? (each curve is normalised; fire pixels are far fewer)", fontsize=11)
    fig.savefig(RES / "feature_histograms.png", dpi=80)
    plt.close(fig)

    # ---- README ----
    n_pass = len(checks)
    n_ok = sum(c[2] for c in checks)
    lines = [
        "# Dataset v1: quality report",
        "",
        "Made by `pipeline/s1_1_report.py`. Stage 1.1 of `research/11_model_plan.md`.",
        "",
        f"**Result: {n_ok} of {n_pass} checks passed.**",
        "",
        "## What is in it",
        "",
        f"- **{len(df):,} rows**, one per GOES-19 pixel, from **{len(ok_passes)} VIIRS overpasses** in Jan, Feb, Aug, Sep and Oct 2026.",
        f"- **{int(df.label.sum()):,} pixels labelled fire** ({df.label.mean():.2%} of rows) "
        f"in about **{n_events} separate fires** (strict count: fire in the same ~100 km cell within 14 days = one fire; "
        f"a looser 25 km / 3-day rule gives {n_events_loose}).",
        f"- NOAA's own product flagged only **{n_fdc} pixels** in these tiles ({n_fdc_near} of them next to a VIIRS fire). "
        "Many VIIRS fires are too small for a 2 km GOES pixel to notice, so no GOES model can find all of them.",
        f"- Tiles: {int((tiles.kind == 'fire').sum())} with VIIRS fire, {int((tiles.kind == 'fdc_only').sum())} where only NOAA's product "
        f"saw fire (hard cases: false alarm or VIIRS miss), {int((tiles.kind == 'random').sum())} random fire-free tiles.",
        f"- File: `{OUT / 'dataset_v1.parquet'}` ({ds_gb:.2f} GB, outside the repo).",
        "",
        "## Checks",
        "",
        "| Check | Result | Target | Pass? | Why it matters |",
        "|---|---|---|---|---|",
    ]
    lines += [f"| {a} | {b} | {t} | {'✅' if p else '❌'} | {w} |" for a, b, p, t, w in checks]
    lines += ["", "## Columns the model will learn from", ""]
    lines += [f"- `{f}`: {DESCRIPTIONS[f]}" for f in FEATURES]
    lines += ["", "Other columns: `label` (1 = VIIRS saw fire in this pixel), `label_near` (fire within 1 pixel), "
              "`fdc_fire` (NOAA's product says fire), `lat`, `lon`, `pass_id`, `scan_start`.", "",
              "## Pictures", "", "![example tiles](example_tiles.png)", "", "![tile map](tile_map.png)", "",
              "![histograms](feature_histograms.png)", "", "## Known limits (honest list)", "",
              "- Labels are VIIRS detections, not ground truth: small or cloud-covered fires are missed, and VIIRS points can be a "
              "pixel or two off from GOES (no terrain correction yet).",
              "- VIIRS only reports fires, not where it looked. Fire-free tiles are taken within 300 km of that overpass's fires, "
              "where VIIRS must have been looking.",
              "- One GOES scan per overpass, matched by time (scan start + 7 min ≈ VIIRS time). VIIRS crosses Argentina over "
              "several minutes, so some pixels are a few minutes apart.",
              "- 2026 only (GOES-19 era). Fires in the same place on nearby dates are related: step 1.2 must split by date.",
              ""]
    failed = ok[ok.status != "ok"]
    if len(failed):
        lines += ["## Overpasses that failed", ""] + [f"- {r.pass_id}: {r.status}" for r in failed.itertuples()] + [""]
    (RES / "README.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:14]))
    for a, b, p, t, _ in checks:
        print(("PASS " if p else "FAIL ") + f"{a}: {b} (target {t})")


if __name__ == "__main__":
    main()
