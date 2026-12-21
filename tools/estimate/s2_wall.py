"""S2 wall-clock estimate (no API calls). usage: python -m tools.estimate.s2_wall [--runs-per-arm 9] [--json OUT]
Hours per 200-round run (low, high), measured:
  B, P, C: S1 OpenAI runs (results/s1_oa_arms/queue.log, results/s1_seed2/queue.log); C uses Dthin as proxy.
  R, D2: dev rounds 4-6 GNU time Elapsed (DS endpoint, 4 concurrent on vm3); OpenAI wall for R/D2 is unmeasured.
Split per order: vm3 runs B P C R with 2 or 3 concurrent; Tron runs D2 one at a time.
Greedy list scheduling, longest-first; reports the makespan of each machine and the overall total."""
import argparse, heapq, json

HOURS = {"B": (4.3, 5.3), "P": (4.8, 5.8), "C": (8.6, 11.0), "R": (3.9, 7.0), "D2": (3.9, 6.3)}
SPLIT = {"vm3": ["B", "P", "C", "R"], "tron": ["D2"]}


def makespan(durs, lanes):
    h = [0.0] * lanes
    for d in sorted(durs, reverse=True):
        heapq.heapreplace(h, h[0] + d)
    return max(h)


def balanced(k, i, n):
    """Soonest split: Tron always runs D2 and also takes whole-arm C runs moved off vm3 while that lowers the
    overall makespan (C is the longest run, so moving it gains most per run)."""
    best = None
    for moved in range(k + 1):
        vm3 = [HOURS[a][i] for a in ("B", "P", "R") for _ in range(k)] + [HOURS["C"][i]] * (k - moved)
        tron = [HOURS["D2"][i]] * k + [HOURS["C"][i]] * moved
        v, t = makespan(vm3, n), makespan(tron, 1)
        if best is None or max(v, t) < best["total_h"]:
            best = {"c_runs_on_tron": moved, "vm3_h": round(v, 1), "tron_h": round(t, 1), "total_h": round(max(v, t), 1),
                    "total_days": round(max(v, t) / 24, 2)}
    return best


def plan(k=9, vm3_lanes=(2, 3), tron_lanes=1):
    out = {}
    for case, i in (("low", 0), ("high", 1)):
        vm3 = [HOURS[a][i] for a in SPLIT["vm3"] for _ in range(k)]
        tron = [HOURS["D2"][i]] * k
        for n in vm3_lanes:
            v, t = makespan(vm3, n), makespan(tron, tron_lanes)
            out[f"{case}_vm3x{n}"] = {"vm3_h": round(v, 1), "tron_h": round(t, 1), "total_h": round(max(v, t), 1),
                                     "total_days": round(max(v, t) / 24, 2)}
    for case, i in (("low", 0), ("high", 1)):
        for n in vm3_lanes:
            out[f"{case}_balanced_vm3x{n}"] = balanced(k, i, n)
    return {"hours_per_run": HOURS, "split": SPLIT, "runs_per_arm": k, "plans": out}


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--runs-per-arm", type=int, default=9)
    ap.add_argument("--json", default=None); a = ap.parse_args(argv)
    r = plan(a.runs_per_arm); print(json.dumps(r["plans"], indent=1))
    if a.json:
        json.dump(r, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
