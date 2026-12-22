"""The recommended row 2 rule with the contrast condition. Reads no run data and uses no G1b mean.
A kind passes when (a) its mean need change is <= -2 SE and (b) it is lower than the mean change of the kinds not
mapped to that need by >= 2 SE of the difference. Rule: each of the 4 engine needs has at least one passing kind.
Design: R sealed runs, one third each with 2, 3 and 5 agents, 200 rounds, equal weight per run.
Assumptions: SDs and counts from G1b R (3 agents); the other kinds have the same SD on that need; kinds independent;
normal approximation; deff widens the variance for correlated moves."""
import json, math
SD = {"DevelopNeglected": .2674, "ConnectClusters": .2868, "Predict": .1382, "Objection": .2255, "ReviveStale": .262}
N = {"DevelopNeglected": 105, "ConnectClusters": 102, "Predict": 104, "Objection": 107.5, "ReviveStale": 66}
TOTAL = 599  # moves per 3-agent run
phi = lambda z: .5 * math.erfc(-z / math.sqrt(2))
AG = (3 / 2 + 1 + 3 / 5) / 3  # mean of 3/agents: equal run weights


def p_kind(k, own, other, runs, deff):
    v = SD[k] ** 2 * deff * AG / runs
    mates = N["Objection"] + N["ReviveStale"] if k in ("Objection", "ReviveStale") else N[k]
    se, so = math.sqrt(v / N[k]), math.sqrt(v / (TOTAL - mates))
    sd = math.hypot(se, so)
    # integrate over the kind's own mean x (in SE units around -own); (a) x <= -2 se, (b) x - y <= -2 sd
    tot, h = 0., .01
    for i in range(-800, 801):
        z = i * h; x = -own + z * se
        if x <= -2 * se:
            tot += math.exp(-z * z / 2) / math.sqrt(2 * math.pi) * h * (1 - phi((x + 2 * sd + other) / so))
    return tot


def rule(own, other, runs, deff, null=()):
    p = {k: p_kind(k, 0 if k in null else own, 0 if k in null else other, runs, deff) for k in SD}
    clo = 1 - (1 - p["Objection"]) * (1 - p["ReviveStale"])
    return round(p["DevelopNeglected"] * p["ConnectClusters"] * p["Predict"] * clo, 7)



def row1_min_effect(kinds):
    """Smallest effect of the mapped kinds (all other kinds 0) that gives eta2 = .10 on their need."""
    n = sum(N[k] for k in kinds); q = n / TOTAL
    sd = math.sqrt(sum(N[k] * SD[k] ** 2 for k in kinds) / n)
    return round(sd * math.sqrt((.1 / .9) / (q * (1 - q))), 3)


def row1_eta2(kinds, e):
    """Expected eta2 on a need when its mapped kinds lower it by e and all other kinds do nothing."""
    n = sum(N[k] for k in kinds); q = n / TOTAL
    v = sum(N[k] * SD[k] ** 2 for k in kinds) / n
    b = q * (1 - q) * e * e
    return round(b / (b + v), 3)


MAP = {"novelty": ["DevelopNeglected"], "relatedness": ["ConnectClusters"], "uptake": ["Predict"],
       "closure": ["Objection", "ReviveStale"]}
out = {"real effect": {f"effect {e}, runs {r}, deff {d}": rule(e, 0, r, d)
                       for e in (.03, .05, .10) for r in (6, 12, 18, 24) for d in (1, 1.5, 2, 3)},
       "no effect": rule(0, 0, 12, 1.5),
       "memory ignores the kind, all needs fall by": {str(e): rule(e, e, 12, 1.5) for e in (.05, .10, .20)},
       "one engine need unregulated (Predict), effect .10 else": rule(.10, 0, 12, 1.5, ("Predict",))}
out["row 1: effect needed for eta2 .10 if only the mapped kinds act"] = {
    "novelty": row1_min_effect(["DevelopNeglected"]), "relatedness": row1_min_effect(["ConnectClusters"]),
    "uptake": row1_min_effect(["Predict"]), "closure": row1_min_effect(["Objection", "ReviveStale"])}
out["row 1: expected eta2 at a given effect"] = {str(e): {n: row1_eta2(k, e) for n, k in MAP.items()}
    for e in (.05, .10, .15, .20, .25)}
print(json.dumps(out, indent=1))
