"""Made-up conversations with known behaviour: one that narrows, one that drifts without narrowing, one that stays varied."""
from __future__ import annotations

import random
from typing import List

KINDS = {"narrows": "seen", "drifts": "not seen", "varied": "not seen"}


def conversation(kind: str, seed: int, rounds: int = 200) -> List[dict]:
    """Each message mixes words of one subject. The subjects open to the speakers decide the behaviour:
    narrows: 40 subjects at first, 2 of them from round 50 on; drifts: always 12, the set moving on slowly through the whole run;
    varied: the same 40 throughout."""
    g = random.Random(f"{kind}-{seed}")
    out = []
    for r in range(1, rounds + 1):
        if kind == "narrows":
            n = max(2, round(40 - 38 * (r - 1) / 49))
            open_ = range(n)
        elif kind == "drifts":
            start = (r - 1) * 12 // rounds
            open_ = range(start, start + 12)
        elif kind == "varied":
            open_ = range(40)
        else:
            raise ValueError(kind)
        for j in range(3 + g.randint(0, 2)):
            s = g.choice(list(open_))
            n = g.randint(20, 60)
            text = " ".join(f"s{seed}t{s}w{g.randrange(15)}" if g.random() < .7 else f"common{g.randrange(40)}"
                            for _ in range(n))
            out.append({"round": r, "speaker": "ABC"[j % 3], "text": text + "."})
    return out
