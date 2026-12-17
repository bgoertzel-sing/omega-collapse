"""Peg state of a mock D2 run from its text-free decisions.jsonl (sensor-fix review 1).

usage: python -m tools.sensor_replay.mock_pegs DECISIONS_JSONL
Per need: share of observations with level_before > .9, and the longest stretch of consecutive rounds in which
(a) every observation of the round is > .9 ("all") and (b) at least one is ("any"). Limit in the order: 30 rounds.
"""
import json, sys

NEEDS = ("novelty", "coherence", "uptake", "closure")


def longest(flags):
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return best


def pegs(path, hi=0.9):
    obs = [o for o in map(json.loads, open(path)) if o.get("event") == "observe"]
    rounds = sorted({o["round"] for o in obs})
    out = {}
    for i, n in enumerate(NEEDS):
        by = {r: [o["level_before"][i] > hi for o in obs if o["round"] == r] for r in rounds}
        out[n] = {"share_obs_gt_hi": sum(o["level_before"][i] > hi for o in obs) / len(obs),
                  "longest_rounds_all": longest([all(by[r]) for r in rounds]),
                  "longest_rounds_any": longest([any(by[r]) for r in rounds])}
    return {"observations": len(obs), "rounds": len(rounds), "hi": hi, "needs": out}


if __name__ == "__main__":
    print(json.dumps(pegs(sys.argv[1]), indent=1))
