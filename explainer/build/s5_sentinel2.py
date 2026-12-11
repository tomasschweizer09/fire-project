"""Step 5: a real Sentinel-2 view of one of the fires (option B imagery), with the size of one GOES pixel drawn on it.

Uses the public Earth Search STAC catalogue (AWS open data, no account). Reads only small windows of the
Cloud-Optimised GeoTIFFs over HTTPS.
Output: explainer/img/sentinel2_*.png
"""
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from pyproj import Transformer
from pystac_client import Client
from rasterio.windows import from_bounds

ROOT = Path(__file__).resolve().parents[2]
IMG = ROOT / "explainer" / "img"

CANDIDATES = [  # name, lat, lon, date range
    ("Formosa (Chaco)", -23.52, -61.55, "2026-09-20/2026-10-05"),
    ("Formosa (Chaco)", -24.51, -60.02, "2026-09-20/2026-10-05"),
    ("Chubut (Andes)", -42.53, -71.52, "2026-01-18/2026-02-05"),
]
HALF_M = 12000  # 24 km x 24 km window

cat = Client.open("https://earth-search.aws.element84.com/v1")
done = 0
for label, lat, lon, dates in CANDIDATES:
    items = list(cat.search(collections=["sentinel-2-l2a"], intersects={"type": "Point", "coordinates": [lon, lat]},
                            datetime=dates, query={"eo:cloud_cover": {"lt": 30}}, max_items=20).items())
    print(label, lat, lon, "items:", len(items))
    best = None
    for it in sorted(items, key=lambda i: i.properties["eo:cloud_cover"]):
        try:
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
                with rasterio.open(it.assets["swir22"].href) as src:
                    tf = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
                    x, y = tf.transform(lon, lat)
                    win = from_bounds(x - HALF_M, y - HALF_M, x + HALF_M, y + HALF_M, src.transform)
                    b12 = src.read(1, window=win, boundless=True, fill_value=0).astype("float32")
            if (b12 > 0).mean() < 0.9:
                continue
            hot = (b12 > 4000).sum()  # very bright SWIR = flames (rough rule, for picking a scene only)
            print("  ", it.id, "cloud", it.properties["eo:cloud_cover"], "hot px", hot)
            if best is None or hot > best[0]:
                best = (hot, it, x, y)
            if hot > 200:
                break
        except Exception as e:  # noqa: BLE001
            print("   skip", it.id, e)
    if best is None:
        continue
    hot, it, x, y = best

    def read(asset):
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
            with rasterio.open(it.assets[asset].href) as src:
                win = from_bounds(x - HALF_M, y - HALF_M, x + HALF_M, y + HALF_M, src.transform)
                out = src.read(window=win, boundless=True, fill_value=0, out_shape=(src.count, 1200, 1200))
                return out.astype("float32")

    swir = np.stack([read("swir22")[0], read("swir16")[0], read("nir08")[0]], -1)
    vis = read("visual").transpose(1, 2, 0)
    stretch = lambda a: np.clip(a / np.percentile(a[a > 0], 99), 0, 1)  # noqa: E731
    fig, ax = plt.subplots(1, 2, figsize=(13, 6.6), constrained_layout=True)
    ax[0].imshow(np.clip(vis / 255 * 1.3, 0, 1))
    ax[0].set_title("Natural colour (what your eye would see): smoke haze, burned forest (grey-brown)", fontsize=10)
    ax[1].imshow(np.clip(swir / 3500, 0, 1))
    ax[1].set_title("Shortwave infrared (bands 12-11-8A): burn scar = orange-brown;\n"
                    "active flames = tiny bright red/yellow specks at the scar's edge", fontsize=10)
    # One GOES pixel is ~2 x 2.4 km here: draw a 2 km grid (1200 px = 24 km -> 100 px per 2 km)
    for a in ax:
        for k in range(0, 1201, 100):
            a.axhline(k, color="white", lw=0.4, alpha=0.5)
            a.axvline(k, color="white", lw=0.4, alpha=0.5)
        a.add_patch(plt.Rectangle((500, 500), 100, 120, fill=False, ec="cyan", lw=2))
        a.set_xlim(0, 1199); a.set_ylim(1199, 0)
        a.set_xticks([]); a.set_yticks([])
    when = datetime.fromisoformat(it.properties["datetime"].replace("Z", "+00:00"))
    fig.suptitle(f"{label} — Sentinel-2 {when:%d %b %Y %H:%M} UTC, 24 × 24 km. White grid ≈ GOES pixel size (2 km); "
                 f"cyan box = ONE GOES pixel. Everything inside it is a single number for GOES.", fontsize=10)
    out = IMG / f"sentinel2_{done}.png"
    fig.savefig(out, dpi=80)
    plt.close(fig)
    print("wrote", out, it.id)
    done += 1
    if done >= 1:
        break
