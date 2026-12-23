"""Row 2 power for the G1 gate (order item 6), from the SDs in wmtm tools/g1b_results.json ONLY.
Reads n and se per kind (row2.by_kind_R); SD = se * sqrt(n). Means and pass flags are never read.
Row 2 passes a kind when its mean change <= -2*SE. If the true change is -d*SD (d = standardized effect), with n deltas
the pass probability is Phi(d*sqrt(n) - 2) (normal approximation). Usage: g1_row2_power.py G1B_RESULTS.json"""
import json
import math
import sys

D = (0.2, 0.3, 0.5)


def phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def z_of(p):
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if phi(mid) < p else (lo, mid)
    return lo


def n_for(d, power=0.8):
    return math.ceil(((2 + z_of(power)) / d) ** 2)


def main(p):
    g = json.load(open(p))["row2"]["by_kind_R"]
    kinds = {k: {"n": v["n"], "sd": round(v["se"] * math.sqrt(v["n"]), 4)} for k, v in sorted(g.items())}
    out = {"kinds": kinds, "effects": {}}
    for d in D:
        need = n_for(d)
        at_n = {k: round(phi(d * math.sqrt(v["n"]) - 2), 3) for k, v in kinds.items()}
        out["effects"][str(d)] = {"n_deltas_per_kind_for_80pct": need, "p_pass_each_kind_at_g1b_n": at_n,
                                  "p_pass_all6_at_g1b_n": round(math.prod(at_n.values()), 4),
                                  "p_pass_all6_at_80pct_each": round(0.8 ** 6, 4),
                                  "n_per_kind_for_80pct_all6": n_for(d, 0.8 ** (1 / 6))}
    # R runs needed: g1b pooled 2 R runs (R_s0, R_s1: 200 rounds, 3 agents; reports/g1b_result.md:28), one delta per
    # main turn (n_deltas_R = 1198 ~ 2 x 600). Assumption: each kind keeps its share of main turns with 2 or 5 agents.
    total = sum(v["n"] for v in kinds.values())
    share = {k: v["n"] / total for k, v in kinds.items()}
    rarest = min(share, key=share.get)
    out["kind_share_of_turns"] = {k: round(s, 4) for k, s in share.items()}
    out["r_runs_200_rounds"] = {}
    for d in D:
        for lab, need in (("80pct_each_kind", n_for(d)), ("80pct_all6", n_for(d, 0.8 ** (1 / 6)))):
            out["r_runs_200_rounds"][f"d={d} {lab}"] = {
                f"{a}_agents": math.ceil(need / (share[rarest] * 200 * a)) for a in (2, 3, 5)}
    out["rarest_kind"] = rarest
    json.dump(out, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main(sys.argv[1])
