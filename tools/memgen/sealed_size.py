"""Size of the sealed M1 set for marks (a) and (b) alone (docs/MEMGEN_SEALED_SIZE.md).

Arithmetic only: no transcript text, read log or score of any memory is read. Every number that is not measured is
an ASSUMPTION and is labelled so in the code and the output. Fixed seed, so the output is reproducible:

    python3 tools/memgen/sealed_size.py --out results/memgen/sealed_size/sizes.json

Model for measure (b) (MEMGEN_SPEC.md sections 3, 5, 6). A group has K runs; each run has m planted pairs; each pair
is scored for the n-1 agents other than the fact's speaker, so the group has K*m*(n-1) callbacks. A callback is used
with probability expit(mu + u_run + v_pair + w_agent), u, v, w normal with the SDs of a correlation scenario
(ASSUMED; none is measured). mu is set so that the mean over all callbacks is the group's true used rate p. The group
passes (b) when it has at least 20 callbacks and the pooled used rate is at least 0.50. Groups are independent; the
test passes (b) when all six groups pass.

Model for measure (a) (section 2). Each agent's recency in a run = true mean + run effect (shared by the run's
agents) + agent effect, both normal with ASSUMED SDs. The group passes (a) when every agent in every run is >= 0.90.
"""
from __future__ import annotations

import argparse
import json
import math

import numpy as np

SEED = 20261223
MARK_B, MIN_CALLBACKS, MARK_A = 0.50, 20, 0.90
AGENTS = (2, 3, 5)
LENGTHS = ("short", "long")

# ASSUMED (not measured): SDs on the logit scale of the run, pair and agent effects on whether a callback is used.
SCENARIOS_B = {
    "independent": (0.0, 0.0, 0.0),
    "moderate": (0.5, 1.0, 0.5),
    "strong": (1.0, 1.5, 0.5),
    "extreme": (1.5, 2.0, 0.5),
}
# ASSUMED (not measured): SD of the run effect and of the agent effect on an agent's recency in a run.
SCENARIOS_A = {"small": (0.01, 0.01), "medium": (0.02, 0.02), "large": (0.04, 0.03)}

P_TRUE = (0.30, 0.40, 0.45, 0.50, 0.55, 0.60, 0.70)
RUNS = (2, 3, 4, 6, 8)
PAIRS = (4, 8, 12, 16)
A_TRUE = (0.86, 0.88, 0.89, 0.90, 0.91, 0.92, 0.94, 0.96)

# MEASURED: records per round of the four development-round-6 runs (3 agents; record counts of
# results/dev_round_6/runs/*/transcript.jsonl / 200 rounds): R_s0 627, R_s1 688, D2g_s0 691, D2g_s1 934 records.
DEV6_RECORDS_PER_ROUND_3AG = (627 / 200, 688 / 200, 691 / 200, 934 / 200)
# MEASURED (MEMGEN_SPEC.md s11, dev6 chat_stats.json): DeepSeek calls per 3-agent 200-round run.
CALLS_3AG_200 = (1254, 1868)
# MEASURED (MEMGEN_SPEC.md s11, A3 file times, authoring 4-CPU host): replay minutes per 3-agent 200-round run.
REPLAY_MIN_3AG_200 = {"off": (4, 8), "on": (25, 40)}
# ASSUMED (MEMGEN_SPEC.md s11; no latency was measured): seconds per sequential call.
SEC_PER_CALL = (3, 10)
GAP_RECORDS = 80  # MEMGEN_SPEC.md s7: at least 80 records between fact and callback.
FIRST_ROUND, LAST_CALLBACK_ROUND = 40, 190  # s7: pairs spread over rounds 40-190.
MIN_FACT_SPACING = 5  # a choice of this document, not a spec rule: facts at least 5 rounds apart.


def expit(x):
    return 1.0 / (1.0 + np.exp(-x))


def mu_for(p, total_sd):
    """Logit-scale intercept so that E[expit(mu + total_sd * Z)] = p (Gauss-Hermite, bisection)."""
    if total_sd == 0:
        return math.log(p / (1 - p))
    x, w = np.polynomial.hermite_e.hermegauss(80)
    w = w / w.sum()
    lo, hi = -20.0, 20.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if float((w * expit(mid + total_sd * x)).sum()) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def group_pass_b(rng, n, k, m, p, sds, reps):
    """P(group passes (b)) by simulation, and the group's number of callbacks."""
    sr, sp, sa = sds
    mu = mu_for(p, math.sqrt(sr * sr + sp * sp + sa * sa))
    shape = (reps, k, m, n - 1)
    eta = (mu + rng.normal(0, sr, (reps, k, 1, 1)) + rng.normal(0, sp, (reps, k, m, 1))
           + rng.normal(0, sa, shape))
    used = (rng.random(shape) < expit(eta)).sum(axis=(1, 2, 3))
    total = k * m * (n - 1)
    if total < MIN_CALLBACKS:
        return 0.0, total
    return float((2 * used >= total).mean()), total


def latent_icc(sds):
    """Share of latent variance that callbacks of one run (or one pair) have in common (logistic residual pi^2/3)."""
    sr, sp, sa = sds
    tot = sr * sr + sp * sp + sa * sa + math.pi ** 2 / 3
    return {"same_run": round(sr * sr / tot, 3), "same_pair": round((sr * sr + sp * sp) / tot, 3)}


def part_b(rng, reps):
    out = {}
    for sname, sds in SCENARIOS_B.items():
        rows = []
        for n in AGENTS:
            for k in RUNS:
                for m in PAIRS:
                    for p in P_TRUE:
                        pp, total = group_pass_b(rng, n, k, m, p, sds, reps)
                        rows.append({"agents": n, "runs": k, "pairs_per_run": m, "callbacks": total,
                                     "p_true": p, "p_group_pass": round(pp, 4)})
        out[sname] = {"sds_logit_run_pair_agent": sds, "latent_icc": latent_icc(sds), "rows": rows}
    return out


def lookup(rows, n, k, m, p):
    for r in rows:
        if (r["agents"], r["runs"], r["pairs_per_run"], r["p_true"]) == (n, k, m, p):
            return r["p_group_pass"]
    raise KeyError((n, k, m, p))


def whole_test_b(b):
    """Whole test on (b): (1) all six groups at the same true rate; (2) one group at a low rate, the other five at
    0.70 (the worst case over which group is the low one)."""
    out = {}
    for sname, s in b.items():
        rows = s["rows"]
        res = []
        for k in RUNS:
            for m in PAIRS:
                same = {str(p): round(math.prod(lookup(rows, n, k, m, p) ** 2 for n in AGENTS), 4) for p in P_TRUE}
                one_low = {}
                for pl in (0.30, 0.40, 0.45):
                    worst = 0.0
                    for nl in AGENTS:
                        pr = lookup(rows, nl, k, m, pl) * lookup(rows, nl, k, m, 0.70)
                        pr *= math.prod(lookup(rows, n, k, m, 0.70) ** 2 for n in AGENTS if n != nl)
                        worst = max(worst, pr)
                    one_low[str(pl)] = round(worst, 4)
                res.append({"runs": k, "pairs_per_run": m, "all_groups_at_p": same,
                            "one_group_low_others_0.70": one_low})
        out[sname] = res
    return out


def part_a(rng, reps):
    out = {}
    for sname, (sr, sa) in SCENARIOS_A.items():
        rows = []
        for k in RUNS:
            for mu in A_TRUE:
                per_n = {}
                for n in AGENTS:
                    x = mu + rng.normal(0, sr, (reps, k, 1)) + rng.normal(0, sa, (reps, k, n))
                    per_n[n] = float((x >= MARK_A).all(axis=(1, 2)).mean())
                test = math.prod(per_n[n] ** 2 for n in AGENTS)
                rows.append({"runs": k, "true_mean_recency": mu,
                             "p_group_pass": {str(n): round(per_n[n], 4) for n in AGENTS},
                             "p_test_pass_all_six": round(test, 4)})
        out[sname] = {"sd_run_agent": (sr, sa), "rows": rows}
    return out


def length_plan():
    """Rounds needed for the >= 80-record gap, per group, and what a run of a given length leaves for the pairs."""
    per_agent = [x / 3 for x in DEV6_RECORDS_PER_ROUND_3AG]
    lo, hi = min(per_agent), max(per_agent)
    out = {"assumption": "ASSUMED: records per round scale with the number of agents (per agent %.2f-%.2f, measured "
                         "with 3 agents on dev6); worst case 1 record per agent per round" % (lo, hi), "groups": {}}
    for n in AGENTS:
        rpr = {"worst": n * 1.0, "dev6_low": n * lo, "dev6_high": n * hi}
        gap = {key: math.ceil(GAP_RECORDS / v) for key, v in rpr.items()}
        first_a_read = {key: math.ceil(60 / v) for key, v in rpr.items()}
        lens = {}
        for rounds in (100, 150, 200):
            last_cb = min(LAST_CALLBACK_ROUND, rounds - 10)
            span = last_cb - gap["worst"] - FIRST_ROUND  # rounds available for the facts
            lens[str(rounds)] = {
                "last_callback_round": last_cb,
                "fact_rounds_available": max(0, span + 1),
                "max_pairs_facts_5_rounds_apart": span // MIN_FACT_SPACING + 1 if span >= 0 else 0,
                "a_reads_per_agent_dev6_low": max(0, rounds - first_a_read["dev6_low"]),
                "heard_at_end_dev6_low_high": (round(rounds * rpr["dev6_low"]), round(rounds * rpr["dev6_high"])),
            }
        out["groups"][str(n)] = {"records_per_round": {k: round(v, 2) for k, v in rpr.items()},
                                 "rounds_for_80_records": gap,
                                 "first_round_with_60_heard": first_a_read, "by_run_length": lens}
    return out


def cost(runs_per_group, rounds=200):
    """Generation calls and hours for the sealed set (ASSUMED: calls scale with agents x rounds; 3-10 s a call)."""
    eq = len(LENGTHS) * runs_per_group * sum(AGENTS) / 3 * rounds / 200  # 3-agent 200-round run-equivalents
    calls = tuple(round(eq * c) for c in CALLS_3AG_200)
    hours = (round(calls[0] * SEC_PER_CALL[0] / 3600, 1), round(calls[1] * SEC_PER_CALL[1] / 3600, 1))
    rep = {f: (round(eq * a / 60, 1), round(eq * b / 60, 1)) for f, (a, b) in REPLAY_MIN_3AG_200.items()}
    return {"runs_per_group": runs_per_group, "rounds": rounds, "runs": len(LENGTHS) * 3 * runs_per_group,
            "three_agent_200_round_equivalents": round(eq, 2), "calls": calls,
            "sequential_hours_at_assumed_3_to_10_s_per_call": hours,
            "replay_core_hours_per_memory_version": rep}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=20000)
    ap.add_argument("--out", default="results/memgen/sealed_size/sizes.json")
    a = ap.parse_args()
    rng = np.random.default_rng(SEED)
    b = part_b(rng, a.reps)
    res = {
        "seed": SEED, "reps": a.reps, "numpy": np.__version__,
        "assumed_not_measured": ["SCENARIOS_B (correlation of callbacks within a run and within a pair)",
                                 "SCENARIOS_A (run-to-run and agent-to-agent spread of recency)",
                                 "groups independent of each other", "same model for short and long groups",
                                 "records per round proportional to agents (2 and 5 agents)",
                                 "calls proportional to agents x rounds (2 and 5 agents)", "3-10 s per call"],
        "b": b, "b_whole_test": whole_test_b(b), "a": part_a(rng, a.reps), "length": length_plan(),
        "cost": [cost(k) for k in RUNS],
    }
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
