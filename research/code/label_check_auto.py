"""Second reading of the label check, by program (research/18_next_steps.md, section 3; rule written before running).

The pictures of pipeline/s5_7_label_cards.py (before | after; red, green, blue = short-wave infrared, near infrared, red) are turned back into
reflectance and measured with the thresholds of pipeline/s4_5_scars.py, unchanged. New burn = a new patch of 5 ha or more inside the outline.
Run:  python -X utf8 research/code/label_check_auto.py <folder with cards_0..7>
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
from scipy.ndimage import label

ROOT = Path(__file__).resolve().parents[2] / "results" / "label_check"
GOT, SIZE = Path(sys.argv[1]), 420
HA = (6000 / SIZE) ** 2 / 1e4
R = pd.DataFrame([r for f in sorted(GOT.glob("**/part_*.json")) for r in json.loads(f.read_text(encoding="utf-8")) if r["state"] == "ok"])


def burnt(e):
    z = (np.asarray(Image.open(next(GOT.glob(f"*/{e.id}.jpg")))).astype("float32") / 255) ** 1.25
    s2, n8 = z[..., 0] * .45, z[..., 1] * .45
    i = (n8 - s2) / np.maximum(n8 + s2, .01)
    m = Image.new("L", (SIZE, SIZE))
    ImageDraw.Draw(m).polygon([(x * SIZE, y * SIZE) for x, y in e.shape], fill=1)
    lab, n = label((i[:, :SIZE] - i[:, SIZE:] > .27) & (i[:, SIZE:] < .1) & (n8[:, SIZE:] < .25) & (np.asarray(m) > 0))
    return float(np.bincount(lab.ravel())[1:].max() * HA) if n else 0.0


R["ha"] = [burnt(e) for e in R.itertuples()]
R["burn"] = R.ha >= 5
K = pd.read_csv(ROOT / "key.csv")[["id", "card"]].merge(pd.read_csv(ROOT / "answers.csv"), on="card")
R = R.merge(K, on="id", how="left")
rng, rep = np.random.default_rng(0), {"places": len(R)}
for name, d in (("not_seen_by_the_owner", R[R.card.isna()]), ("the_150", R[R.card.notna()]), ("all", R)):
    g = d.groupby("group").burn.agg(["size", "sum", "mean"])
    B = {k: rng.beta(v["sum"] + .5, v["size"] - v["sum"] + .5, 20000) for k, v in g.iterrows()}
    rep[name] = {"groups": {k: {"places": int(v["size"]), "new_burn": int(v["sum"]), "share": round(v["mean"], 3)} for k, v in g.iterrows()}}
    for s in ("no_fire_hotter", "no_fire_noaa"):
        q = (B[s] - B["no_fire"]) / np.maximum(B["fire_big"] - B["no_fire"], .01)
        rep[name][s] = {"against_clear_fires": round((g["mean"][s] - g["mean"]["no_fire"]) / (g["mean"]["fire_big"] - g["mean"]["no_fire"]), 2), "interval_95": np.round(np.percentile(q, [2.5, 97.5]), 2).tolist()}
a = R[R.answer.isin(["in", "out", "no"])]
x, y = a.answer == "in", a.burn
po, pe = (x == y).mean(), x.mean() * y.mean() + (1 - x.mean()) * (1 - y.mean())
rep["against_the_owner"] = {"cards": len(a), "same": round(float(po), 3), "kappa": round(float((po - pe) / (1 - pe)), 2), "table": {k: {str(b): int(n) for b, n in v.burn.value_counts().items()} for k, v in R[R.answer.notna()].groupby("answer")}}
(ROOT / "auto.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
R.drop(columns=["shape", "state", "card", "answer"]).to_csv(ROOT / "auto.csv", index=False)
print(json.dumps(rep, indent=1))
