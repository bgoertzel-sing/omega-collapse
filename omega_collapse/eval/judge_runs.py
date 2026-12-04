"""Judge pilot runs: writes runs/<run_id>/judge.json for the GO rule.

For every non-reference run and each sampled late window (rounds 101-200),
pair its blinded excerpt with the reference arm's excerpt of the same
window (judge.plan_pairs) and judge both orders. A run's quality is the mean
over its excerpts; reference runs get the mean over all their appearances.
Default: 5 windows per run x 2 orders = 10 calls per non-reference run
(design budget: ~20 calls per run).

LLM: OpenAI-compatible chat endpoint (--base-url, --model, key from
--key-env). The judge model must be from a different family than the agents
(gpt-4o-mini). Calls and token counts are logged to judge_log.jsonl.
"""
from __future__ import annotations

import argparse
import json
import os
import random
from pathlib import Path
from typing import Callable, Dict, List

from ..metrics.utterances import read_transcript_jsonl
from .judge import Excerpt, blind_excerpt, judge_pair, plan_pairs


def collect_excerpts(runs_dir: Path, windows: List[int]) -> List[Excerpt]:
    out = []
    for t in sorted(runs_dir.glob("*/transcript.jsonl")):
        utts, _ = read_transcript_jsonl(t)
        arms = {u.tag for u in utts}
        if len(arms) != 1:
            raise ValueError(f"{t}: mixed arms {arms}")
        arm = arms.pop()
        if arm == "A0":
            continue  # canary only, not judged
        for w in windows:
            out.append(blind_excerpt(utts, t.parent.name, arm, w))
    return out


def judge_all(runs_dir: Path, llm: Callable[[str], str], ref_arm: str = "B", n_windows: int = 5,
              seed: int = 0) -> Dict[str, Dict[str, float]]:
    rng = random.Random(seed)
    windows = sorted(rng.sample(range(11, 21), n_windows))
    ex = collect_excerpts(runs_dir, windows)
    acc: Dict[str, List[Dict[str, float]]] = {}
    for a, b in plan_pairs(ex, ref_arm, seed):
        r = judge_pair(llm, a, b, rng)
        acc.setdefault(a.run_id, []).append(r["a"])
        acc.setdefault(b.run_id, []).append(r["b"])
    out = {}
    for rid, xs in acc.items():
        out[rid] = {"quality": sum(x["quality"] for x in xs) / len(xs),
                    "ideas": sum(x["ideas"] for x in xs) / len(xs),
                    "coherence": sum(x["coherence"] for x in xs) / len(xs),
                    "interesting": sum(x["interesting"] for x in xs) / len(xs),
                    "n_judgments": len(xs), "windows": windows}
        (runs_dir / rid / "judge.json").write_text(json.dumps(out[rid]))
    return out


def openai_compatible_llm(base_url: str, model: str, key_env: str, log: Path) -> Callable[[str], str]:
    from openai import OpenAI
    client = OpenAI(base_url=base_url or None, api_key=os.environ[key_env])

    def call(prompt: str) -> str:
        r = client.chat.completions.create(model=model, temperature=0,
                                           messages=[{"role": "user", "content": prompt}])
        u = getattr(r, "usage", None)
        with open(log, "a") as fh:
            fh.write(json.dumps({"model": model, "in": getattr(u, "prompt_tokens", None),
                                 "out": getattr(u, "completion_tokens", None)}) + "\n")
        return r.choices[0].message.content or ""
    return call


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-dir", type=Path, required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--base-url", default="")
    ap.add_argument("--key-env", default="JUDGE_API_KEY")
    ap.add_argument("--ref-arm", default="B")
    ap.add_argument("--windows", type=int, default=5)
    a = ap.parse_args(argv)
    if a.model.startswith("gpt-4o-mini"):
        raise SystemExit("judge must be from a different model family than the agents (gpt-4o-mini)")
    llm = openai_compatible_llm(a.base_url, a.model, a.key_env, a.runs_dir / "judge_log.jsonl")
    print(json.dumps(judge_all(a.runs_dir, llm, a.ref_arm, a.windows), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
