"""Stage 5.2: were the live alerts real? Compares the live runner's alerts with NASA FIRMS near-real-time fire points.

Same rule as the Stage 3 scorecard (pipeline/s3_3_scorecard.py): a new alert over Argentina is REAL if a polar satellite
(VIIRS on NOAA-20 / NOAA-21, or MODIS) saw a fire within 5 km of its first-hour pixels in the 12 hours after it started.
Extra line: a point in the 12 hours before (a fire already burning). Low-confidence VIIRS points and MODIS below 30 are
left out. Until 12 hours (plus up to 3 for NASA's processing) have passed, an unconfirmed alert is only "not confirmed
yet". Not checked here: whether an unconfirmed alert was under clouds (the scorecard's "doubtful").
Near-real-time files have no fire type, so industry can count as "real"; alerts at known heat sources are marked.

Run:  uv run python -X utf8 pipeline/s5_2_trial_check.py [--out results/stage5/trial_check.json]
"""
import argparse
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires import alerts  # noqa: E402
from fires.config import DATA  # noqa: E402

LIVE = "https://raw.githubusercontent.com/tomasschweizer09/fire-project/live/"
FIRMS = "https://firms.modaps.eosdis.nasa.gov/data/active_fire/"
SETS = {"VIIRS NOAA-20": "noaa-20-viirs-c2/csv/J1_VIIRS_C2_South_America_{}.csv",
        "VIIRS NOAA-21": "noaa-21-viirs-c2/csv/J2_VIIRS_C2_South_America_{}.csv",
        "MODIS": "modis-c6.1/csv/MODIS_C6_1_South_America_{}.csv"}
H = 3600


def csv(url):
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    return pd.read_csv(io.StringIO(r.text))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--span", default="48h", choices=["24h", "48h", "7d"])
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    pts = []
    for name, u in SETS.items():
        d = csv(FIRMS + u.format(a.span))
        c = d.confidence.astype(str)
        d = d[(pd.to_numeric(c, errors="coerce") >= 30) if name == "MODIS" else ~c.isin(["l", "low"])]
        t = pd.to_datetime(d.acq_date + " " + d.acq_time.astype(str).str.replace(":", "").str.zfill(4), format="%Y-%m-%d %H%M")
        pts.append(pd.DataFrame({"lat": d.latitude, "lon": d.longitude, "frp": d.frp, "sat": name,
                                 "ts": t.values.astype("datetime64[s]").astype("int64")}))
        print(f"{name}: {len(d)} points, newest {t.max()} UTC")
    P = pd.concat(pts, ignore_index=True)
    z = np.load(DATA / "stage2" / "masks_s3.npz")
    px = csv(LIVE + "pixels.csv")
    px["scan"] = pd.to_datetime(px.scan)
    im = csv(LIVE + "images.csv")
    ok = im[im.status == "ok"]
    al, E = alerts.events(alerts.alert_pixels(px, "W02", 2.0, z["arg"].shape, "2of3"), z["arg"].shape)
    E = E[E.new & z["arg"][E.row.values, E["col"].values]]
    rows = []
    for e in E.itertuples():
        g = al[(al.event == e.event) & (al.ts <= e.start + H)]
        d = np.min([alerts.km(la, lo, P.lat.values, P.lon.values) for la, lo in zip(g.lat, g.lon)], axis=0)
        near = P[d <= 5]
        after = near[(near.ts >= e.start) & (near.ts <= e.start + 12 * H)]
        before = near[(near.ts < e.start) & (near.ts >= e.start - 12 * H)]
        rows.append({"start": str(pd.Timestamp(e.start, unit="s")), "lat": round(e.lat, 3), "lon": round(e.lon, 3),
                     "images": int(e.images), "known_heat_source": bool(z["hot"][e.row, e.col]),
                     "real": len(after) > 0, "seen_12h_before": len(before) > 0,
                     "lead_min": round((after.ts.min() - e.start) / 60) if len(after) else None,
                     "frp_max": float(near.frp.max()) if len(near) else None})
    t = pd.DataFrame(rows)
    delay = (pd.to_datetime(ok.finished) - pd.to_datetime(ok.scan)).dt.total_seconds() / 60 - 7
    rep = {"checked_at": str(pd.Timestamp.now("UTC"))[:16], "images_ok": len(ok), "images_not_ok": len(im) - len(ok),
           "first_image": ok.scan.min(), "last_image": ok.scan.max(), "delay_min_median": round(float(delay.median()), 1),
           "delay_min_max": round(float(delay.max()), 1), "newest_polar_point": str(pd.Timestamp(int(P.ts.max()), unit="s")),
           "new_alerts": len(t), "real": int(t.real.sum()), "seen_12h_before_only": int((t.seen_12h_before & ~t.real).sum()),
           "neither": int((~t.real & ~t.seen_12h_before).sum()), "alerts": rows}
    print(t.to_string())
    print(json.dumps({k: v for k, v in rep.items() if k != "alerts"}, indent=1))
    if a.out:
        Path(a.out).write_text(json.dumps(rep, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
