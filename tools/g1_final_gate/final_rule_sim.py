"""Simulation of the exact row 2 rule in docs/G1_FINAL_GATE_DRAFT.md. Reads no run data and uses no G1b mean.
Unit = the run. Per run and need: own = mean change of a mapped kind; other = mean change of the comparison kinds
(kinds not mapped to the need; for novelty also without FarRecall, because its task text is an earlier memory item,
so by definition it brings back old content; keeping it in could only make DevelopNeglected's comparison easier).
Kind passes: mean(own) <= -2 SE and mean(own - other) <= -2 SE, SE = SD over runs / sqrt(runs).
Need passes: at least one mapped kind passes and no mapped kind has mean(own) >= +2 SE. Row 2: all 4 engine needs.
Inputs: SD and moves per kind from G1b R (3 agents, 200 rounds); moves scale with agents (2, 3, 5 in equal parts).
deff widens the variance for correlated moves. Comparison kinds get the mapped kind's SD (an assumption)."""
import json
import numpy as np
SD = {"DevelopNeglected": .2674, "ConnectClusters": .2868, "Predict": .1382, "Objection": .2255, "ReviveStale": .262}
N = {"DevelopNeglected": 105, "ConnectClusters": 102, "Predict": 104, "Objection": 107.5, "ReviveStale": 66, "FarRecall": 114.5}
MAP = {"novelty": ["DevelopNeglected"], "coherence": ["ConnectClusters"], "uptake": ["Predict"],
       "closure": ["Objection", "ReviveStale"]}
SIMS = 20000


def sim(own, other, runs, deff, zero=(), wrong=()):
    rng = np.random.default_rng(1)
    ag = np.resize([2, 3, 5], runs) / 3
    ok = np.ones(SIMS, bool)
    for need, kinds in MAP.items():
        comp = [k for k in N if k not in kinds and not (need == "novelty" and k == "FarRecall")]
        nc = sum(N[k] for k in comp)
        good, bad = np.zeros(SIMS, bool), np.zeros(SIMS, bool)
        for k in kinds:
            e = 0 if k in zero else (-own if k in wrong else own)
            x = -e + rng.normal(size=(SIMS, runs)) * SD[k] * np.sqrt(deff / (N[k] * ag))
            y = -other + rng.normal(size=(SIMS, runs)) * SD[k] * np.sqrt(deff / (nc * ag))
            t = lambda v: v.mean(1) / (v.std(1, ddof=1) / np.sqrt(runs))
            good |= (t(x) <= -2) & (t(x - y) <= -2)
            bad |= t(x) >= 2
        ok &= good & ~bad
    return round(float(ok.mean()), 4)


R = (6, 12, 18, 24)
out = {"sims": SIMS,
       "real, other kinds do nothing": {f"effect {e}, deff {d}": {r: sim(e, 0, r, d) for r in R}
                                        for e in (.03, .05, .10) for d in (1, 1.5, 2, 3)},
       "real, own -0.15 and other kinds -0.10 (gap .05, near the engine's asserted sizes)":
           {f"deff {d}": {r: sim(.15, .10, r, d) for r in R} for d in (1, 1.5, 2, 3)},
       "luck, no effect": sim(0, 0, 12, 1.5),
       "luck, every kind lowers every need by 0.10": sim(.10, .10, 12, 1.5),
       "Predict does nothing, others 0.10": sim(.10, 0, 12, 1.5, zero=("Predict",)),
       "ReviveStale does nothing, others 0.10": sim(.10, 0, 12, 1.5, zero=("ReviveStale",)),
       "ReviveStale raises closure by 0.10, others 0.10": sim(.10, 0, 12, 1.5, wrong=("ReviveStale",))}
print(json.dumps(out, indent=1))
