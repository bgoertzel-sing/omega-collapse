"""Arm R end to end against a mock LLM, with the norm filter shown (order t-2026-12-16-omega-collapse-arm-r-eval, A1).

Runs arm R (omega_harness.dthin.LazyR: WMTM memory + ArmR) on the vendored scaffold through omega_harness.run, offline:
fake OpenAI clients (tests/fake_openai.py) with the cue-phrase agent of tests/dthin_golden.py, the extractor MockLLM,
the HashEmbedder, and the real WMTM memory (HashEmbedder recall). Writes to --out: the run directory (transcript.jsonl,
transcript.txt, controller_log.jsonl, omega_run.json) and summary.json with the kind counts, how often each kind was
admissible, the norm checks recomputed from the log and the final agenda, and the controller-turn counts.

usage: python tools/s2_eval/arm_r_mock.py --out results/arm_r_mock --rounds 30 --seed 3
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "vendor" / "semantic-collapse-replication"), str(ROOT / "tests")]
os.environ.setdefault("OPENAI_API_KEY", "sk-offline-mock-key")
os.environ.setdefault("DEEPSEEK_API_KEY", "unused-placeholder")
os.environ.setdefault("AZURE_ENDPOINT", "https://unused.invalid")
os.environ.setdefault("AZURE_KEY", "unused-placeholder")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rounds", type=int, default=30)
    ap.add_argument("--seed", type=int, default=3)
    a = ap.parse_args(argv)
    import dthin_golden as G
    from simulation import llm_clients
    from omega_collapse.memgoal import moves as M
    from omega_collapse.memgoal.embed import HashEmbedder
    from omega_collapse.memgoal.extractor import MockLLM
    from omega_collapse.memgoal.wmtm_memory import WMTMMemory
    from omega_harness.dthin import LazyR, arm_r_config
    from omega_harness.run import run

    class MeterMock(MockLLM):
        usage = {"prompt_tokens": 0, "completion_tokens": 0}

    out = a.out.resolve()
    run_dir = out / "run"
    if run_dir.exists():
        shutil.rmtree(run_dir)
    G.install_cue_chat(llm_clients)
    lazy = LazyR(run_dir, "mock-model", llm_factory=lambda m: MeterMock(), seed=a.seed, embedder_factory=HashEmbedder,
                 memory_factory=lambda d, n: WMTMMemory(d / "armr", n, embedder=HashEmbedder()))
    cfg, lazy = arm_r_config(seed=a.seed, topic="How do migratory birds find their way?", total_rounds=a.rounds,
                             out_dir=str(run_dir), lazy=lazy)
    try:
        run(cfg)
    finally:
        lazy.close()
    log = [json.loads(l) for l in (run_dir / "controller_log.jsonl").read_text().splitlines()]
    moves = [x for x in log if x["event"] == "move"]
    chosen = [x for x in moves if x["move"]]
    ag = lazy.hook.x.agenda
    dead_final = ag.dead_targets()
    own_obj = [x for x in chosen if x["move"]["kind"] == "Objection"
               and ag.atoms[x["move"]["target_ids"][0]].speaker == x["agent"]]
    outside = [x for x in chosen if x["move"]["kind"] not in x["admissible"]]
    summary = {
        "rounds": a.rounds, "seed": a.seed, "decisions": len(moves), "moves": len(chosen),
        "kind_counts": dict(Counter(x["move"]["kind"] for x in chosen)),
        "kind_admissible_in_n_decisions": {k: sum(1 for x in moves if k in x["admissible"]) for k in M.MENU},
        "mean_n_admissible_kinds": sum(len(x["admissible"]) for x in moves) / max(1, len(moves)),
        "norm_checks": {"moves_with_kind_outside_admissible_set": len(outside),
                        "objections_against_own_proposal": len(own_obj),
                        "targets_dead_at_end_of_run_chosen_after_their_DeadEnd": sum(
                            1 for x in chosen for t in x["move"]["target_ids"]
                            if t in dead_final and x["round"] > max((d.round for d in ag.of("DeadEnd") if d.target == t),
                                                                     default=10 ** 9))},
        "controller_turns": lazy.hook.controller_turns(),
        "transcript_arm_labels": sorted({json.loads(l)["arm"] for l in (run_dir / "transcript.jsonl").read_text().splitlines()}),
    }
    for heavy in ("rag_database", "armr"):              # keep the reviewable files only (no chroma db, WMTM stores)
        shutil.rmtree(run_dir / heavy, ignore_errors=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
