"""Stage 5.1: the live runner. Scores the newest GOES-19 images with the final tree model (W02, raw > 2.0, 2 of 3
images; results/stage3/tree_final.json) and writes what the "Live (v1)" page shows. Runs on GitHub Actions
(.github/workflows/live.yml), one short run about every 10 minutes.

Every run:
  1. looks for images of the last 2.5 hours that were not handled yet (oldest first, at most --max_images);
  2. scores each exactly like the all-day factory and the harvest (same reader, features, candidates, model), and
     keeps the alarm pixels (raw score above the threshold) of the last 48 hours;
  3. turns them into alerts and events with the scorecard's own code (src/fires/alerts.py);
  4. writes the files below.

Files, in --state (the branch "live" of this repo, one commit, replaced every run):
  latest.json        what the page shows: image times, delay, pixels checked, alerts now and in the last 24 h
  argentina.png      latest band 14 picture, evenly spaced in lat / lon (box in latest.json); grey level = 1 + 254 x
                     (temperature - 190 K) / 130 K, so cold cloud tops are dark; 0 = no data
  globe.png          the same for everything the satellite sees, 1 pixel = 1 degree, whole world, 0 = not seen
  pixels.csv         alarm pixels of the last 48 h (the memory between runs)
  images.csv         one line per image: times, seconds, counts, or why it was skipped
  days/<date>.csv    every alarm pixel, kept for good, by UTC day

Big inputs (grid, masks, "normal for this hour" maps, the two model files) come from the GitHub release "live-inputs"
and are checked against results/stage5/live_inputs_sha256.txt before use.

Run:    python -X utf8 pipeline/s5_1_live.py --state live [--max_images 6] [--stop_after 9]
Check:  python -X utf8 pipeline/s5_1_live.py --state tmp --replay 2024-02-21T03:20 --replay_out scores.parquet
"""
import argparse
import hashlib
import io
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import binary_dilation, label

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import s3_2_allday as F  # noqa: E402
from fires import alerts, features3, goes, goes2  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402

S2 = DATA / "stage2"
TREE = json.loads((RESULTS / "stage3" / "tree_final.json").read_text(encoding="utf-8"))
THR, RULE = TREE["threshold_raw"], TREE["rule"]
RELEASE = "https://github.com/tomasschweizer09/fire-project/releases/download/live-inputs/"
SUMS = RESULTS / "stage5" / "live_inputs_sha256.txt"
BOX = (-76.0, -56.0, -52.0, -21.0)         # picture of Argentina: west, south, east, north
PIC_W, PIC_H = 288, 532                     # evenly spaced in degrees; about square on the ground at 38 S
LOOKBACK_H, GIVE_UP_MIN = 2.5, 40
KEEP_H = 48
PX = ["scan", "row", "col", "lat", "lon", "W02"]
_w = {}


def now():
    return datetime.now(UTC).replace(tzinfo=None)


def iso(t):
    return pd.Timestamp(t).strftime("%Y-%m-%dT%H:%M:%SZ")


def inputs(names):
    """Local paths of input files; downloads the missing ones and checks every fingerprint once per run."""
    want = dict(reversed(x.split(" *")) for x in SUMS.read_text(encoding="utf-8").split("\n") if x)
    out = {}
    for n in names:
        p = S2 / (f"normal/{n[7:]}" if n.startswith("normal_") else n)
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_suffix(".part")
            urllib.request.urlretrieve(RELEASE + n, tmp)
            tmp.rename(p)
        if n not in _w.setdefault("ok", set()):
            if hashlib.sha256(p.read_bytes()).hexdigest() != want[n]:
                sys.exit(f"fingerprint differs: {n}")
            _w["ok"].add(n)
        out[n] = str(p)
    return out


def setup():
    p = inputs(["grid.npz", "keep_mask.npz", "masks_s3.npz", "E13.lgb.txt", "W02.lgb.txt"])
    import lightgbm as lgb
    F._setup([("E13", p["E13.lgb.txt"])])
    m = lgb.Booster(model_file=p["W02.lgb.txt"])
    z = np.load(p["masks_s3.npz"])
    _w.update(model=m, feats=m.feature_name(), arg=z["arg"], hot=z["hot"],
              groups=[g for g, f in features3.GROUPS.items() if set(f) & set(m.feature_name())])


def files_of(s):
    """The files of one image, or None for those NOAA has not published."""
    f = {b: goes2.nearest_scan("ABI-L1b-RadF", s, b, max_gap_s=90) for b in ("C06", "C07", "C14", "C15")}
    f["fdc"] = goes2.nearest_scan("ABI-L2-FDCF", s, None, max_gap_s=90)
    return f


def score(s, hist, th):
    """Scored candidate pixels of the image that starts at s, plus counts. Same steps as pipeline/s4_1_harvest.py."""
    def old(m):
        want = s - timedelta(minutes=m)
        near = [x for x in hist if abs((x - want).total_seconds()) <= 90]
        if near:
            return hist[min(near, key=lambda x: abs(x - want))]
        r = [th.submit(F._read, "ABI-L1b-RadF", want, b) for b in ("C07", "C14")]
        return tuple(f.result() for f in r)
    jobs = {b: th.submit(F._read, "ABI-L1b-RadF", s, b) for b in ("C06", "C07", "C14", "C15")}
    jobs["fdc"] = th.submit(F._read, "ABI-L2-FDCF", s, None)
    got = {b: f.result() for b, f in jobs.items()}
    if got["C07"] is not None and got["C14"] is not None:
        hist[s] = (got["C07"], got["C14"])
    h10, h20 = old(10), old(20)
    miss = [b for b, v in got.items() if v is None]
    miss += [f"m{m}" for m, v in ((10, h10), (20, h20)) if v[0] is None or v[1] is None]
    if miss:
        raise LookupError("missing " + ",".join(miss))
    z = {"c06": got["C06"], "c07": got["C07"], "c14": got["C14"], "c15": got["C15"],
         "c07_m10": h10[0], "c14_m10": h10[1], "c07_m20": h20[0], "c14_m20": h20[1],
         "fdc": got["fdc"][0], "fdc_power": got["fdc"][1]}
    t = pd.Timestamp(s) + pd.Timedelta(minutes=7)
    h1 = (t.hour + 1) % 24
    inputs([f"normal_{t.month:02d}_{h:02d}.npz" for h in (t.hour, h1)])
    g = F.score_image(s, z, threads=os.cpu_count())
    g = features3.add(g, t, _w["groups"])
    g["W02"] = _w["model"].predict(g[_w["feats"]].values.astype("float32"), raw_score=True).astype("float32")
    for x in [x for x in hist if x < s - timedelta(minutes=25)]:
        del hist[x]
    noaa = np.isin(z["fdc"], (10, 11, 30, 31)) & _w["arg"]
    # NOAA's fire pixels grouped like our alerts (up to 3 pixels apart = one fire), so the two counts can be compared
    fires = label(binary_dilation(noaa, np.ones((3, 3), bool)), np.ones((3, 3)))[1]
    n = {"pixels_checked": int(((z["c07"] > 0) & (z["c14"] > 0) & _w["arg"]).sum()),
         "noaa_strict_arg": int(noaa.sum()), "noaa_fires_arg": int(fires)}
    return g, n


def pictures(key, out):
    """argentina.png and globe.png from the full band 14 file (also the sea, which the model's inputs leave out)."""
    import xarray as xr
    from matplotlib import image as mpimg
    ds = xr.open_dataset(io.BytesIO(goes2.fs().cat_file(key)), engine="h5netcdf")
    rad = ds.Rad.values.astype("float64")
    fk1, fk2, bc1, bc2 = (float(ds[v]) for v in ("planck_fk1", "planck_fk2", "planck_bc1", "planck_bc2"))
    with np.errstate(invalid="ignore", divide="ignore"):
        bt = (fk2 / np.log(fk1 / rad + 1) - bc1) / bc2
    g = goes.Grid(ds)
    w, s, e, n = BOX
    grids = {"argentina": (np.linspace(w, e, PIC_W), np.linspace(n, s, PIC_H)),
             "globe": (np.arange(-179.5, 180), np.arange(89.5, -90, -1))}
    for name, (lons, lats) in grids.items():
        lo, la = np.meshgrid(lons, lats)
        r, c = g.rowcol(lo, la)
        ok = (r >= 0) & (r < bt.shape[0]) & (c >= 0) & (c < bt.shape[1])
        v = np.full(lo.shape, np.nan)
        v[ok] = bt[r[ok], c[ok]]
        grey = np.where(np.isfinite(v), np.clip(1 + 254 * (v - 190) / 130, 1, 255), 0).astype("uint8")
        mpimg.imsave(out / f"{name}.png", np.repeat(grey[..., None], 3, -1))


def summary(px, images, last):
    """The part of latest.json about alerts. Events as in the scorecard; Argentina = the event's first pixel."""
    a = alerts.alert_pixels(px, "W02", THR, _w["arg"].shape, RULE)
    a, E = alerts.events(a, _w["arg"].shape)
    ts = int(pd.Timestamp(last).timestamp())
    if len(E):
        E = E[_w["arg"][E.row.values, E["col"].values]]
        E = E[E.end >= ts - 24 * 3600]
    top = px.assign(ts=px.scan.values.astype("datetime64[s]").astype("int64")).merge(
        a[["ts", "row", "col", "event"]], on=["ts", "row", "col"]).groupby("event").W02.max() if len(a) else {}
    ev = [{"id": f"{e.start}-{e.row}-{e.col}", "lat": round(e.lat, 3), "lon": round(e.lon, 3),
           "start": iso(pd.Timestamp(e.start, unit="s")), "last": iso(pd.Timestamp(e.end, unit="s")),
           "images": int(e.images), "now": bool(e.end == ts), "new": bool(e.new),
           "score": round(float(top[e.event]), 2), "known_heat_source": bool(_w["hot"][e.row, e.col])}
          for e in E.sort_values("start", ascending=False).itertuples()] if len(E) else []
    done = images[images.status == "ok"]
    recent = done[pd.to_datetime(done.scan).dt.tz_localize(None) > pd.Timestamp(last) - pd.Timedelta(hours=24)]
    return {"alerts_now": sum(e["now"] for e in ev), "alerts_24h": len(ev),
            "new_alerts_24h": sum(e["new"] and pd.Timestamp(e["start"]).timestamp() > ts - 24 * 3600 for e in ev),
            "images_24h": len(recent), "first_image": iso(done.scan.iloc[0]), "events": ev}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--max_images", type=int, default=6)
    ap.add_argument("--stop_after", type=int, help="do nothing once this many images were scored (for a trial)")
    ap.add_argument("--replay", default="", help="comma list of image times (UTC): score them, write --replay_out, stop")
    ap.add_argument("--replay_out", default="")
    a = ap.parse_args()
    st = Path(a.state)
    (st / "days").mkdir(parents=True, exist_ok=True)

    if a.replay:
        setup()
        out = []
        with ThreadPoolExecutor(9) as th:
            for t in a.replay.split(","):
                hit = goes2.nearest_scan("ABI-L1b-RadF", datetime.fromisoformat(t), "C07", max_gap_s=90)
                t0 = time.time()
                g, n = score(hit[0], {}, th)
                print(hit[0], len(g), "candidates", n, round(time.time() - t0, 1), "s", flush=True)
                out.append(g)
        pd.concat(out).to_parquet(a.replay_out, index=False)
        return

    f_im, f_px = st / "images.csv", st / "pixels.csv"
    images = pd.read_csv(f_im) if f_im.exists() else pd.DataFrame(columns=["scan", "status"])
    px = pd.read_csv(f_px, parse_dates=["scan"]) if f_px.exists() else pd.DataFrame(columns=PX)
    if a.stop_after and (images.status == "ok").sum() >= a.stop_after:
        print("trial finished: nothing to do")
        return
    t0 = now()
    scans = F.scans_between(t0 - timedelta(hours=LOOKBACK_H), t0)
    cold = not len(images)
    # never go back to images from before the runner's first one
    todo = [s for s in scans if iso(s) not in set(images.scan) and (cold or iso(s) > images.scan.min())]
    late, todo = todo[:-(3 if cold else a.max_images)], todo[-(3 if cold else a.max_images):]
    rows = [] if cold else [{"scan": iso(s), "status": "skipped: runner was late"} for s in late]
    if a.stop_after:
        todo = todo[:a.stop_after - int((images.status == "ok").sum())]
    hist, last = {}, None
    with ThreadPoolExecutor(9) as th:
        for s in todo:
            t1 = now()
            f = files_of(s)
            miss = [k for k, v in f.items() if v is None]
            if miss:
                if t1 - s < timedelta(minutes=GIVE_UP_MIN):
                    print(s, "not complete yet:", miss)
                    break
                rows.append({"scan": iso(s), "status": "skipped: missing " + ",".join(miss)})
                continue
            if "model" not in _w:
                setup()
            pub = max(pd.Timestamp(goes2.fs().info(v[1])["LastModified"]).tz_convert(None) for v in f.values())
            try:
                g, n = score(s, hist, th)
            except LookupError as e:
                rows.append({"scan": iso(s), "status": f"skipped: {e}"})
                continue
            al = g.loc[g.W02 > THR, PX]
            px = al if not len(px) else pd.concat([px, al], ignore_index=True)
            day = st / "days" / f"{s:%Y-%m-%d}.csv"
            al.to_csv(day, mode="a", header=not day.exists(), index=False, date_format="%Y-%m-%dT%H:%M:%SZ")
            rows.append({"scan": iso(s), "status": "ok", "published": iso(pub), "finished": iso(now()),
                         "seconds": round((now() - t1).total_seconds(), 1), "alarm_px_region": len(al),
                         "alarm_px_arg": int(_w["arg"][al.row.values.astype(int), al["col"].values.astype(int)].sum()),
                         **n})
            last = (s, f["C14"][1])
            print(rows[-1], flush=True)
    if rows:
        images = pd.concat([images, pd.DataFrame(rows)], ignore_index=True).sort_values("scan")
        images.to_csv(f_im, index=False)
    if last is None:
        print("no new image scored")
        return
    s, key = last
    px["scan"] = pd.to_datetime(px.scan).dt.tz_localize(None)
    px = px[px.scan > pd.Timestamp(s) - pd.Timedelta(hours=KEEP_H)].reset_index(drop=True)
    px.to_csv(f_px, index=False, date_format="%Y-%m-%dT%H:%M:%S")
    pictures(key, st)
    r = images[images.scan == iso(s)].iloc[0]
    out = {"model": "W02", "model_sha256": TREE["sha256"], "commit": os.environ.get("GITHUB_SHA", ""),
           "threshold_raw": THR, "rule": RULE, "satellite": "GOES-19",
           "image": {"start": iso(s), "argentina_seen": iso(s + timedelta(minutes=7)), "published": r.published,
                     "finished": iso(now()),
                     "delay_min": round((now() - s).total_seconds() / 60 - 7, 1)},
           "picture_box": dict(zip(("west", "south", "east", "north"), BOX)),
           "pixels_checked": int(r.pixels_checked), "noaa_strict_now": int(r.noaa_strict_arg),
           "noaa_fires_now": int(r.noaa_fires_arg), **summary(px, images, s)}
    (st / "latest.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "events"}, indent=1))


if __name__ == "__main__":
    main()
