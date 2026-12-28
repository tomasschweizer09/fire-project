"""Stage 4.4: the first deep learning reviewer, R02 (research/14_stage4_plan.md, step 4.4). Version 2 of 10.

A small convolutional network looks at the alert's patch (32 x 32 pixels, 7 images = the last hour) plus a few numbers
from the detector, and answers how likely it is a real fire. It learns from the same examples as R01.

Inputs of one look, all from images up to that look:
  per image    bands 7, 14, 15 and 6, band 7 - band 14, the same minus its usual value around the alert, NOAA's cloud
               mask, and whether the image exists (8 maps x 7 images = 56 maps)
  numbers      W02, E13, sun angle, difference from normal for this hour, static hot spot days, local hour, which look
Every training alert is shown three ways: when it appears, and 10 and 20 minutes later (plan, section 9, option B). The
answer to learn is the same. Patches are flipped and turned at random, so the network can't learn a direction.

Fixed here, nothing is searched: the network, 12 passes over the data, the learning rate.
1. Trained on 4 of the 5 groups of days, scored on the 5th after every pass: the learning curve, honest scores.
2. Trained the same way on all the training days; it scores every development alert (doubtful included).
The threshold and the verdict belong to pipeline/s4_scorecard.py.

Run:  python -X utf8 pipeline/s4_4_train.py [--examples folder] [--out folder] [--trial]
      --trial: any days, 2 passes, works without a GPU; only to check that the program runs
"""
import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import s4_3_baseline as B  # noqa: E402
from fires import goes2  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402
from fires.features2 import FDC_CLOUD_MIN  # noqa: E402

VERSION, EPOCHS, BATCH, LR, DECAY, WIDTH = "R02", 12, 512, 2e-3, 0.02, 48
NUMBERS = ["W02", "E13", "sza", "t7_dep", "d_dep", "d_anom_dep", "static_days"]


def load(folder, dates, only_patches):
    """Alert table, images (N, 9, 4, P, P), cloud (N, 9, P, P), present (N, 9), numbers (N, 3 looks, K)."""
    Es = [pd.read_parquet(folder / f"{d}.parquet") for d in dates]
    Es = [(E[E.patch >= 0] if only_patches else E).reset_index(drop=True) for E in Es]
    assert all((E.patch >= 0).all() for E in Es)
    n, at, x = sum(map(len, Es)), 0, None
    for d, E in zip(dates, Es):
        with np.load(folder / f"{d}_x.npz") as z:
            for k in ("", "after_"):
                b, f, ok = z[k + "bands"], z[k + "fdc"], z[k + "ok"]
                if x is None:
                    P = b.shape[-1]
                    x = np.zeros((n, 9, 4, P, P), "uint16")
                    cloud, present = np.zeros((n, 9, P, P), bool), np.zeros((n, 9), bool)
                    nums = np.full((n, 3, len(NUMBERS)), np.nan, "float32")
                s = slice(0, 7) if not k else slice(7, 9)
                i, j = slice(at, at + len(E)), E.patch.values
                x[i, s], cloud[i, s], present[i, s] = b[j], f[j] >= FDC_CLOUD_MIN, ok[j]
        nums[at:at + len(E), 0] = E[NUMBERS].values
        L = pd.read_parquet(folder / f"{d}_looks.parquet")
        row = pd.Series(np.arange(len(E)), E.patch.values)
        nums[at + row.loc[L.patch].values, L["look"].values] = L[NUMBERS].values
        at += len(E)
    return pd.concat(Es, ignore_index=True), x, cloud, present, nums


class Block(nn.Module):
    def __init__(self, a, b, step):
        super().__init__()
        self.f = nn.Sequential(nn.Conv2d(a, b, 3, step, 1, bias=False), nn.BatchNorm2d(b), nn.SiLU(),
                               nn.Conv2d(b, b, 3, 1, 1, bias=False), nn.BatchNorm2d(b))
        self.skip = nn.Identity() if a == b and step == 1 else nn.Sequential(nn.Conv2d(a, b, 1, step, bias=False),
                                                                          nn.BatchNorm2d(b))

    def forward(self, x):
        return nn.functional.silu(self.f(x) + self.skip(x))


class Net(nn.Module):
    """About 1 million weights. The 4 x 4 pixels at the centre are read apart: that is where the alert is."""

    def __init__(self, maps, numbers, w=WIDTH):
        super().__init__()
        self.stem = nn.Sequential(nn.Conv2d(maps, w, 3, 1, 1, bias=False), nn.BatchNorm2d(w), nn.SiLU())
        self.a, self.b, self.c = Block(w, w, 1), Block(w, 2 * w, 2), Block(2 * w, 4 * w, 2)
        self.head = nn.Sequential(nn.Linear(w + 2 * 4 * w + numbers, 128), nn.SiLU(), nn.Dropout(0.3), nn.Linear(128, 1))

    def forward(self, x, n):
        a = self.a(self.stem(x))
        c = self.c(self.b(a))
        m = a.shape[-1] // 2
        near = a[..., m - 2:m + 2, m - 2:m + 2].mean((2, 3))
        return self.head(torch.cat([near, c.mean((2, 3)), c.amax((2, 3)), n], 1)).squeeze(1)


class Data:
    """Batches on the GPU, from the arrays in memory."""

    def __init__(self, E, x, cloud, present, nums, dev, scale=None):
        self.E, self.x, self.cloud, self.present, self.nums, self.dev = E, x, cloud, present, nums, dev
        self.y = torch.tensor((E.label == "real").values.astype("float32"))
        self.hour = ((E.start.values // 60 - 180) % 1440) / 1440 * 2 * math.pi
        flat = nums.reshape(-1, nums.shape[-1])
        self.scale = scale or (np.nanmean(flat, 0), np.nanstd(flat, 0) + 1e-6)

    def batch(self, i, look, turn):
        """i, look: arrays of the same length. The window ends at the look's own image: nothing after it is read."""
        f = look[:, None] + np.arange(7)
        g = lambda a: torch.from_numpy(a).to(self.dev, non_blocking=True)  # noqa: E731
        raw = g(self.x[i[:, None], f].astype("int32"))
        cl, ok = g(self.cloud[i[:, None], f]).float(), g(self.present[i[:, None], f])
        v = goes_units(raw)
        out = ~ok[:, :, None, None] | (raw[:, :, 1] == 0)
        t6, t7, t14, t15 = v.unbind(2)
        t6 = t6.masked_fill(raw[:, :, 0] == 65535, 0.0)             # band 6 missing on its own
        d = t7 - t14
        P = d.shape[-1]
        s = slice(P // 2 - 5, P // 2 + 6)
        ring = d.masked_fill(out, float("nan"))[:, :, s, s].flatten(2).nanmedian(2).values
        maps = [t6, (t7 - 295) / 20, (t14 - 285) / 20, (t15 - 285) / 20, d / 15, (d - ring[..., None, None]) / 10, cl]
        maps = torch.stack([m.masked_fill(out, 0.0) for m in maps] + [(~out).float()], 2).nan_to_num(0.0).flatten(1, 2)
        if turn:
            maps = torch.rot90(maps, int(np.random.randint(4)), (2, 3))
            maps = maps.flip(3) if np.random.rand() < 0.5 else maps
        q = (self.nums[i, look] - self.scale[0]) / self.scale[1]
        h = self.hour[i] + look * 600 / 86400 * 2 * math.pi
        q = np.c_[np.nan_to_num(q).clip(-6, 6), np.isnan(q[:, :1]), np.sin(h), np.cos(h), look == 0, look == 1]
        return maps, g(q.astype("float32"))


def goes_units(raw):
    """Stored units -> reflectance and kelvin, the same as goes2.u16_to_refl and u16_to_bt (checked at the start)."""
    r = raw.float()
    return torch.cat([r[:, :, :1] * UNITS["refl"][0] + UNITS["refl"][1], r[:, :, 1:] * UNITS["bt"][0] + UNITS["bt"][1]], 2)


def units():
    u = {}
    for k, f in (("refl", goes2.u16_to_refl), ("bt", goes2.u16_to_bt)):
        q = np.array([1000, 20000, 11000], "uint16")
        v = np.asarray(f(q), "float64")
        a = (v[1] - v[0]) / 19000
        u[k] = (a, v[0] - 1000 * a)
        assert abs(u[k][0] * 11000 + u[k][1] - v[2]) < 1e-3, f"{k}: stored units are not a straight line"
    return u


UNITS = units()


def predict(net, D, look, idx=None):
    """Probability per alert at one look; NaN where that look has no image."""
    idx = np.arange(len(D.E)) if idx is None else idx
    p = np.full(len(idx), np.nan)
    net.eval()
    with torch.no_grad():
        for s in range(0, len(idx), 1024):
            i = idx[s:s + 1024]
            m, q = D.batch(i, np.full(len(i), look), False)
            p[s:s + 1024] = torch.sigmoid(net(m, q).float()).cpu().numpy()
    return np.where(D.present[idx, 6 + look], p, np.nan)


def train(D, idx, epochs, dev, held=None):
    torch.manual_seed(0)
    np.random.seed(0)
    m, q = D.batch(idx[:2], np.zeros(2, int), False)
    net = Net(m.shape[1], q.shape[1]).to(dev)
    pairs = np.concatenate([np.c_[idx, np.full(len(idx), k)][D.present[idx, 6 + k]] for k in range(3)])
    steps = epochs * (len(pairs) // BATCH + 1)
    opt = torch.optim.AdamW(net.parameters(), LR, weight_decay=DECAY)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, LR, total_steps=steps, pct_start=0.15)
    gpu, curve = dev.type == "cuda", []
    amp = torch.amp.GradScaler("cuda", enabled=gpu)
    for e in range(epochs):
        t, tot = time.time(), 0.0
        net.train()
        order = np.random.permutation(len(pairs))
        for s in range(0, len(order), BATCH):
            b = pairs[order[s:s + BATCH]]
            if len(b) < 2:
                continue
            m, q = D.batch(b[:, 0], b[:, 1], True)
            with torch.autocast(dev.type, enabled=gpu):
                loss = nn.functional.binary_cross_entropy_with_logits(net(m, q), D.y[b[:, 0]].to(dev))
            opt.zero_grad(set_to_none=True)
            amp.scale(loss).backward()
            amp.step(opt)
            amp.update()
            sch.step()
            tot += float(loss.detach()) * len(b)
        row = {"pass": e + 1, "train_loss": round(tot / len(pairs), 4)}
        if held is not None:
            p, y = predict(net, D, 0, held).clip(1e-6, 1 - 1e-6), D.y[held].numpy()
            g = ~np.isnan(p)
            row["held_loss"] = round(float(-(y * np.log(p) + (1 - y) * np.log(1 - p))[g].mean()), 4)
            r = B.reading(y[g].astype(int), p[g])
            row.update({k: v for k, v in (r or {}).items() if k not in ("real", "false")})
        curve.append({**row, "seconds": round(time.time() - t, 1)})
        print(curve[-1], flush=True)
    return net, curve


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--examples", default=str(DATA / "stage2" / "examples"))
    ap.add_argument("--out", default=str(RESULTS / "stage4" / "deep"))
    ap.add_argument("--trial", action="store_true")
    a = ap.parse_args()
    t0, folder, out = time.time(), Path(a.examples), Path(a.out)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if dev.type == "cpu" and not a.trial:
        sys.exit("no GPU: start this job with a GPU")
    print("torch", torch.__version__, torch.cuda.get_device_name() if dev.type == "cuda" else "cpu", flush=True)
    torch.zeros(8, device=dev).add_(1).sum().item()                 # fails at once if this GPU isn't supported
    D = pd.read_csv(RESULTS / "stage4" / "harvest_days.csv")
    D = D[D.set != "warm"]          # the days before the development blocks: only scored by later versions
    here = D.date.map(lambda d: (folder / f"{d}.json").exists())
    if not a.trial and not here.all():
        sys.exit(f"days without examples: {list(D.date[~here])}")
    D, epochs = D[here], 2 if a.trial else EPOCHS
    T = Data(*load(folder, list(D[D.set == "train"].date), True), dev)
    assert (pd.to_datetime(T.E.date) < pd.Timestamp("2024-01-01")).all() and (T.E.label != "doubtful").all()
    part, k = B.day_parts(T.E.date, B.PARTS)
    p = T.E.date.map(part).values
    net = Net(56, len(NUMBERS) + 5)
    size = sum(v.numel() for v in net.parameters())
    print(f"{T.E.date.nunique()} days, {len(T.E)} alerts, {size:,} weights, loaded in {time.time() - t0:.0f} s", flush=True)
    held = np.nonzero(p == 0)[0]
    net, curve = train(T, np.nonzero(p != 0)[0], epochs, dev, held)
    H = T.E.iloc[held].reset_index(drop=True)
    for c, look in (("score", 0), ("score_10", 1), ("score_20", 2)):
        H[c] = predict(net, T, look, held)
    out.mkdir(parents=True, exist_ok=True)
    ident = ["date", "event", "start", "row", "col", "row0", "col0", "label", "arg", "W02", "score", "score_10", "score_20"]
    H[ident].to_parquet(out / f"{VERSION}_held.parquet", index=False)
    g = lambda c: B.compare(H[H[c].notna()], c)  # noqa: E731
    rep = {"version": VERSION, "trial": a.trial, "weights": size, "train_days": int(T.E.date.nunique()), "alerts": len(T.E),
           "settings": {"passes": epochs, "batch": BATCH, "lr": LR, "decay": DECAY, "width": WIDTH, "numbers": NUMBERS},
           "held_days": sorted(H.date.unique()), "held": {c: g(c) for c in ("score", "score_10", "score_20")}, "curve": curve}
    print("now on all the training days", flush=True)
    net, rep["curve_all_days"] = train(T, np.arange(len(T.E)), epochs, dev)
    f = out / f"{VERSION}.pt"
    torch.save({"net": net.state_dict(), "scale": [torch.tensor(v) for v in T.scale], "numbers": NUMBERS, "width": WIDTH}, f)
    rep["sha256"] = hashlib.sha256(f.read_bytes()).hexdigest()
    days = list(D[D.set == "dev"].date)
    if days:
        scale = T.scale
        del T
        V = Data(*load(folder, days, False), dev, scale)
        for c, look in (("score", 0), ("score_10", 1), ("score_20", 2)):
            V.E[c] = predict(net, V, look)
        V.E[ident].to_parquet(out / f"{VERSION}_dev.parquet", index=False)
        rep["development"] = B.compare(V.E[(V.E.label != "doubtful") & V.E.score.notna()], "score")
    rep["minutes"] = round((time.time() - t0) / 60, 1)
    (out / f"{VERSION}_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k not in ("curve", "curve_all_days")}, indent=1))


if __name__ == "__main__":
    main()
