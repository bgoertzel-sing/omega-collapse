"""Memory check of docs/DIRECT_TEST_PLAN.md section 8, for one R or D2g run. Reads no score.

usage: python -m tools.direct_test.memcheck RUN_DIR [--rounds 200]     exit 0 pass, 1 fail

For every agent: (a) WMTM itself resolved wm_turnover on (flags.json provider_flags.wmtm_effective, written from
wmtm.runtime_config.resolve); (b) of the items held at the end (_wmtm_state.json), at least MIN_LATE come from messages
after round 100 and at least MIN_LAST from the last 10 rounds. Anything missing or unreadable is a failure.
The two minimums are for 200 rounds; a mock trial with another number of rounds is checked for the rest only.
"""
import argparse
import glob
import json
import os
import re
import sys

LATE_AFTER, MIN_LATE = 100, 25          # what they separate in four mock runs: plan section 8
LAST_ROUNDS, MIN_LAST = 10, 10
AGENTS = 3
ROUNDS = 200
ROUND = re.compile(r"\[round (\d+)\]")


def held_rounds(state_file):
    """The message round of each held item; None for an item that names no round."""
    with open(state_file, encoding="utf-8") as f:
        items = json.load(f)["store"]["items"]
    items = items.values() if isinstance(items, dict) else items
    found = [ROUND.search(it["content"]) for it in items]
    return [int(m.group(1)) if m else None for m in found]


def check(run_dir, rounds=ROUNDS, agents=AGENTS):
    bad, rows = [], {}
    try:
        with open(os.path.join(run_dir, "flags.json"), encoding="utf-8") as f:
            eff = (json.load(f).get("provider_flags") or {}).get("wmtm_effective") or {}
    except (OSError, ValueError) as e:
        eff = {}
        bad.append(f"flags.json: {type(e).__name__}")
    states = {p.split(os.sep)[-3]: p
              for p in glob.glob(os.path.join(run_dir, "*", "agents", "*", "wmtm", "_wmtm_state.json"))}
    names = sorted(set(eff) | set(states))
    if len(names) != agents:
        bad.append(f"{len(names)} agents found, expected {agents}")
    for a in names:
        on = (eff.get(a) or {}).get("wm_turnover")
        if on is not True:
            bad.append(f"{a}: wm_turnover is {on!r}")
        try:
            rs = held_rounds(states[a])
        except (KeyError, OSError, ValueError, TypeError, AttributeError) as e:
            bad.append(f"{a}: no readable memory state ({type(e).__name__})")
            continue
        late = sum(r is not None and r > LATE_AFTER for r in rs)
        last = sum(r is not None and r > rounds - LAST_ROUNDS for r in rs)
        rows[a] = {"wm_turnover": on, "held": len(rs), "after_round_100": late, "last_10_rounds": last}
        if rounds != ROUNDS:
            continue
        if late < MIN_LATE:
            bad.append(f"{a}: {late} held items from after round {LATE_AFTER}, needs {MIN_LATE}")
        if last < MIN_LAST:
            bad.append(f"{a}: {last} held items from the last {LAST_ROUNDS} rounds, needs {MIN_LAST}")
    return {"ok": not bad, "bad": bad, "agents": rows}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--rounds", type=int, default=ROUNDS)
    a = ap.parse_args(argv)
    r = check(a.run_dir, a.rounds)
    print(json.dumps({"check": "memory", **r}))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
