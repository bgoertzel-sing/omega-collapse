"""Row 2 chances for the final G1 gate draft. Reads no run data and uses no G1b mean.
Inputs: SD and count per kind, G1b R runs (3 agents, 200 rounds, 2 runs). FarRecall's SD on Coverage is unknown and
was not computed, so three assumed values are used. Normal approximation; kinds independent; DEFF widens the
variance for correlated moves in one run. Kind pass = mean change <= -2 SE."""
import json, math
from itertools import product
SD = {"DevelopNeglected": .2674, "ConnectClusters": .2868, "Predict": .1382, "Objection": .2255, "ReviveStale": .262}
N = {"DevelopNeglected": 210, "ConnectClusters": 204, "Predict": 208, "Objection": 215, "ReviveStale": 132, "FarRecall": 229}
KINDS = list(N)
phi = lambda z: .5 * math.erfc(-z / math.sqrt(2))


def p_kind(k, eff, runs, deff, fr_sd):
    sd = SD.get(k, fr_sd)
    return phi(eff / (sd * math.sqrt(deff / (N[k] / 2 * runs))) - 2)


def rules(p):
    """p: pass chance per kind -> chance that each candidate rule passes (exact enumeration)."""
    r = {f"at least {m} of 6": 0. for m in range(1, 7)}
    r.update({"each of 4 engine needs": 0., "3 of 4 engine needs": 0., "each of 5 needs": 0.})
    for bits in product((0, 1), repeat=6):
        w = math.prod(p[k] if b else 1 - p[k] for k, b in zip(KINDS, bits))
        dn, cc, pr, ob, rs, fr = bits
        need4 = dn + cc + pr + (ob or rs)
        for m in range(1, 7):
            r[f"at least {m} of 6"] += w * (sum(bits) >= m)
        r["each of 4 engine needs"] += w * (need4 == 4)
        r["3 of 4 engine needs"] += w * (need4 >= 3)
        r["each of 5 needs"] += w * (need4 + fr == 5)
    return {k: round(v, 7) for k, v in r.items()}


out = {"luck, no effect at all": rules({k: phi(-2) for k in KINDS})}
out["luck, every move lowers every need by 0.05 (memory ignores the move kind), 4 runs, deff 1.5"] = rules(
    {k: p_kind(k, .05, 4, 1.5, .2) for k in KINDS})
out["real"] = {f"effect {e}, runs {r}, deff {d}": rules({k: p_kind(k, e, r, d, .2) for k in KINDS})
               for e in (.03, .05, .10, .15) for r in (2, 4, 6, 8, 10, 12) for d in (1, 1.5, 2)}
out["real, FarRecall SD on Coverage"] = {f"SD {s}, effect .05, runs 6, deff 1.5": rules(
    {k: p_kind(k, .05, 6, 1.5, s) for k in KINDS}) for s in (.1, .2, .3)}
out["real, two kinds have no effect (Objection, FarRecall), effect .05 else, runs 8, deff 1.5"] = rules(
    {k: phi(-2) if k in ("Objection", "FarRecall") else p_kind(k, .05, 8, 1.5, .2) for k in KINDS})
out["per kind, effect .05, runs 8, deff 1.5"] = {k: round(p_kind(k, .05, 8, 1.5, .2), 4) for k in KINDS}
print(json.dumps(out, indent=1))
