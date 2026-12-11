"""Group VIIRS fire pixels into "separate fires" (events), so we can check that no fire is in both train and test."""
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def event_ids(fire_px: pd.DataFrame, max_km=50.0, gap_days=14) -> pd.Series:
    """Give each fire pixel an event number.

    Two fire pixels are linked if they are within max_km and gap_days of each other; linked pixels (also via
    chains) form one event. Strict on purpose: when in doubt, two pixels count as the same fire, so they
    can't end up on both sides of the split. (An earlier version used fixed 1° map cells; a fire on a
    cell border was then split into two "fires", one in train and one in test.)
    Needs columns lat, lon, scan_start. Returns a Series aligned with fire_px.index.
    """
    lat = np.radians(fire_px.lat.values.astype("float64"))
    lon = np.radians(fire_px.lon.values.astype("float64"))
    t = fire_px.scan_start.values.astype("datetime64[s]").astype("float64") / 86400
    a = (np.sin((lat[:, None] - lat[None, :]) / 2) ** 2 +
         np.cos(lat[:, None]) * np.cos(lat[None, :]) * np.sin((lon[:, None] - lon[None, :]) / 2) ** 2)
    km = 2 * 6371 * np.arcsin(np.sqrt(a))
    linked = (km <= max_km) & (np.abs(t[:, None] - t[None, :]) <= gap_days)
    i, j = np.nonzero(linked)
    n = len(fire_px)
    _, lab = connected_components(coo_matrix((np.ones(len(i)), (i, j)), shape=(n, n)), directed=False)
    return pd.Series(lab, index=fire_px.index, name="event")
