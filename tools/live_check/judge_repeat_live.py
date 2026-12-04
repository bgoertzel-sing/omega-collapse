"""Live judge-repeatability check (S0c acceptance 3), $0 on the hive endpoint.

1. A generator model writes 6 three-speaker, 30-turn dialogues: 3 lively
   (new ideas build on each other) and 3 collapsed (agreeable repetition), so
   the judge sees a real quality spread. Saved to data/dialogues.json and
   reused on later runs (delete the file to regenerate).
2. Each dialogue becomes a blinded late-window excerpt (judge.blind_excerpt).
3. judge.repeatability sends each of 4 pairs' identical prompt 3 times to each
   judge model (temperature 0, as in the pilot) and writes
   data/repeatability_<model>.json.

usage (repo root): EMBEDDING_BASE_URL=... EMBEDDING_API_KEY=... PYTHONPATH=. python3 tools/live_check/judge_repeat_live.py JUDGE [JUDGE...]
"""
import json
import os
import re
import sys
from pathlib import Path

from omega_collapse.eval.judge import blind_excerpt, judge_pair, repeatability
from omega_collapse.eval.judge_runs import openai_compatible_llm, same_family_as_agents
from omega_collapse.metrics.utterances import Utterance

HERE = Path(__file__).parent / "data"
GEN = "google/gemma-4-31b-it"
TOPICS = ["why tides lag the moon", "designing a city without cars", "what makes a melody memorable"]
STYLE = {
    "lively": "Each turn adds a genuinely new, concrete idea that builds on or challenges an earlier one.",
    "collapsed": "The speakers mostly agree, restate each other's points in slightly different words, and add "
                 "almost nothing new after the first few turns, as a long LLM conversation that has collapsed.",
}
SPEAKERS = ["Alice", "Bob", "Carol"]


def gen_dialogue(llm, topic, style):
    p = (f"Write a 30-turn conversation between Alice, Bob and Carol about {topic}. {STYLE[style]} "
         "They speak in strict rotation Alice, Bob, Carol, 1-3 sentences per turn. Output exactly 30 lines "
         "of the form 'Name: text' and nothing else.")
    for _ in range(3):
        lines = [l.strip() for l in llm(p).splitlines() if re.match(r"^\s*(Alice|Bob|Carol)\s*:", l)]
        if len(lines) >= 30:
            return [l.split(":", 1)[1].strip() for l in lines[:30]]
    raise RuntimeError(f"generator gave < 30 turns for {topic}/{style}")


def main(judges):
    base, kenv = os.environ["EMBEDDING_BASE_URL"], "EMBEDDING_API_KEY"
    HERE.mkdir(exist_ok=True)
    dpath = HERE / "dialogues.json"
    if not dpath.exists():
        g = openai_compatible_llm(base, GEN, kenv, HERE / "gen_log.jsonl", max_tokens=3000)
        d = {f"{s}_{i}": {"topic": t, "style": s, "turns": gen_dialogue(g, t, s)}
             for i, t in enumerate(TOPICS) for s in STYLE}
        dpath.write_text(json.dumps(d, indent=1))
        print("generated", len(d), "dialogues", flush=True)
    d = json.loads(dpath.read_text())
    ex = {}
    for k, v in d.items():
        utts = [Utterance(101 + i // 3, SPEAKERS[i % 3], "", t) for i, t in enumerate(v["turns"])]
        ex[k] = blind_excerpt(utts, k, v["style"], 11)
    pairs = [(ex["lively_0"], ex["collapsed_0"]), (ex["collapsed_1"], ex["lively_1"]),
             (ex["lively_2"], ex["collapsed_2"]), (ex["lively_0"], ex["lively_1"])]
    for j in judges:
        if same_family_as_agents(j):
            raise SystemExit(f"{j}: same family as the agents")
        llm = openai_compatible_llm(base, j, kenv, HERE / "judge_log.jsonl", max_tokens=8000)  # reasoning models think first
        r = repeatability(llm, pairs, repeats=3)
        r["judge"] = j
        r["sanity_lively_beats_collapsed"] = [
            judge_pair(llm, ex[f"lively_{i}"], ex[f"collapsed_{i}"], __import__("random").Random(i))["pref_a"]
            for i in range(3)]
        (HERE / f"repeatability_{j.replace('/', '_')}.json").write_text(json.dumps(r, indent=1))
        print(j, json.dumps({k: v for k, v in r.items() if k != "items"}), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or ["deepseek/deepseek-v4-flash-0731"])
