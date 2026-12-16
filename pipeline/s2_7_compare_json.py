"""Stage 2.7: compare a result JSON made now with the committed version of the same file (git HEAD), number by
number. Used on Kaggle to check that the production run reproduces the laptop's official numbers.

Run:  python -X utf8 pipeline/s2_7_compare_json.py results/model_v2/whole_test_v2.json [--tol 1e-4]
      [--report out.json] [--ignore key1,key2]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def walk(a, b, path, diffs, ignore):
    if path.split("/")[-1] in ignore:
        return
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in ignore:
                continue
            if k not in a or k not in b:
                diffs.append((f"{path}/{k}", "missing in " + ("new" if k not in a else "ref"), None))
            else:
                walk(a[k], b[k], f"{path}/{k}", diffs, ignore)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            diffs.append((path, f"length {len(a)} vs {len(b)}", None))
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}[{i}]", diffs, ignore)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        diffs.append((path, None, abs(float(a) - float(b))))
    elif a != b:
        diffs.append((path, f"{a!r} vs {b!r}", None))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--tol", type=float, default=1e-4)
    ap.add_argument("--report")
    ap.add_argument("--ignore", default="")
    a = ap.parse_args()
    new = json.loads((ROOT / a.file).read_text(encoding="utf-8"))
    ref = json.loads(subprocess.run(["git", "-C", str(ROOT), "show", f"HEAD:{a.file}"], capture_output=True,
                                    text=True, check=True).stdout)
    diffs = []
    walk(new, ref, "", diffs, set(filter(None, a.ignore.split(","))))
    numeric = [d for d in diffs if d[2] is not None]
    other = [d for d in diffs if d[2] is None]
    worst = max((d[2] for d in numeric), default=0.0)
    bad = [d for d in numeric if d[2] > a.tol] + other
    rep = {"file": a.file, "numbers_compared": len(numeric), "max_abs_diff": worst, "tol": a.tol,
           "differences_over_tol": [list(map(str, d)) for d in bad[:50]], "same": not bad}
    print(json.dumps(rep, indent=1))
    if a.report:
        Path(a.report).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    main()
