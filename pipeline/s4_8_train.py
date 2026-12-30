"""Stage 4.8, step 2b: the deep reviewer R05 (research/14_stage4_plan.md, section 13). Version 5 of 10, if the gate passes.

Three views of one question (spot, image), nothing after it:
  pictures  9 patches of 32 x 32 (the hour before the spot first alarmed, 10 and 20 minutes later): bands 6, 7, 14, 15, 7-14, heat over the
            surroundings, cloud, and whether the image exists. Those later than the question are hidden
  sequence  the place's last 4 hours, image by image (pipeline/s4_8_sequences.py)
  numbers   the 122 inputs of R03 and R04
Labels: R04's; for unproven afternoon spots, the probability from burn scars (s4_8_labels.py). Two questions per spot and pass,
drawn at random. Everything is fixed, nothing is searched.

1. Gate, training days only: trees (as R03 and as R04) and the network learn from 4 of the 5 groups of days and answer the 5th.
2. The network learns from all training days and answers every question of the development and warm-up days.

Repeat (--repeat, plan section 13 "Repeat"): the training of step 1 twice. "as before" is the same run, with measurements after every
pass that change nothing in it; "repaired" has no reduced precision, drops the short last batch and works out the stored averages of the
batch normalization again after every pass. The gate reads the last pass of "repaired". Step 2 only runs if it passes, also repaired.

Version 6 (--mixed --name R06 --held 1, plan section 14): the questions of a pass are really mixed. In R05 the drawing left those of
long-lived spots first and those of short-lived ones last. The only change; the repaired training of R05 is done too, on the same days, to compare.

Out (R05 or --name): R05.pt, R05_dev.parquet, R05_held.parquet, R05_report.json
Run:  python -X utf8 pipeline/s4_8_train.py [--out folder] [--trial]
"""
import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import QuantileTransformer
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import s4_3_baseline as B  # noqa: E402
from s4_4_train import Block, goes_units  # noqa: E402
from s4_6_looks import NOT_INPUTS  # noqa: E402
from s4_6_train import IDENT, evidence  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

EPOCHS, BATCH, LR, DECAY, WIDTH, PER_SPOT = 10, 512, 1.5e-3, 0.03, 48, 2
TREES = {"R03": 1989, "R04": 1999}
GATE, GATE_R05 = 0.10, 0.10       # fewer false first looks than the trees; version 6: also than R05 trained on the same days
S2 = DATA / "stage2"


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def load(days):
    """Questions, sequences and patches of these days, in the same order."""
    L, seq, pick, parts, n = [], [], [], [], 0
    sizes = [json.loads((S2 / "seqs" / f"{d}.json").read_text())["patches"] for d in days]
    x, cloud = np.zeros((sum(sizes), 9, 4, 32, 32), "uint16"), np.zeros((sum(sizes), 9, 32, 4), "uint8")
    ok, when = np.zeros((sum(sizes), 9), bool), np.zeros((sum(sizes), 9), "int64")
    for d, k in zip(days, sizes):
        t = pd.read_parquet(S2 / "looks" / f"{d}.parquet")
        with np.load(S2 / "seqs" / f"{d}.npz") as z:
            assert all((z[c] == t[c].values).all() for c in ("ts", "row", "col")), f"{d}: questions and sequences differ"
            x[n:n + k], cloud[n:n + k], ok[n:n + k], when[n:n + k] = z["bands"], z["cloud"], z["ok"], z["when"]
            p = z["pick"]
            seq.append(z["seq"])
            pick.append(np.where(p >= 0, p + n, -1))
        L.append(t)
        n += k
    return pd.concat(L, ignore_index=True), np.concatenate(seq), np.concatenate(pick), x, cloud, ok, when


class Net(nn.Module):
    def __init__(self, maps, series, numbers, w=WIDTH):
        super().__init__()
        self.stem = nn.Sequential(nn.Conv2d(maps, w, 3, 1, 1, bias=False), nn.BatchNorm2d(w), nn.SiLU())
        self.a, self.b, self.c = Block(w, w, 1), Block(w, 2 * w, 2), Block(2 * w, 4 * w, 2)
        self.pic = nn.Sequential(nn.Linear(w + 8 * w, 128), nn.SiLU(), nn.Dropout(0.3))
        self.inp = nn.Linear(series, 64)
        self.gru = nn.GRU(64, 96, 2, batch_first=True, dropout=0.1)
        self.num = nn.Sequential(nn.Linear(numbers, 256), nn.BatchNorm1d(256), nn.SiLU(), nn.Dropout(0.3), nn.Linear(256, 128), nn.SiLU())
        self.head = nn.Sequential(nn.Linear(128 + 192 + 128, 128), nn.SiLU(), nn.Dropout(0.3), nn.Linear(128, 1))

    def forward(self, m, has, s, q):
        a = self.a(self.stem(m))
        c = self.c(self.b(a))
        h = a.shape[-1] // 2
        p = self.pic(torch.cat([a[..., h - 2:h + 2, h - 2:h + 2].mean((2, 3)), c.mean((2, 3)), c.amax((2, 3))], 1)) * has[:, None]
        g, _ = self.gru(nn.functional.silu(self.inp(s)))
        return self.head(torch.cat([p, g[:, -1], g.amax(1), self.num(q)], 1)).squeeze(1)


class Data:
    def __init__(self, got, feats, dev, scale=None):
        self.L, self.seq, self.pick, self.x, self.cloud, self.ok, self.when = got
        self.dev, self.ts = dev, self.L.ts.values
        q = self.L[feats].values.astype("float32")
        self.scale = scale or QuantileTransformer(n_quantiles=500, output_distribution="normal", subsample=200_000, random_state=0).fit(q)
        self.q = np.nan_to_num(self.scale.transform(q).astype("float32")).clip(-4, 4)

    def batch(self, i, turn):
        g = lambda a: torch.from_numpy(a).to(self.dev, non_blocking=True)  # noqa: E731
        k = self.pick[i]
        j = np.maximum(k, 0)
        shown = self.ok[j] & (self.when[j] <= self.ts[i][:, None] + 150) & (k >= 0)[:, None]      # nothing after the question
        raw = g(self.x[j].astype("int32"))
        cl = g(np.unpackbits(self.cloud[j], axis=-1).astype("float32"))
        v = goes_units(raw)
        out = ~g(shown)[:, :, None, None] | (raw[:, :, 1] == 0)
        t6, t7, t14, t15 = v.unbind(2)
        t6 = t6.masked_fill(raw[:, :, 0] == 65535, 0.0)
        d = t7 - t14
        c = slice(11, 22)
        ring = d.masked_fill(out, float("nan"))[:, :, c, c].flatten(2).nanmedian(2).values
        maps = [t6, (t7 - 295) / 20, (t14 - 285) / 20, (t15 - 285) / 20, d / 15, (d - ring[..., None, None]) / 10, cl]
        maps = torch.stack([m.masked_fill(out, 0.0) for m in maps] + [(~out).float()], 2).nan_to_num(0.0).flatten(1, 2)
        if turn:
            maps = torch.rot90(maps, int(np.random.randint(4)), (2, 3))
            maps = maps.flip(3) if np.random.rand() < 0.5 else maps
        s = g(self.seq[i].astype("float32"))
        on = s[..., 6:7]
        s = torch.cat([s[..., :2] / 3, s[..., 2:3] / 10, (s[..., 3:4] - 300) / 20 * on, torch.log1p(s[..., 4:5]), s[..., 5:]], 2).clamp(-6, 6)
        return maps, g((k >= 0).astype("float32")), s, g(self.q[i])


def predict(net, D, idx):
    p = np.zeros(len(idx))
    net.eval()
    with torch.no_grad(), torch.autocast(D.dev.type, enabled=D.dev.type == "cuda"):
        for s in range(0, len(idx), 2048):
            p[s:s + 2048] = net(*D.batch(idx[s:s + 2048], False)).float().cpu().numpy()
    return 1 / (1 + np.exp(-p))


def draw(spot, mixed):
    """Two random questions of each spot, in the order they are learned. Not mixed: R05's order, uneven from first to last."""
    r = np.random.permutation(len(spot))
    r = r[pd.Series(spot[r]).groupby(spot[r]).cumcount().values < PER_SPOT]
    return np.random.permutation(r) if mixed else r


def refresh(net, D, idx, batches=100):
    """The stored averages of the batch normalization, from many whole batches with the weights as they are now."""
    net.eval()
    bn = [m for m in net.modules() if isinstance(m, nn.modules.batchnorm._BatchNorm)]
    was = [m.momentum for m in bn]
    for m in bn:
        m.reset_running_stats()
        m.momentum = None                   # plain average
        m.train()
    pick = np.random.default_rng(1).permutation(len(idx))[:batches * BATCH]
    with torch.no_grad():
        for b in range(0, len(pick) - min(BATCH, len(pick)) + 1, BATCH):
            net(*D.batch(idx[pick[b:b + BATCH]], True))
    for m, k in zip(bn, was):
        m.momentum = k
    net.eval()


def fixed_error(net, D, idx, y, batch_averages):
    """Error on the same 8,192 training questions every time, with the stored averages or with each batch's own. Changes nothing."""
    keep = {k: v.clone() for k, v in net.state_dict().items()}
    net.eval()
    if batch_averages:
        for m in net.modules():
            if isinstance(m, nn.modules.batchnorm._BatchNorm):
                m.train()
    i, tot = np.random.default_rng(2).permutation(idx)[:8192], 0.0
    with torch.no_grad():
        for b in range(0, len(i), 512):
            Y = torch.tensor(y[i[b:b + 512]], dtype=torch.float32, device=D.dev)
            tot += float(nn.functional.binary_cross_entropy_with_logits(net(*D.batch(i[b:b + 512], False)).float(), Y, reduction="sum"))
    net.load_state_dict(keep)
    return round(tot / len(i), 4)


def train(D, idx, y, weight, epochs, held=None, repaired=False, watch=None, mixed=False):
    torch.manual_seed(0)
    np.random.seed(0)
    m, _, s, q = D.batch(idx[:2], False)
    net = Net(m.shape[1], s.shape[2], q.shape[1]).to(D.dev)
    spot = D.L.groupby(["date", "event"]).ngroup().values[idx]
    n = int(np.bincount(np.unique(spot, return_inverse=True)[1]).clip(max=PER_SPOT).sum())
    opt = torch.optim.AdamW(net.parameters(), LR, weight_decay=DECAY)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, LR, total_steps=epochs * (n // BATCH + 1), pct_start=0.15)
    gpu, curve = D.dev.type == "cuda" and not repaired, []
    amp = torch.amp.GradScaler("cuda", enabled=gpu)
    for e in range(epochs):
        t, tot, count, parts, norms, skipped = time.time(), 0.0, 0, [], [], 0
        start = [v.detach().clone() for v in net.parameters()]
        net.train()
        r = draw(spot, mixed)
        assert len(r) == n
        for b in range(0, n, BATCH):
            i = idx[r[b:b + BATCH]]
            if len(i) < (BATCH if repaired and n >= BATCH else 2):
                sch.step()
                continue
            Y, W = (torch.tensor(v[i], dtype=torch.float32, device=D.dev) for v in (y, weight))
            with torch.autocast(D.dev.type, enabled=gpu):
                loss = (nn.functional.binary_cross_entropy_with_logits(net(*D.batch(i, True)), Y, reduction="none") * W).mean()
            opt.zero_grad(set_to_none=True)
            amp.scale(loss).backward()
            amp.unscale_(opt)
            norm = nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            amp.step(opt)
            scale = amp.get_scale()
            amp.update()
            if watch is not None:
                norms.append(float(norm))
                skipped += amp.get_scale() < scale
                parts.append(float(loss.detach()))
            sch.step()
            tot += float(loss.detach()) * len(i)
            count += len(i)
        row = {"pass": e + 1, "train_loss": round(tot / count, 4)}
        if repaired:
            refresh(net, D, idx)
        if watch is not None:
            q4 = [round(float(np.mean(v)), 4) for v in np.array_split(parts, 4)]
            moved = float(sum(((a - b.detach()) ** 2).sum() for a, b in zip(start, net.parameters())) ** 0.5)
            row.update(lr_end=opt.param_groups[0]["lr"], moved=round(moved, 5), loss_by_quarter=q4, scale=amp.get_scale(), skipped=int(skipped),
                       gradient_median=round(float(np.median(norms)), 4), gradients_not_finite=int((~np.isfinite(norms)).sum()),
                       fixed_stored=fixed_error(net, D, idx, y, False), fixed_batch=fixed_error(net, D, idx, y, True))
            torch.save({k: v.cpu() for k, v in net.state_dict().items()}, f"{watch}_pass{e + 1}.pt")
        if held is not None:
            row.update(held(net))
        curve.append({**row, "seconds": round(time.time() - t, 1)})
        print(curve[-1], flush=True)
    return net, curve


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "stage4" / "deep5"))
    ap.add_argument("--repeat", action="store_true", help="train as before and repaired, with measurements")
    ap.add_argument("--mixed", action="store_true", help="version 6: questions really mixed; also trains R05's way to compare")
    ap.add_argument("--name", default="R05")
    ap.add_argument("--held", type=int, default=0, help="group of days kept apart")
    ap.add_argument("--trial", action="store_true", help="any days, 1 pass, few trees, no GPU: only to check that it runs")
    a = ap.parse_args()
    t0, out = time.time(), Path(a.out)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if dev.type == "cpu" and not a.trial:
        sys.exit("no GPU: start this job with a GPU")
    torch.zeros(8, device=dev).add_(1).sum().item()
    H = pd.read_csv(RESULTS / "stage4" / "harvest_days.csv")
    here = H.date.map(lambda d: (S2 / "seqs" / f"{d}.json").exists() and (S2 / "looks" / f"{d}.parquet").exists())
    if not a.trial and not here.all():
        sys.exit(f"days without sequences: {list(H.date[~here])}")
    H, epochs = H[here], 1 if a.trial else EPOCHS
    days = list(H[H.set == "train"].date)
    got = load(days)
    T = got[0]
    assert (pd.to_datetime(T.date) < pd.Timestamp("2024-01-01")).all() and set(T.label) <= {"real", "false"}
    feats = [c for c in T if c not in NOT_INPUTS]
    with ProcessPoolExecutor(4) as ex:
        ev = list(ex.map(evidence, [(S2 / "looks" / f"{d}.parquet", 3) for d in days]))
    seen, checked = (np.concatenate(v) for v in zip(*ev))
    real3 = (T.label == "real").values
    real4 = real3 | seen
    unproven = ~real4 & ~checked
    soft = pd.read_csv(RESULTS / "stage4" / "scars_train" / "soft.csv", dtype={"date": str})
    p = T[["date", "event"]].astype({"date": str}).merge(soft, on=["date", "event"], how="left", validate="many_to_one").p.values
    use = unproven & T.hour.between(15, 19).values & ~np.isnan(p)
    y, w = np.where(use, np.nan_to_num(p), real4).astype("float32"), np.where(unproven & ~use, .5, 1.0).astype("float32")
    part, k = B.day_parts(T.date, B.PARTS)
    g = T.date.map(part).values
    fit, held = np.nonzero(g != a.held)[0], np.nonzero(g == a.held)[0]
    print(f"{len(days)} days, {len(T)} questions, {len(got[3])} patches, soft answers {int(use.sum())} (mean {y[use].mean() if use.any() else 0:.3f}), "
          f"held {len(held)}, {time.time() - t0:.0f} s", flush=True)
    # trees on the same 4 groups of days
    size = T.groupby(["date", "event"]).ts.transform("size").values
    X, trees = T[feats].astype("float32"), {}
    for name, yy, ww in (("R03", real3, 1 / size), ("R04", real4, np.where(unproven, .5, 1) / size)):
        m = lgb.train(B.PARAMS, lgb.Dataset(X.iloc[fit], yy[fit].astype(int), weight=ww[fit]), 20 if a.trial else TREES[name])
        trees[name] = logit(m.predict(X.iloc[held]))
        print(name, f"on 4 groups, {time.time() - t0:.0f} s", flush=True)
    del X
    old = (trees["R03"] + trees["R04"]) / 2
    q = T.iloc[held]
    first = (q.ts == q.groupby(["date", "event"]).ts.transform("min")).values & (q.kind == "new").values
    test = real4[held] | checked[held]                      # real, or a "false" that a pass did check
    late = q.hour.between(15, 19).values

    def readings(new):
        r = {}
        for name, m in (("first looks, Argentina", first & q["arg"].values), ("first looks, region", first), ("all looks, Argentina", q["arg"].values),
                        ("first looks, Argentina, 15-19 h", first & q["arg"].values & late)):
            m = m & test
            if m.sum() and real4[held][m].min() != real4[held][m].max():
                r[name] = {n: B.reading(real4[held][m].astype(int), s[m]) for n, s in (("trees", old), ("network", new), ("joined", (old + new) / 2))}
        return r
    D = Data(got, feats, dev)

    def after_pass(net):
        r = readings(logit(predict(net, D, held))).get("first looks, Argentina")
        return {} if r is None else {f"{n}_{c}": r[n][c] for n in ("network", "joined") for c in ("auc", "false_removed_keeping_90")}
    out.mkdir(parents=True, exist_ok=True)
    before = None
    fixed = a.repeat or a.mixed
    if fixed:
        net, c = train(D, fit, y, w, epochs, after_pass, repaired=a.mixed, watch=out / "before")
        before = {"curve": c, "held": readings(logit(predict(net, D, held)))}
        (out / "before.json").write_text(json.dumps(before, indent=1), encoding="utf-8")
    net, curve = train(D, fit, y, w, epochs, after_pass, repaired=fixed, watch=out / "repaired" if fixed else None, mixed=a.mixed)
    new = logit(predict(net, D, held))
    q[["date", "event", "kind", "ts", "label", "arg", "hour", "W02"]].assign(real4=real4[held], checked=checked[held], first=first, trees=old, network=new
                                                                          ).to_parquet(out / f"{a.name}_held.parquet", index=False)
    R = readings(new)
    z = R.get("first looks, Argentina")
    left = {n: 1 - z[n]["false_removed_keeping_90"] for n in ("trees", "joined")} if z else None
    fewer = 1 - left["joined"] / left["trees"] if left else float("nan")
    than_r05, passed = None, bool(fewer >= GATE)
    if a.mixed:
        b = before["held"].get("first looks, Argentina")
        than_r05 = round(float(1 - left["joined"] / (1 - b["joined"]["false_removed_keeping_90"])), 4) if left and b else None
        passed = passed and than_r05 is not None and than_r05 >= GATE_R05
    rep = {"version": a.name, "held_group": a.held, "mixed": a.mixed, "trial": a.trial, "train_days": len(days), "questions": len(T), "patches": len(got[3]),
           "weights": sum(v.numel() for v in net.parameters()),
           "settings": {"passes": epochs, "batch": BATCH, "lr": LR, "decay": DECAY, "width": WIDTH, "per_spot": PER_SPOT},
           "labels": {"real": int(real4.sum()), "unproven": int(unproven.sum()), "soft": int(use.sum()), "soft_mean": round(float(y[use].mean()), 3) if use.any() else None},
           "held_days": sorted(q.date.astype(str).unique()), "held": R, "curve": curve, "as_before": before,
           "gate": {"rule": f"at least {GATE:.0%} fewer checked false first looks in Argentina, keeping 90% of the real", "fewer": round(float(fewer), 4),
                    "fewer_than_R05": than_r05, "needed_than_R05": GATE_R05 if a.mixed else None, "pass": passed}}
    print(json.dumps({"held": R, "gate": rep["gate"]}, indent=1), flush=True)
    if fixed and not rep["gate"]["pass"] and not a.trial:
        rep["minutes"] = round((time.time() - t0) / 60, 1)
        (out / f"{a.name}_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
        print("gate not passed: no training on all the days", rep["minutes"], "minutes", flush=True)
        return
    net, rep["curve_all_days"] = train(D, np.arange(len(T)), y, w, epochs, repaired=fixed, mixed=a.mixed)
    f = out / f"{a.name}.pt"
    torch.save({"net": net.state_dict(), "inputs": feats, "width": WIDTH, "quantiles": torch.tensor(D.scale.quantiles_), "references": torch.tensor(D.scale.references_)}, f)
    rep["sha256"] = hashlib.sha256(f.read_bytes()).hexdigest()
    scale, V = D.scale, []
    del D, got, T, q
    rest = list(H[H.set != "train"].date)
    for i in range(0, len(rest), 8):
        E = Data(load(rest[i:i + 8]), feats, dev, scale)
        E.L["score"] = predict(net, E, np.arange(len(E.L)))
        V.append(E.L[IDENT])
    if V:
        pd.concat(V, ignore_index=True).to_parquet(out / f"{a.name}_dev.parquet", index=False)
    rep["minutes"] = round((time.time() - t0) / 60, 1)
    (out / f"{a.name}_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print("done", rep["minutes"], "minutes", flush=True)


if __name__ == "__main__":
    main()
