"""Stage 4 scorecard: detector + reviewer on the 30 development days (research/14_stage4_plan.md, sections 2 and 9).

The same events, labels, fires and checks as Stage 3 (pipeline/s3_3_scorecard.py, unchanged). Only the alerts differ: the
detector's alert pixels (W02 raw 0.5, "fast") go out only if the reviewer said yes.

Who is asked, and when (each Argentine day stands alone, like the harvest):
  - a new spot: the reviewer looks at the alert (look 0). Yes: the spot's alerts go out from then on.
  - option A   a "no" holds for the day: that event, and later alerts within 5 km of it, stay silent.
  - option B   after a "no" it looks again 10 and 20 minutes later. A yes there sends the spot's pixels at that moment.
  - alerts near an earlier spot of the day (5 km) follow that spot's answer, without a new look.
  - spots already burning at 03:00 UTC follow the day before. They are not counted as new, as in Stage 3.

The warm-up day (corrected 2026-12-28, approved by the owner; the targets don't change). Each block has an unscored day
before its 3 scored days. Stage 3 uses its alerts as history: what is already known isn't new, and H2 looks 24 h back. The
first version of this program left that day out, so "reviewer always says yes" didn't equal the detector alone. The harvest
has no patches of that day, so the reviewer can't score it. --warmup says what goes out then:
  match   (default) the spots with the highest W02 score, in the same share as the reviewer accepts on the scored days
          in Argentina (at any look). Always yes = everything goes out = the detector alone of Stage 3, exactly.
  all     everything goes out: the most favourable the missing day can be
  none    nothing: the first version (spots burning at the start of the first scored day follow the tree alone at 2.0)
Fixed before seeing any result with it: the verdict uses "match"; "all" and "none" are given to show how much it matters.

Thresholds: a fixed list, from keeping every real first-look alert down to 70% of them. Option B tries, for the later
looks, the same threshold and stricter ones (+1 and +2 in log-odds). Chosen, per option: the fewest false or doubtful new
alerts a day (fire season) among those meeting D1-D6 and H2. Success: 20 a day; full target: 10.

Input: scores <version>_dev.parquet with date, start, row0, col0, label, arg, score, score_10, score_20 (0 to 1).
  own     (automatic, when the scores include the warm-up days) the reviewer's own answers. Then the other three are not used.
          (For R01 and R02, spots already burning when the warm-up day starts still use match.)

Option C, for a reviewer that can be asked at every image (R03, pipeline/s4_6_looks.py; its scores have a column "ts"):
every spot is asked at its first image of the day, and after a "no" at every later image where it still alarms. The first
yes sends it from then on. First looks use the threshold; later ones the same or a stricter one (LATER), because many
questions give many chances to be wrong. A spot near one already sent follows it; near a silent one it is asked by itself. A
spot burning at 03:00 UTC goes on if it was sent the day before, and is asked if not. The list of thresholds goes down
to keeping 30% of the real first looks (KEEP_C), because the later questions bring fires back.

Speed (S1-S3) is measured for: the chosen settings, the fewest alerts meeting D1-D6, the fewest of all, always yes and
W02 alone, whether or not something is chosen.

Each block is measured by itself (they are weeks apart) and the tables are put together at the end. Only groups of alert
pixels that can touch Argentina are kept: a group is every pixel within 3 pixels of another in the whole block, the
furthest that events, "new" and the 5 km rule reach, so nothing changes for the ones that stay.

Run:  python -X utf8 pipeline/s4_scorecard.py --scores R01_dev.parquet --name R01 --out folder [--folder dev_v3c]
          [--workers 4] [--detector W02] [--warmup match,all,none] [--blocks dev00,dev01 (only to check that it runs)]
"""
import argparse
import functools
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import binary_dilation, label as nd_label

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import s3_3_scorecard as S  # noqa: E402
import s3_5_select as Q  # noqa: E402
import s3_8_hours as H  # noqa: E402
from fires import alerts  # noqa: E402
from fires.config import RESULTS  # noqa: E402

TREE = json.loads((RESULTS / "stage3" / "tree_final.json").read_text(encoding="utf-8"))
THR, RULE = (TREE["detector_setting_for_stage4"][k] for k in ("threshold_raw", "rule"))
KEEP = [1.0, 0.995, 0.99, 0.98, 0.97, 0.95, 0.93, 0.90, 0.87, 0.84, 0.80, 0.75, 0.70]
KEEP_C = KEEP + [0.60, 0.50, 0.40, 0.30]
LATER = [0.0, 1.0, 2.0]
COMPARE = ("always_yes", "A_0.84", "A_0.75", "A_0.7", "B_0.84_0", "B_0.75_0", "B_0.7_0")   # also with --warmup all / none
NEVER = 10**12
REACH = 4       # pixels around Argentina: 5 km, and the 3 x 3 match at overpasses


class Day:
    """One day's detector events, with everything about them that doesn't depend on the reviewer."""

    def __init__(self, df, det, date, a0, shape, R, warm=False):
        ts = df.scan.values.astype("datetime64[s]").astype("int64")
        df = df[(ts >= a0 - 3600) & (ts < a0 + S.H24)]
        self.scans = np.unique(df.scan.values.astype("datetime64[s]").astype("int64"))
        px, E = alerts.events(alerts.alert_pixels(df, det, THR, shape, RULE), shape)
        E = E.sort_values(["start", "event"]).reset_index(drop=True)
        self.date, self.a0, self.warm = date, a0, warm
        self.pos = {e: i for i, e in enumerate(E.event)}
        px = px.assign(i=px.event.map(self.pos).values).sort_values("ts", kind="stable").reset_index(drop=True)
        self.px, self.start = px, E.start.values
        g = df[(df[det] > TREE["threshold_raw"])]
        g = g.assign(ts=g.scan.values.astype("datetime64[s]").astype("int64"))
        self.tree = set(zip(*(g.loc[g.ts < a0, c] for c in ("ts", "row", "col"))))      # the hour before, tree alone
        self.kind = np.where(E.start < a0, "before", np.where(E.new, "new", "near"))
        if warm:        # nobody reviewed this day: only the detector's score at the strongest first pixel
            f = px[px.ts == self.start[px.i.values]].merge(
                df.assign(ts=df.scan.values.astype("datetime64[s]").astype("int64"))[["ts", "row", "col", det]],
                on=["ts", "row", "col"])
            self.w = f.groupby("i")[det].max().reindex(range(len(E))).values
        self.asked = None
        if "ts" in R:       # option C: event -> its looks in time order, matched by the pixel each look was asked at
            q = px[["ts", "row", "col", "i"]].astype("int64").merge(R[R.date == date], on=["ts", "row", "col"], validate="one_to_one")
            q = q.sort_values(["i", "ts"])
            self.asked = {i: (g.ts.values, g.score.values) for i, g in q.groupby("i")}
            self.s = np.zeros((len(E), 3))
            self.unmatched = sum(i not in self.asked for i in np.nonzero(E.end.values >= a0)[0])
        else:
            self.old_scores(E, R[R.date == date])
        self.near_links(px)

    def old_scores(self, E, R):
        """R01 and R02: three looks per new spot."""
        m = E.merge(R.drop(columns="date"), left_on=["start", "row", "col"],
                    right_on=["start", "row0", "col0"], how="left", validate="one_to_one")
        self.s = m[["score", "score_10", "score_20"]].values
        self.unmatched = int((np.isnan(self.s[:, 0]) & (self.kind == "new")).sum())

    def near_links(self, px):
        # earlier spots of the day within 5 km of a "near" event's first pixels
        near = S.cKDTree(S.xyz(px.lat.values, px.lon.values)) if len(px) else None
        self.links = {}
        for i in np.nonzero(self.kind == "near")[0]:
            f = px[(px.i == i) & (px.ts == self.start[i])]
            hit = np.unique(np.concatenate([np.asarray(h, int) for h in
                                            near.query_ball_point(S.xyz(f.lat.values, f.lon.values), alerts.NEW_KM + 0.01)]))
            hit = hit[px.ts.values[hit] < self.start[i]]
            self.links[i] = [j for j in np.unique(px.i.values[hit]) if j != i]

    def decide(self, v, sent_before):
        """Time from which each event's alerts go out (NEVER = silent). t1 None: option A."""
        ok = np.full(len(self.start), NEVER)
        if self.asked is not None:
            before = {i for i, t, x, c in zip(self.px.i, self.px.ts, self.px.row, self.px["col"]) if t < self.a0 and (t, x, c) in sent_before}
            for i in range(len(ok)):            # in time order
                if i in before:
                    ok[i] = self.start[i]
                    continue
                if i in self.asked:
                    t, p = self.asked[i]
                    yes = p >= v["t1"]
                    yes[0] = p[0] >= v["t0"]
                    if yes.any():
                        ok[i] = t[np.argmax(yes)] if np.argmax(yes) else self.start[i]
                near = min((ok[j] for j in self.links.get(i, [])), default=NEVER)
                if near < NEVER:
                    ok[i] = min(ok[i], max(near, self.start[i]))
            return ok
        if self.warm and v["warmup"] != "own":
            go = (self.kind != "near") & (self.w >= v["cut"])
            ok[go] = self.start[go]
        else:
            old = self.px[self.px.ts < self.a0]
            for i, t, r, c in zip(old.i, old.ts, old.row, old["col"]):
                if (t, r, c) in sent_before:
                    ok[i] = self.start[i]
            if self.warm:       # spots already burning when the warm-up day starts have no answer: imitated
                go = (self.kind != "near") & np.isnan(self.s[:, 0]) & (self.w >= v["cut"])
                ok[go] = self.start[go]
            new = self.kind == "new"
            ok[new & (self.s[:, 0] >= v["t0"])] = self.start[new & (self.s[:, 0] >= v["t0"])]
            if v["t1"] is not None:
                for k in (1, 2):
                    for i in np.nonzero(new & (ok == NEVER) & (self.s[:, k] >= v["t1"]))[0]:
                        want = self.start[i] + 600 * k
                        j = int(np.argmin(np.abs(self.scans - want)))
                        if abs(self.scans[j] - want) <= 120:
                            ok[i] = self.scans[j]
        for i in np.nonzero(self.kind == "near")[0]:        # in time order, so earlier spots are already decided
            first = min((ok[j] for j in self.links[i]), default=NEVER)
            if first < NEVER:
                ok[i] = max(first, self.start[i])
        return ok

    def send(self, v, sent_before=None):
        """sent_before None: nothing is known of the day before."""
        first = sent_before is None
        ok = self.decide(v, self.tree if first else sent_before)
        go = ok[self.px.i.values] if len(self.px) else np.empty(0, "int64")
        p = self.px[go < NEVER]
        # pixels seen before a late yes are sent at the moment of the yes
        ts = np.maximum(p.ts.values, go[go < NEVER])
        p = p.assign(ts=ts)[ts >= (self.a0 - 3600 if first else self.a0)].drop_duplicates(["ts", "row", "col"])
        return p


def stream(days, v):
    """The pixels that go out in one block, in the shape World.px has."""
    parts, sent = [], None
    for d in days:
        if d.warm and v["warmup"] == "none":
            continue
        p = d.send(v, sent)
        sent = set(zip(p.ts, p.row, p["col"]))
        parts.append(p)
    p = pd.concat(parts, ignore_index=True).drop_duplicates(["ts", "row", "col"])
    return pd.DataFrame({"scan": p.ts.values.astype("datetime64[s]").astype("datetime64[ns]"), "row": p.row.values,
                         "col": p["col"].values, "lat": p.lat.values, "lon": p.lon.values, "fdc_fire": 0, "REV": 1.0})


def only_argentina(df, det, area):
    """Rows that can raise an alert, in groups that can touch the area (exact, see the header)."""
    df = df[(df[det] > THR) | (df.E13 > H.E13_THR) | (df.fdc_fire > S.NOAA_STRICT)]
    m = np.zeros(area.shape, bool)
    m[df.row.values, df["col"].values] = True
    # squares of side 3 placed on pixels up to 3 apart touch each other, also diagonally
    lab, _ = nd_label(binary_dilation(m, np.ones((3, 3), bool)), structure=np.ones((3, 3)))
    near = binary_dilation(area, np.ones((3, 3), bool), iterations=REACH)
    good = np.unique(lab[m & near])
    return df[np.isin(lab[df.row.values, df["col"].values], good)].reset_index(drop=True)


def widen(m, _):
    """Same as binary_dilation with a 3 x 3 square, much faster on a map with few alarms."""
    r, c = np.nonzero(m)
    out = np.zeros((m.shape[0] + 2, m.shape[1] + 2), bool)
    for i in range(3):
        for j in range(3):
            out[r + i, c + j] = True
    return out[1:-1, 1:-1]


def load_block(b, det, folder, R):
    alerts.binary_dilation = widen
    w = S.World("dev", "arg", ["E13", det], folder, block=b)
    if w.missing_blocks:
        return None, None
    w.px[b] = only_argentina(w.px[b], det, w.area)
    looks = functools.lru_cache(None)(w.looks)          # the same places are asked for every variant
    w.looks = lambda lat, lon, t0: looks(lat, lon, t0)
    return w, [Day(w.px[b], det, d.date, d.a, w.shape, R, warm=not d.scored) for d in w.D.itertuples()]


def one_block(job):
    """All the tables of one block: the references, then every variant."""
    b, det, folder, R, V, speed = job
    t = time.time()
    w, days = load_block(b, det, folder, R)
    if w is None:
        return b, None
    rng = np.random.default_rng(0)
    a0 = pd.Timestamp(int(min(d.a0 for d in days if not d.warm)), unit="s")
    full = w.px[b]
    out = {"t_load": time.time() - t, "tables": {}, "D": w.D}
    E = S.run(w, "fdc_fire", S.NOAA_STRICT, "first", False, rng, speed_too=False)["E"]
    noaa = E[E.status == "real"].assign(hour=lambda d: ((d.start // 3600) - 3) % 24).reset_index(drop=True)

    def put(k, col, thr, rule, sp):
        r = S.run(w, col, thr, rule, False, rng, speed_too=sp)
        near = H.alert_near(w, col, thr, rule)
        r["got"] = noaa[["hour", "start", "lat", "lon"]].assign(
            block=b, got=[S.any_in(x, s - H.BEFORE, s + H.AFTER)
                          for x, s in zip(near.times(noaa.lat.values, noaa.lon.values), noaa.start)])
        out["tables"][k] = r
    put("noaa_strict", "fdc_fire", S.NOAA_STRICT, RULE, True)
    put("E13", "E13", H.E13_THR, "first", False)
    put("w02_alone", det, TREE["threshold_raw"], TREE["rule"], True)
    put("detector_alone", det, THR, RULE, True)
    w.px[b] = full[full.scan >= a0]
    put("w02_alone_no_warmup", det, TREE["threshold_raw"], TREE["rule"], False)
    for i, v in enumerate(V):
        w.px[b] = stream(days, v)
        put(i, "REV", 0.5, "first", v["id"] in speed)
    sc = [d for d in days if not d.warm]
    out["info"] = {"new_spots": sum(int((d.kind == "new").sum()) for d in sc), "without_score": sum(d.unmatched for d in sc),
                   "near_an_earlier_spot": sum(int((d.kind == "near").sum()) for d in sc),
                   "burning_at_day_start": sum(int((d.kind == "before").sum()) for d in sc),
                   "warm_up_spots": sum(int((d.kind != "near").sum()) for d in days if d.warm)}
    out["seconds"] = round(time.time() - t)
    print(b, f"loaded in {out['t_load']:.0f} s, done in {out['seconds']} s", flush=True)
    return b, out


def variants(R, warmups, warm=()):
    """The fixed list of settings, for each way to treat the warm-up day."""
    if "ts" in R:
        return variants_c(R)
    a = R[R["arg"] & ~R.date.isin(warm)]
    s = a[a.label == "real"].score.dropna().values
    logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))  # noqa: E731
    base = [{"option": "A", "keep": None, "t0": -1.0, "t1": None}]
    for k in KEEP:
        t0 = float(np.quantile(s, 1 - k, method="lower"))
        base.append({"option": "A", "keep": k, "t0": t0, "t1": None})
        base += [{"option": "B", "keep": k, "later": x, "t0": t0, "t1": float(1 / (1 + np.exp(-(logit(t0) + x))))} for x in LATER]
    V = []
    for v in base:
        yes = a.score >= v["t0"]
        if v["t1"] is not None:
            yes |= (a.score_10 >= v["t1"]) | (a.score_20 >= v["t1"])
        cut = -np.inf if yes.all() else float(np.quantile(a.W02, 1 - yes.mean(), method="lower"))
        name = "always_yes" if v["keep"] is None else f"{v['option']}_{v['keep']}" + (f"_{v['later']:.0f}" if "later" in v else "")
        for u in warmups:
            if u not in ("match", "own") and name not in COMPARE:
                continue
            V.append({**v, "name": name, "id": f"{name}|{u}", "warmup": u, "accepted": round(float(yes.mean()), 4),
                      "cut": cut if u in ("match", "own") else -np.inf})
    return V


def variants_c(R):
    """Option C. The threshold comes from the first looks of the new real spots in Argentina, scored days."""
    a = R[R["arg"] & (R.set == "dev")]
    a = a.assign(first=a.ts == a.groupby(["date", "start", "row0", "col0"]).ts.transform("min"))
    s = a[a["first"] & (a.kind == "new") & (a.label == "real")].score.values
    logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))  # noqa: E731
    V = [{"option": "C", "keep": None, "t0": -1.0, "t1": -1.0, "name": "always_yes"}]
    for k in KEEP_C:
        t0 = float(np.quantile(s, 1 - k, method="lower"))
        V += [{"option": "C", "keep": k, "later": x, "t0": t0, "t1": float(1 / (1 + np.exp(-(logit(t0) + x)))),
               "name": f"C_{k}_{x:.0f}"} for x in LATER]
    return [{**v, "warmup": "own", "id": f"{v['name']}|own"} for v in V]


def join(parts, k):
    """One source's tables of all the blocks together."""
    t = [p["tables"][k] for p in parts]
    return {x: pd.concat([q[x] for q in t], ignore_index=True) for x in ("E", "F", "pix", "S", "got")}


def shares(got):
    g = got.groupby("hour").got
    return {int(h): {"noaa_real": int(n), "found": int(f), "share": round(float(m), 4)}
            for h, n, f, m in zip(g.size().index, g.size(), g.sum(), g.mean())}


def judge(q, nq, cov, ref, hours):
    """Adds D1-D6 and H2 to the quick numbers."""
    q["D1_D5"] = all((q[b] or 0) >= t for b, t in Q.NEED.items())
    q["D6"] = all((q[b[0]] or 0) > (nq[b[0]] or 0) for b in S.BINS)
    q["H2_hours_short"] = [h for h in hours if cov[h]["share"] < ref[h]["share"] - H.SLACK]
    q["H2"] = not q["H2_hours_short"]
    q["H2_found"] = {h: f"{cov[h]['found']}/{cov[h]['noaa_real']}" for h in hours}
    return q


def full_card(D, r, nr, v=None):
    w = argparse.Namespace(D=D)
    rng = np.random.default_rng(0)
    both = r["S"].lead.notna() & nr["S"].lead.notna()
    tie = round(float((r["S"].lead[both] >= nr["S"].lead[both]).mean()), 4) if both.any() else None
    m, n = S.summary(w, r, rng), S.summary(w, nr, rng)
    return {"variant": v, "summary": m, "noaa_strict": n, "targets": S.verdicts(m, n, tie)}


def pool(jobs, workers):
    if workers == 1:
        return dict(map(one_block, jobs))
    with mp.Pool(workers, maxtasksperchild=1) as p:
        return dict(p.imap_unordered(one_block, jobs, chunksize=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--folder", default="dev_v3c")
    ap.add_argument("--detector", default="W02")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--warmup", default="match,all,none")
    ap.add_argument("--blocks", default="", help="only some blocks: a check that the program runs, not a result")
    a = ap.parse_args()
    t = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    det = a.detector
    src = Path(a.scores) if Path(a.scores).exists() else S.S2 / a.scores        # on Kaggle: a linked folder in stage2
    R = pd.read_parquet(src)
    c = "ts" in R
    R = R[["date", "start", "row0", "col0", "label", "arg", "W02", "score"] + (["set", "kind", "ts", "row", "col"] if c else ["score_10", "score_20"])]
    R["date"] = R.date.astype(str)
    days = pd.read_csv(RESULTS / "stage3" / "days.csv")
    every = sorted(days[days.set == "dev"].block.unique())
    blocks = a.blocks.split(",") if a.blocks else every
    warm = set(days[(days.set == "dev") & ~days.scored].date)
    own = warm <= set(R.date)
    if c and not own:
        sys.exit("option C needs the warm-up days scored too")
    V = variants(R, ["own"] if own else a.warmup.split(","), warm)
    speed = {v["id"] for v in V if v["warmup"] in ("match", "own")}
    keep = ["date", "start", "row0", "col0", "score"] + (["ts", "row", "col"] if c else ["score_10", "score_20"])
    jobs = [(b, det, a.folder, R.loc[R.date.isin(days[days.block == b].date), keep], V, speed) for b in blocks]
    got = pool(jobs, a.workers)
    missing = [b for b in blocks if got[b] is None]
    if missing:
        sys.exit(f"development days missing: {missing}")
    parts = [got[b] for b in blocks]
    D = pd.concat([p["D"] for p in parts], ignore_index=True)
    info = {k: sum(p["info"][k] for p in parts) for k in parts[0]["info"]}
    print(json.dumps(info), f"{time.time() - t:.0f} s", flush=True)
    if info["without_score"] > 0.01 * info["new_spots"]:
        sys.exit("more than 1% of the new spots have no score: the examples don't match these scores")
    nr = join(parts, "noaa_strict")
    nq = Q.count(nr, D, "fdc_fire", S.NOAA_STRICT, RULE, False)
    ref = shares(join(parts, "E13")["got"])
    hours = [h for h, x in ref.items() if x["noaa_real"] >= H.MIN_NOAA]
    refs, cards = {"noaa_strict": nq}, {}
    for k, thr, rule in (("w02_alone", TREE["threshold_raw"], TREE["rule"]), ("detector_alone", THR, RULE),
                         ("w02_alone_no_warmup", TREE["threshold_raw"], TREE["rule"])):
        r = join(parts, k)
        refs[k] = judge(Q.count(r, D, det, thr, rule, False), nq, shares(r["got"]), ref, hours)
        if k != "w02_alone_no_warmup":
            cards[k] = full_card(D, r, nr)
    rows = []
    for i, v in enumerate(V):
        r = join(parts, i)
        q = judge(Q.count(r, D, "REV", 0.5, "first", False), nq, shares(r["got"]), ref, hours)
        rows.append({**{k: x for k, x in q.items() if k not in ("score", "thr", "rule")}, **v})
    main_way = [r for r in rows if r["warmup"] in ("match", "own")]
    fewest = lambda g: min(g, key=lambda r: r["not_real_per_day"]) if g else None  # noqa: E731
    rep = {"name": a.name, "trial": bool(a.blocks), "blocks": blocks, "scored_days": int(D.scored.sum()), "spots": info,
           "references": refs, "h2_hours": hours, "h2_reference_E13": ref,
           "rule": __doc__.split("Chosen, per option:")[1].split("Input")[0].strip(), "chosen": {}, "speed": {}, "all": rows}
    pick = {}
    for o in ("C",) if c else ("A", "B"):
        g = [r for r in main_way if r["option"] == o and r["keep"] is not None]
        det_ok = [r for r in g if r["D1_D5"] and r["D6"]]
        c = fewest([r for r in det_ok if r["H2"]])
        rep["chosen"][o] = "none meets D1-D6 and H2" if c is None else {
            "id": c["id"], "quick": c, "success_20": c["not_real_per_day"] <= 20, "full_10": c["not_real_per_day"] <= 10}
        pick.update({f"{o}: fewest meeting D1-D6 and H2": c, f"{o}: fewest meeting D1-D6": fewest(det_ok), f"{o}: fewest": fewest(g)})
    pick["always_yes"] = next((r for r in main_way if r["keep"] is None), None)
    for k, r in pick.items():
        if r is not None:
            x = join(parts, V.index(next(v for v in V if v["id"] == r["id"])))
            cards[k] = full_card(D, x, nr, r["id"])
            x["E"].to_csv(out / f"{a.name}_{r['name']}_events.csv", index=False)
    # which of NOAA's real fires H2 counts, one by one, with each way to treat the warm-up day
    g = join(parts, "E13")["got"].rename(columns={"got": "E13"}).assign(detector_alone=join(parts, "detector_alone")["got"].got)
    for i, v in enumerate(V):
        if v["name"] in ("always_yes", "A_0.7", "B_0.75_0", "C_0.7_0", "C_0.5_0"):
            g[v["id"]] = join(parts, i)["got"].got
    g.to_csv(out / f"{a.name}_h2_fires.csv", index=False)
    rep["cards"] = cards
    rep["speed"] = {k: {"id": c["variant"], **c["summary"]["speed"], **{s: c["targets"][s] for s in ("S1", "S2", "S3")}}
                    for k, c in cards.items()}
    (out / f"{a.name}_scorecard.json").write_text(
        json.dumps(rep, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    cols = ["name", "warmup", "not_real_per_day", "false_per_day", "any", ">=100 MW", "D1_D5", "D6", "H2", "H2_hours_short"]
    print(pd.DataFrame([{"name": k, **r} for k, r in refs.items()] + rows).reindex(columns=cols).to_string(index=False))
    print(json.dumps({"chosen": {o: c if isinstance(c, str) else c["id"] for o, c in rep["chosen"].items()}, "speed": rep["speed"]},
                     indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(f"{time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
