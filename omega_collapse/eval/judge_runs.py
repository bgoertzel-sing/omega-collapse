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
import re
import urllib.request
from pathlib import Path
from typing import Callable, Dict, List, Optional

from ..metrics.utterances import read_transcript_jsonl
from .judge import Excerpt, blind_excerpt, judge_pair, plan_pairs, repeatability

# The agents are gpt-4o-mini (OpenAI). Review 1: refusing only "gpt-4o-mini"
# let gpt-4o / gpt-5.x / o3 / gpt-oss through. Refuse the whole OpenAI family,
# with or without a provider prefix ("openai/gpt-oss-120b", "azure/gpt-4o").
_OPENAI_FAMILY = re.compile(r"(^|/)(openai/|gpt|chatgpt|o[1-9](\b|-|$)|text-davinci|davinci|babbage|codex)",
                            re.IGNORECASE)


def same_family_as_agents(model: str) -> bool:
    m = model.strip()
    return m.lower().startswith("openai/") or bool(_OPENAI_FAMILY.search(m))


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
              seed: int = 0, skip_unusable: bool = False) -> Dict[str, Dict[str, float]]:
    """skip_unusable (default off): a pair whose judge reply is unusable (e.g. truncated
    twice) is recorded in runs_dir/judge_skipped.json and left out, instead of aborting."""
    rng = random.Random(seed)
    windows = sorted(rng.sample(range(11, 21), n_windows))
    ex = collect_excerpts(runs_dir, windows)
    acc: Dict[str, List[Dict[str, float]]] = {}
    skipped: List[Dict[str, object]] = []
    for a, b in plan_pairs(ex, ref_arm, seed):
        try:
            r = judge_pair(llm, a, b, rng)
        except RuntimeError as e:
            if not skip_unusable:
                raise
            skipped.append({"a": a.run_id, "b": b.run_id, "window": a.window, "error": str(e)})
            (runs_dir / "judge_skipped.json").write_text(json.dumps(skipped, indent=1))
            continue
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


PILOT_JUDGE_MODEL = "deepseek/deepseek-v4-flash-0731"   # cos decision (S0d): non-OpenAI family, $0 on the hive
                                                        # endpoint, repeatability measured in S0c (exact 0.94, wkappa 0.985)


# T0 judge truncation fix (t-2026-12-22-omega-collapse-t0-continuity-judge). deepseek-v4-flash on the hive endpoint
# reasons before it answers, and the hidden reasoning counts against max_tokens: replies that hit the limit had spent
# the whole budget on reasoning and returned no JSON (results/judge_trunc/README.md). "low" still ran away (8000 of
# 8000 tokens reasoning) and the endpoint ignores a reasoning token cap, so the request now carries
# reasoning_effort "none" (the setting the agents already use, omega_harness/hive_endpoint.py); the prompt, rubric
# and parsing are unchanged. None (the Python value) omits the field: the request body from before the fix.
JUDGE_REASONING_EFFORT = "none"


def openai_compatible_llm(base_url: str, model: str, key_env: str, log: Path,
                          max_tokens: int = 8000,
                          reasoning_effort: Optional[str] = JUDGE_REASONING_EFFORT) -> Callable[[str], str]:
    """Stdlib client for any OpenAI-compatible /chat/completions endpoint
    (no `openai` package needed). temperature 0; usage, reasoning tokens and finish_reason logged per call.
    reasoning_effort is sent when not None (see JUDGE_REASONING_EFFORT).
    A reply cut off at max_tokens (finish_reason "length"; reasoning models think first) is retried ONCE with
    twice the budget; a second truncation raises RuntimeError instead of passing a cut-off reply on."""
    url = (base_url or "https://api.openai.com/v1").rstrip("/") + "/chat/completions"
    key = os.environ[key_env]

    def once(prompt: str, budget: int):
        req_body = {"model": model, "temperature": 0, "max_tokens": budget,
                    "messages": [{"role": "user", "content": prompt}]}
        if reasoning_effort is not None:
            req_body["reasoning_effort"] = reasoning_effort
        body = json.dumps(req_body).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json",
                                                              "Authorization": "Bearer " + key})
        with urllib.request.urlopen(req, timeout=180) as r:
            d = json.load(r)
        u, ch = d.get("usage") or {}, d["choices"][0]
        reasoning = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
        with open(log, "a") as fh:
            fh.write(json.dumps({"model": model, "in": u.get("prompt_tokens"), "out": u.get("completion_tokens"),
                                 "reasoning": reasoning, "content_chars": len(ch["message"].get("content") or ""),
                                 "reasoning_effort": reasoning_effort,
                                 "max_tokens": budget, "finish": ch.get("finish_reason")}) + "\n")
        return ch.get("finish_reason"), ch["message"].get("content") or ""

    def call(prompt: str) -> str:
        fin, text = once(prompt, max_tokens)
        if fin == "length":
            fin, text = once(prompt, 2 * max_tokens)
            if fin == "length":
                raise RuntimeError(f"judge reply truncated twice (max_tokens {max_tokens}, then {2 * max_tokens})")
        return text
    return call


def repeat_check(runs_dir: Path, llm: Callable[[str], str], n_pairs: int = 4, repeats: int = 2,
                 ref_arm: str = "B", seed: int = 0) -> Dict[str, object]:
    """Judge n_pairs planned pairs `repeats` times each (identical prompt) and
    write runs_dir/judge_repeatability.json (acceptance 3)."""
    rng = random.Random(seed)
    windows = sorted(rng.sample(range(11, 21), 2))
    pairs = plan_pairs(collect_excerpts(runs_dir, windows), ref_arm, seed)
    rng.shuffle(pairs)
    r = repeatability(llm, pairs[:n_pairs], repeats)
    (runs_dir / "judge_repeatability.json").write_text(json.dumps(r, indent=1))
    return r


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-dir", type=Path, required=True)
    ap.add_argument("--model", default=PILOT_JUDGE_MODEL)
    ap.add_argument("--max-tokens", type=int, default=8000)
    ap.add_argument("--reasoning-effort", default=JUDGE_REASONING_EFFORT,
                    help=f"sent as reasoning_effort (default {JUDGE_REASONING_EFFORT!r}); 'omit' leaves the field out "
                         "(the request body before the T0 fix)")
    ap.add_argument("--base-url", default="")
    ap.add_argument("--key-env", default="JUDGE_API_KEY")
    ap.add_argument("--ref-arm", default="B")
    ap.add_argument("--windows", type=int, default=5)
    ap.add_argument("--skip-unusable", action="store_true", help="record and skip pairs with unusable judge replies instead of aborting")
    ap.add_argument("--repeat-check", type=int, default=0, metavar="N",
                    help="only run the repeatability check on N pairs (judge_repeatability.json)")
    ap.add_argument("--repeats", type=int, default=2)
    a = ap.parse_args(argv)
    if same_family_as_agents(a.model):
        raise SystemExit(f"judge {a.model!r} is OpenAI family, like the agents (gpt-4o-mini); "
                         "the design requires a different family")
    llm = openai_compatible_llm(a.base_url, a.model, a.key_env, a.runs_dir / "judge_log.jsonl",
                                a.max_tokens, None if a.reasoning_effort == "omit" else a.reasoning_effort)
    if a.repeat_check:
        r = repeat_check(a.runs_dir, llm, a.repeat_check, a.repeats, a.ref_arm)
        print(json.dumps({k: v for k, v in r.items() if k != "items"}, indent=1))
        return 0
    print(json.dumps(judge_all(a.runs_dir, llm, a.ref_arm, a.windows, skip_unusable=a.skip_unusable), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
