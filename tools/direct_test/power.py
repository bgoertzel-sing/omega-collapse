"""Chance that the direct test passes, by simulation (docs/DIRECT_TEST_PLAN.md). No run data is read.

Each arm's per-run primary scores are drawn as normal(mean, sd), independent, same sd in both arms. For a true
difference d and n runs per arm, four events are counted:
  mean>=.03  the difference of the two arm means is at least 0.03 (the margin)
  above 0    one-sided pooled t test of difference > 0, p < 0.05
  above .03  one-sided pooled t test of difference > 0.03, p < 0.05
  pass       mean>=.03 and above 0 together: the plan's rule
usage (repository root): python -m tools.direct_test.power [--draws 200000] [--seed 20261226]
"""
import argparse

import numpy as np

from omega_collapse.metrics.stats import t_two_sided_p

MARGIN, ALPHA = 0.03, 0.05
RUNS, DIFFS, SDS = (3, 5, 6, 8, 10), (0.0, 0.02, 0.03, 0.058), (0.01, 0.02, 0.03, 0.04)


def t_crit(df):
    """One-sided critical value at ALPHA, by bisection on the repository's t distribution."""
    lo, hi = 0.0, 50.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_two_sided_p(mid, df) > 2 * ALPHA else (lo, mid)
    return (lo + hi) / 2


def chances(d, sd, n, draws, rng):
    a = rng.normal(d, sd, (draws, n))
    b = rng.normal(0.0, sd, (draws, n))
    diff = a.mean(1) - b.mean(1)
    se = np.sqrt((a.var(1, ddof=1) + b.var(1, ddof=1)) / n)
    crit = t_crit(2 * n - 2)
    return ((diff >= MARGIN).mean(), (diff > crit * se).mean(), (diff - MARGIN > crit * se).mean(),
            ((diff >= MARGIN) & (diff > crit * se)).mean())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=200000)
    ap.add_argument("--seed", type=int, default=20261226)
    o = ap.parse_args()
    print(f"seed {o.seed}, {o.draws} draws, margin {MARGIN}, one-sided alpha {ALPHA}; each cell in %")
    print("| run sd | true diff | " + " | ".join(f"n={n}: mean>=.03 / above 0 / above .03 / pass" for n in RUNS) + " |")
    print("|" + "---|" * (len(RUNS) + 2))
    for i, sd in enumerate(SDS):
        for j, d in enumerate(DIFFS):
            cells = []
            for n in RUNS:
                rng = np.random.default_rng([o.seed, i, j, n])
                cells.append(" / ".join(f"{100 * x:.0f}" for x in chances(d, sd, n, o.draws, rng)))
            print(f"| {sd:.2f} | {d:.3f} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
