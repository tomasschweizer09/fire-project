"""Stage 1.2: split dataset v1 into train and test BY DATE, with no fire on both sides.

Rule (decided before looking at any scores):
- train = overpasses in Jan, Aug, Sep 2026; test = Feb and Oct 2026.
  Feb brings Patagonia and summer fires into the test, Oct the northern spring.
- A fire that burns across the boundary (e.g. Chubut, late Jan into Feb) stays only on the side holding most
  of its fire pixels; tiles with that fire on the other side are dropped (not moved, so the split stays by date).
- Fires = fire pixels within 50 km and 14 days of each other, chained (src/fires/events.py).

Targets (set in advance): 0 fires on both sides; test >= 15 overpasses, >= 5 day and >= 5 night,
>= 300 fire pixels, includes Patagonia; train >= 1000 fire pixels; < 25% of fire pixels dropped.

Writes results/split_v1/tiles.csv (one row per tile: side, kept) and results/split_v1/README.md.
Run:  uv run python -I -X utf8 pipeline/s1_2_split.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires.config import DATA, RESULTS  # noqa: E402
from fires.events import event_ids  # noqa: E402

TRAIN_MONTHS = (1, 8, 9)
TEST_MONTHS = (2, 10)
RES = RESULTS / "split_v1"


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(a))


def main():
    RES.mkdir(parents=True, exist_ok=True)
    cols = ["pass_id", "tile", "tile_kind", "lat", "lon", "label", "scan_start", "sza"]
    df = pd.read_parquet(DATA / "dataset_v1" / "dataset_v1.parquet", columns=cols)
    month = df.scan_start.dt.month
    df["side"] = np.where(month.isin(TRAIN_MONTHS), "train", np.where(month.isin(TEST_MONTHS), "test", "none"))
    assert (df.side != "none").all()

    fire = df[df.label == 1].copy()
    fire["event"] = event_ids(fire)
    sides_per_event = fire.groupby("event").side.nunique()
    shared = sides_per_event[sides_per_event > 1].index
    # the side with most fire pixels keeps the event
    counts = fire[fire.event.isin(shared)].groupby(["event", "side"]).size().unstack(fill_value=0)
    keep_side = counts.idxmax(axis=1)
    lose = fire[fire.event.isin(shared) & (fire.side != fire.event.map(keep_side))]
    drop_tiles = set(zip(lose.pass_id, lose.tile))

    tiles = (df.groupby(["pass_id", "tile"])
             .agg(side=("side", "first"), tile_kind=("tile_kind", "first"), fire_pixels=("label", "sum"),
                  night=("sza", lambda s: bool((s > 90).mean() > 0.5)))
             .reset_index())
    tiles["kept"] = [(p, t) not in drop_tiles for p, t in zip(tiles.pass_id, tiles.tile)]

    # Tiles without VIIRS fire (NOAA-only and random) can still show a fire from the other side, e.g. a
    # February tile where NOAA saw the Chubut fire but VIIRS didn't. Drop those too: any fire-free tile
    # within 50 km and 14 days of a fire kept on the other side.
    kept_fire = fire.merge(tiles[tiles.kept][["pass_id", "tile"]], on=["pass_id", "tile"])
    box = df.groupby(["pass_id", "tile"]).agg(lat0=("lat", "min"), lat1=("lat", "max"), lon0=("lon", "min"),
                                               lon1=("lon", "max"), t=("scan_start", "first")).reset_index()
    tiles = tiles.merge(box, on=["pass_id", "tile"])
    near_other = np.zeros(len(tiles), bool)
    for side in ("train", "test"):
        other = kept_fire[kept_fire.side != side]
        m = ((tiles.side == side) & (tiles.fire_pixels == 0)).values
        tb = tiles[m]
        lat = np.clip(other.lat.values[None, :], tb.lat0.values[:, None], tb.lat1.values[:, None])
        lon = np.clip(other.lon.values[None, :], tb.lon0.values[:, None], tb.lon1.values[:, None])
        km = haversine_km(lat, lon, other.lat.values[None, :], other.lon.values[None, :])
        days = np.abs((tb.t.values[:, None] - other.scan_start.values[None, :]) / np.timedelta64(1, "D"))
        near_other[np.where(m)[0]] = ((km <= 50) & (days <= 14)).any(axis=1)
    n_near_dropped = int((near_other & tiles.kept).sum())
    tiles["kept"] = tiles.kept & ~near_other
    tiles = tiles.drop(columns=["lat0", "lat1", "lon0", "lon1", "t"])
    tiles.to_csv(RES / "tiles.csv", index=False)

    # ---- checks
    n_both = int((kept_fire.groupby("event").side.nunique() > 1).sum())
    k = tiles[tiles.kept]
    passes = pd.read_csv(RESULTS / "dataset_v1" / "passes_selected.csv")
    passes["side"] = passes.pass_id.map(tiles.drop_duplicates("pass_id").set_index("pass_id").side)
    tp = passes[passes.side == "test"]
    test_fire = int(k[k.side == "test"].fire_pixels.sum())
    train_fire = int(k[k.side == "train"].fire_pixels.sum())
    dropped_share = 1 - (test_fire + train_fire) / int(tiles.fire_pixels.sum())
    # Patagonia measured on the fire pixels actually kept in test (south of 37°S), not on the overpass's
    # main province: a February overpass can be "Chubut" while its Chubut tiles were dropped above.
    kept_test_fire = kept_fire[kept_fire.side == "test"]
    n_pat = int((kept_test_fire.lat < -37).sum())
    test_pat = [f"{n_pat} fire pixels south of 37°S"]
    checks = [
        ("No fire on both sides", f"{n_both} fires ({len(shared)} found and fixed by dropping tiles)", n_both == 0, "0"),
        ("Test overpasses", f"{len(tp)}", len(tp) >= 15, "≥ 15"),
        ("Test day / night", f"{(tp.daynight == 'day').sum()} / {(tp.daynight == 'night').sum()}",
         min((tp.daynight == "day").sum(), (tp.daynight == "night").sum()) >= 5, "≥ 5 each"),
        ("Test fire pixels", f"{test_fire}", test_fire >= 300, "≥ 300"),
        ("Test includes Patagonia", test_pat[0], n_pat >= 20, "≥ 20 fire pixels south of 37°S"),
        ("Train fire pixels", f"{train_fire}", train_fire >= 1000, "≥ 1000"),
        ("Fire-free tiles dropped (near a fire of the other side)", f"{n_near_dropped} of "
         f"{int((tiles.fire_pixels == 0).sum())}", True, "(info)"),
        ("Fire pixels dropped", f"{dropped_share:.1%} ({len(drop_tiles)} tiles)", dropped_share < 0.25, "< 25%"),
    ]
    real = [c for c in checks if c[3] != "(info)"]
    n_ok = sum(c[2] for c in real)
    side_tab = (k.groupby("side").agg(overpasses=("pass_id", "nunique"), tiles=("tile", "size"),
                                      fire_pixels=("fire_pixels", "sum")).reindex(["train", "test"]).astype(int))

    lines = [
        "# Split v1: train and test",
        "",
        "Made by `pipeline/s1_2_split.py`. Stage 1.2 of `research/11_model_plan.md`.",
        "",
        f"**Result: {n_ok} of {len(real)} checks passed.**",
        "",
        "## Rule",
        "",
        "- **Train:** overpasses in January, August and September 2026. **Test:** February and October 2026.",
        "- Split by date, never by pixel: neighbouring pixels of one fire are almost copies of each other, so a",
        "  pixel split would let the model 'see the exam' during training.",
        "- A fire burning across the boundary (fire pixels within 50 km and 14 days, chained) stays on the side with most of",
        "  its fire pixels; its tiles on the other side are dropped.",
        "",
        "## Checks",
        "",
        "| Check | Result | Target | Pass? |",
        "|---|---|---|---|",
        *[f"| {n} | {r} | {t} | {'—' if t == '(info)' else '✅' if ok else '❌'} |" for n, r, ok, t in checks],
        "",
        "## Sizes (after dropping)",
        "",
        "| Side | Overpasses | Tiles | Fire pixels |",
        "|---|---|---|---|",
        *[f"| {s} | {row.overpasses} | {row.tiles} | {row.fire_pixels} |" for s, row in side_tab.iterrows()],
        "",
        "Fires that crossed the boundary:",
        "",
        "| Fire (event) | Train pixels | Test pixels | Kept on |",
        "|---|---|---|---|",
    ]
    ev = fire.groupby("event").agg(lat=("lat", "mean"), lon=("lon", "mean"),
                                   first=("scan_start", "min"), last=("scan_start", "max"))
    for e, row in counts.iterrows():
        g = ev.loc[e]
        name = f"{g.lat:.1f}°, {g.lon:.1f}° ({g['first']:%d %b}–{g['last']:%d %b})"
        lines.append(f"| {name} | {row.get('train', 0)} | {row.get('test', 0)} | {keep_side[e]} |")
    lines += ["", "The list of tiles and their side is in `tiles.csv` (used by steps 1.3 and 1.4).", ""]
    (RES / "README.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
