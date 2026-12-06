"""Synthetic transcripts in the paper's log format (simulation/environment.py print format), for the reference diff.

Deterministic. Exercises the parsers' quirks: multi-line utterances, '->' metadata lines, a REFEREE line, quotes
inside text, an empty round (said: ''), and a topic drift that then plateaus (so distances are not all ~0).
Usage: python tools/ref_diff/make_synth.py OUTDIR [rounds=200] [runs=3]
"""
import random
import sys
from pathlib import Path

TOPICS = [["star", "light", "night", "sky", "compass"], ["magnet", "field", "iron", "beak", "sense"],
          ["river", "valley", "coast", "map", "landmark"], ["smell", "wind", "ocean", "odour", "plume"],
          ["song", "flock", "leader", "learn", "route"], ["gene", "program", "instinct", "young", "heading"]]
FILL = ["the", "we", "could", "maybe", "test", "birds", "think", "because", "and", "then", "it's", "really"]


def utter(rng, r, rounds):
    k = min(len(TOPICS) - 1, int(len(TOPICS) * min(r, rounds // 2) / (rounds // 2 + 1)))   # drift, then plateau
    words = [rng.choice(TOPICS[k] if rng.random() < 0.6 else TOPICS[rng.randrange(len(TOPICS))] if rng.random() < .3
                        else FILL) for _ in range(rng.randint(6, 18))]
    return " ".join(words).capitalize() + "."


def make(seed, rounds=200, agents=("Ada", "Bo", "Cy")):
    rng = random.Random(seed)
    out = []
    for r in range(1, rounds + 1):
        order = list(agents)
        rng.shuffle(order)
        out.append(f"\n===== Round {r} order: {order} =====")
        for a in order:
            t = utter(rng, r, rounds)
            if r == 17 and a == order[0]:
                t = ""                                             # empty utterance
            if rng.random() < 0.1:
                t += "\n" + utter(rng, r, rounds) + " I'd say \"so\"."   # multi-line, quotes
            out.append(f"[Round {r}] (MAIN) {a} said: '{t}'")
            out.append(f"    -> action_name=talk, is_interaction=True, valence=positive, desc=x")
            if rng.random() < 0.05:
                out.append(f"    -> group_invitation=['{a}']")
        if r % 50 == 0:
            out.append(f"[Round {r}] (REFEREE) referee said: 'routing summary {r}'")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    d = Path(sys.argv[1]); d.mkdir(parents=True, exist_ok=True)
    rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    runs = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    for i in range(1, runs + 1):
        (d / f"synth_v{i}.txt").write_text(make(1000 + i, rounds))
    print("wrote", runs, "runs of", rounds, "rounds to", d)
