"""Chance that the F1 response marks pass (docs/SENSOR_CHECK_PLAN.md, section 5). Fixed seed; reads no run data.

It applies judge.py's own marks (SIZE, ALPHA, own / gap / net) to simulated run means. The spread marks are taken as met.
ASSUMED, not measured for the new sensors:
- SD of a need change per turn and moves per kind: G1b's published R-run figures (3 agents, 200 rounds), for other
  sensors; uptake's SD is raised by sqrt(2) because its change spans two own turns; moves scale with the number of agents (2, 3, 5 in equal parts).
- alike: factor by which likeness between turns of one run widens the variance.
- tau: SD of the true effect from run to run. The twin has the same noise as the sensor, independent of it, no effect.
- comparison moves: all turns with another kind count. judge.py compares only turns where the intended move was allowed
  too, so the real number is lower; "fewer comparison turns" shows the result with a half and a quarter of them.
- normal errors; needs independent of each other.
Usage: python -m tools.sensor_check.power > tools/sensor_check/power.json
"""
import json

import numpy as np

from .judge import LEFT_OUT, NEEDS, OWN, SIZE, t_crit

SD = {"novelty": .2674, "relatedness": .2868, "uptake": .1382 * 2 ** .5, "closure": .262}
N = {"DevelopNeglected": 105, "ConnectClusters": 102, "Predict": 104, "Objection": 107.5, "ReviveStale": 66, "FarRecall": 114.5}
SIMS, SEED = 20000, 20261223


def sim(own, other, runs, alike, tau, twin_own=0.0, share=1.0):
    """Mean fall after the intended move (own) and after the others (other); twin_own: the part of own - other that the
    twin shows too; share: part of the other moves that can be compared. Returns the pass rate per need and for all four."""
    rng = np.random.default_rng(SEED)
    ag, crit = np.resize([2, 3, 5], runs) / 3, t_crit(runs - 1)
    every, out = np.ones(SIMS, bool), {}
    for need in NEEDS:
        nb = sum(v for k, v in N.items() if k != OWN[need] and k not in LEFT_OUT.get(need, ())) * share
        noise = lambda n: rng.normal(size=(SIMS, runs)) * SD[need] * np.sqrt(alike / (n * ag))
        a = -own + rng.normal(size=(SIMS, runs)) * tau + noise(N[OWN[need]])
        gap = a - (-other + noise(nb))
        net = gap - (-twin_own + noise(N[OWN[need]]) - noise(nb))
        ok = np.ones(SIMS, bool)
        for v in (a, gap, net):
            m = v.mean(1)
            ok &= (m <= -SIZE) & (m / (v.std(1, ddof=1) / np.sqrt(runs)) <= -crit)
        out[need] = round(float(ok.mean()), 4)
        every &= ok
    out["all four"] = round(float(every.mean()), 4)
    return out


def main():
    R = (6, 12, 18, 24)
    real = {f"effect {e}, alike {d}, tau {t}": {r: sim(e, 0, r, d, t) for r in R}
            for e in (.05, .075, .10, .15) for d, t in ((1.5, .02), (3, .05))}
    none = {"no effect": (0, 0, 0), "every move lowers by 0.10": (.10, .10, 0),
            "effect 0.02, too small to matter": (.02, 0, 0), "effect 0.10, all of it in the twin": (.10, 0, .10)}
    fewer = {f"effect 0.1, alike 3, tau 0.05, share {s}": {r: sim(.10, 0, r, 3, .05, share=s) for r in R} for s in (.5, .25)}
    print(json.dumps({"sims": SIMS, "seed": SEED, "real": real, "fewer comparison turns": fewer, "not real (alike 3, tau 0.05)":
                      {k: {r: sim(a, b, r, 3, .05, w) for r in R} for k, (a, b, w) in none.items()}}, indent=1))


if __name__ == "__main__":
    main()
