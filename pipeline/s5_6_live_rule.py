"""Stage 5.6: the new rule (v2), live. Runs on GitHub after every run of the live v1 (.github/workflows/live_rule.yml), with its own
results, so a failure here doesn't touch v1. Rules and what it must pass before the page shows it: research/18_next_steps.md, section 2.

The same frozen pieces as the test of 23-29 December (results/stage4/combine/candidate_noaa.json): W02 at raw 0.5 "fast" marks every
suspicious spot; R03 and R04 are asked about each one at every image where it alarms; it goes out when their average says yes, or when
NOAA's strict code is on it and they don't find it hopeless. Same code too: s5_1_live.py (reading and W02), s4_1_harvest.py (patches),
s4_6_looks.py (the questions) and s5_4_new_days.py (the decision). Here it is done image by image, knowing only what has already
happened. What went out is never changed afterwards.

Memory between runs, in --memory (GitHub's cache; if it is lost, the day is scored again from its start):
  hist.parquet     candidate pixels of the Argentine day (03:00 to 03:00 UTC) and the hour before
  patches.parquet  summary of the pictures of each place when it first alarmed that day
  asked.parquet    every question of the day and both answers
  scans.csv        images handled, and why one was skipped
Results, in --state (branch "live-rule", one commit, replaced every run):
  latest.json      what the page shows, same shape as v1's
  sent.csv         pixels that went out in the last 48 h;   days/<date>.csv: all of them for good, by UTC day
  images.csv       one line per image: when it was ready

Run:       python -X utf8 pipeline/s5_6_live_rule.py live --state folder --memory folder [--max_images 40]
Checks:    ... score --dates 2026-12-28,2026-12-29 --part 0 --parts 12 --out folder     (images of a replay, one part per machine)
           ... replay --scored folder --out folder                                      (the same steps as live, in order)
           ... compare --scored <folder of the replay> --days folder --r03 file --r04 file   (check L1: its answers against the test's)
           ... simulate --days folder --r03 file --r04 file --firms folder --out file   (23-29 December, only what was known at each moment)
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import find_objects, label as nd_label
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import s4_1_harvest as Hv  # noqa: E402
import s4_6_looks as L  # noqa: E402
import s5_1_live as live  # noqa: E402
import s5_4_new_days as N  # noqa: E402
from fires import goes2, patch_features  # noqa: E402

C, F, alerts = N.C, live.F, N.alerts
V = N.VARIANTS[1]
RELEASE = "https://github.com/tomasschweizer09/fire-project/releases/download/live-rule-inputs/"
HIST = ["ts", "row", "col", "lat", "lon", "W02", "E13", "d_anom", "t7", "fdc_fire"]
SENT = ["ts", "row", "col", "lat", "lon", "score"]
DAY, HOUR = 86400, 3600
KEEP_H, GIVE_UP_MIN = 48, 40
_m = {}


def widen(m, _):
    """The scorecard's widen (binary_dilation with a 3 x 3 square), looking for the few alarms 8 pixels at a time."""
    f = np.ascontiguousarray(m).ravel()
    n = len(f) // 8 * 8
    k = np.flatnonzero(f[:n].view("uint64"))
    k = (k[:, None] * 8 + np.arange(8)).ravel()
    k = np.concatenate([k[f[k]], n + np.flatnonzero(f[n:])])
    r, c = np.divmod(k, m.shape[1])
    out = np.zeros((m.shape[0] + 2, m.shape[1] + 2), bool)
    for i in range(3):
        for j in range(3):
            out[r + i, c + j] = True
    return out[1:-1, 1:-1]


alerts.binary_dilation = widen


def day_of(ts):
    """Argentine day of an image: its name and its start (03:00 UTC)."""
    a0 = (int(ts) - 3 * HOUR) // DAY * DAY + 3 * HOUR
    return str(pd.Timestamp(a0, unit="s").date()), a0


def secs(s):
    return int(pd.Timestamp(s).timestamp())


def reviewers():
    if not _m:
        import lightgbm as lgb
        for n, want in N.RULE["reviewers"].items():
            p = live.S2 / f"{n}.lgb.txt"
            if not p.exists():
                p.parent.mkdir(parents=True, exist_ok=True)
                urllib.request.urlretrieve(RELEASE + p.name, p.with_suffix(".part"))
                p.with_suffix(".part").rename(p)
            if hashlib.sha256(p.read_bytes()).hexdigest() != want:
                sys.exit(f"fingerprint differs: {n}")
            _m[n] = lgb.Booster(model_file=str(p))
    return _m


class Pictures:
    """Reads each file once and keeps the last ones, so v1's scoring code and the patches share them."""

    def __init__(self, keep=9):
        self.read, self.got, self.keep = F._read, {}, keep
        F._read = self

    def __call__(self, prod, start, band):
        k = (prod, start, band)
        if k not in self.got:
            self.got[k] = self.read(prod, start, band)
        return self.got[k]

    def image(self, s, th):
        """The five layers of one image as the harvest kept them, or None."""
        jobs = {b: th.submit(self, "ABI-L1b-RadF", s, b.upper()) for b in Hv.BANDS}
        fdc = th.submit(self, "ABI-L2-FDCF", s, None).result()
        z = {b: f.result() for b, f in jobs.items()}
        return None if fdc is None or any(v is None for v in z.values()) else {**z, "fdc": fdc[0]}

    def forget(self, s):
        old = s - timedelta(minutes=10 * self.keep)
        for k in [k for k in self.got if k[1] < old]:
            del self.got[k]


class Memory:
    def __init__(self, folder=None):
        self.hist = pd.DataFrame(columns=HIST)
        self.patches, self.asked = pd.DataFrame(), pd.DataFrame(columns=["date", "ts", "row", "col", "R03", "R04", "score"])
        self.scans = pd.DataFrame(columns=["ts", "status"])
        self.sent = pd.DataFrame(columns=SENT)
        if folder and (Path(folder) / "scans.csv").exists():
            f = Path(folder)
            self.hist, self.asked = pd.read_parquet(f / "hist.parquet"), pd.read_parquet(f / "asked.parquet")
            self.patches, self.scans = pd.read_parquet(f / "patches.parquet"), pd.read_csv(f / "scans.csv")

    def save(self, folder):
        f = Path(folder)
        f.mkdir(parents=True, exist_ok=True)
        self.hist.to_parquet(f / "hist.parquet", index=False)
        self.asked.to_parquet(f / "asked.parquet", index=False)
        self.patches.to_parquet(f / "patches.parquet", index=False)
        self.scans.to_csv(f / "scans.csv", index=False)      # last: without it the folder counts as empty

    @property
    def first_day(self):
        """Start of the first whole day it has seen: it begins with the hour before one."""
        return day_of(self.scans.ts.min() + HOUR)[1] if len(self.scans) else None


def spots(df, shape):
    """The detector's alarms of the day so far, grouped."""
    x = df[df.W02 > C.THR]
    x = x.assign(scan=pd.to_datetime(x.ts, unit="s"))
    return alerts.events(alerts.alert_pixels(x, "W02", C.THR, shape, C.RULE), shape)


def new_patches(a, ts, w02, images, shape):
    """Where a spot shows for the first time (no alarm within 5 km that day): summary of the hour before, as in the harvest."""
    P = alerts.LINK_PX
    now, old = a[a.ts == ts], a[a.ts < ts]
    if not len(now):
        return None
    near = {i: [] for i in range(len(now))}
    if len(old):
        o = old[["row", "col", "lat", "lon"]].drop_duplicates(["row", "col"])
        near = cKDTree(np.c_[o.row, o["col"]]).query_ball_point(np.c_[now.row, now["col"]], P + .1, p=np.inf)
    new = np.array([not (len(i) and (alerts.km(la, lo, o.lat.values[i], o.lon.values[i]) <= alerts.NEW_KM).any())
                    for i, la, lo in zip(near.values() if isinstance(near, dict) else near, now.lat, now.lon)])
    if not new.any():
        return None
    r, c = now.row.values[new], now["col"].values[new]
    nm = np.full(shape, -np.inf, "float32")
    nm[r, c] = w02[r, c]
    lab, _ = nd_label(np.isfinite(nm), np.ones((3, 3), bool))
    buf, got = images(), []
    for j, box in enumerate(find_objects(lab), 1):
        yy, xx = np.nonzero(lab[box] == j)
        yy, xx = yy + box[0].start, xx + box[1].start
        k = int(np.argmax(nm[yy, xx]))
        got.append((int(yy[k]), int(xx[k]), *Hv.patch(buf, ts, int(yy[k]), int(xx[k]))))
    k = (Hv.PATCH - 32) // 2
    s = slice(k, k + 32)
    b, f, ok = (np.array([g[i] for g in got]) for i in (2, 3, 4))
    Q = pd.DataFrame(patch_features.summary(b[..., s, s], f[..., s, s], ok)).add_prefix("p_")
    Q.insert(0, "col", np.array([g[1] for g in got], "int64"))
    Q.insert(0, "row", np.array([g[0] for g in got], "int64"))
    Q.insert(0, "ts", ts)
    return Q


def questions(a, E, ts, df, g, scans, patches):
    """The questions about this image, one per spot at its strongest pixel, with the inputs of s4_6_looks.py."""
    now = a[a.ts == ts]
    q = g.merge(now[["row", "col", "event"]], on=["row", "col"]).sort_values("W02", ascending=False, kind="stable").drop_duplicates("event")
    q = q.merge(E[["event", "start"]], on="event").sort_values("event").reset_index(drop=True)
    if not len(q):
        return q
    W = L.WIN
    near = np.zeros(live._w["arg"].shape, bool)
    for r, c in zip(q.row, q["col"]):
        near[max(r - W, 0):r + W + 1, max(c - W, 0):c + W + 1] = True
    h = df[near[df.row.values, df["col"].values]].merge(a[["ts", "row", "col"]].assign(alert=True), on=["ts", "row", "col"], how="left")
    H = {k: h[k].values for k in HIST} | {"alert": h.alert.notna().values}
    tree = cKDTree(np.c_[H["row"], H["col"]].astype(float))
    rows, first = [], []
    for r, c in zip(q.row, q["col"]):
        i = np.asarray(tree.query_ball_point([r, c], W + .1, p=np.inf), int)
        f = L.history(ts, r, c, {k: v[i] for k, v in H.items()}, scans)
        d = np.maximum(np.abs(now.row.values - r), np.abs(now["col"].values - c))
        f["others_near"] = int(((d > W) & (d <= L.CROWD)).sum())
        first.append(int(H["ts"][i][H["alert"][i]].min()))
        rows.append(f)
    pick = np.full(len(q), -1)
    for n, (t, r, c) in enumerate(zip(first, q.row, q["col"])):
        if len(patches):
            j = np.nonzero(patches.ts.values == t)[0]
            if len(j):
                d = np.maximum(np.abs(patches.row.values[j] - r), np.abs(patches["col"].values[j] - c))
                if d.min() <= W:
                    pick[n] = j[np.argmin(d)]
    Q = patches.drop(columns=["ts", "row", "col"]).reindex(pick).reset_index(drop=True) if len(patches) else pd.DataFrame(index=q.index)
    q["hour"] = (ts // 3600 - 3) % 24
    return pd.concat([q, pd.DataFrame(rows).add_prefix("h_"), Q], axis=1)


def goes_out(df, asked, date, a0, ts, before, area):
    """Pixels that go out at this image: the decision of s5_4_new_days.py with what is known so far."""
    df = C.only_argentina(df.assign(scan=pd.to_datetime(df.ts, unit="s")), "W02", area)
    # nothing alarms yet, or only in one image: normal just after 03:00 UTC, when a day starts
    if not len(alerts.alert_pixels(df, "W02", C.THR, area.shape, C.RULE)):
        return pd.DataFrame(columns=SENT[:5])
    R = asked[["date", "ts", "row", "col", "score"]].astype({"ts": "int64", "row": "int64", "col": "int64", "score": "float64"})
    d = N.Day(df, "W02", date, a0, area.shape, R)
    if not len(d.px):
        return pd.DataFrame(columns=SENT[:5])
    p = d.send(V, before)
    return p[p.ts == ts][SENT[:5]]


def step(m, s, g, images):
    """One image, after v1's code scored it. g: its candidate pixels; images: gives the pictures of the hour before if they are needed."""
    ts, area = secs(s), live._w["arg"]
    date, a0 = day_of(ts)
    g = g[(g[["E13", "W02"]] > -2).any(axis=1) | (g.fdc_fire > 0)].assign(ts=ts).astype({"row": "int64", "col": "int64"})
    m.scans = pd.concat([m.scans, pd.DataFrame({"ts": [ts], "status": ["ok"]})], ignore_index=True)
    h = m.hist[m.hist.ts >= a0 - HOUR]
    m.hist = pd.concat([h, g[HIST]], ignore_index=True) if len(h) else g[HIST].reset_index(drop=True)
    if ts < m.first_day:                    # the hour before the first day: only memory
        return 0, 0
    m.asked = m.asked[m.asked.date == date]
    if len(m.patches):
        m.patches = m.patches[m.patches.ts >= a0]
    a, E = spots(m.hist, area.shape)
    a = a.astype({"row": "int64", "col": "int64"})
    w02 = np.full(area.shape, -99, "float32")
    w02[g.row.values, g["col"].values] = g.W02.values
    q = new_patches(a, ts, w02, images, area.shape)
    if q is not None:
        m.patches = pd.concat([m.patches, q], ignore_index=True)
    ok = m.scans.ts.values[(m.scans.status == "ok").values]
    q = questions(a, E, ts, m.hist, g, np.sort(ok[ok >= a0 - HOUR]), m.patches)
    if len(q):
        r = [N.J.logit(b.predict(q.reindex(columns=b.feature_name()).astype("float32"))) for b in reviewers().values()]
        q = q[["ts", "row", "col"]].assign(date=date, R03=r[0], R04=r[1], score=1 / (1 + np.exp(-(r[0] + r[1]) / 2)))
        m.asked = pd.concat([m.asked, q[m.asked.columns]], ignore_index=True) if len(m.asked) else q[m.asked.columns]
    before = None
    if a0 > m.first_day:
        y = m.sent[(m.sent.ts >= a0 - DAY) & (m.sent.ts < a0)]
        before = set(zip(y.ts, y.row, y["col"]))
    p = goes_out(m.hist, m.asked, date, a0, ts, before, area)
    if len(p):
        p = p.merge(m.asked[["ts", "row", "col", "score"]], on=["ts", "row", "col"], how="left")[SENT]
        m.sent = pd.concat([m.sent, p], ignore_index=True) if len(m.sent) else p
    return len(q), len(p)


def hour_before(s, scans, pics, th):
    """The pictures of this image and the six before it, for the patches."""
    want = [x for x in scans if timedelta(0) <= s - x <= timedelta(minutes=62)]
    got = [(x, pics.image(x, th)) for x in want]
    return [(pd.Timestamp(x).timestamp(), z) for x, z in got if z is not None]


# ---------------------------------------------------------------- live

def summary(m, images, last):
    """The part of latest.json about alerts, same shape as v1's."""
    area, ts = live._w["arg"], secs(last)
    p = m.sent.assign(scan=pd.to_datetime(m.sent.ts, unit="s"), REV=1.0)
    a, E = alerts.events(alerts.alert_pixels(p, "REV", .5, area.shape, "first"), area.shape)
    if len(E):
        E = E[area[E.row.values, E["col"].values]]
        E = E[E.end >= ts - DAY]
    top = a.merge(m.sent[["ts", "row", "col", "score"]], on=["ts", "row", "col"]).groupby("event").score.max() if len(a) else {}
    t = lambda x: live.iso(pd.Timestamp(x, unit="s"))  # noqa: E731
    ev = [{"id": f"{e.start}-{e.row}-{e.col}", "lat": round(e.lat, 3), "lon": round(e.lon, 3), "start": t(e.start), "last": t(e.end),
           "images": int(e.images), "now": bool(e.end == ts), "new": bool(e.new),
           "score": None if pd.isna(top[e.event]) else round(float(top[e.event]), 3), "known_heat_source": bool(live._w["hot"][e.row, e.col])}
          for e in E.sort_values("start", ascending=False).itertuples()] if len(E) else []
    ok = images[images.status == "ok"]
    return {"alerts_now": sum(e["now"] for e in ev), "alerts_24h": len(ev),
            "new_alerts_24h": sum(e["new"] and secs(e["start"]) > ts - DAY for e in ev),
            "images_24h": int((pd.to_datetime(ok.scan).dt.tz_localize(None) > pd.Timestamp(last) - pd.Timedelta(hours=24)).sum()),
            "first_image": ok.scan.min(), "events": ev}


def run_live(a):
    st, mem = Path(a.state), Path(a.memory)
    (st / "days").mkdir(parents=True, exist_ok=True)
    m, now = Memory(mem), live.now()
    f_sent, f_im = st / "sent.csv", st / "images.csv"
    if f_sent.exists():
        m.sent = pd.read_csv(f_sent)
    images = pd.read_csv(f_im) if f_im.exists() else pd.DataFrame(columns=["scan", "status"])
    _, a0 = day_of(secs(now))
    if not len(m.scans):                    # first run, or the memory was lost: the whole day again, nothing sent twice
        print("no memory: starting from the beginning of the day")
    elif m.scans.ts.max() < a0 - HOUR:
        m = Memory()                        # stopped for more than a day
    # nothing is asked about the hour before a day it starts with; "sent" of the day before still counts if it is known
    lo = m.scans.ts.max() + 1 if len(m.scans) else a0 - HOUR
    todo = F.scans_between(pd.Timestamp(lo, unit="s").to_pydatetime(), now)
    todo, waiting = todo[:a.max_images], max(len(todo) - a.max_images, 0)
    known = set(images.scan[images.status == "ok"])
    pics, hist, rows, last, failed = Pictures(), {}, [], None, None
    done = [pd.Timestamp(t, unit="s").to_pydatetime() for t in m.scans.ts[m.scans.status == "ok"].tail(8)]
    real = {}                               # exact start of the images already handled (memory keeps whole seconds)
    for h in sorted({d.replace(minute=0, second=0, microsecond=0) for d in done}):
        real.update({secs(s): s for s, _ in goes2.list_scans("ABI-L1b-RadF", h, "C07")})
    scans = [real[secs(d)] for d in done if secs(d) in real]
    with ThreadPoolExecutor(9) as th:
        for s in todo:
            t1 = live.now()
            try:
                f = live.files_of(s)
                miss = [k for k, v in f.items() if v is None]
                if miss:
                    if t1 - s < timedelta(minutes=GIVE_UP_MIN):
                        print(s, "not complete yet:", miss)
                        break
                    raise LookupError("missing " + ",".join(miss))
                if "model" not in live._w:
                    live.setup()
                    reviewers()
                g, n = live.score(s, hist, th)
                nq, np_ = step(m, s, g, lambda: hour_before(s, [*scans, s], pics, th))
            except LookupError as e:
                m.scans = pd.concat([m.scans, pd.DataFrame({"ts": [secs(s)], "status": [f"skipped: {e}"]})], ignore_index=True)
                rows.append({"scan": live.iso(s), "status": f"skipped: {e}"})
                continue
            except Exception as e:  # noqa: BLE001  (network, mostly: the next run tries this image again)
                failed = f"{s} {e!r}"
                break
            scans.append(s)
            pics.forget(s)
            if live.iso(s) not in known:
                pub = max(pd.Timestamp(goes2.fs().info(v[1])["LastModified"]).tz_convert(None) for v in f.values())
                rows.append({"scan": live.iso(s), "status": "ok", "published": live.iso(pub), "finished": live.iso(live.now()),
                             "seconds": round((live.now() - t1).total_seconds(), 1), "questions": nq, "pixels_out": np_, **n})
            last = (s, n)
            print(live.iso(s), "questions", nq, "pixels out", np_, round((live.now() - t1).total_seconds(), 1), "s", flush=True)
    if rows:
        images = pd.concat([images, pd.DataFrame(rows)], ignore_index=True).drop_duplicates("scan").sort_values("scan")
        images.to_csv(f_im, index=False)
    if last:
        s, n = last
        m.sent = m.sent.drop_duplicates(["ts", "row", "col"])
        x = m.sent.assign(day=pd.to_datetime(m.sent.ts, unit="s").dt.strftime("%Y-%m-%d"))
        for d, p in x[x.ts >= secs(todo[0])].groupby("day"):
            f = st / "days" / f"{d}.csv"
            p = p.drop(columns="day")
            (pd.concat([pd.read_csv(f), p]).drop_duplicates(["ts", "row", "col"]) if f.exists() else p).to_csv(f, index=False)
        m.sent = m.sent[m.sent.ts > secs(s) - KEEP_H * HOUR].astype({"ts": "int64", "row": "int64", "col": "int64"})
        m.sent.to_csv(f_sent, index=False)
        r = images[images.scan == live.iso(s)].iloc[0]
        out = {"model": "v2: W02, reviewed by R03 and R04, with NOAA's code", "rule": N.RULE["name"], "commit": os.environ.get("GITHUB_SHA", ""),
               "sha256": {"W02": live.TREE["sha256"], **N.RULE["reviewers"]}, "satellite": "GOES-19", "images_waiting": waiting,
               "image": {"start": live.iso(s), "argentina_seen": live.iso(s + timedelta(minutes=7)), "published": r.published, "finished": live.iso(live.now()),
                         "delay_min": round((live.now() - s).total_seconds() / 60 - 7, 1)},
               "picture_box": dict(zip(("west", "south", "east", "north"), live.BOX)), "pixels_checked": n["pixels_checked"],
               "noaa_strict_now": n["noaa_strict_arg"], "noaa_fires_now": n["noaa_fires_arg"], **summary(m, images, s)}
        (st / "latest.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        print(json.dumps({k: v for k, v in out.items() if k != "events"}, indent=1))
    else:
        print("no new image")
    m.save(mem)
    if failed:
        sys.exit(f"stopped at {failed}; saved up to the image before")


# ---------------------------------------------------------------- checks

def score_part(a):
    """The images of a replay, scored with v1's code: one part per machine."""
    days = a.dates.split(",")
    lo = pd.Timestamp(days[0]) + pd.Timedelta(hours=2)
    todo = F.scans_between(lo.to_pydatetime(), (pd.Timestamp(days[-1]) + pd.Timedelta(hours=27)).to_pydatetime())
    todo = np.array_split(np.array(todo, dtype=object), a.parts)[a.part]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    live.setup()
    hist = {}
    with ThreadPoolExecutor(9) as th:
        for s in todo:
            t = time.time()
            g, _ = live.score(s, hist, th)
            g = g[(g[["E13", "W02"]] > -2).any(axis=1) | (g.fdc_fire > 0)]
            g.to_parquet(out / f"{s:%Y%m%dT%H%M%S}.parquet", index=False)
            print(s, len(g), round(time.time() - t, 1), "s", flush=True)


def replay(a):
    """The live steps in order over scored images, starting without memory."""
    files = sorted(Path(a.scored).glob("**/*.parquet"), key=lambda f: f.name)      # by time: each part is in its own folder
    live.setup()
    reviewers()
    pics, m, asked, scans, out = Pictures(), Memory(), [], [], Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    when = [pd.Timestamp(f.stem).to_pydatetime() for f in files]
    with ThreadPoolExecutor(12) as th, ThreadPoolExecutor(3) as ahead:
        jobs = {}
        for i, (s, f) in enumerate(zip(when, files)):
            for x in when[i:i + 4]:
                if x not in jobs:
                    jobs[x] = ahead.submit(pics.image, x, th)
            jobs[s].result()
            scans.append(s)
            t = time.time()
            nq, n = step(m, s, pd.read_parquet(f), lambda: hour_before(s, scans, pics, th))
            asked.append(m.asked[m.asked.ts == secs(s)])
            pics.forget(s)
            print(s, "questions", nq, "pixels out", n, round(time.time() - t, 1), "s", flush=True)
    m.save(out / "memory")
    m.sent.to_csv(out / "sent.csv", index=False)
    pd.concat(asked, ignore_index=True).to_parquet(out / "asked.parquet", index=False)


def compare(a):
    """Check L1: at least 99% of the test's answers on the replayed days are repeated (same place and image, difference up to 0.001)."""
    new = pd.read_parquet(Path(a.scored) / "asked.parquet")
    days = sorted(new.date.unique())
    old = N.reviewers(pd.concat([pd.read_parquet(Path(a.days) / f"{x}_looks.parquet") for x in days], ignore_index=True), a.r03, a.r04)
    k = ["ts", "row", "col"]
    m = old.astype({c: "int64" for c in k}).merge(new.astype({c: "int64" for c in k}), on=k, how="outer", suffixes=("", "_live"), indicator=True)
    both = m._merge == "both"
    d = (m.score - m.score_live).abs()
    same = both & (d <= .001)
    share = same.sum() / len(old)
    print(f"{days}: {len(old)} answers in the test, {len(new)} in the replay, {both.sum()} at the same place and image")
    print(f"equal: {same.sum()} ({share:.2%}); largest difference {d.max():.4f}; only in the test {(m._merge == 'left_only').sum()}, only in the replay {(m._merge == 'right_only').sum()}")
    x = m[~same]
    if len(x):
        print("different, by hour UTC:", pd.to_datetime(x.ts, unit="s").dt.strftime("%d %Hh").value_counts().sort_index().to_dict())
    print("L1", "passes" if share >= .99 else "FAILS")


def sim_day(job):
    """Some images of a day, each knowing only the ones before it, from the saved pixels and answers of the test. before: what the test
    sent the day before. The images don't depend on each other here, so they are shared out among the processors."""
    date, times, px, R, before, area = job
    a0, sent = secs(date) + 3 * HOUR, []
    for ts in times:
        p = goes_out(px[px.ts <= ts], R[R.ts <= ts], date, a0, ts, before, area)
        if len(p):
            sent.append(p)
    return pd.concat(sent, ignore_index=True) if sent else pd.DataFrame(columns=SENT[:5])


def simulate(a):
    """Check L2: the seven days of the test knowing only the past, against v1, with the test's own count."""
    d = Path(a.days)
    area = np.load(N.S.S2 / "masks_s3.npz")["arg"]
    R = N.reviewers(pd.concat([pd.read_parquet(d / f"{x}_looks.parquet") for x in N.DAYS], ignore_index=True), a.r03, a.r04)
    px = pd.concat([pd.read_parquet(d / f"{x}_pixels.parquet") for x in N.DAYS], ignore_index=True).drop_duplicates(["scan", "row", "col"])
    px = C.only_argentina(px, "W02", area)
    px["ts"] = N.secs(px.scan)
    # the day before, as the test sent it: only decides which spots already burning at 03:00 UTC go on
    known = pd.read_pickle(a.known)
    jobs = []
    for x in N.DAYS:
        a0 = secs(x) + 3 * HOUR
        y = known[(known.ts >= a0 - DAY) & (known.ts < a0)]
        p = px[(px.ts >= a0 - HOUR) & (px.ts < a0 + DAY)]
        times = np.unique(p.ts.values[p.ts.values >= a0])
        jobs += [(x, times[i::4], p, R[R.date == x], set(zip(y.ts, y.row, y["col"])) if x != N.DAYS[0] else None, area) for i in range(4)]
    with ProcessPoolExecutor(a.workers) as ex:
        sent = pd.concat([x for x in ex.map(sim_day, jobs) if len(x)], ignore_index=True).drop_duplicates(["ts", "row", "col"])
    polar, _ = N.points(a.firms)
    lo, hi = secs(N.DAYS[1]) + 3 * HOUR, secs(N.DAYS[-1]) + 3 * HOUR + DAY
    e = {"v1": N.new_events(px, "W02", C.TREE["threshold_raw"], C.TREE["rule"], area, polar, lo, hi),
         "v2, known so far": N.new_events(sent.assign(scan=pd.to_datetime(sent.ts, unit="s"), REV=1.0), "REV", .5, "first", area, polar, lo, hi),
         "v2, the test": N.new_events(known.assign(REV=1.0), "REV", .5, "first", area, polar, lo, hi)}
    n = len(N.DAYS) - 1
    rep = {k: {"alerts": len(x), "confirmed": int(x.real.sum()), "unconfirmed_per_day": round(float((~x.real).sum() / n), 1),
               "share_confirmed": round(float(x.real.mean()), 3)} for k, x in e.items()}
    v1, v2 = e["v1"].real, e["v2, known so far"].real
    rep["unconfirmed_v2_over_v1"], rep["confirmed_v2_over_v1"] = round((~v2).sum() / (~v1).sum(), 3), round(v2.sum() / v1.sum(), 3)
    rep["L2"] = bool(rep["unconfirmed_v2_over_v1"] <= .75 and rep["confirmed_v2_over_v1"] >= .90)
    Path(a.out).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["live", "score", "replay", "compare", "simulate"])
    for k in ("state", "memory", "dates", "scored", "out", "days", "r03", "r04", "firms", "known"):
        ap.add_argument(f"--{k}", default="")
    ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--parts", type=int, default=1)
    ap.add_argument("--max_images", type=int, default=40)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    {"live": run_live, "score": score_part, "replay": replay, "compare": compare, "simulate": simulate}[a.what](a)
