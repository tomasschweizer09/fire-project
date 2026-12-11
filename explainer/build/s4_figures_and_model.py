"""Step 4: figures for the explainer + a tiny real random-forest train/test demo.

Train on 2 fires (Chubut 2026-01-25, Formosa 2026-09-27); test on a different fire (Formosa 2026-09-28).
Output: explainer/img/*.png and explainer/data.js
"""
import json
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import xarray as xr
from pyproj import Transformer
from scipy.ndimage import median_filter, generic_filter, uniform_filter
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_score, recall_score, f1_score

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("FIRES_DATA_DIR", r"C:\fires-data"))  # big files live outside OneDrive
SCN = DATA / "explainer" / "scenes"
IMG = ROOT / "explainer" / "img"
IMG.mkdir(parents=True, exist_ok=True)

TRAIN = ["chubut_2026-01-25", "formosa_2026-09-27"]
TEST = ["formosa_2026-09-28"]
NICE = {"chubut_2026-01-25": "Chubut, 25 Jan 2026 (Andean forest)",
        "formosa_2026-09-27": "Formosa, 27 Sep 2026 (Chaco)",
        "formosa_2026-09-28": "Formosa, 28 Sep 2026 (Chaco, another fire)"}
FIRE_CODES = [10, 11, 30, 31]


def load(name):
    z = np.load(SCN / f"{name}.npz")
    return {k: z[k] for k in z.files}


def features(s):
    t7, t14 = s["t7"].astype("float64"), s["t14"].astype("float64")
    d = t7 - t14
    t7_bg = median_filter(t7, size=7)
    d_bg = median_filter(d, size=7)
    t7_sd = np.sqrt(np.maximum(uniform_filter(t7 ** 2, 7) - uniform_filter(t7, 7) ** 2, 0))
    F = np.stack([t7, t14, d, t7 - t7_bg, d - d_bg, t7_sd], axis=-1)
    return F, ["T7 (3.9 µm)", "T14 (11 µm)", "T7 − T14", "T7 minus neighbours", "(T7−T14) minus neighbours", "T7 variability nearby"]


scenes = {n: load(n) for n in TRAIN + TEST}

# ---------- Figure: one panel per scene ----------
for name, s in scenes.items():
    fig, ax = plt.subplots(1, 4, figsize=(16, 4.4), constrained_layout=True)
    im = ax[0].imshow(s["t14"], cmap="gray_r", vmin=np.nanpercentile(s["t14"], 2), vmax=np.nanpercentile(s["t14"], 98))
    ax[0].set_title("Band 14 (11 µm): normal 'heat camera'\nwarm ground looks dark", fontsize=10)
    fig.colorbar(im, ax=ax[0], shrink=0.8, label="K")
    im = ax[1].imshow(s["t7"], cmap="inferno", vmin=np.nanpercentile(s["t7"], 1), vmax=max(np.nanmax(s["t7"]), 320))
    ax[1].set_title("Band 7 (3.9 µm): fires glow much brighter", fontsize=10)
    fig.colorbar(im, ax=ax[1], shrink=0.8, label="K")
    d = s["t7"] - s["t14"]
    im = ax[2].imshow(d, cmap="magma", vmin=0, vmax=max(np.nanpercentile(d, 99.8), 20))
    ax[2].set_title("Difference T7 − T14\n(the classic fire signal)", fontsize=10)
    fig.colorbar(im, ax=ax[2], shrink=0.8, label="K")
    ax[3].imshow(s["t7"], cmap="gray", vmin=np.nanpercentile(s["t7"], 1), vmax=np.nanpercentile(s["t7"], 99.5))
    fy, fx = np.where(np.isin(s["fdc"], FIRE_CODES))
    ax[3].scatter(fx, fy, s=28, facecolors="none", edgecolors="cyan", linewidths=1.2, label="NOAA FDC fire pixel")
    ly, lx = np.where(s["label"] == 1)
    ax[3].scatter(lx, ly, s=6, c="red", label="VIIRS fire (our label)")
    ax[3].legend(loc="lower left", fontsize=8, framealpha=0.85)
    ax[3].set_title("Labels: VIIRS points (red)\nvs NOAA's own GOES product (cyan)", fontsize=10)
    for a in ax:
        a.set_xticks([]); a.set_yticks([])
    fig.suptitle(f"{NICE[name]} — GOES-19 scan {s['goes_start']} UTC, 101 × 101 pixels (~200 km wide); "
                 f"view angle ≈ {float(s['vza']):.0f}°", fontsize=11)
    fig.savefig(IMG / f"scene_{name}.png", dpi=90)
    plt.close(fig)

# ---------- Figure: overview of the whole Full Disk (South America part) ----------
f14 = sorted((DATA / "explainer" / "goes").glob("*RadF-M6C14_G19_s20262701720*.nc"))[0]
ds = xr.open_dataset(f14)
step = 6
r0, r1, c0, c1 = 2500, 5424, 1700, 4300
rad = ds.Rad.isel(y=slice(r0, r1, step), x=slice(c0, c1, step)).values.astype("float64")
fk1, fk2, bc1, bc2 = (float(ds[v]) for v in ["planck_fk1", "planck_fk2", "planck_bc1", "planck_bc2"])
with np.errstate(invalid="ignore", divide="ignore"):
    bt14 = (fk2 / np.log(fk1 / rad + 1) - bc1) / bc2
p = ds.goes_imager_projection.attrs
h = float(p["perspective_point_height"])
geos = f"+proj=geos +h={h} +lon_0={float(p['longitude_of_projection_origin'])} +sweep=x +a={float(p['semi_major_axis'])} +b={float(p['semi_minor_axis'])}"
tg = Transformer.from_crs("EPSG:4326", geos, always_xy=True)
xs, ys = ds.x.values * h, ds.y.values * h
fig, ax = plt.subplots(figsize=(7, 7.8), constrained_layout=True)
ax.imshow(bt14, cmap="gray_r", vmin=200, vmax=310)
for name, s in scenes.items():
    lat0, lon0 = float(s["lat"][50, 50]), float(s["lon"][50, 50])
    gx, gy = tg.transform(lon0, lat0)
    ci = (np.argmin(abs(ys - gy)) - r0) / step
    cj = (np.argmin(abs(xs - gx)) - c0) / step
    ax.add_patch(plt.Rectangle((cj - 50 / step, ci - 50 / step), 100 / step, 100 / step, fill=False, ec="red", lw=2))
    ax.annotate(NICE[name].split(" (")[0], (cj + 60 / step, ci), color="red", fontsize=9, weight="bold")
ax.set_xticks([]); ax.set_yticks([])
ax.set_title("One GOES-19 picture (band 14, 27 Sep 2026 17:20 UTC), cropped to South America.\n"
             "It takes one of these every 10 minutes. Red boxes = the three fires used below.", fontsize=10)
fig.savefig(IMG / "overview_fulldisk.png", dpi=90)
plt.close(fig)
ds.close()

# ---------- Train a random forest on the 2 training fires, test on the third ----------
Xtr, ytr = [], []
names = None
for n in TRAIN:
    F, names = features(scenes[n])
    ok = np.isfinite(F).all(-1)
    Xtr.append(F[ok]); ytr.append(scenes[n]["label"][ok])
Xtr, ytr = np.concatenate(Xtr), np.concatenate(ytr)
rf = RandomForestClassifier(n_estimators=200, max_depth=8, class_weight="balanced", random_state=0, n_jobs=-1)
rf.fit(Xtr, ytr)

results = {}
for n in TRAIN + TEST:
    s = scenes[n]
    F, _ = features(s)
    ok = np.isfinite(F).all(-1)
    prob = np.zeros(s["t7"].shape, "float32")
    prob[ok] = rf.predict_proba(F[ok])[:, 1]
    pred = prob >= 0.5
    y = s["label"].astype(bool)
    fdc = np.isin(s["fdc"], FIRE_CODES)
    results[n] = {
        "rf": {"precision": precision_score(y.ravel(), pred.ravel(), zero_division=0),
               "recall": recall_score(y.ravel(), pred.ravel(), zero_division=0),
               "f1": f1_score(y.ravel(), pred.ravel(), zero_division=0)},
        "fdc": {"precision": precision_score(y.ravel(), fdc.ravel(), zero_division=0),
                "recall": recall_score(y.ravel(), fdc.ravel(), zero_division=0),
                "f1": f1_score(y.ravel(), fdc.ravel(), zero_division=0)},
    }
    s["prob"] = prob
    print(n, json.dumps({k: {m: round(v, 2) for m, v in d.items()} for k, d in results[n].items()}))

imp = sorted(zip(names, rf.feature_importances_), key=lambda t: -t[1])
print("feature importances:", [(a, round(b, 3)) for a, b in imp])

# Prediction map on the test fire
s = scenes[TEST[0]]
y = s["label"].astype(bool); pred = s["prob"] >= 0.5
fig, ax = plt.subplots(1, 2, figsize=(11, 5.4), constrained_layout=True)
for a, (title, p_) in zip(ax, [("Random forest (trained on the other 2 fires)", pred),
                              ("NOAA FDC product (codes 10/11/30/31)", np.isin(s["fdc"], FIRE_CODES))]):
    a.imshow(s["t7"], cmap="gray", vmin=np.nanpercentile(s["t7"], 1), vmax=np.nanpercentile(s["t7"], 99.5))
    for mask, col, lab in [(p_ & y, "lime", "correct fire (true positive)"),
                           (p_ & ~y, "red", "false alarm (false positive)"),
                           (~p_ & y, "yellow", "missed fire (false negative)")]:
        yy, xx = np.where(mask)
        a.scatter(xx, yy, s=10, c=col, label=f"{lab}: {mask.sum()}")
    a.legend(loc="lower left", fontsize=8, framealpha=0.85)
    a.set_title(title, fontsize=10); a.set_xticks([]); a.set_yticks([])
fig.suptitle(f"TEST fire the model never saw: {NICE[TEST[0]]}", fontsize=11)
fig.savefig(IMG / "test_prediction.png", dpi=90)
plt.close(fig)

# Scatter: what the model "sees" in the training data
F, _ = features(scenes[TRAIN[1]])
y = scenes[TRAIN[1]]["label"].ravel().astype(bool)
fig, ax = plt.subplots(figsize=(6.5, 4.8), constrained_layout=True)
ax.scatter(F[..., 0].ravel()[~y], F[..., 2].ravel()[~y], s=3, c="#9aa5b1", alpha=0.5, label="no fire (VIIRS saw nothing)")
ax.scatter(F[..., 0].ravel()[y], F[..., 2].ravel()[y], s=14, c="#d9480f", label="fire (VIIRS saw fire)")
ax.set_xlabel("T7: 3.9 µm brightness temperature (K)"); ax.set_ylabel("T7 − T14 (K)")
ax.set_title("Each dot = one GOES pixel of the Formosa 27 Sep scene", fontsize=10)
ax.legend(fontsize=8)
fig.savefig(IMG / "scatter_train.png", dpi=90)
plt.close(fig)

# ---------- data.js for the interactive page ----------
def pack(n):
    s = scenes[n]
    return {"name": NICE[n], "w": int(s["t7"].shape[1]), "h": int(s["t7"].shape[0]),
            "t7": np.round(np.nan_to_num(s["t7"]), 1).ravel().tolist(),
            "d": np.round(np.nan_to_num(s["t7"] - s["t14"]), 1).ravel().tolist(),
            "label": s["label"].ravel().astype(int).tolist(),
            "fdc": np.isin(s["fdc"], FIRE_CODES).ravel().astype(int).tolist(),
            "rf": np.round(s["prob"], 2).ravel().tolist(),
            "goes_start": str(s["goes_start"]), "vza": round(float(s["vza"]), 1)}

payload = {"train": [pack(n) for n in TRAIN], "test": [pack(n) for n in TEST],
           "results": {NICE[n]: r for n, r in results.items()},
           "importances": [[a, round(float(b), 3)] for a, b in imp],
           "n_train_pixels": int(len(ytr)), "n_train_fire": int(ytr.sum())}
(ROOT / "explainer" / "data.js").write_text("window.FIRE_DATA = " + json.dumps(payload) + ";\n", encoding="utf-8")
print("wrote explainer/data.js and images")
