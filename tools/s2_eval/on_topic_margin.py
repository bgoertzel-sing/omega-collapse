"""On-topic margin m for S2 (order t-2026-12-16-omega-collapse-arm-r-eval, Do 3).

The S2 on-topic guard: D2's mean late on-topic similarity must not fall below B's by more than m. This script computes
m from a given set of arm A and arm B runs:

  on-topic(run) = mean over late windows (rounds 101-200) of cos(within-run window vector, topic-seed vector),
                  on the evaluation embedder (omega_harness.s2_eval.on_topic_late; semantic.within_run's path)
  gap_AB        = max(0, mean_A - mean_B)   the drift off the topic that B's prompt already causes relative to the
                                            bare topic seed (A)
  noise_B       = 2 x sd(B runs, ddof=1)    B's run-to-run spread
  m             = max(gap_AB, noise_B)

so D2 may sit below B by no more than the larger of B's own drift and B's noise. The rule is this script's proposal;
the final m (and the rule) is fixed at the freeze by cos and andy. Inputs are hashed (sha256 of each
transcript.jsonl) so the value can be traced.

usage: python tools/s2_eval/on_topic_margin.py --a DIR... --b DIR... --cache-dir C
           [--local-model WhereIsAI/UAE-Large-V1 | --fake-embed | --cross-check-model M --dim N --base-url U --key-env K]
           [--out m.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from omega_harness import s2_eval  # noqa: E402


def margin(a_vals, b_vals) -> dict:
    ma, mb = statistics.fmean(a_vals), statistics.fmean(b_vals)
    gap = max(0.0, ma - mb)
    noise = 2.0 * statistics.stdev(b_vals) if len(b_vals) >= 2 else float("nan")
    return {"mean_A": ma, "mean_B": mb, "gap_AB": gap, "noise_B_2sd": noise, "m": max(gap, noise),
            "rule": "m = max(max(0, mean_A - mean_B), 2 * sd_B)"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--a", type=Path, nargs="+", required=True)
    ap.add_argument("--b", type=Path, nargs="+", required=True)
    ap.add_argument("--cache-dir", type=Path, required=True)
    ap.add_argument("--fake-embed", action="store_true")
    ap.add_argument("--local-model", default="")
    ap.add_argument("--cross-check-model", default="")
    ap.add_argument("--dim", type=int, default=3072)
    ap.add_argument("--base-url", default="")
    ap.add_argument("--key-env", default="OPENAI_API_KEY")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    emb = s2_eval.make_embedder(a)
    per, inputs = {"A": {}, "B": {}}, {}
    for arm, dirs in (("A", a.a), ("B", a.b)):
        for d in dirs:
            per[arm][d.name] = s2_eval.on_topic_late(d, emb)
            inputs[d.name] = {"transcript.jsonl_sha256": hashlib.sha256((d / "transcript.jsonl").read_bytes()).hexdigest(),
                              "topic": s2_eval.run_topic(d)}
    res = {"per_run_on_topic_late": per, **margin(list(per["A"].values()), list(per["B"].values())),
           "embedder": emb.served_model, "inputs": inputs,
           "embedding": {"api_calls": emb.api_calls, "cache_hits": emb.hits}}
    print(json.dumps(res, indent=1))
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
