"""Acceptance A3: the same mock runs from two checkouts, compared with tools/memgen/same_output.py.

Usage: python -m tools.harness_memory.same_runs BEFORE_REPO AFTER_REPO OUT [--rounds 44] [--agents 2,3,5] [VAR=VAL ...]
VAR=VAL settings go to the AFTER runs only. Runs of 2, 3 and 5 agents, each with and without a plan; the before and
after run of a case go side by side (2 processes) under the same folder name, OUT/before/<case> and OUT/after/<case>.
Both use this file's mock_run.py if the checkout has it, so commit it in both. Exit 1 if a run fails or a file differs.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
for p in (REPO, REPO / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
TOPIC = "organising a research lab's shared data"


def finished(run, code, rounds):
    """True if the run did all its rounds and ended ok with exit code 0."""
    try:
        flags = json.loads((run / "flags.json").read_text(encoding="utf-8"))
        done = json.loads((run / "gate.json").read_text(encoding="utf-8")).get("rounds_done")
    except (OSError, ValueError):
        return False
    return done == rounds and (code, flags.get("status"), flags.get("error")) == (0, "ok", None)


def main(argv=None):
    from memgen_plans import make_plan, write_plan
    from tools.memgen import plan as P
    ap = argparse.ArgumentParser()
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("out")
    ap.add_argument("settings", nargs="*")
    ap.add_argument("--rounds", type=int, default=44)
    ap.add_argument("--agents", default="2,3,5")
    ap.add_argument("--plans-only", action="store_true", help="write and check the plans, start no run")
    a = ap.parse_args(argv)
    out = Path(a.out).resolve()
    lo, hi = 2, a.rounds - 2
    extra = dict(x.split("=", 1) for x in a.settings)
    cases = []
    for n in (int(x) for x in a.agents.split(",")):
        plan = make_plan(n, k=1, lo=2, hi=82)       # as tests/test_memgen_harness.py small_plan
        plan["pairs"][0].update(r_i=lo, r_c=hi)
        bad = P.check(plan, n, lo=lo, hi=hi, rounds=a.rounds)
        if bad:
            print(f"plan for {n} agents refused: {bad}")
            return 1
        out.mkdir(parents=True, exist_ok=True)
        path = write_plan(out / f"plan{n}.json", plan)
        cases += [(f"a{n}", n, []), (f"a{n}_plan", n, ["--plan", path, "--plan-range", f"{lo},{hi}"])]
    if a.plans_only:
        print("plans ok:", ", ".join(c[0] for c in cases))
        return 0
    failed = 0
    for name, n, more in cases:
        procs = []
        for side, repo in (("before", a.before), ("after", a.after)):
            run = out / side / name
            run.parent.mkdir(parents=True, exist_ok=True)
            cmd = [sys.executable, "-m", "tools.harness_memory.mock_run", "--arm", "R", "--seed", "0", "--rounds",
                   str(a.rounds), "--agents", str(n), "--topic", TOPIC, "--length", "short", "--mock", "v2_native",
                   "--mock-memory", "wmtm", "--out", str(run), *more]
            env = {**os.environ, **(extra if side == "after" else {})}
            log = open(out / f"{side}_{name}.log", "wb")
            procs.append(subprocess.Popen(cmd, cwd=repo, env=env, stdout=log, stderr=subprocess.STDOUT))
        rc = [p.wait() for p in procs]
        print(f"== {name}: exit codes before {rc[0]}, after {rc[1]}", flush=True)
        if not all(finished(out / side / name, c, a.rounds) for side, c in zip(("before", "after"), rc)):
            print("   not finished properly, not compared")
            failed += 1
            continue
        failed += subprocess.run([sys.executable, str(REPO / "tools/memgen/same_output.py"),
                                  str(out / "before" / name), str(out / "after" / name)]).returncode != 0
        sys.stdout.flush()
    print(f"{len(cases)} cases, {failed} failed or different")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
