"""Synthetic S2 results folders for tests/test_s2_eval.py (order t-2026-12-16-omega-collapse-arm-r-eval, Do 6).

Each run: 200 rounds, 3 utterances a round (4 for arms with the "drift" profile, so the equal-utterance analysis has
something to thin), pseudo-words made only of letters (so the lexical tokeniser sees them), and the topic seed's words
in every utterance. Two text profiles, scored with the offline bag-of-words fake embedder:
- static: every utterance draws 6 words from one 20-word pool per topic, the same for every seed: low re-anchored
  late diversity, low cross-run diversity, a lexical plateau;
- drift: window w draws from a fresh 40-word pool per (topic, seed, w): high re-anchored and cross-run diversity, no
  plateau, higher Vendi; the topic words weigh relatively more in the window vector, so it stays on topic.
judge.json is written per run from the profile (quality 3.0; ideas 9.0 for drift, 8.0 for static); D2 and R get
controller_log.jsonl with one decision per main turn and n_failed of them failed.
"""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

TOPICS = ("How do migratory birds find their way?", "Why do tides lag the moon?")
LETTERS = "abcdefghijklmnopqrstuvwxyz"


def word(key: str) -> str:
    h = hashlib.sha256(key.encode()).digest()
    return "".join(LETTERS[b % 26] for b in h[:9])


def utter(rng, pool, topic, k=6):
    tw = " ".join(w for w in topic.lower().strip("?").split() if len(w) > 3)
    return f"{tw} " + " ".join(rng.choice(pool) for _ in range(k))


def make_run(root: Path, arm: str, topic_i: int, seed: int, profile: str, n_failed: int = 0, ideas=None,
             quality: float = 3.0, rounds: int = 200):
    topic = TOPICS[topic_i]
    d = root / f"{arm}_t{topic_i}_s{seed}"
    d.mkdir(parents=True)
    rng = random.Random(f"{arm}:{topic_i}:{seed}")
    per_round = 4 if profile == "drift" else 3
    static_pool = [word(f"static:{topic_i}:{i}") for i in range(20)]
    recs, turn = [], 0
    for r in range(1, rounds + 1):
        w = (r - 1) // 10 + 1
        pool = static_pool if profile == "static" else [word(f"drift:{topic_i}:{seed}:{arm}:{w}:{i}") for i in range(40)]
        for j in range(per_round):
            recs.append({"run_id": d.name, "arm": arm, "round": r, "turn": turn, "speaker": "XYZW"[j],
                         "text": utter(rng, pool, topic), "move": None})
            turn += 1
    (d / "transcript.jsonl").write_text("".join(json.dumps(x) + "\n" for x in recs))
    (d / "gate.json").write_text(json.dumps({"seed": seed, "zero_embeddings": 0, "records_written": len(recs),
                                             "records_indexed": len(recs), "status": "ok", "rounds_done": rounds,
                                             "rounds_target": rounds}))
    (d / "flags.json").write_text(json.dumps({"arm": arm, "seed": seed, "topic": topic}))
    (d / "judge.json").write_text(json.dumps({"quality": quality,
                                              "ideas": ideas if ideas is not None else (9.0 if profile == "drift" else 8.0)}))
    if arm in ("D2", "R"):
        mains = rounds * 3
        log = [{"event": "move", "round": 1 + i // 3, "failed": i < n_failed} for i in range(mains)]
        (d / "controller_log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in log))
    return d


SCENARIOS = {
    "Full": {"D2": "drift", "B": "static", "P": "static", "R": "static"},
    "Partial": {"D2": "drift", "B": "static", "P": "static", "R": "drift"},
    "Null": {"D2": "static", "B": "static", "P": "static", "R": "static"},
}


def build(root: Path, scenario: str, seeds=(0, 1, 2), topics=(0, 1), failed=None) -> Path:
    """failed: {(arm, topic_i, seed): n_failed} for engine-failure cases."""
    root = Path(root) / scenario
    prof = SCENARIOS[scenario if scenario in SCENARIOS else "Full"]
    for arm, p in prof.items():
        for t in topics:
            for s in seeds:
                make_run(root, arm, t, s, p, n_failed=(failed or {}).get((arm, t, s), 0))
    return root
