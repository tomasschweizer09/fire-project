"""Per-pixel features (the columns the model learns from)."""
import numpy as np
from scipy.ndimage import median_filter, uniform_filter

FEATURES = ["t7", "t14", "d", "t7_anom", "d_anom", "t7_sd", "vza", "sza"]
DESCRIPTIONS = {
    "t7": "3.9 µm brightness temperature (K): fires are very bright here",
    "t14": "11.2 µm brightness temperature (K): the 'normal' heat image",
    "d": "t7 − t14 (K): the classic fire signal",
    "t7_anom": "t7 minus the median of the 7×7 neighbourhood (K): 'hotter than the pixels around it?'",
    "d_anom": "d minus the median of the 7×7 neighbourhood (K)",
    "t7_sd": "standard deviation of t7 in the 7×7 neighbourhood (K)",
    "vza": "satellite view angle (degrees): bigger in the south, pixels get larger",
    "sza": "sun angle from vertical (degrees): over 90 = night",
}


def compute(t7, t14, vza, sza):
    valid = np.isfinite(t7) & np.isfinite(t14)
    fill7 = np.where(valid, t7, np.nanmedian(t7)).astype("float64")
    fill14 = np.where(valid, t14, np.nanmedian(t14)).astype("float64")
    d = fill7 - fill14
    t7_sd = np.sqrt(np.maximum(uniform_filter(fill7 ** 2, 7) - uniform_filter(fill7, 7) ** 2, 0))
    out = {
        "t7": fill7, "t14": fill14, "d": d,
        "t7_anom": fill7 - median_filter(fill7, size=7),
        "d_anom": d - median_filter(d, size=7),
        "t7_sd": t7_sd, "vza": vza, "sza": sza,
    }
    return {k: v.astype("float32") for k, v in out.items()}, valid
