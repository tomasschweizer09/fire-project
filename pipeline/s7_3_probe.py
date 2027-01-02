"""Why did the trainings of 2027-01-02 die after a minute without a message? Run without a GPU (it costs no GPU hours).

Copies the pieces like the training does and reads one whole pass with two programs at once, first as now (each piece from its
place in the file) and then as before (files mapped into memory), watching the memory. It also checks every piece: numbers that
make no sense, and the loss of each batch with the network's first answer.

Run:  python -X utf8 pipeline/s7_3_probe.py
"""
import multiprocessing as mp
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch

import s7_3_train as T


class Mapped(T.Pieces):
    """As it was before."""
    def __init__(self, folder):
        super().__init__(folder)
        n = [f.stat().st_size // (T.SIDE * T.SIDE) for f in self.y]
        self.x = [np.memmap(f, "<u2", "r", shape=(k, T.LAYERS, T.SIDE, T.SIDE)) for f, k in zip(self.x, n)]
        self.y = [np.memmap(f, "u1", "r", shape=(k, T.SIDE, T.SIDE)) for f, k in zip(self.y, n)]

    def get(self, k):
        x = torch.from_numpy(np.stack([self.x[p][i] for p, i in zip(self.part[k], self.i[k])]).astype("int32"))
        return x, torch.from_numpy(np.stack([self.y[p][i] for p, i in zip(self.part[k], self.i[k])])), torch.from_numpy(self.w[k])


def read(how, who, folder, check):
    T.faulthandler.enable()
    torch.set_num_threads(1)
    D = (Mapped if how == "mapped" else T.Pieces)(Path(folder))
    M = D.M
    order = np.random.default_rng(0).permutation(np.nonzero(~M.watch.values)[0])
    t0, n, bad, worst, total = time.time(), 0, 0, 0., 0
    for x, y, w in T.feed(D, order):
        n += 1
        total += int((y == 1).sum())
        if check and n % 2 == who:                      # the two programs share the checking
            a, b = T.inputs(x)
            bad += int(not (torch.isfinite(a).all() and torch.isfinite(b).all() and torch.isfinite(w).all()))
            y = y[:, T.EDGE:-T.EDGE, T.EDGE:-T.EDGE]
            fire, use = (y == 1).float(), (y != 255).float()
            s = torch.full_like(fire, T.PRIOR)
            each = T.Fn.binary_cross_entropy_with_logits(s, fire, reduction="none") * use * torch.where(fire > 0, 1., T.NEG) * w[:, None, None]
            worst = max(worst, float(each.sum() / T.FIRES))
    print(f"{how} {who}: {n} batches in {time.time() - t0:.0f} s, fire pixels {total:,}, batches with impossible numbers {bad}, largest loss {worst:.1f}", flush=True)


def rss():
    out = []
    for f in Path("/proc").glob("[0-9]*/status"):
        try:
            s = f.read_text()
            if "python" in s.split("\n", 1)[0] and "VmRSS:" in s:
                out.append(int(s.split("VmRSS:")[1].split()[0]) / 1e6)
        except OSError:
            pass
    return f"{sum(out):.1f} GB added over {len(out)} programs"


def group():
    for f in ("/sys/fs/cgroup/memory.current", "/sys/fs/cgroup/memory/memory.usage_in_bytes"):
        if Path(f).exists():
            return f"{int(Path(f).read_text()) / 1e9:.1f} GB counted by the machine"
    return "no count"


if __name__ == "__main__":
    for c in ("free -g", "df -h /tmp /dev/shm /kaggle/working", "cat /sys/fs/cgroup/memory.max", "nproc", "mount | grep -E ' (/|/tmp|/dev/shm) '"):
        r = subprocess.run(c, shell=True, capture_output=True, text=True)
        print("$", c, "\n" + r.stdout + r.stderr, flush=True)
    T.FAST.mkdir(exist_ok=True)
    t = time.time()
    for f in T.TILES.glob("*.*"):
        shutil.copyfile(f, T.FAST / f.name)
    print(f"copied in {time.time() - t:.0f} s:", T.memory(), group(), flush=True)
    ctx = mp.get_context("spawn")
    for how in ("from the file", "mapped"):
        ps = [ctx.Process(target=read, args=(how, i, str(T.FAST), how != "mapped")) for i in (0, 1)]
        [p.start() for p in ps]
        k = 0
        while any(p.is_alive() for p in ps):
            time.sleep(5)
            if k % 3 == 0:
                print(how, T.memory(), "|", group(), "|", rss(), flush=True)
            k += 1
        print(how, "ended with", [p.exitcode for p in ps], flush=True)
