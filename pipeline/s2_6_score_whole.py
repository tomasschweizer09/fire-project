"""Stage 2.5b / 2.6: score the whole-image outputs of s2_6_whole_image.py (every pixel, weight 1) and read the
7 test criteria of research/12_stage2_plan.md.

Validation (--freeze): choose the model threshold by the rule fixed in results/model_v2/README.md (round 3):
best F1 among thresholds whose whole-image precision >= NOAA strict's whole-image precision - 0.04; if none,
best F1. Writes results/model_v2/frozen_threshold.json. Also reports a cross-fitted F1 (odd / even months),
so the validation number is not graded on the threshold it was tuned on.
Test (--threshold_file): uses the frozen threshold only; nothing is tuned.

NOAA variant per criterion (fixed in round 3: the one scoring higher on validation on that measure):
strict for 1, 3, 4, 6; all codes for 2 (day F1) and 5 (big fires). B04 uses its own validation threshold
from experiments.csv (run r3).

Run:  uv run python -X utf8 pipeline/s2_6_score_whole.py --tag val_r3 --model E13 --freeze
      uv run python -X utf8 pipeline/s2_6_score_whole.py --tag test_v2 --extra_tag corrientes_v2 --model E13 \
            --threshold_file results/model_v2/frozen_threshold.json
"""
import argparse
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import modeling2 as M  # noqa: E402
from fires.config import DATA, RESULTS  # noqa: E402
from fires.scoring2 import Scorer, bootstrap_diff  # noqa: E402

OUT = RESULTS / "model_v2"
MARGIN = 0.04
COLS = ["pass_id", "row", "col", "lat", "lon", "label", "label_near", "cluster", "cluster_frp", "w", "day", "fdc_fire"]


def load(tag, model, box=None, max_files=None):
    files = sorted(glob.glob(str(DATA / "stage2" / "whole" / tag / "*.parquet")))[:max_files]
    parts = []
    for f in files:
        d = pd.read_parquet(f, columns=COLS + [model, "B04"])
        if box is not None:
            w, s, e, n = box
            d = d[d.lon.between(w, e) & d.lat.between(s, n)]
        parts.append(d)
    df = pd.concat(parts, ignore_index=True)
    S = M.selected().set_index("pass_id")
    df["t_med"] = S.t_med.reindex(df.pass_id).values
    df["goes"] = S.goes.reindex(df.pass_id).values
    df["pass_id"] = df.pass_id.astype("category")
    return df


def days_of(df, sc):
    return pd.to_datetime(df.groupby("pass_id", observed=True).t_med.first()
                          .reindex(sc.pass_names)).dt.strftime("%Y-%m-%d").values


def r(x):
    return None if x is None or x != x else round(float(x), 4)


def ci(a, b, days, **kw):
    lo, hi = bootstrap_diff(a, 0.5, b, 0.5, days, n=2000, **kw)
    return [round(lo, 4), round(hi, 4)]


def summary(sc):
    m = sc.score(0.5)
    return {p: {k: r(m[p][k]) for k in ("precision", "recall", "f1", "fire_recall", "big_fire_recall", "alarms")}
            for p in ("all", "day", "night")}


def criteria(df, alarms, label):
    """alarms: dict name -> 0/1 array. Returns the 7 criteria with point values and 95% intervals."""
    sc = {k: Scorer(df, v) for k, v in alarms.items()}
    days = days_of(df, sc["model"])
    m = {k: summary(v) for k, v in sc.items()}
    out = {"set": label, "passes": int(df.pass_id.nunique()), "scores": m}
    c = {}
    c["1 beats NOAA overall (F1 - NOAA strict, interval > 0)"] = ci(sc["model"], sc["noaa_strict"], days)
    c["2 beats NOAA by day (day F1 - NOAA all codes, interval > 0)"] = ci(sc["model"], sc["noaa_all"], days, part="day")
    c["3 night recall >= 0.30 and precision >= 0.50 (point)"] = [m["model"]["night"]["recall"],
                                                                m["model"]["night"]["precision"]]
    c["4 precision >= NOAA strict - 0.05 (point: model, NOAA strict; interval of difference)"] = [
        m["model"]["all"]["precision"], m["noaa_strict"]["all"]["precision"],
        ci(sc["model"], sc["noaa_strict"], days, metric="precision")]
    c["5 big fires >= NOAA all codes (point: model, NOAA all; interval of difference)"] = [
        m["model"]["all"]["big_fire_recall"], m["noaa_all"]["all"]["big_fire_recall"],
        ci(sc["model"], sc["noaa_all"], days, metric="big_fire_recall")]
    g19 = (df.goes == "G19").values
    if g19.any():
        sub = df[g19].copy()
        sub["pass_id"] = sub.pass_id.cat.remove_unused_categories()
        a19, n19 = Scorer(sub, alarms["model"][g19]), Scorer(sub, alarms["noaa_strict"][g19])
        c["6 criterion 1 on GOES-19 alone (interval > 0)"] = ci(a19, n19, days_of(sub, a19))
        out["goes19"] = {"passes": int(sub.pass_id.nunique()), "model": summary(a19), "noaa_strict": summary(n19)}
    c["7 beats model v1 recipe B04 (F1 difference, interval > 0)"] = ci(sc["model"], sc["b04"], days)
    out["criteria"] = c
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--extra_tag", help="Corrientes whole-image outputs, scored inside the box and pooled")
    ap.add_argument("--model", default="E13")
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--threshold_file")
    ap.add_argument("--max_files", type=int, help="smoke test: first N files, writes nothing")
    a = ap.parse_args()
    df = load(a.tag, a.model, max_files=a.max_files)
    if a.max_files:
        global OUT
        OUT = Path("C:/Users/nicoy/AppData/Local/Temp/claude/s/140160765099/scratchpad")
    if a.extra_tag:
        co = load(a.extra_tag, a.model, box=M.CORR_BOX)
        df = pd.concat([df, co], ignore_index=True)
        df["pass_id"] = df.pass_id.astype(str).astype("category")
    ex = pd.read_csv(RESULTS / "model_v2" / "experiments.csv")
    t_b04 = float(ex[(ex.id == "B04") & (ex.run == "r3")].threshold_all_val.iloc[0])
    s = df[a.model].values.astype("float64")
    noaa_s = (df.fdc_fire.values >= 4).astype(float)
    noaa_a = (df.fdc_fire.values > 0).astype(float)
    print(f"{a.tag}: {df.pass_id.nunique()} passes, {len(df):,} rows, fire px {int(df.label.sum())}", flush=True)
    res = {"tag": a.tag, "model": a.model, "b04_threshold": t_b04}
    if a.freeze:
        p_noaa = Scorer(df, noaa_s).score(0.5)["all"]["precision"]
        sc = Scorer(df, s)
        cand = np.unique(np.quantile(s[s > -3.0], np.linspace(0, 1, 400)))
        grid = []
        for t in cand:
            mm = sc.score(t)["all"]
            grid.append((float(t), mm["f1"], mm["precision"], mm["recall"]))
        g = pd.DataFrame(grid, columns=["t", "f1", "precision", "recall"])
        ok = g[g.precision >= p_noaa - MARGIN]
        best_free = g.loc[g.f1.idxmax()]
        chosen = ok.loc[ok.f1.idxmax()] if len(ok) else best_free
        res["noaa_strict_precision"] = r(p_noaa)
        res["rule"] = f"best F1 with precision >= NOAA strict precision - {MARGIN}"
        res["rule_met"] = bool(len(ok))
        res["threshold"] = float(chosen.t)
        res["at_threshold"] = {k: r(chosen[k]) for k in ("f1", "precision", "recall")}
        res["best_f1_without_rule"] = {k: r(best_free[k]) for k in ("t", "f1", "precision", "recall")}
        # cross-fitted: the same rule tuned on odd months, applied to even months, and the other way round
        half = (pd.to_datetime(df.t_med).dt.month.values % 2).astype(bool)
        alarm_cf = np.zeros(len(df))
        for h in (True, False):
            sub = df[half == h]
            sc_h, pn_h = Scorer(sub, s[half == h]), Scorer(sub, noaa_s[half == h]).score(0.5)["all"]["precision"]
            rows = [(t, *(lambda mm: (mm["f1"], mm["precision"]))(sc_h.score(t)["all"])) for t in cand]
            gh = pd.DataFrame(rows, columns=["t", "f1", "precision"])
            okh = gh[gh.precision >= pn_h - MARGIN]
            th = float((okh if len(okh) else gh).sort_values("f1").t.iloc[-1])
            alarm_cf[half != h] = s[half != h] > th
        res["cross_fitted"] = summary(Scorer(df, alarm_cf))
        t_model = res["threshold"]
        (OUT / "frozen_threshold.json").write_text(json.dumps(
            {"model": a.model, "threshold": t_model, "rule": res["rule"], "rule_met": res["rule_met"],
             "set": a.tag}, indent=1), encoding="utf-8")
    else:
        t_model = json.loads(Path(a.threshold_file).read_text())["threshold"]
        res["threshold"] = t_model
    alarms = {"model": (s > t_model).astype(float), "noaa_strict": noaa_s, "noaa_all": noaa_a,
              "b04": (df.B04.values > t_b04).astype(float)}
    res.update(criteria(df, alarms, a.tag))
    yr = pd.to_datetime(df.t_med).dt.year.values   # label source: FIRMS up to 2025, INPE in 2026 (test_plan M1)
    for name, m in (("2025 and earlier (FIRMS labels)", yr <= 2025), ("2026 (INPE labels)", yr == 2026)):
        if m.any():
            sub = df[m].copy()
            sub["pass_id"] = sub.pass_id.cat.remove_unused_categories()
            res.setdefault("by_label_source", {})[name] = {
                "passes": int(sub.pass_id.nunique()),
                **{k: summary(Scorer(sub, v[m])) for k, v in alarms.items()}}
    if a.extra_tag:   # the named Corrientes event alone, inside its box
        m = df.pass_id.astype(str).isin(set(co.pass_id.astype(str))).values
        sub = df[m].copy()
        sub["pass_id"] = sub.pass_id.cat.remove_unused_categories()
        res["corrientes_alone"] = criteria(sub, {k: v[m] for k, v in alarms.items()}, a.extra_tag)
    path = OUT / f"whole_{a.tag}.json"
    path.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
