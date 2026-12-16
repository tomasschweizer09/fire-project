"""Small made-up cases for the alert rules and event grouping. Run: uv run python -X utf8 tests/test_alerts.py"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fires.alerts import alert_pixels, events  # noqa: E402

T0 = pd.Timestamp("2024-01-01")


def table(items):   # (minutes, row, col, score); 1 pixel = 0.02 degrees, about 2.2 km
    return pd.DataFrame([{"scan": T0 + pd.Timedelta(minutes=m), "row": r, "col": c, "lat": -30 - r * .02,
                          "lon": -60 + c * .02, "s": s} for m, r, c, s in items])


d = table([(0, 10, 10, 5), (10, 11, 10, 5), (20, 40, 40, 5), (50, 40, 40, 5), (30, 10, 10, 1)])
a = alert_pixels(d, "s", 2, (60, 60), "first")
assert len(a) == 4
b = alert_pixels(d, "s", 2, (60, 60), "2of3")
assert [(r, c) for r, c in zip(b.row, b.col)] == [(11, 10)], b      # 30-minute gap at (40, 40) doesn't count
assert b.ts.iloc[0] == T0.timestamp() + 600

_, e = events(a, (60, 60))
assert len(e) == 2 and e.new.all() and sorted(e.n_px) == [2, 2]
# same place after 3 hours: another event, but not a new one; after 25 hours: new again
_, e = events(alert_pixels(table([(0, 5, 5, 9), (180, 5, 6, 9), (180 + 1500, 5, 6, 9)]), "s", 2, (60, 60)), (60, 60))
assert list(e.new) == [True, False, True], e
# two separate events joined by a later pixel between them become one, starting at the first
_, e = events(alert_pixels(table([(0, 5, 5, 9), (10, 5, 11, 9), (20, 5, 8, 9)]), "s", 2, (60, 60)), (60, 60))
assert len(e) == 1 and e.start.iloc[0] == T0.timestamp() and e.n_px.iloc[0] == 3
print("alerts: all checks pass")
