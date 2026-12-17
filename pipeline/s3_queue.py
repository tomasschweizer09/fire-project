"""Run a list of Kaggle jobs from the laptop, respecting Kaggle's limit of 5 runs at once.

Queue file (JSON list): {"name": kernel, "job": "kaggle/jobs/x.json", "after": [kernels that must finish first],
"kernels": [kernels whose outputs are attached]}. A job starts when everything in `after` is complete and a slot is free.
Stops with an error if a run fails. Safe to start again: runs already pushed (state file) are not pushed twice.

Run:  uv run python -X utf8 pipeline/s3_queue.py <queue.json>
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from s2_7_launch import status  # noqa: E402


def main():
    qf = Path(sys.argv[1])
    Q, state = json.loads(qf.read_text()), qf.with_suffix(".state.json")
    pushed = set(json.loads(state.read_text())) if state.exists() else set()
    done, last = set(), {}
    ours = {q["name"] for q in Q}
    while True:
        for q in Q:
            names = [q["name"]] if q["name"] in pushed else []
            for n in names + q.get("after", []):
                if n in done or (n in ours and n not in pushed):     # not started yet: nothing to ask
                    continue
                s = status(n).lower()
                if "complete" in s:
                    done.add(n)
                    print(time.strftime("%H:%M"), n, "complete", flush=True)
                elif any(w in s for w in ('status "kernelworkerstatus.error', "cancel")):
                    sys.exit(f"{n} failed: {s[-200:]}")
        for q in Q:
            if q["name"] in pushed or not set(q.get("after", [])) <= done:
                continue
            r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "pipeline" / "s2_7_launch.py"), "--name", q["name"],
                                "--job", q["job"], "--kernels", ",".join(q.get("kernels", []))],
                               cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
            text = r.stdout + r.stderr
            if "successfully pushed" in text:
                pushed.add(q["name"])
                state.write_text(json.dumps(sorted(pushed)))
                print(time.strftime("%H:%M"), q["name"], "started", flush=True)
                time.sleep(60)
            elif "Maximum batch" not in text and last.get(q["name"]) != text:
                last[q["name"]] = text
                print(time.strftime("%H:%M"), q["name"], "push problem:", text[-300:], flush=True)
        if all(q["name"] in done for q in Q):
            print("all done", flush=True)
            return
        time.sleep(300)


if __name__ == "__main__":
    main()
