"""Run a list of Kaggle jobs from the laptop, respecting Kaggle's limit of 5 runs at once.

Queue file (JSON list): {"name": kernel, "job": "kaggle/jobs/x.json", "after": [kernels that must finish first],
"kernels": [kernels whose outputs are attached]}. "gpu": true asks for a GPU.
A job starts when everything in `after` is complete and a slot is free.
Stops with an error if a run fails. Safe to start again: runs already pushed (state file) are not pushed twice.

Only asks Kaggle to start a run when one of our 5 slots is free, one failed try per pass, then waits (30 min, then 60)
before trying again: on 2026-12-25 trying all 19 waiting runs every 5 minutes got us rate limited (error 429).

Run:  uv run python -X utf8 pipeline/s3_queue.py <queue.json> [minutes to wait before the first push] [--resume]
--resume: no state file needed, the runs that already exist on Kaggle count as started. Used by the GitHub workflow
.github/workflows/kaggle_queue.yml. Never run the same queue in two places at once.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

SLOTS = 5                    # Kaggle's limit of runs at once
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from s2_7_launch import status  # noqa: E402


def on_kaggle(name):
    """Does this run exist? Any unclear answer stops the program, so nothing is started twice."""
    for _ in range(3):
        s = status(name).lower()
        if "kernelworkerstatus" in s:
            return True
        if "cannot access kernel" in s or "404" in s:
            return False
        time.sleep(60)
    sys.exit(f"Kaggle's answer about {name} is not clear: {s[-200:]}")


def main():
    resume = "--resume" in sys.argv
    sys.argv = [x for x in sys.argv if x != "--resume"]
    qf = Path(sys.argv[1])
    Q, state = json.loads(qf.read_text()), qf.with_suffix(".state.json")
    pushed = set(json.loads(state.read_text())) if state.exists() else set()
    if resume:
        # a wrong or expired key also gives "cannot access": first something that must exist has to be visible
        known = [n for q in Q for n in q.get("after", []) + q.get("kernels", []) if n not in {x["name"] for x in Q}]
        if known and not on_kaggle(known[0]):
            sys.exit(f"{known[0]} should exist and is not visible: check the Kaggle key")
        pushed |= {q["name"] for q in Q if on_kaggle(q["name"])}
        print(time.strftime("%H:%M"), "already on Kaggle:", ", ".join(sorted(pushed)) or "none", flush=True)
    done, fails = set(), 0
    next_try = time.time() + 60 * (float(sys.argv[2]) if len(sys.argv) > 2 else 0)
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
            if time.time() < next_try or len(pushed - done) >= SLOTS:
                break
            if q["name"] in pushed or not set(q.get("after", [])) <= done:
                continue
            r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "pipeline" / "s2_7_launch.py"), "--name", q["name"],
                                "--job", q["job"], "--kernels", ",".join(q.get("kernels", [])), *(["--gpu"] if q.get("gpu") else [])],
                               cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
            text = r.stdout + r.stderr
            if "successfully pushed" in text:
                pushed.add(q["name"])
                state.write_text(json.dumps(sorted(pushed)))
                print(time.strftime("%H:%M"), q["name"], "started", flush=True)
                fails = 0
                time.sleep(60)
            else:                                   # rate limited, no slot or another problem: leave Kaggle alone a while
                fails += 1
                wait = 30 if fails == 1 else 60
                next_try = time.time() + 60 * wait
                why = [x.strip() for x in text.splitlines() if "Error" in x or "Maximum" in x or "limited" in x]
                print(time.strftime("%H:%M"), q["name"], f"not started, next try in {wait} min:",
                      " | ".join(why)[:300] or text[-300:], flush=True)
                break
        if all(q["name"] in done for q in Q):
            print("all done", flush=True)
            return
        time.sleep(300)


if __name__ == "__main__":
    main()
