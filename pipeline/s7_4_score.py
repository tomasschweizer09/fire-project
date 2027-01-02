"""Stage 7, step 4: the trained networks on whole images they never saw (research/21_network_detector.md). With or without GPU.

  val    the 393 validation passes of stage 2: score of every network, and of W02, on the rows of their tables  -> val/all.parquet
         then fires found at W02's own number of false alarms                                                   -> val.json
         with --batch 0/4, only one of four parts and no count: it is done once with all the parts by `choice`
  prep   the slow half of `val` without any network: each pass's layers and W02's scores on disk                 -> prep/<pass>.npz, .parquet
         `val --prep folder` starts from them: minutes of GPU instead of more than an hour
  choice reads the parts of `val` found under --nets and does that count                                       -> val.json
  days   every image of the 30 development days: pixels above -2 or with a NOAA code, as W02's files           -> dev_net/<date>_<k>.parquet

Run:  python -X utf8 pipeline/s7_4_score.py val --nets folder --w02 file --out folder [--first 4]
      python -X utf8 pipeline/s7_4_score.py days --nets folder --only F,Fs1,Fs2 --out folder [--batch 0/2] [--first 1]
"""
import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import s3_2_allday as F  # noqa: E402
import s7_2_tiles as T  # noqa: E402
from fires import features2, goes2, scoring2  # noqa: E402
from fires import modeling2 as M  # noqa: E402
from fires.config import RESULTS  # noqa: E402
from fires.cube import row_offset_s  # noqa: E402

S2, FLOOR, AHEAD = T.S2, -2.0, 10
W02_AT = (0.5, 2.0)                     # W02's two settings in use
_n = {}


def grab(t, now):
    """Runs apart: one image's file. Now: all bands, what is usual, the sun and NOAA's code. Past: bands 7 and 14."""
    T.T3._setup()
    try:
        f = T.read(t, ("C07", "C14") + (T.NOW if now else ()))
        if f is None or not now:
            return f
        code = T.fire_code(t)
        if code is None:
            return None
        u = [f["C07"]] * 5
        rest = T.stack([{"C07": v, "C14": v} for v in u], f, pd.Timestamp(t) + pd.Timedelta(minutes=7))[10:]
        return {"C07": f["C07"], "C14": f["C14"], "rest": rest, "code": code}
    except Exception as e:  # noqa: BLE001
        return repr(e)[:200]


def nets(folder, only):
    """Every network found, shared among the GPUs by weight of work (T and U on one, F and P on the other), at the same time."""
    import torch
    import s7_3_train as N
    cards = [torch.device("cuda", i) for i in range(torch.cuda.device_count())] or [torch.device("cpu")]
    files = {p.stem: p for p in sorted(Path(folder).glob("**/*.pt")) if not only or p.stem in only}
    assert files and (not only or set(files) == set(only)), f"networks: {list(files)}"
    lots = [[] for _ in cards]
    for i, k in enumerate(sorted(files, key=lambda k: ("TPFU".index(k[0]), k))):      # slowest first: 0 1 1 0 0 1 1 0
        lots[min(i % (2 * len(cards)), 2 * len(cards) - 1 - i % (2 * len(cards)))].append(k)
    got = {k: (dev, *N.load(files[k], dev)) for dev, lot in zip(cards, lots) for k in lot}
    print("networks:", {str(d): lot for d, lot in zip(cards, lots)}, flush=True)

    def some(x, lot):
        out = {}
        with torch.no_grad():
            for k in lot:
                dev, net, past = got[k]
                with torch.autocast(dev.type, enabled=dev.type == "cuda"):
                    out[k] = net(*N.inputs(x.to(dev), past))[0].float().cpu().numpy()
        return out
    hands = ThreadPoolExecutor(len(cards))

    def score(x):
        x, out = torch.from_numpy(x.astype("int32"))[None], {}
        for o in hands.map(lambda lot: some(x, lot), lots):
            out.update(o)
        return {k: out[k] for k in files}
    return list(files), score


def layers(now, past):
    """past: bands 7 and 14 of 10, 20, 30 and 60 minutes before. The last two can be missing: then the one after stands in."""
    p = [now]
    for m, f in zip(T.AGO[1:], past):
        if not isinstance(f, dict):
            if m <= 20:
                return None
            f = p[-1]
        p.append(f)
    return np.concatenate([np.stack([*(f["C07"] for f in p), *(f["C14"] for f in p)]), now["rest"]])


def passes(a, bad):
    """Each validation pass: its rows with W02's score, and the whole image's layers."""
    import lightgbm as lgb
    from fires import features3
    w02 = Path(a.w02) if a.w02 != "find" else next(Path("/kaggle/input").glob("**/W02.lgb.txt"))
    assert hashlib.sha256(w02.read_bytes()).hexdigest() == json.loads((RESULTS / "stage3" / "tree_final.json").read_text())["sha256"], "not W02"
    tree = lgb.Booster(model_file=str(w02))
    S = M.selected()
    S = S[S.split == "val"].sort_values("t_med")
    S = S[[(S2 / "tables" / f"{p}.parquet").exists() for p in S.pass_id]]
    k, n = map(int, a.batch.split("/")) if a.batch else (0, 1)
    S = S.iloc[k::n].head(a.first)
    T.T3._setup()
    grid = T.T3._c["cube"]["grid"]
    print(len(S), "passes", flush=True)
    with ProcessPoolExecutor(4) as ex:
        todo, run = list(S.itertuples()), []
        while todo or run:
            while todo and len(run) < 4:
                r = todo.pop(0)
                i, _ = grid.rowcol([r.lon_med], [r.lat_med])
                first = goes2.nearest_scan("ABI-L1b-RadF", pd.Timestamp(r.t_med).to_pydatetime() - pd.Timedelta(seconds=float(row_offset_s(i[0]))), "C07", max_gap_s=301)
                run.append((r, [ex.submit(grab, first[0] - pd.Timedelta(minutes=m), m == 0) for m in T.AGO], first[0]))
            r, jobs, t = run.pop(0)
            got = [j.result() for j in jobs]
            x = layers(got[0], got[1:]) if isinstance(got[0], dict) else None
            if x is None:
                bad.append([r.pass_id, [g for g in got if isinstance(g, str)][:1]])
                continue
            d = features3.add(pd.read_parquet(S2 / "tables" / f"{r.pass_id}.parquet"), r.t_med, ["normal", "static"])
            o = d[["pass_id", "row", "col", "label", "label_near", "w", "cluster", "cluster_frp", "day", "t7"]].copy()
            o["same_image"] = np.abs(goes2.u16_to_bt(got[0]["C07"])[d.row, d.col] - d.t7.values) < .05
            o["W02"] = tree.predict(d[tree.feature_name()].values.astype("float32"), raw_score=True).astype("float32")
            yield o.drop(columns="t7").assign(t_med=r.t_med), x


def prep(a):
    out, bad, n, t0 = Path(a.out) / "prep", [], 0, time.time()
    out.mkdir(parents=True, exist_ok=True)
    for o, x in passes(a, bad):
        assert x.dtype == np.uint16, x.dtype
        name = o.pass_id.iloc[0]
        np.savez_compressed(out / f"{name}.npz", x=x)
        o.to_parquet(out / f"{name}.parquet", index=False)
        n += 1
        if n % 10 == 1:
            print(n, f"passes, {time.time() - t0:.0f} s, same image {o.same_image.mean():.4f}", flush=True)
    (out / f"log_{(a.batch or 'all').replace('/', '_')}.json").write_text(json.dumps({"passes": n, "without_files": bad}), encoding="utf-8")
    print(n, "passes ready,", len(bad), "without files", bad[:5], flush=True)


def ready(folder, bad, k=0, n=1):
    """What `prep` left (part k of n), read ahead by a few threads."""
    logs = [json.loads(f.read_text()) for f in sorted(Path(folder).glob("**/prep/log_*.json"))]
    files = sorted(Path(folder).glob("**/prep/*.npz"))
    assert files and len(files) == sum(x["passes"] for x in logs), (len(files), logs)
    bad += [b for x in logs for b in x["without_files"]]
    files = files[k::n]

    def one(f):
        with np.load(f) as z:
            return pd.read_parquet(f.with_suffix(".parquet")), z["x"]
    with ThreadPoolExecutor(4) as ex:
        run = []
        while files or run:
            while files and len(run) < 6:
                run.append(ex.submit(one, files.pop(0)))
            yield run.pop(0).result()


def val(a):
    names, score = nets(a.nets, a.only.split(",") if a.only else None)
    rows, bad, t0 = [], [], time.time()
    out = Path(a.out) / "val"
    out.mkdir(parents=True, exist_ok=True)
    k, n = map(int, a.batch.split("/")) if a.batch else (0, 1)
    for o, x in ready(a.prep, bad, k, n) if a.prep else passes(a, bad):
        for name, s in score(x).items():
            o[name] = s[o.row, o.col]
        rows.append(o[[c for c in o.columns if c != "t_med"] + ["t_med"]])
        if len(rows) % 20 == 1:
            print(len(rows), f"passes, {time.time() - t0:.0f} s, same image {o.same_image.mean():.4f}", flush=True)
    D = pd.concat(rows, ignore_index=True)
    D.to_parquet(out / (f"part_{k}_of_{n}.parquet" if a.batch else "all.parquet"), index=False)
    print(len(rows), "passes,", len(bad), "without files", bad[:5], "same image", float(D.same_image.mean()), flush=True)
    if not a.batch:
        judge(D, names, Path(a.out))


def choice(a):
    files = sorted(Path(a.nets).glob("**/part_*_of_*.parquet"))
    n = int(files[0].stem.split("_")[-1])
    assert [f.stem for f in files] == [f"part_{k}_of_{n}" for k in range(n)], files
    D = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True).sort_values(["t_med", "pass_id"], kind="stable", ignore_index=True)
    print(D.pass_id.nunique(), "passes,", len(D), "rows, same image", float(D.same_image.mean()), flush=True)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    judge(D, [k for k in D.columns[D.columns.get_loc("W02") + 1:] if k != "t_med"], Path(a.out))


def judge(D, names, out):
    """Each network where it gives as many false alarms as W02 does: fires found, all and by size; 95% by redrawing days."""
    D["day_id"] = (pd.to_datetime(D.t_med) - pd.Timedelta(hours=3)).dt.strftime("%Y-%m-%d")
    day_of = D.drop_duplicates("pass_id").set_index("pass_id").day_id
    SC = {k: scoring2.Scorer(D, D[k].values) for k in ["W02", *names]}
    codes, uniq = pd.factorize(day_of.reindex(SC["W02"].pass_names))
    rep = {"passes": int(D.pass_id.nunique()), "same_image": round(float(D.same_image.mean()), 5)}

    def curve(sc, pw):
        """False alarms and fires found at every threshold, as functions."""
        o = np.argsort(-sc.s)
        fa = np.cumsum((sc.w * pw[sc.pass_codes] * ~sc.near)[o])
        return sc.s[o], fa

    def at(k, thr0, pw):
        ref = SC["W02"].counts(thr0, pw)["all"]
        false = ref["alarms"] - ref["tp"]
        s, fa = curve(SC[k], pw)
        t = thr0 if k == "W02" else s[min(np.searchsorted(fa, false, "right"), len(s) - 1)]
        c = SC[k].counts(t, pw)
        share = lambda x, n, d: c[x][n] / max(c[x][d], 1)  # noqa: E731
        return {"threshold": float(t), "false": c["all"]["alarms"] - c["all"]["tp"], "fires": share("all", "fires_found", "fires"), "big": share("all", "big_found", "big"),
                "pixels": share("all", "found", "fire"), "fires_day": share("day", "fires_found", "fires"), "fires_night": share("night", "fires_found", "fires")}
    ones, rng = np.ones(len(codes)), np.random.default_rng(0)
    draws = [np.bincount(rng.integers(0, len(uniq), len(uniq)), minlength=len(uniq)).astype(float)[codes] for _ in range(200)]
    for thr in W02_AT:
        base = at("W02", thr, ones)
        rep[str(thr)] = {"W02": {k: round(v, 4) for k, v in base.items()}}
        b0 = [at("W02", thr, p)["fires"] for p in draws]
        for k in names:
            v = at(k, thr, ones)
            gain = [at(k, thr, p)["fires"] - b for p, b in zip(draws, b0)]
            rep[str(thr)][k] = {**{a: round(b, 4) for a, b in v.items()}, "more_fires": round(v["fires"] - base["fires"], 4),
                                "interval_95": np.round(np.percentile(gain, [2.5, 97.5]), 4).tolist()}
    rep["mean_more_fires"] = {k: round(float(np.mean([rep[str(t)][k]["more_fires"] for t in W02_AT])), 4) for k in names}
    (out / "val.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))


def days(a):
    names, score = nets(a.nets, a.only.split(",") if a.only else None)
    D = pd.read_csv(RESULTS / "stage3" / "days.csv")
    dates = sorted(D[D.set == "dev"].date)
    assert pd.Timestamp(max(dates)) < pd.Timestamp("2025-07-01")
    if a.batch:
        k, n = map(int, a.batch.split("/"))
        dates = dates[k::n]
    dates = dates[:a.first]
    out = Path(a.out) / "dev_net"
    out.mkdir(parents=True, exist_ok=True)
    T.T3._setup()
    lat, lon = T.T3._c["lat"], T.T3._c["lon"]
    keep, rep, t0 = T.T3._c["cube"]["keep"], {}, time.time()
    with ProcessPoolExecutor(4) as ex:
        for date in dates:
            start = (pd.Timestamp(date) + pd.Timedelta(hours=3)).to_pydatetime()
            scans = F.scans_between(start, start + pd.Timedelta(hours=24))
            jobs, past, parts, skipped = {}, {}, {}, []
            for s in F.scans_between(start - pd.Timedelta(minutes=65), start):
                past[s] = ex.submit(grab, s, False)
            for i, s in enumerate(scans):
                for z in scans[i:i + AHEAD]:
                    if z not in jobs:
                        jobs[z] = ex.submit(grab, z, True)
                now = jobs[s].result()

                def old(m):
                    want = s - pd.Timedelta(minutes=m)
                    near = [z for z in past if abs((z - want).total_seconds()) <= 90]
                    f = past[min(near, key=lambda z: abs(z - want))] if near else None
                    return f.result() if hasattr(f, "result") else f
                x = layers(now, [old(m) for m in T.AGO[1:]]) if isinstance(now, dict) else None
                past[s] = {"C07": now["C07"], "C14": now["C14"]} if isinstance(now, dict) else None
                jobs[s] = None
                for z in [z for z in past if z < s - pd.Timedelta(minutes=65)]:
                    del past[z]
                if x is None:
                    skipped.append([str(s), now if isinstance(now, str) else "missing"])
                    continue
                v = score(x)
                level = features2.fdc_level(now["code"])
                seen = keep & (x[0] > 0) & (x[5] > 0)
                rr, cc = np.nonzero(seen & ((np.max([v[k] for k in names], 0) > FLOOR) | (level > 0)))
                parts.setdefault(int((s - start).total_seconds() // 10800), []).append(pd.DataFrame({
                    "scan": np.full(len(rr), np.datetime64(s, "us")), "row": rr.astype("int16"), "col": cc.astype("int16"), "lat": lat[rr, cc], "lon": lon[rr, cc],
                    "fdc_fire": level[rr, cc], **{k: v[k][rr, cc] for k in names}}))
            for k, p in parts.items():
                pd.concat(p, ignore_index=True).to_parquet(out / f"{date}_{k}.parquet", index=False)
            rep[date] = {"images": len(scans), "skipped": skipped, "rows": sum(len(q) for p in parts.values() for q in p)}
            print(date, len(scans), "images,", len(skipped), "skipped,", rep[date]["rows"], f"rows, {(time.time() - t0) / 60:.1f} min", flush=True)
    (Path(a.out) / f"days_{(a.batch or 'all').replace('/', '_')}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["val", "prep", "choice", "days"])
    ap.add_argument("--nets", default="")
    ap.add_argument("--prep", default="")
    ap.add_argument("--only")
    ap.add_argument("--w02")
    ap.add_argument("--out", required=True)
    ap.add_argument("--batch")
    ap.add_argument("--first", type=int)
    a = ap.parse_args()
    {"val": val, "prep": prep, "choice": choice, "days": days}[a.what](a)
