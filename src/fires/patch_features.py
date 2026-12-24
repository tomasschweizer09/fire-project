"""Summary numbers of an alert's patches, for the simple reviewer (research/14_stage4_plan.md, step 4.3).

Input: the examples of pipeline/s4_2_examples.py: 7 images (60 minutes before the alert ... the alert), bands 6, 7, 14,
15, and NOAA's mask, centred on the alert's strongest pixel. Every number uses only images up to the alert.

"Heat" below = band 7 minus band 14, minus the usual value of the ring around the alert (the median of the 11 x 11
square without its inner 5 x 5): how much the spot stands out as a fire would.

  how long    heat_0 ... heat_60 (minutes before the alert), images already hot, heat before the alert
  growth      change in 10 and 60 minutes, slope, variability; the same for band 7 and band 14 alone
  shape       hot pixels in 5 x 5, 11 x 11 and the whole patch, how the heat falls off around the centre
  cloud       share of cloud near the alert now and in the last hour, how cold and how uneven the surroundings are
  sunlight    band 6 reflectance at the centre, against the ring, and its change (glint, bright cloud)
"""
import warnings

import numpy as np

from . import goes2
from .features2 import FDC_CLOUD_MIN

B6, B7, B14, B15 = range(4)
MINUTES = (60, 50, 40, 30, 20, 10, 0)


def _box(x, h):
    c = x.shape[-1] // 2
    return x[..., c - h:c + h + 1, c - h:c + h + 1].reshape(*x.shape[:-2], -1)


def _ring(x):
    """The 11 x 11 square around the centre, without the inner 5 x 5."""
    m = np.ones((11, 11), bool)
    m[3:8, 3:8] = False
    return _box(x, 5)[..., m.ravel()]


def _some(bands, fdc, ok):
    f = {}
    t7, t14, t15 = (goes2.u16_to_bt(bands[:, :, b]) for b in (B7, B14, B15))
    r6 = goes2.u16_to_refl(bands[:, :, B6])
    out = ~ok[:, :, None, None] | (bands[:, :, B7] == 0)            # missing image, or outside the area
    for v in (t7, t14, t15, r6):
        v[out] = np.nan
    cl = np.where(out, np.nan, (fdc >= FDC_CLOUD_MIN).astype("float32"))
    d = t7 - t14
    ring = np.nanmedian(_ring(d), -1)
    heat = d - ring[..., None, None]
    h = np.nanmax(_box(heat, 1), -1)                                # hottest of the 3 x 3 at the centre, per image
    for k, m in enumerate(MINUTES):
        f[f"heat_{m}"] = h[:, k]
    now, past = h[:, 6], h[:, :6]
    f["heat_past_mean"], f["heat_past_max"] = np.nanmean(past, 1), np.nanmax(past, 1)
    f["heat_past_sd"] = np.nanstd(past, 1)
    f["images_hot"] = (past > 0.5 * now[:, None]).sum(1)
    f["heat_up_10"], f["heat_up_60"] = now - h[:, 5], now - h[:, 0]
    x = np.arange(7) - 3.0
    f["heat_slope"] = np.nansum((h - np.nanmean(h, 1, keepdims=True)) * x, 1) / 28
    for name, v in (("t7", t7), ("t14", t14)):
        c = np.nanmean(_box(v, 1), -1)
        f[f"{name}_up_10"], f[f"{name}_up_60"] = c[:, 6] - c[:, 5], c[:, 6] - c[:, 0]
        f[f"{name}_sd_hour"] = np.nanstd(c, 1)
    n = heat[:, 6]
    hot = n > 0.5 * now[:, None, None]
    n5, n11 = _box(hot, 2).sum(-1), _box(hot, 5).sum(-1)
    f["hot_5"], f["hot_11_out"], f["hot_far"] = n5, n11 - n5, hot.sum((1, 2)) - n11
    order = np.sort(np.nan_to_num(_box(n, 2), nan=-99.0), -1)
    f["heat_2nd"], f["heat_5th"] = order[:, -2] / np.maximum(now, 0.1), order[:, -5] / np.maximum(now, 0.1)
    f["ring_d"], f["ring_d_sd"] = ring[:, 6], np.nanstd(_ring(d[:, 6]), -1)
    for s, v in ((2, "5"), (5, "11")):
        c = np.nanmean(_box(cl, s), -1)
        f[f"cloud_{v}"], f[f"cloud_{v}_hour"] = c[:, 6], np.nanmean(c, 1)
    f["cloud_all"] = np.nanmean(cl[:, 6], (1, 2))
    near = _box(t14[:, 6], 5)
    f["t14_near_sd"] = np.nanstd(near, -1)
    f["t14_cold_spot"] = np.nanmin(near, -1) - np.nanmedian(near, -1)
    f["t14_vs_patch"] = np.nanmean(_box(t14[:, 6], 1), -1) - np.nanmedian(t14[:, 6], (1, 2))
    s = t14 - t15
    f["split_now"] = np.nanmean(_box(s[:, 6], 1), -1)
    f["split_vs_ring"] = f["split_now"] - np.nanmedian(_ring(s[:, 6]), -1)
    c6 = np.nanmean(_box(r6, 1), -1)
    f["r6_now"], f["r6_vs_ring"] = c6[:, 6], c6[:, 6] - np.nanmedian(_ring(r6[:, 6]), -1)
    f["r6_up_60"], f["r6_near_max"] = c6[:, 6] - c6[:, 0], np.nanmax(_box(r6[:, 6], 5), -1)
    f["images_present"] = ok.sum(1)
    return {k: np.asarray(v, "float32") for k, v in f.items()}


def summary(bands, fdc, ok, step=400):
    """Dictionary name -> value per alert, worked out in slices to save memory."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)              # all-missing slices give NaN, which is right
        parts = [_some(bands[i:i + step], fdc[i:i + step], ok[i:i + step]) for i in range(0, len(ok), step)]
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
