"""Shared settings. Big data lives outside the repo (and outside OneDrive) in FIRES_DATA_DIR."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("FIRES_DATA_DIR", r"C:\fires-data"))
RESULTS = ROOT / "results"

# Argentina bounding box (west, south, east, north), research/02_data_sources.md §4.1
ARG_BOX = (-73.6, -55.1, -53.6, -21.8)

# NOAA FDC codes counted as "fire" (research/03_methods_classical.md; on GOES-19 the temporal
# filter that separates 30/31 from 10/11 is not working as designed, so all four are kept)
FDC_FIRE_CODES = (10, 11, 30, 31)

# The 10-minute Full Disk scan goes north to south; Argentina is scanned roughly 6-9 minutes after
# the scan starts (research/05_datasets.md §4.2). We match a VIIRS time to the scan whose start + 7 min
# is closest.
SCAN_OFFSET_MIN = 7

# Stage 2 training region (research/08_regional_context.md §1.8): southern South America, GOES-East view
REGION_BOX = (-75.0, -55.0, -44.0, -15.0)
