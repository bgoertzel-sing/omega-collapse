"""Re-judge the S1-OpenAI arms' pairs with the judge code at this commit (T0 truncation check, $0, hive endpoint).

Calls omega_collapse.eval.judge_runs.judge_all unchanged (ref arm B, 5 late windows, seed 0, skip_unusable on so a
twice-truncated pair is counted, not fatal) with judge_runs.openai_compatible_llm (max_tokens 8000, retry 16000, as
PREREG). The only addition is outside the judge: HTTP 429/5xx/timeouts from the shared endpoint are retried after a
pause (they raise before any reply exists, so they are not judge calls and are not logged as such).

--subset ARM copies runs ARM_s* and B_s* only: plan_pairs pairs every ARM_sK excerpt with B_sK's excerpt of the same
window both in the full folder and in the subset (round-robin over B_s0, B_s1 in run order), so the three subsets
together send the same prompts (pair x order) as one run over all eight runs; they run side by side to save time.

  python results/judge_trunc/rejudge.py --src results/s1_oa_arms/runs --dest <dir> --subset A --reasoning-effort low
"""
import argparse
import json
import shutil
import sys
import time
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from omega_collapse.eval import judge_runs   # noqa: E402

URL = "https://llm.a.singularitycompute.com/v1"


def patient(llm, tries=12):
    def call(prompt):
        delay = 10.0
        for i in range(tries):
            try:
                return llm(prompt)
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
                code = getattr(e, "code", None)
                if (code is not None and code != 429 and code < 500) or i == tries - 1:
                    raise
                print(f"endpoint error {code or e!r}; retry in {delay:.0f}s", file=sys.stderr, flush=True)
                time.sleep(delay)
                delay = min(delay * 2, 120)
    return call


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--dest", type=Path, required=True)
    ap.add_argument("--subset", default="", help="arm whose runs are judged against B (default: all runs)")
    ap.add_argument("--reasoning-effort", default=judge_runs.JUDGE_REASONING_EFFORT)
    ap.add_argument("--key-env", default="HIVE_KEY")
    a = ap.parse_args()
    a.dest.mkdir(parents=True, exist_ok=False)
    for d in sorted(p for p in a.src.iterdir() if (p / "transcript.jsonl").exists()):
        if a.subset and not (d.name.startswith(a.subset + "_s") or d.name.startswith("B_s")):
            continue
        (a.dest / d.name).mkdir()
        for f in ("transcript.jsonl", "flags.json", "gate.json"):
            shutil.copy2(d / f, a.dest / d.name / f)
    eff = None if a.reasoning_effort == "omit" else a.reasoning_effort
    llm = judge_runs.openai_compatible_llm(URL, judge_runs.PILOT_JUDGE_MODEL, a.key_env, a.dest / "judge_log.jsonl",
                                           8000, eff)
    out = judge_runs.judge_all(a.dest, patient(llm), "B", 5, 0, skip_unusable=True)
    (a.dest / "judge_all.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
