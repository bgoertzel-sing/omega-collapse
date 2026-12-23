"""Known-answer canary: invented 12-round dialogues (3 and 5 agents) through the real memory and read_memory.py's exact path.

Same environment as read_memory.py. Usage: python -m tools.sensor_check.canary SCRATCH_DIR   (exits non-zero on a miss)
"""
import json
import random
import sys
from pathlib import Path

from omega_harness.drive import KIND_IDS

from . import read_memory as m
from . import run as r
from .rows import rows_for
from .sensors import CANDIDATES

WORDS = [a + b for a in ("lantern", "copper", "meadow", "harbor", "violin", "saddle", "pepper", "glacier")
         for b in ("wood", "field", "stone", "light", "song", "gate")]
KINDS, AGENTS, ROUNDS = sorted(KIND_IDS), ("ANN", "BOB", "CAT"), 12


def write(d):
    rng, n = random.Random(5), 0
    with open(d / "transcript.jsonl", "w") as t, open(d / "controller_log.jsonl", "w") as c:
        for rnd in range(1, ROUNDS + 1):
            for a in AGENTS:
                text = "The " + " ".join(rng.sample(WORDS, 9)) + " matter here."
                if n % 3 == 1:      # quotes, backslashes and a line break early on: the memory stores the first two escaped
                    text = f'On "{rng.choice(WORDS)} {rng.choice(WORDS)}" and C:\\{rng.choice(WORDS)}\\new,\nI say: ' + text
                if n % 4 == 0:
                    text += f" Why does the {rng.choice(WORDS)} fail so often?"
                move = {"kind": rng.choice(KINDS), "task": f'Say something about "{rng.choice(WORDS)}"', "hide_current_round": True}
                t.write(json.dumps({"round": rnd, "turn": n, "speaker": a, "text": text, "move": move}) + "\n")
                c.write(json.dumps({"event": "move", "round": rnd, "agent": a,
                                    "admissible": [KIND_IDS[k] for k in KINDS]}) + "\n")
                n += 1


def check(d, agents):
    global AGENTS
    AGENTS = agents
    d.mkdir(parents=True, exist_ok=True)
    write(d)
    m.ROUNDS = ROUNDS
    m.main(str(d), str(d / "reads.json"))
    data = r.load(d / "reads.json")
    reads, recs = data["reads"], [json.loads(x) for x in (d / "transcript.jsonl").open()]
    from wmtm.recall_bridge import RecallBridge      # importable once read_memory has run
    words = [frozenset(RecallBridge._tokenize(x["text"])) for x in recs]
    print("coverage", data["coverage"])
    ok = {"one read per turn": len(reads) == ROUNDS * len(AGENTS),
          "first reads are empty": all(not x["items"] for x in reads[:len(AGENTS)]),
          "nothing from the current round": all(i.rnd < x["round"] for x in reads for i in x["items"]),
          "each read holds the agent's own turn of the round before": all(
              any(i.rnd == x["round"] - 1 and i.speaker == x["agent"] for i in x["items"]) for x in reads if x["round"] > 1),
          "each read holds the whole round before": all(
              {i.speaker for i in x["items"] if i.rnd == x["round"] - 1} == set(AGENTS) for x in reads if x["round"] > 1),
          "every resident item is a turn, a bare copy or a task prompt": data["coverage"]["unmapped_share"] == 0,
          "quoted turns are read": len({i.turn for x in reads for i in x["items"] if i.turn % 3 == 1}) >= 8,
          "items hold the turn's own words": all(i.toks == words[i.turn] for x in reads for i in x["items"]),
          "memory fills": len(reads[-1]["items"]) >= 20,
          "open items found": any(i.is_open for i in reads[-1]["items"]),
          "open items are the right ones": all(i.is_open == (i.turn % 4 == 0) for x in reads for i in x["items"])}
    for need, c in CANDIDATES.items():
        for name in c:
            v = [x["after"] for x in rows_for("canary", reads, need, name, 2)][6:]
            ok[f"{name} is graded"] = len({round(x, 3) for x in v}) >= 10
    for k, v in ok.items():
        print("ok  " if v else "MISS", k)
    if not all(ok.values()):
        raise SystemExit("canary failed")


def main(scratch):
    for agents in (("ANN", "BOB", "CAT"), ("ANN", "BOB", "CAT", "DAN", "EVE")):
        print(len(agents), "agents")
        check(Path(scratch) / f"agents{len(agents)}", agents)


if __name__ == "__main__":
    main(sys.argv[1])
