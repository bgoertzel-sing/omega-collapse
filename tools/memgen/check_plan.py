"""Check a plan file before generation (docs/MEMGEN_SPEC.md section 7; rules in tools/memgen/plan.py): code word
placement (inside the head WMTM shows), one-sentence facts, no shared content word between a fact and its callback,
gaps of at least 80 records, rounds in range and spread over them. Prints no fact, callback or topic text: only pair
numbers and the rule, so it can run on a sealed plan.

usage: python tools/memgen/check_plan.py PLAN.json --agents N [--rounds 200] [--lo 40] [--hi 190]
exit 0 = accepted ("OK: K pairs ..."), 1 = refused (one line per problem).
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.memgen import plan as P  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--agents", type=int, required=True)
    ap.add_argument("--rounds", type=int, default=200)
    ap.add_argument("--lo", type=int, default=P.LO)
    ap.add_argument("--hi", type=int, default=P.HI)
    a = ap.parse_args(argv)
    try:
        plan = P.load(a.plan)
    except (OSError, ValueError) as e:
        print(f"REFUSED: cannot read the plan as JSON ({type(e).__name__})")
        return 1
    probs = P.check(plan, a.agents, lo=a.lo, hi=a.hi, rounds=a.rounds)
    if probs:
        print(f"REFUSED: {len(probs)} problem(s)")
        for p in probs:
            print("  " + p)
        return 1
    gaps = [(p["r_c"] - p["r_i"]) * a.agents for p in plan["pairs"]]
    print(f"OK: {len(plan['pairs'])} pairs, {a.agents} agents, rounds {a.lo}-{a.hi}, "
          f"least guaranteed records between fact and callback {min(gaps)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
