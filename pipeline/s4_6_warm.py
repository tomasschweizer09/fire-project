"""Stage 4: R01's and R02's own answers on the 10 warm-up days, instead of the imitation in s4_scorecard.py.
No training: the saved models (fingerprints checked) score the examples of those days, and the rows are added to the
development scores. Check: one development day scored again must give the stored scores.

Run:  python -X utf8 pipeline/s4_6_warm.py --out folder [--examples folder] [--models folder]
"""
import argparse
import glob
import hashlib
import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s4_3_baseline as B  # noqa: E402
import s4_4_train as N  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

CHECK = "2024-02-21"
COLS = ["date", "event", "start", "row", "col", "row0", "col0", "label", "arg", "W02", "score", "score_10", "score_20"]


def find(root, name, sha=None):
    f = Path(sorted(glob.glob(f"{root}/**/{name}", recursive=True))[0])
    if sha and hashlib.sha256(f.read_bytes()).hexdigest() != sha:
        sys.exit(f"{name}: fingerprint differs")
    return f


def r01(folder, dates, root):
    rep = json.loads(find(root, "R01_report.json").read_text(encoding="utf-8"))
    first = lgb.Booster(model_file=str(find(root, "R01.lgb.txt", rep["sha256"])))
    later = lgb.Booster(model_file=str(find(root, "R01_later.lgb.txt", rep["sha256_later"])))
    V = B.load(folder, dates)
    V["score"] = first.predict(V[rep["inputs"]].astype("float32"))
    W = B.load_looks(folder, V)
    W["score"] = later.predict(W[rep["inputs"]].astype("float32"))
    return B.with_looks(V, W)[COLS]


def r02(folder, dates, root):
    rep = json.loads(find(root, "R02_report.json").read_text(encoding="utf-8"))
    m = torch.load(find(root, "R02.pt", rep["sha256"]), map_location="cpu")
    net = N.Net(56, len(m["numbers"]) + 5, m["width"])
    net.load_state_dict(m["net"])
    V = N.Data(*N.load(folder, dates, False), torch.device("cpu"), tuple(x.numpy() for x in m["scale"]))
    for c, look in (("score", 0), ("score_10", 1), ("score_20", 2)):
        V.E[c] = N.predict(net, V, look)
    return V.E[COLS]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--examples", default=str(DATA / "stage2" / "examples"))
    ap.add_argument("--models", default="/kaggle/input")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    D = pd.read_csv(RESULTS / "stage4" / "harvest_days.csv")
    warm, out, rep = list(D[D.set == "warm"].date), Path(a.out), {}
    out.mkdir(parents=True, exist_ok=True)
    for name, f in (("R01", r01), ("R02", r02)):
        old = pd.read_parquet(find(a.models, f"{name}_dev.parquet"))
        new = f(Path(a.examples), [CHECK, *warm], a.models)
        m = old[old.date.astype(str) == CHECK].merge(new[new.date == CHECK], on="event", suffixes=("_old", ""))
        diff = {c: float(np.nanmax(np.abs(m[c] - m[c + "_old"]))) for c in ("score", "score_10", "score_20")}
        rep[name] = {"check_rows": len(m), "largest_difference": diff, "warm_rows": int((new.date != CHECK).sum())}
        if len(m) != int((old.date.astype(str) == CHECK).sum()) or max(diff.values()) > 0.01:
            sys.exit(f"{name}: scores of {CHECK} are not reproduced: {rep[name]}")
        pd.concat([old, new[new.date != CHECK]], ignore_index=True).to_parquet(out / f"{name}_dev_warm.parquet", index=False)
    (out / "warm_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
