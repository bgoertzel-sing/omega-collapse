"""F1 end to end on an invented dialogue of made-up words: real sensors, twin, tuning rule and verdict."""
import random

from tools.sensor_check import judge as j
from tools.sensor_check.rows import rows_for
from tools.sensor_check.sensors import CANDIDATES, GRID, Item

KINDS = ["DevelopNeglected", "ConnectClusters", "Predict", "Objection", "ReviveStale", "FarRecall"]
WORDS = [f"w{i}" for i in range(300)]


def dialogue(run, obey=True, rounds=50, agents="ABC", n=14, keep=18, longer=None):
    """Invented reads. longer: a move that only doubles the message length. If obey, each move shapes the words as its task asks; otherwise words ignore the move."""
    rng, items, reads, turn, hot, fresh = random.Random(f"d{run}{obey}"), [], [], 0, {}, 0
    for r in range(rounds):
        for a in agents:
            kind = rng.choice(KINDS)
            reads.append({"agent": a, "round": r, "kind": kind, "allowed": KINDS, "items": [i for i in items if i.rnd < r][-keep:]})
            mem, words = reads[-1]["items"], set(rng.sample(WORDS[:60], 2 * n if kind == longer else n))
            if obey and mem:
                h = [w for (q, b), w in hot.items() if q == r - 1 and b != a]
                if h:                                        # others take up last round's prediction
                    words = set(rng.sample(sorted(h[0]), n - 4)) | set(rng.sample(WORDS[:60], 4))
                if kind == "DevelopNeglected":
                    words = {f"new{fresh + i}" for i in range(n)}; fresh += n
                elif kind == "ConnectClusters" and len(mem) > 1:
                    x, y = rng.sample(mem, 2)
                    words = set(x.toks) | set(y.toks)
                elif kind == "ReviveStale" and any(i.is_open for i in mem):
                    words = set().union(*(i.toks for i in mem if i.is_open and i.speaker != a)) or words
                if kind == "Predict":
                    hot[r, a] = frozenset(words)
            items.append(Item(f"{turn}", a, r, turn, rng.random(), frozenset(words), kind == "Objection"))
            turn += 1
    return reads


def tune(obey, runs=3):
    D = {f"p{k}": dialogue(f"p{k}", obey) for k in range(runs)}
    return {n: j.select([(c, h, [x for r, d in D.items() for x in rows_for(r, d, n, c, h)])
                         for c in CANDIDATES[n] for h in GRID["half"]], n) for n in j.NEEDS}


def judged(chosen, obey):
    D = {f"t{k}": dialogue(f"t{k}", obey) for k in range(j.RUNS)}
    return j.judge([x for n, c in chosen.items() if c for r, d in D.items()
                    for x in rows_for(r, d, n, c["candidate"], c["half"])], chosen)


def test_end_to_end_verdicts():
    chosen = tune(True)
    good, blind = judged(chosen, True), judged(chosen, False)
    for n in j.NEEDS:
        g = good["needs"][n]
        print(n, chosen[n], g["pass"], g.get("spread", {}).get("share_of_runs_ok"),
              {k: round(g["response"][k]["mean"], 3) for k in ("own", "gap", "net")} if "response" in g else g)
    print(good["verdict"], blind["verdict"])
    assert good["verdict"] in ("yes", "partly")
    assert blind["verdict"] == "no"


def test_a_move_that_only_makes_messages_longer_passes_no_candidate():
    """The words ignore the move; only the length of the intended move's messages differs."""
    for n in j.NEEDS:
        D = {f"l{k}": dialogue(f"l{k}", False, longer=j.OWN[n]) for k in range(j.RUNS)}
        for c in CANDIDATES[n]:
            r = j.response([x for run, d in D.items() for x in rows_for(run, d, n, c, 1)], n)
            print(n, c, {k: (round(r[k]["mean"], 3), round(r[k]["t"], 1)) for k in ("own", "gap", "net")})
            assert not r["pass"], (n, c)
