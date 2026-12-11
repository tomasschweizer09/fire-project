# Split v1: train and test

Made by `pipeline/s1_2_split.py`. Stage 1.2 of `research/11_model_plan.md`.

**Result: 7 of 7 checks passed.**

## Rule

- **Train:** overpasses in January, August and September 2026. **Test:** February and October 2026.
- Split by date, never by pixel: neighbouring pixels of one fire are almost copies of each other, so a
  pixel split would let the model 'see the exam' during training.
- A fire burning across the boundary (fire pixels within 50 km and 14 days, chained) stays on the side with most of
  its fire pixels; its tiles on the other side are dropped.

## Checks

| Check | Result | Target | Pass? |
|---|---|---|---|
| No fire on both sides | 0 fires (19 found and fixed by dropping tiles) | 0 | ✅ |
| Test overpasses | 24 | ≥ 15 | ✅ |
| Test day / night | 12 / 12 | ≥ 5 each | ✅ |
| Test fire pixels | 683 | ≥ 300 | ✅ |
| Test includes Patagonia | 32 fire pixels south of 37°S | ≥ 20 fire pixels south of 37°S | ✅ |
| Train fire pixels | 1463 | ≥ 1000 | ✅ |
| Fire-free tiles dropped (near a fire of the other side) | 26 of 291 | (info) | — |
| Fire pixels dropped | 8.4% (38 tiles) | < 25% | ✅ |

## Sizes (after dropping)

| Side | Overpasses | Tiles | Fire pixels |
|---|---|---|---|
| train | 36 | 485 | 1463 |
| test | 24 | 316 | 683 |

Fires that crossed the boundary:

| Fire (event) | Train pixels | Test pixels | Kept on |
|---|---|---|---|
| -42.6°, -71.5° (13 Jan–22 Feb) | 124 | 78 | train |
| -38.1°, -72.4° (07 Jan–06 Feb) | 5 | 3 | train |
| -23.4°, -59.0° (27 Jan–19 Feb) | 5 | 43 | test |
| -25.9°, -58.1° (27 Jan–19 Feb) | 30 | 177 | test |
| -32.4°, -58.9° (27 Jan–10 Feb) | 1 | 3 | test |
| -29.4°, -57.5° (27 Jan–08 Feb) | 5 | 2 | train |
| -27.3°, -61.1° (30 Jan–19 Feb) | 1 | 5 | test |
| -24.9°, -60.3° (30 Jan–10 Feb) | 2 | 1 | train |
| -33.9°, -58.8° (30 Jan–22 Feb) | 5 | 12 | test |
| -36.2°, -71.3° (27 Jan–22 Feb) | 4 | 24 | test |
| -36.5°, -72.4° (31 Jan–22 Feb) | 1 | 5 | test |
| -28.2°, -62.7° (25 Aug–30 Oct) | 76 | 34 | train |
| -34.7°, -68.1° (15 Sep–03 Oct) | 5 | 3 | train |
| -31.6°, -64.9° (21 Sep–03 Oct) | 1 | 1 | test |
| -29.8°, -62.7° (27 Jan–08 Feb) | 4 | 4 | test |
| -33.2°, -59.4° (30 Jan–08 Feb) | 1 | 6 | test |
| -30.1°, -58.9° (30 Jan–08 Feb) | 1 | 4 | test |
| -31.2°, -60.2° (30 Jan–08 Feb) | 2 | 1 | train |
| -32.5°, -65.2° (26 Sep–03 Oct) | 2 | 2 | test |

The list of tiles and their side is in `tiles.csv` (used by steps 1.3 and 1.4).
