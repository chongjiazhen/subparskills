"""Run the 24-cell matrix. Usage: matrix.py <work-dir> [target...]

Local cells run one at a time (one GPU slot), cloud cells two at a time. A void
cell is retried under a new attempt suffix, at most three attempts. Valid cells
are skipped, so the command can be rerun after an interruption.
"""
import json
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
work = pathlib.Path(sys.argv[1]).resolve()
targets = sys.argv[2:] or ["local", "cloud"]


def cell(target, sc, arm, rep):
    for attempt in "abc":
        name = f"{target}-{sc}-{arm}-{rep}{attempt}"
        state = work / "results" / f"{name}.state.json"
        if not (work / "results" / f"{name}.prompt.txt").exists():
            subprocess.run([sys.executable, str(HERE / "run.py"), str(work), target, sc, arm, rep + attempt])
        if state.exists() and not json.loads(state.read_text(encoding="utf-8"))["void"]:
            return True
    print(f"NOT RUN: {target}-{sc}-{arm}-{rep} void after 3 attempts", flush=True)
    return False


pools = {t: ThreadPoolExecutor(1 if t == "local" else 2) for t in targets}
jobs = [pools[t].submit(cell, t, sc, arm, rep) for rep in "12" for sc in ("c1", "s2", "m1")
        for arm in ("skill", "none") for t in targets]
done = [j.result() for j in jobs]
print(f"MATRIX DONE valid {sum(done)}/{len(done)}", flush=True)
