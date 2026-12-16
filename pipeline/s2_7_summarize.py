"""Stage 2.7: gather the factory_report.json of every attached factory run (on Kaggle, under /kaggle/input) into one
summary: passes built, failures, speed, and how many rebuilt tables are identical to the laptop-built ones.

Run:  python -X utf8 pipeline/s2_7_summarize.py [--root /kaggle/input] [--out summary.json]
"""
import argparse
import glob
import json
import os
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="/kaggle/input")
    ap.add_argument("--out", default="factory_summary.json")
    a = ap.parse_args()
    runs = {}
    for f in sorted(glob.glob(f"{a.root}/**/factory_report.json", recursive=True)):
        r = json.load(open(f))
        not_identical = {k: v for k, v in r.get("tables_detail", {}).items() if not v.get("identical")}
        runs[os.path.relpath(f, a.root)] = {
            "passes": r["passes"], "ok": r["ok"], "failed": r["failed"], "passes_per_hour": r["passes_per_hour"],
            "tables_compared": r.get("tables_compared"), "tables_identical": r.get("tables_identical"),
            "not_identical": not_identical}
    tot = {k: sum(v[k] or 0 for v in runs.values()) for k in ("passes", "ok", "tables_compared", "tables_identical")}
    out = {"runs": runs, "total": tot}
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
