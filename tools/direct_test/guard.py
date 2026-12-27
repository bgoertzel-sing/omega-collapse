"""Batch-1 guard step of docs/DIRECT_TEST_PLAN.md: jumps and continuity only, then the stop rule.

usage: python -m tools.direct_test.guard --results DIR --cache-dir C --base-url U --key-env K --out guard.json

Equal-utterance view, all four arms, seeds 11-13. It never calls the primary score, Vendi, the lexical measures or the
judge. omega_collapse.eval.continuity_eval is not used for this step because its validity check computes the primary
score and Vendi; validity here is the gate, the engine-failure rule and the memory check.
It refuses (exit 2, nothing computed) unless the three R and three B runs are valid. An invalid D2 or P run is left out
and named in the output. A missing D2 or P run is accepted only if a failed memory check had stopped the launches.
Exit 0: batch 2 runs. Exit 3: stop.
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

from omega_collapse.eval import continuity_eval, pipeline
from omega_collapse.metrics import continuity
from omega_harness import s2_eval
from omega_harness.drive_hook import count_controller_turns

from . import memcheck

ARMS = ("B", "P", "R", "D2")            # D2 is the plan's D2g
MEMORY_ARMS = ("R", "D2")
NEEDED_ARMS = ("R", "B")                # Q1 needs both; an invalid run of either ends the test
BATCH1 = (11, 12, 13)
SCORING_MODEL, SCORING_DIM = "WhereIsAI/UAE-Large-V1", 1024
STOP_R_JUMPS = 0.16                     # stop if the mean jump rate of R is above this


def controller_turns(run_dir, arm):
    """Turns and failed turns of a run. D2 writes its log to d2/ and marks a failed move only by its disposition, which
    s2_eval.controller_turns does not read, so both are handled here."""
    log = Path(run_dir) / "d2" / "controller_log.jsonl"
    if arm != "D2" or not log.exists():
        return s2_eval.controller_turns(run_dir)
    events = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.strip()]
    return count_controller_turns({**e, "failed": e.get("failed") or e.get("disposition") == "failed"} for e in events)


def run_problems(run_dir, arm):
    """Reasons this run may not enter the guard step; empty if none. No score is involved."""
    ok, why = pipeline.gate_ok(run_dir)
    bad = [] if ok else [f"gate: {why}"]
    eng_ok, _, eng_why = s2_eval.engine_check(arm, controller_turns(run_dir, arm), s2_eval.S2Rule())
    if not eng_ok:
        bad.append(eng_why)
    if arm in MEMORY_ARMS:
        bad += [f"memory: {b}" for b in memcheck.check(str(run_dir))["bad"]]
    return bad


def ends_launches(arm, problems):
    """Plan section 10: an invalid R or B run, or a failed or unreadable memory check, stops all new starts."""
    return bool(problems) and (arm in NEEDED_ARMS or any(p.startswith(("memory: ", "unreadable: ")) for p in problems))


def collect(results):
    """(valid batch-1 folders, {left-out D2 or P run: why}); ValueError if the guard step may not run."""
    seen, bad, left_out, stopped = {}, [], {}, False
    for d in s2_eval.find_runs(Path(results)):
        arm = continuity_eval.run_arm(d)
        seed = json.loads((d / "flags.json").read_text(encoding="utf-8"))["seed"]
        if (arm, seed) in seen:
            bad.append(f"two folders for {arm} seed {seed}")
        seen[(arm, seed)] = d
        problems = run_problems(d, arm)
        stopped |= ends_launches(arm, problems)
        if problems and arm in NEEDED_ARMS:
            bad += [f"{d.name}: {b}" for b in problems]
        elif problems:
            left_out[(arm, seed)] = problems
    want = {(a, s) for a in ARMS for s in BATCH1}
    for a, s in sorted(want - set(seen)):
        if a in NEEDED_ARMS or not stopped:
            bad.append(f"missing {a} seed {s}")
        else:
            left_out[(a, s)] = ["not run: a failed memory check had stopped the launches"]
    bad += [f"not a batch-1 run: {a} seed {s}" for a, s in sorted(set(seen) - want)]
    if bad:
        raise ValueError("; ".join(bad))
    return [seen[k] for k in sorted(seen) if k not in left_out], {f"{a} seed {s}": w for (a, s), w in left_out.items()}


def decide(r_jumps):
    return "stop" if r_jumps > STOP_R_JUMPS else "run batch 2"


def evaluate(run_dirs, embedder):
    k = s2_eval.equal_k(run_dirs)
    with tempfile.TemporaryDirectory() as tmp:
        eq = [s2_eval.write_equalized(d, Path(tmp), k) for d in run_dirs]
        s2_eval.check_equalized(eq, k)
        res = continuity.score_runs([continuity_eval.embed_run(d, embedder) for d in eq])
    arms = {a: {"jumps": res["arms"][a]["J"], "continuity": res["arms"][a]["C"]} for a in ARMS if a in res["arms"]}
    runs = {n: {"jumps": r["J_run"], "continuity": r["C_run"]} for n, r in res["runs"].items()}
    return {"view": "equal-utterance", "stop_if_R_jumps_above": STOP_R_JUMPS, "arms": arms, "runs": runs,
            "decision": decide(arms["R"]["jumps"])}


def add_embedder_args(ap):
    """The arguments s2_eval.make_embedder reads; the scoring model is fixed."""
    ap.add_argument("--base-url", default="", help="endpoint that serves the scoring model")
    ap.add_argument("--key-env", default="EMBEDDING_API_KEY", help="name of the variable holding the key")
    ap.add_argument("--local-model", default="", choices=("", SCORING_MODEL), help="instead of the endpoint")
    ap.add_argument("--fake-embed", action="store_true", help="tests only")
    ap.set_defaults(cross_check_model=SCORING_MODEL, dim=SCORING_DIM)


def check_embedder_args(ap, a):
    if sum(map(bool, (a.base_url, a.local_model, a.fake_embed))) != 1:
        ap.error("give exactly one of --base-url and --local-model")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--cache-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    add_embedder_args(ap)
    a = ap.parse_args(argv)
    check_embedder_args(ap, a)
    try:
        dirs, left_out = collect(a.results)
    except (ValueError, OSError, KeyError) as e:
        print(f"refused, nothing computed: {e}")
        return 2
    res = {**evaluate(dirs, s2_eval.make_embedder(a)), "left_out": left_out}
    a.out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return 3 if res["decision"] == "stop" else 0


if __name__ == "__main__":
    sys.exit(main())
