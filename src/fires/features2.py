"""Stage 2 per-pixel features (inputs), computed from a GOES cube (src/fires/cube.py).

Groups (so step 2.5 can add them one at a time and see what helps):
  base      the 7 inputs of model v1 (vza left out, as in v1)
  bands     band 6 (2.2 µm) reflectance and band 15 (12.3 µm): hot fires by day, thin cloud / water vapour
  context   wider neighbourhood (15 x 15) and cloud hints
  time      change since 10 and 20 minutes earlier, and that change compared with the neighbours
            (a new fire makes its own pixel jump; sunrise or clouds move whole areas)
  noaa      NOAA's own fire product at the same scan (as an input: a "fusion" of our model and theirs)
"""
import numpy as np
from scipy.ndimage import median_filter, uniform_filter

from . import goes2

GROUPS = {
    "base": ["t7", "t14", "d", "t7_anom", "d_anom", "t7_sd", "sza"],
    "bands": ["r6", "r6_anom", "t15", "split", "t14_anom"],
    "context": ["d_anom15", "t7_sd15", "t14_sd7", "cold_cloud"],
    "time": ["dt7_10", "dt7_20", "dd_10", "dd_20", "dd_10_anom", "dd_20_anom", "dt14_10"],
    "noaa": ["fdc_fire", "fdc_power", "fdc_cloud"],
}
ALL = [f for g in GROUPS.values() for f in g]
FDC_FIRE = (10, 11, 12, 13, 14, 15, 30, 31, 32, 33, 34, 35)
# NOAA's confidence as a number: 4 good/saturated, 3 high, 2 medium or cloud-contaminated, 1 low, 0 none
FDC_LEVEL = {10: 4, 11: 4, 30: 4, 31: 4, 13: 3, 33: 3, 12: 2, 32: 2, 14: 2, 34: 2, 15: 1, 35: 1}
FDC_CLOUD_MIN = 200   # FDC Mask codes 200-245 = cloud tests (flag_meanings in the FDCF files, G16 and G19 alike)


def _fill(a, valid):
    med = np.nanmedian(a[valid]) if valid.any() else 0.0
    return np.where(valid & np.isfinite(a), a, med).astype("float64")


def _sd(a, k):
    return np.sqrt(np.maximum(uniform_filter(a * a, k) - uniform_filter(a, k) ** 2, 0))


def fdc_level(fdc):
    out = np.zeros(fdc.shape, "float32")
    for code, lev in FDC_LEVEL.items():
        out[fdc == code] = lev
    return out


def compute(z, sza, keep):
    """z: dict of cube arrays (uint16 etc.). Returns (dict of float32 feature arrays, valid mask)."""
    t7 = goes2.u16_to_bt(z["c07"])
    t14 = goes2.u16_to_bt(z["c14"])
    valid = keep & np.isfinite(t7) & np.isfinite(t14)
    t7, t14 = _fill(t7, valid), _fill(t14, valid)
    t15 = _fill(goes2.u16_to_bt(z["c15"]), valid)
    r6 = _fill(goes2.u16_to_refl(z["c06"]), valid)
    h = {k: _fill(goes2.u16_to_bt(z[k]), valid) for k in ("c07_m10", "c14_m10", "c07_m20", "c14_m20")}
    d = t7 - t14
    d10 = h["c07_m10"] - h["c14_m10"]
    d20 = h["c07_m20"] - h["c14_m20"]
    dd10, dd20 = d - d10, d - d20
    fdc = z["fdc"]
    f = {
        "t7": t7, "t14": t14, "d": d,
        "t7_anom": t7 - median_filter(t7, 7), "d_anom": d - median_filter(d, 7), "t7_sd": _sd(t7, 7),
        "sza": sza,
        "r6": r6, "r6_anom": r6 - median_filter(r6, 7), "t15": t15, "split": t14 - t15,
        "t14_anom": t14 - median_filter(t14, 7),
        "d_anom15": d - uniform_filter(d, 15), "t7_sd15": _sd(t7, 15), "t14_sd7": _sd(t14, 7),
        "cold_cloud": (t14 < 265).astype("float32"),
        "dt7_10": t7 - h["c07_m10"], "dt7_20": t7 - h["c07_m20"], "dd_10": dd10, "dd_20": dd20,
        "dd_10_anom": dd10 - median_filter(dd10, 7), "dd_20_anom": dd20 - median_filter(dd20, 7),
        "dt14_10": t14 - h["c14_m10"],
        "fdc_fire": fdc_level(fdc),
        "fdc_power": np.nan_to_num(z["fdc_power"].astype("float32")),
        "fdc_cloud": (fdc >= FDC_CLOUD_MIN).astype("float32"),
    }
    return {k: np.asarray(v, "float32") for k, v in f.items()}, valid
