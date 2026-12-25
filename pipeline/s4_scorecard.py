"""Stage 4 scorecard: detector + reviewer on the 30 development days (research/14_stage4_plan.md, sections 2 and 9).

The same events, labels, fires and checks as Stage 3 (pipeline/s3_3_scorecard.py, unchanged). Only the alerts differ: the
detector's alert pixels (W02 raw 0.5, "fast") go out only if the reviewer said yes.

Who is asked, and when (each Argentine day stands alone, like the harvest):
  - a new spot: the reviewer looks at the alert (look 0). Yes: the spot's alerts go out from then on.
  - option A   a "no" holds for the day: that event, and later alerts within 5 km of it, stay silent.
  - option B   after a "no" it looks again 10 and 20 minutes later. A yes there sends the spot's pixels at that moment.
  - alerts near an earlier spot of the day (5 km) follow that spot's answer, without a new look.
  - spots already burning at 03:00 UTC follow the day before. On the first day of a block nobody reviewed them, so they
    follow the tree alone (sent if W02 passed 2.0 in the hour before). They are not counted as new, as in Stage 3.
Counting starts empty on the first day of each block (no warm-up day), so a few more alerts count as new, never fewer.
W02 alone at 2.0 is given with and without warm-up, to show how much that changes.

Thresholds: a fixed list, from keeping every real first-look alert down to 70% of them. Option B tries, for the later
looks, the same threshold and stricter ones (+1 and +2 in log-odds). Chosen, per option: the fewest false or doubtful new
alerts a day (fire season) among those meeting D1-D6 and H2. Success: 20 a day; full target: 10.

Input: scores <version>_dev.parquet with date, start, row0, col0, label, arg, score, score_10, score_20 (0 to 1).
Run:  python -X utf8 pipeline/s4_scorecard.py --scores R01_dev.parquet --name R01 --out folder [--folder dev_v3c]
          [--workers 4] [--detector W02] [--trial]
"""
import argparse
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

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
LATER = [0.0, 1.0, 2.0]
NEVER = 10**12
G = {}


class Day:
    """One day's detector events, with everything about them that doesn't depend on the reviewer."""

    def __init__(self, df, det, date, a0, shape, R):
        ts = df.scan.values.astype("datetime64[s]").astype("int64")
        df = df[(ts >= a0 - 3600) & (ts < a0 + S.H24)]
        self.scans = np.unique(df.scan.values.astype("datetime64[s]").astype("int64"))
        px, E = alerts.events(alerts.alert_pixels(df, det, THR, shape, RULE), shape)
        E = E.sort_values(["start", "event"]).reset_index(drop=True)
        self.date, self.a0 = date, a0
        self.pos = {e: i for i, e in enumerate(E.event)}
        px = px.assign(i=px.event.map(self.pos).values).sort_values("ts", kind="stable").reset_index(drop=True)
        self.px, self.start = px, E.start.values
        g = df[(df[det] > TREE["threshold_raw"])]
        g = g.assign(ts=g.scan.values.astype("datetime64[s]").astype("int64"))
        self.tree = set(zip(*(g.loc[g.ts < a0, c] for c in ("ts", "row", "col"))))      # the hour before, tree alone
        self.kind = np.where(E.start < a0, "before", np.where(E.new, "new", "near"))
        m = E.merge(R[R.date == date].drop(columns="date"), left_on=["start", "row", "col"],
                    right_on=["start", "row0", "col0"], how="left", validate="one_to_one")
        self.s = m[["score", "score_10", "score_20"]].values
        self.unmatched = int((np.isnan(self.s[:, 0]) & (self.kind == "new")).sum())
        self.unused = int((R.date == date).sum() - (~np.isnan(self.s[:, 0]) & (self.kind == "new")).sum())
        # earlier spots of the day within 5 km of a "near" event's first pixels
        near = S.cKDTree(S.xyz(px.lat.values, px.lon.values)) if len(px) else None
        self.links = {}
        for i in np.nonzero(self.kind == "near")[0]:
            f = px[(px.i == i) & (px.ts == self.start[i])]
            hit = np.unique(np.concatenate([np.asarray(h, int) for h in
                                            near.query_ball_point(S.xyz(f.lat.values, f.lon.values), alerts.NEW_KM + 0.01)]))
            hit = hit[px.ts.values[hit] < self.start[i]]
            self.links[i] = [j for j in np.unique(px.i.values[hit]) if j != i]

    def decide(self, t0, t1, sent_before):
        """Time from which each event's alerts go out (NEVER = silent). t1 None: option A."""
        ok = np.full(len(self.start), NEVER)
        old = self.px[self.px.ts < self.a0]
        for i, t, r, c in zip(old.i, old.ts, old.row, old["col"]):
            if (t, r, c) in sent_before:
                ok[i] = self.start[i]
        new = self.kind == "new"
        ok[new & (self.s[:, 0] >= t0)] = self.start[new & (self.s[:, 0] >= t0)]
        if t1 is not None:
            for k in (1, 2):
                for i in np.nonzero(new & (ok == NEVER) & (self.s[:, k] >= t1))[0]:
                    want = self.start[i] + 600 * k
                    j = int(np.argmin(np.abs(self.scans - want)))
                    if abs(self.scans[j] - want) <= 120:
                        ok[i] = self.scans[j]
        for i in np.nonzero(self.kind == "near")[0]:        # in time order, so earlier spots are already decided
            first = min((ok[j] for j in self.links[i]), default=NEVER)
            if first < NEVER:
                ok[i] = max(first, self.start[i])
        return ok

    def send(self, t0, t1, sent_before=None):
        """sent_before None: first day of a block."""
        first = sent_before is None
        sent_before = self.tree if first else sent_before
        ok = self.decide(t0, t1, sent_before)
        go = ok[self.px.i.values] if len(self.px) else np.empty(0, "int64")
        p = self.px[go < NEVER]
        # pixels seen before a late yes are sent at the moment of the yes
        ts = np.maximum(p.ts.values, go[go < NEVER])
        p = p.assign(ts=ts)[ts >= (self.a0 - 3600 if first else self.a0)].drop_duplicates(["ts", "row", "col"])
        return p


def stream(days, t0, t1):
    """block -> table of the pixels that go out, in the shape World.px has."""
    out = {}
    for b, ds in days.items():
        parts, sent = [], None
        for d in ds:
            p = d.send(t0, t1, sent)
            sent = set(zip(p.ts, p.row, p["col"]))
            parts.append(p)
        p = pd.concat(parts, ignore_index=True).drop_duplicates(["ts", "row", "col"])
        out[b] = pd.DataFrame({"scan": p.ts.values.astype("datetime64[s]").astype("datetime64[ns]"), "row": p.row.values,
                               "col": p["col"].values, "lat": p.lat.values, "lon": p.lon.values, "fdc_fire": 0,
                               "REV": 1.0})
    return out


def measured(v):
    """Quick numbers and H2 of one variant (runs in a worker)."""
    w, full = G["w"], G["w"].px
    w.px = stream(G["days"], v["t0"], v["t1"])
    try:
        q = Q.quick(w, "REV", 0.5, "first", False)
        cov = H.coverage(w, G["noaa"], "REV", 0.5, "first")
    finally:
        w.px = full
    q["D1_D5"] = all((q[b] or 0) >= t for b, t in Q.NEED.items())
    q["D6"] = all((q[b[0]] or 0) > (G["nq"][b[0]] or 0) for b in S.BINS)
    q["H2_hours_short"] = [h for h in G["hours"] if cov.get(h, {"share": 0})["share"] < G["ref"][h]["share"] - H.SLACK]
    q["H2"] = not q["H2_hours_short"]
    return {**{k: x for k, x in q.items() if k not in ("score", "thr", "rule")}, **v}


def full_card(w, days, v, noaa_run):
    rng = np.random.default_rng(0)
    px, w.px = w.px, stream(days, v["t0"], v["t1"])
    r = S.run(w, "REV", 0.5, "first", False, rng)
    w.px = px
    both = r["S"].lead.notna() & noaa_run["S"].lead.notna()
    tie = round(float((r["S"].lead[both] >= noaa_run["S"].lead[both]).mean()), 4) if both.any() else None
    m, n = S.summary(w, r, rng), S.summary(w, noaa_run, rng)
    return {"variant": v, "summary": m, "noaa_strict": n, "targets": S.verdicts(m, n, tie)}, r["E"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--folder", default="dev_v3c")
    ap.add_argument("--detector", default="W02")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--trial", action="store_true", help="accept missing blocks; only to check that the program runs")
    a = ap.parse_args()
    t = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    det = a.detector
    w = S.World("dev", "arg", ["E13", det], a.folder)
    if w.missing_blocks and not a.trial:
        sys.exit(f"development days missing: {w.missing_blocks}")
    src = Path(a.scores) if Path(a.scores).exists() else S.S2 / a.scores        # on Kaggle: a linked folder in stage2
    R = pd.read_parquet(src, columns=["date", "start", "row0", "col0", "label", "arg", "score", "score_10", "score_20"])
    R["date"] = R.date.astype(str)
    days = {b: [Day(w.px[b], det, d.date, d.a, w.shape, R) for d in g[g.scored].itertuples()]
            for b, g in w.D.groupby("block")}
    flat = [d for ds in days.values() for d in ds]
    n_new = sum(int((d.kind == "new").sum()) for d in flat)
    info = {"new_spots": n_new, "without_score": sum(d.unmatched for d in flat), "scores_unused": sum(d.unused for d in flat),
            "near_an_earlier_spot": sum(int((d.kind == "near").sum()) for d in flat),
            "burning_at_day_start": sum(int((d.kind == "before").sum()) for d in flat),
            "of_them_first_day_of_block": sum(int((ds[0].kind == "before").sum()) for ds in days.values() if ds)}
    print(json.dumps(info), f"{time.time() - t:.0f} s", flush=True)
    if info["without_score"] > 0.01 * n_new and not a.trial:
        sys.exit("more than 1% of the new spots have no score: the examples don't match these scores")
    # references: NOAA, E13's hours, W02 alone, the detector alone
    nq = Q.quick(w, "fdc_fire", S.NOAA_STRICT, RULE, False)
    nr = S.run(w, "fdc_fire", S.NOAA_STRICT, RULE, False, np.random.default_rng(0))
    E = S.run(w, "fdc_fire", S.NOAA_STRICT, "first", False, np.random.default_rng(0), speed_too=False)["E"]
    noaa = E[E.status == "real"].assign(hour=lambda d: ((d.start // 3600) - 3) % 24).reset_index(drop=True)
    hours = [h for h, n in noaa.groupby("hour").size().items() if n >= H.MIN_NOAA]
    G.update(w=w, days=days, nq=nq, noaa=noaa, hours=hours, ref=H.coverage(w, noaa, "E13", H.E13_THR, "first"))
    refs = {"noaa_strict": nq, "w02_alone": Q.quick(w, det, TREE["threshold_raw"], TREE["rule"], False),
            "detector_alone": Q.quick(w, det, THR, RULE, False)}
    px = w.px
    w.px = {b: f[f.scan >= pd.Timestamp(int(min(d.a0 for d in days[b])), unit="s")] for b, f in px.items()}
    refs["w02_alone_no_warmup"] = Q.quick(w, det, TREE["threshold_raw"], TREE["rule"], False)
    w.px = px
    refs["reviewer_always_yes"] = measured({"option": "A", "keep": None, "t0": -1.0, "t1": None})
    print(json.dumps({k: {x: r[x] for x in ("not_real_per_day", "false_per_day", "events", "any", ">=100 MW")}
                      for k, r in refs.items()}, indent=1), f"{time.time() - t:.0f} s", flush=True)
    keeps = KEEP[:1] + KEEP[5::5] if a.trial else KEEP
    s = R[(R.label == "real") & R.arg].score.dropna().values
    logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))  # noqa: E731
    V = []
    for k in keeps:
        t0 = float(np.quantile(s, 1 - k, method="lower"))
        V.append({"option": "A", "keep": k, "t0": t0, "t1": None})
        V += [{"option": "B", "keep": k, "later": x, "t0": t0, "t1": float(1 / (1 + np.exp(-(logit(t0) + x))))} for x in LATER]
    if a.workers > 1 and "fork" in mp.get_all_start_methods():      # Linux: the workers share the loaded days
        with mp.get_context("fork").Pool(a.workers) as pool:
            rows = pool.map(measured, V, chunksize=1)
    else:
        rows = [measured(v) for v in V]
    rep = {"name": a.name, "trial": a.trial, "scored_days": int(w.D.scored.sum()), "missing_blocks": w.missing_blocks,
           "spots": info, "references": refs, "h2_hours": hours, "rule": __doc__.split("Chosen, per option:")[1].split("Input")[0].strip(),
           "chosen": {}, "all": rows}
    for o in ("A", "B"):
        ok = sorted((r for r in rows if r["option"] == o and r["D1_D5"] and r["D6"] and r["H2"]), key=lambda r: r["not_real_per_day"])
        if not ok:
            rep["chosen"][o] = "none meets D1-D6 and H2"
            continue
        v = {k: ok[0][k] for k in ("option", "keep", "later", "t0", "t1") if k in ok[0]}
        card, ev = full_card(w, days, v, nr)
        n = ok[0]["not_real_per_day"]
        rep["chosen"][o] = {**card, "quick": ok[0], "success_20": n <= 20, "full_10": n <= 10}
        ev.to_csv(out / f"{a.name}_{o}_events.csv", index=False)
    (out / f"{a.name}_scorecard.json").write_text(
        json.dumps(rep, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    cols = ["option", "keep", "later", "not_real_per_day", "false_per_day", "any", ">=100 MW", "D1_D5", "D6", "H2"]
    print(pd.DataFrame(rows).reindex(columns=cols).to_string(index=False))
    for o, c in rep["chosen"].items():
        print(o, c if isinstance(c, str) else json.dumps({"variant": c["variant"], "not_real_per_day": c["quick"]["not_real_per_day"],
                                                          "success_20": c["success_20"], "targets": c["targets"]}))
    print(f"{time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
