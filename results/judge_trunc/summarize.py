"""Truncation counts before and after the T0 judge fix, from the judge logs in this folder and the committed logs of
earlier judge runs (token counts and finish reasons only; no reply text is stored anywhere).

  python results/judge_trunc/summarize.py > results/judge_trunc/summary.json
"""
import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def logs(pattern):
    out = []
    for f in sorted(glob.glob(str(ROOT / pattern))):
        out += [json.loads(l) for l in open(f) if l.strip()]
    return out


def skipped(pattern):
    out = []
    for f in sorted(glob.glob(str(ROOT / pattern))):
        out += json.loads(open(f).read())
    return out


def stats(L, skips=None):
    n = len(L)
    k = sum(1 for x in L if x.get("finish") == "length")
    d = {"calls": n, "finish_length": k, "share_length": round(k / n, 4) if n else None,
         "by_budget": {}}
    for x in L:
        key = f"{x.get('max_tokens')}:{x.get('finish')}"
        d["by_budget"][key] = d["by_budget"].get(key, 0) + 1
    if any("reasoning" in x for x in L):
        trunc = [x for x in L if x.get("finish") == "length"]
        d["length_calls_reasoning_out_content"] = [[x.get("reasoning"), x.get("out"), x.get("content_chars")] for x in trunc]
        r = [x.get("reasoning") or 0 for x in L]
        d["reasoning_tokens_mean"] = round(sum(r) / n, 1) if n else None
    if skips is not None:
        d["pairs_skipped"] = len(skips)
    return d


def merged_scores(pattern):
    """judge_all outputs of the three subsets merged per run (B appears in all three: weighted by n_judgments)."""
    acc = {}
    for f in sorted(glob.glob(str(ROOT / pattern))):
        for rid, v in json.loads(open(f).read()).items():
            a = acc.setdefault(rid, {"n": 0, "quality": 0.0, "ideas": 0.0})
            a["n"] += v["n_judgments"]
            a["quality"] += v["quality"] * v["n_judgments"]
            a["ideas"] += v["ideas"] * v["n_judgments"]
    return {rid: {"n_judgments": a["n"], "quality": round(a["quality"] / a["n"], 4), "ideas": round(a["ideas"] / a["n"], 4)}
            for rid, a in sorted(acc.items())}


def main():
    rel = HERE.relative_to(ROOT)
    s = {
        "before": {
            "dev_look_2026-12-21_full_runs (prefreeze attempt 3, 8000/16000)":
                stats(logs("results/prefreeze/attempts/attempt3_judge_log.jsonl"),
                      skipped("results/prefreeze/attempt3/judge_skipped.json")),
            "dev_look_2026-12-21_equalized (prefreeze step 2, 8000/16000)":
                stats(logs("results/prefreeze/final/step2_step3_attempt1/step2_equalized_judge_log.jsonl"),
                      skipped("results/prefreeze/final/step2_step3_attempt1/step2_equalized_judge_skipped.json")),
            "s1_oa_arms final judge (32000/64000)":
                stats(logs("results/s1_oa_arms/runs/judge_log.jsonl"), skipped("results/s1_oa_arms/runs/judge_skipped.json")),
            "s1_oa_arms re-judge, request as before the fix (no reasoning_effort; 8000/16000; stopped after 7 calls)":
                stats(logs(f"{rel}/diag/omit_partial/judge_log.jsonl")),
        },
        "diagnostic_partial_runs": {
            "reasoning_effort=low, 3 subsets (stopped after 22 calls)": stats(logs(f"{rel}/diag/low_partial/*/judge_log.jsonl")),
            "reasoning_effort=low, first launch (stopped by HTTP 429 after 11 calls)": stats(logs(f"{rel}/diag/low_429/judge_log.jsonl")),
            "reasoning_effort=none, first launch (stopped by HTTP 429 after 32 calls)": stats(logs(f"{rel}/diag/none_429/judge_log.jsonl")),
        },
        "after": {
            "s1_oa_arms re-judge, reasoning_effort=none (the fix), 8000/16000, all pairs":
                stats(logs(f"{rel}/after_none/*/judge_log.jsonl"), skipped(f"{rel}/after_none/*/judge_skipped.json")),
        },
        "after_scores_per_run": merged_scores(f"{rel}/after_none/*/judge_all.json"),
    }
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main()
