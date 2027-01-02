"""Stage 7, step 3: the network detector (research/21_network_detector.md). Four kinds of network, same pieces, same recipe.

  P  one pixel and its last hour, no neighbours (what the time-series papers do): a control
  U  small U-Net: shrinks the picture twice and grows it back
  F  full size: never shrinks; the filters open up and close again (1 2 4 8 4 2 1 pixels apart), times stacked as layers
  T  F with the last hour read in order first, by filters that move in space and time (3D)

The answer of a pixel depends on the pixels around it and nothing else (layers are normalized pixel by pixel), so a piece and the
whole image give the same. Fixed for the four: AdamW, 12 passes, pieces really mixed, flips, the loss of W02 (each pixel's log
loss, non-fire x 0.1, easy squares counting for those left out).

Out: <name>.pt and <name>.json (loss per pass, share of pieces with fire in each tenth of a pass, scores on the watched days)
Run:  python -X utf8 pipeline/s7_3_train.py --nets F,U [--seed 0] [--share 1.0] [--no_past] --out folder [--trial]
      Two nets: one on each GPU.
"""
import argparse
import faulthandler
import hashlib
import json
import multiprocessing as mp
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.nn import functional as Fn

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires.config import DATA  # noqa: E402

TILES, FAST = DATA / "stage2" / "tiles", Path("/tmp/tiles")
LAYERS, SIDE, EDGE, AGO = 19, 112, 8, 5
EPOCHS, BATCH, LR, DECAY, NEG, TOP = 12, 32, 1e-3, 0.02, 0.1, 50.0
PRIOR = -7.0
FIRES = 150.                            # fire pixels in an average batch: keeps the loss near 1, so that only odd batches get clipped


def inputs(raw, past=True):
    """Stored numbers (n x 19 x H x W, int) -> what the network sees: 7 layers for each of the 5 times and 10 for now."""
    bt = lambda u: u.float() * .01 + 150  # noqa: E731
    gone = raw[:, :10] == 0
    t7, t14 = bt(raw[:, :5]).masked_fill(gone[:, :5], 290.), bt(raw[:, 5:10]).masked_fill(gone[:, 5:], 285.)
    d = t7 - t14
    u7, ud = bt(raw[:, 15:16]), bt(raw[:, 16:17]) - 150
    no = raw[:, 15:16] == 0
    dep7, depd = (t7 - u7).masked_fill(no, 0.), (d - ud).masked_fill(no, 0.)
    times = torch.stack([(t7 - 290) / 20, (t14 - 285) / 20, d / 10, dep7 / 10, depd / 10, (d - d[:, :1]) / 5, (t14 - t14[:, :1]) / 5], 1)
    if not past:
        times = times[:, :, :1].expand(-1, -1, AGO, -1, -1)
    t15 = bt(raw[:, 10:11]).masked_fill(raw[:, 10:11] == 0, 285.)
    light = raw[:, 11:15].float().masked_fill(raw[:, 11:15] == 65535, 0.) / 1e4
    sun = torch.cos(torch.deg2rad(raw[:, 17:18].float() * .01))
    now = torch.cat([(t14[:, :1] - t15) / 3, light * 2, sun, (sun > 0).float(), torch.log1p(raw[:, 18:19].float()) / 4, no.float(), ud / 10], 1)
    return times.clamp(-8, 8), now.clamp(-8, 8)


class Norm(nn.Module):
    """Each pixel by its own layers: nothing about the rest of the picture."""
    def __init__(self, w):
        super().__init__()
        self.n = nn.LayerNorm(w)

    def forward(self, x):
        return self.n(x.movedim(1, -1)).movedim(-1, 1)


class Block(nn.Module):
    def __init__(self, w, gap=1, k=3):
        super().__init__()
        self.a, self.n = nn.Conv2d(w, w, k, padding=gap * (k // 2), dilation=gap, padding_mode="replicate" if k > 1 else "zeros"), Norm(w)
        self.b, self.c = nn.Conv2d(w, 2 * w, 1), nn.Conv2d(2 * w, w, 1)
        nn.init.zeros_(self.c.weight)
        nn.init.zeros_(self.c.bias)

    def forward(self, x):
        return x + self.c(Fn.gelu(self.b(self.n(self.a(x)))))


class Block3(nn.Module):
    def __init__(self, w):
        super().__init__()
        self.a, self.n = nn.Conv3d(w, w, 3, padding=1, padding_mode="replicate"), Norm(w)
        self.b = nn.Conv3d(w, w, 1)

    def forward(self, x):
        return x + self.b(Fn.gelu(self.n(self.a(x))))


PT, NOW = 7, 10


class Net(nn.Module):
    def __init__(self, kind, w=48):
        super().__init__()
        self.kind = kind
        gaps = (1, 1, 2, 4, 8, 4, 2, 1, 1)
        if kind == "T":
            self.first = nn.Conv3d(PT, 24, 1)
            self.past = nn.Sequential(Block3(24), Block3(24), Block3(24))
            self.stem = nn.Conv2d(24 * AGO + NOW, w, 1)
            gaps = gaps[1:-1]
        elif kind == "P":
            w = 160
            self.stem = nn.Conv2d(PT * AGO + NOW, w, 1)
        else:
            w = 32 if kind == "U" else w
            self.stem = nn.Conv2d(PT * AGO + NOW, w, 3, padding=1, padding_mode="replicate")
        if kind == "U":
            two = lambda v: nn.Sequential(Block(v), Block(v))  # noqa: E731
            self.a, self.b, self.c, self.d, self.e = two(w), two(2 * w), two(4 * w), two(2 * w), two(w)
            self.down1, self.down2 = nn.Conv2d(w, 2 * w, 2, 2), nn.Conv2d(2 * w, 4 * w, 2, 2)
            self.up2, self.up1 = nn.ConvTranspose2d(4 * w, 2 * w, 2, 2), nn.ConvTranspose2d(2 * w, w, 2, 2)
            self.j2, self.j1 = nn.Conv2d(4 * w, 2 * w, 1), nn.Conv2d(2 * w, w, 1)
        else:
            self.body = nn.Sequential(*[Block(w, g, 1 if kind == "P" else 3) for g in ((1,) * 4 if kind == "P" else gaps)])
        self.head = nn.Sequential(Norm(w), nn.Conv2d(w, 1, 1))
        nn.init.zeros_(self.head[1].weight)
        nn.init.constant_(self.head[1].bias, PRIOR)

    def forward(self, times, now):
        if self.kind == "T":
            times = self.past(self.first(times))
        x = self.stem(torch.cat([times.flatten(1, 2), now], 1))
        if self.kind == "U":
            h, w = x.shape[-2:]
            x = Fn.pad(x, (0, -w % 4, 0, -h % 4), mode="replicate") if h % 4 or w % 4 else x
            a = self.a(x)
            b = self.b(self.down1(a))
            y = self.d(self.j2(torch.cat([self.up2(self.c(self.down2(b))), b], 1)))
            x = self.e(self.j1(torch.cat([self.up1(y), a], 1)))[..., :h, :w]
        else:
            x = self.body(x)
        return self.head(x).squeeze(1)


class Pieces:
    """Each piece is read from its place in the file when it is needed. Until 2027-01-02 the files were mapped into memory
    (np.memmap): with the 23 GB of the real run the trainings were killed after a minute, without a message."""

    def __init__(self, folder):
        self.x, self.y, M = [], [], []
        for n, f in enumerate(sorted(folder.glob("*.parquet"))):
            m = pd.read_parquet(f).sort_values("i")
            assert (m.i.values == np.arange(len(m))).all()
            self.x.append(f.with_suffix(".bin"))
            self.y.append(f.with_suffix(".lab"))
            assert self.x[-1].stat().st_size == len(m) * LAYERS * SIDE * SIDE * 2 and self.y[-1].stat().st_size == len(m) * SIDE * SIDE, f
            M.append(m.assign(part=n))
        self.M = pd.concat(M, ignore_index=True)
        self.part, self.i = self.M.part.values, self.M.i.values
        self.w = np.minimum(1 / self.M.chance.values, TOP).astype("float32")

    def get(self, k):
        nx, ny = LAYERS * SIDE * SIDE, SIDE * SIDE
        x = np.stack([np.fromfile(self.x[p], "<u2", nx, offset=int(i) * nx * 2) for p, i in zip(self.part[k], self.i[k])])
        y = np.stack([np.fromfile(self.y[p], "u1", ny, offset=int(i) * ny) for p, i in zip(self.part[k], self.i[k])])
        return torch.from_numpy(x.reshape(-1, LAYERS, SIDE, SIDE).astype("int32")), torch.from_numpy(y.reshape(-1, SIDE, SIDE)), torch.from_numpy(self.w[k])


class Feed(torch.utils.data.Dataset):
    def __init__(self, D, order):
        self.D, self.batches = D, [order[i:i + BATCH] for i in range(0, len(order) - len(order) % BATCH, BATCH)] or [order]

    def __len__(self):
        return len(self.batches)

    def __getitem__(self, b):
        return self.D.get(np.sort(self.batches[b]))


def feed(D, order, workers=2):
    return torch.utils.data.DataLoader(Feed(D, order), batch_size=None, num_workers=workers, pin_memory=torch.cuda.is_available(), prefetch_factor=4 if workers else None)


def loss_of(net, x, y, w, past):
    s = net(*inputs(x, past))[:, EDGE:-EDGE, EDGE:-EDGE].float()
    y = y[:, EDGE:-EDGE, EDGE:-EDGE]
    fire, use = (y == 1).float(), (y != 255).float()
    each = Fn.binary_cross_entropy_with_logits(s, fire, reduction="none") * use * torch.where(fire > 0, 1., NEG) * w[:, None, None]
    return each.sum() / FIRES, s, y


def watch(net, D, k, dev, past):
    """On the days never learned from: loss, and the share of fire pixels found when 1 in 2 marked pixels is right."""
    net.eval()
    S, Y, W, tot = [], [], [], 0.
    with torch.no_grad(), torch.autocast(dev.type, enabled=dev.type == "cuda"):
        for x, y, w in feed(D, k):
            a, s, y = loss_of(net, x.to(dev), y.to(dev), w.to(dev), past)
            tot += float(a)
            m = (y != 255) & ((s > -6) | (y == 1))
            S.append(s[m].cpu().numpy()); Y.append((y[m] == 1).cpu().numpy()); W.append(w.to(dev)[:, None, None].expand_as(s)[m].cpu().numpy())
    net.train()
    s, y, w = map(np.concatenate, (S, Y, W))
    o = np.argsort(-s)
    hit, all_ = np.cumsum((w * y)[o]), np.cumsum(w[o])
    good, found = hit / all_, hit / max((w * y).sum(), 1e-9)
    f1 = 2 * good * found / np.maximum(good + found, 1e-9)
    return {"loss": round(tot / max(len(k) // BATCH, 1), 4), "best_f1": round(float(f1.max()), 4),
            "found_at_half_right": round(float(found[good >= .5].max(initial=0)), 4), "average_precision": round(float(np.sum(good * (w * y)[o]) / max((w * y).sum(), 1e-9)), 4)}


def memory():
    try:
        return f"{int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0]) / 1e6:.1f} GB of memory free"
    except (OSError, IndexError):
        return ""


def fit(kind, seed, share, past, out, gpu, trial, folder):
    faulthandler.enable()                               # a sudden stop leaves a message
    dev = torch.device(f"cuda:{gpu}" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    D = Pieces(Path(folder))
    M = D.M
    days = M.pass_id[~M.watch].unique()
    keep = set(np.random.default_rng(99).permutation(days)[:int(round(share * len(days)))]) if share < 1 else set(days)
    k, kw = np.nonzero(M.pass_id.isin(keep).values)[0], np.nonzero(M.watch.values)[0]
    if trial:
        k, kw = k[:BATCH * 6], k[:BATCH * 2]
    epochs = 2 if trial else EPOCHS
    net = Net(kind).to(dev)
    name = kind + (f"s{seed}" if seed else "") + (f"_{share:.2f}" if share < 1 else "") + ("" if past else "_nopast")
    size, steps = sum(p.numel() for p in net.parameters()), epochs * max(len(k) // BATCH, 1)
    opt = torch.optim.AdamW(net.parameters(), LR, weight_decay=DECAY)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, LR, total_steps=steps, pct_start=.1)
    amp = torch.amp.GradScaler("cuda", enabled=dev.type == "cuda")
    print(f"{name}: {size:,} weights, {len(k):,} pieces ({(M.fire.values[k] > 0).mean():.0%} with fire), {len(kw):,} watched, {dev}", flush=True)
    log, t0 = [], time.time()
    for e in range(epochs):
        order = rng.permutation(k)                      # really mixed: checked below, tenth by tenth
        mix = [round(float((M.fire.values[c] > 0).mean()), 3) for c in np.array_split(order, 10)]
        tot, n, skipped = 0., 0, 0
        for x, y, w in feed(D, order):
            x, y, w = x.to(dev, non_blocking=True), y.to(dev, non_blocking=True), w.to(dev, non_blocking=True)
            if rng.random() < .5:
                x, y = x.flip(-1), y.flip(-1)
            if rng.random() < .5:
                x, y = x.flip(-2), y.flip(-2)
            with torch.autocast(dev.type, enabled=dev.type == "cuda"):
                loss, _, _ = loss_of(net, x, y, w, past)
            opt.zero_grad(set_to_none=True)
            amp.scale(loss).backward()
            amp.unscale_(opt)
            norm = nn.utils.clip_grad_norm_(net.parameters(), 1.)
            was = amp.get_scale()
            amp.step(opt)
            amp.update()
            skipped += amp.get_scale() < was
            sch.step()
            assert torch.isfinite(loss), "the loss broke"
            tot, n = tot + loss.item(), n + 1
            if n in (20, 200) or n % 700 == 0:
                print(f"{name} pass {e + 1} step {n} of {len(k) // BATCH}, loss {tot / n:.3f}, {(time.time() - t0) / 60:.1f} min, {memory()}", flush=True)
        log.append({"pass": e + 1, "loss": round(tot / n, 4), **{f"watched_{a}": b for a, b in watch(net, D, kw, dev, past).items()},
                    "fire_by_tenth": mix, "last_gradient": round(float(norm), 3), "skipped": int(skipped), "minutes": round((time.time() - t0) / 60, 1)})
        print(name, {a: b for a, b in log[-1].items() if a != "fire_by_tenth"}, flush=True)
        torch.save({"kind": kind, "past": past, "state": {a: b.cpu() for a, b in net.state_dict().items()}}, Path(out) / f"{name}.pt")
    sha = hashlib.sha256((Path(out) / f"{name}.pt").read_bytes()).hexdigest()
    (Path(out) / f"{name}.json").write_text(json.dumps({"name": name, "weights": size, "pieces": len(k), "images": len(keep), "sha256": sha, "passes": log}, indent=1), encoding="utf-8")


def load(path, dev):
    z = torch.load(path, map_location="cpu", weights_only=True)
    net = Net(z["kind"])
    net.load_state_dict(z["state"])
    return net.to(dev).eval(), z["past"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nets", required=True, help="kinds; also F:1 (seed 1), F:0:0.33 (a third of the images), F:0:1:now (without the last hour)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tiles", default=str(TILES))
    ap.add_argument("--trial", action="store_true")
    a = ap.parse_args()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    folder = Path(a.tiles)
    if torch.cuda.is_available():                       # the machine's own disk: much faster than the attached one
        t = time.time()
        FAST.mkdir(exist_ok=True)
        for f in folder.glob("*.*"):
            shutil.copyfile(f, FAST / f.name)
        folder = FAST
        print(f"pieces copied in {time.time() - t:.0f} s, free {shutil.disk_usage('/tmp').free / 1e9:.0f} GB, {torch.cuda.device_count()} GPU", flush=True)
    jobs = []
    for s in a.nets.split(","):
        p = s.split(":") + [""] * 3
        jobs.append((p[0], int(p[1] or 0), float(p[2] or 1), p[3] != "now"))
    cards = max(torch.cuda.device_count(), 1)
    ctx = mp.get_context("spawn")
    for i in range(0, len(jobs), cards):
        ps = [ctx.Process(target=fit, args=(*j, a.out, g, a.trial, str(folder))) for g, j in enumerate(jobs[i:i + cards])]
        [p.start() for p in ps]
        [p.join() for p in ps]
        if any(p.exitcode for p in ps):
            sys.exit(f"a training failed: {[p.exitcode for p in ps]} (negative: the system killed it), {memory()}")


if __name__ == "__main__":
    main()
