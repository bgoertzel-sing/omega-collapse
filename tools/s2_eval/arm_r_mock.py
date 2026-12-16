"""Arm R end to end against a mock LLM, with the norm filter shown (order t-2026-12-16-omega-collapse-arm-r-eval, A1).

Runs arm R (omega_harness.dthin.LazyR: WMTM memory + drive_hook.DriveHook with RandomKindDrive, i.e. D2's adapter
with the kind choice replaced) on the vendored scaffold through omega_harness.run, offline: fake OpenAI clients
(tests/fake_openai.py) with the cue-phrase agent of tests/dthin_golden.py, the extractor MockLLM, the HashEmbedder, the
real WMTM memory (HashEmbedder recall), D2's core (--core: v2_native = GoalChainer v2, as D2; reference for hosts
without the v2 runtime) and deterministic stand-in sensors (tests/test_arm_r.py:sensors_a; no sensor module is on
main). Writes to --out: the run directory (transcript.jsonl, transcript.txt, controller_log.jsonl, omega_run.json) and
summary.json with the kind counts, how often each kind was admissible, the norm checks recomputed from the log and the
final agenda, and the controller-turn counts.

usage: python tools/s2_eval/arm_r_mock.py --out results/arm_r_mock --rounds 30 --seed 3 --core v2_native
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
    ap.add_argument("--core", default="v2_native", choices=("v2_native", "reference"))
    a = ap.parse_args(argv)
    import dthin_golden as G
    from simulation import llm_clients
    from test_arm_r import sensors_a
    from omega_harness import drive as D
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
    stores = out / "v2_stores"
    shutil.rmtree(stores, ignore_errors=True)
    stores.mkdir(parents=True)
    dcfg = {"core": a.core, **({"store_dir": str(stores)} if a.core == "v2_native" else {})}
    lazy = LazyR(run_dir, "mock-model", llm_factory=lambda m: MeterMock(), seed=a.seed, embedder_factory=HashEmbedder,
                 memory_factory=lambda d, n: WMTMMemory(d / "armr", n, embedder=HashEmbedder()),
                 drive_config=dcfg, sensors=sensors_a)
    cfg, lazy = arm_r_config(seed=a.seed, topic="How do migratory birds find their way?", total_rounds=a.rounds,
                             out_dir=str(run_dir), lazy=lazy)
    flags = {}
    try:
        run(cfg)
        flags = lazy.run_flags()                       # before close: the drive status asks the live cores
    finally:
        lazy.close()
    log = [json.loads(l) for l in (run_dir / "controller_log.jsonl").read_text().splitlines()]
    moves = [x for x in log if x["event"] == "move"]
    chosen = [x for x in moves if x["move"]]
    ag = lazy.hook.x.agenda
    dead_final = ag.dead_targets()
    own_obj = [x for x in chosen if x["kind"] == "objection"
               and ag.atoms[x["targets"][0]].speaker == x["agent"]]
    outside = [x for x in chosen if x["kind"] not in x["admissible"]]
    summary = {
        "rounds": a.rounds, "seed": a.seed, "core": a.core, "decisions": len(moves), "moves": len(chosen),
        "kind_counts": dict(Counter(x["kind"] for x in chosen)),
        "chosen_by": dict(Counter(x["chosen_by"] for x in chosen)),
        "core_dispositions_logged_not_used": dict(Counter(x["core_disposition"] for x in moves)),
        "kind_equals_core_proposal_share": (sum(1 for x in chosen if x["kind"] == x["core_proposal"])
                                            / max(1, len(chosen))),
        "kind_admissible_in_n_decisions": {k: sum(1 for x in moves if k in x["admissible"]) for k in D.KINDS},
        "mean_n_admissible_kinds": sum(len(x["admissible"]) for x in moves) / max(1, len(moves)),
        "norm_checks": {"moves_with_kind_outside_admissible_set": len(outside),
                        "objections_against_own_proposal": len(own_obj),
                        "targets_dead_at_end_of_run_chosen_after_their_DeadEnd": sum(
                            1 for x in chosen for t in x["move"]["target_ids"]
                            if t in dead_final and x["round"] > max((d.round for d in ag.of("DeadEnd") if d.target == t),
                                                                     default=10 ** 9))},
        "controller_turns": lazy.hook.controller_turns(),
        "drive_status": flags.get("drive_status"),
        "transcript_arm_labels": sorted({json.loads(l)["arm"] for l in (run_dir / "transcript.jsonl").read_text().splitlines()}),
    }
    for heavy in (run_dir / "rag_database", run_dir / "armr", stores):   # reviewable files only (no chroma db,
        shutil.rmtree(heavy, ignore_errors=True)                         # WMTM stores, v2 sqlite stores)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
