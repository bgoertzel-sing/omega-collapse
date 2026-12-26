"""S1/S2 run driver: one arm x seed x topic on the hive endpoint, writes gate.json + flags.json.

usage: python -m omega_harness.s1_run --arm R --seed 0 --rounds 200 --out runs/s2/R_t1_s0 --topic "..."

Every arm is built by its own module's builder, through one table (ARMS: arm -> builder); an unknown arm is an error.
  A0, A, B, P   omega_harness.config.arm_config (the vendored RAG; P with the diversity packer)
  C             config.arm_config("C") + per-agent WMTM memory (s1_run.LazyC: WMTMMemory(<run>/armc, names), bge recall)
  D (D-thin)    config.arm_config("D") + dthin.LazyD (WMTM + ThinD); WMTM bounded_stimulus required
  D2            config.arm_config("D2") + omega_collapse.memgoal.drive_controller.LazyD2 (WMTM + DriveD2, GoalChainer v2)
  R             dthin.arm_r_config (dthin.LazyR: D2's adapter with the uniform kind choice, D2's calibrated sensors on
                the run topic); v2 stores in <run>/armr/v2 (as D2's in <run>/d2/v2)
Every arm with WMTM memory (C, D, D2, R) must report bounded_stimulus=true, or the run is marked failed.
flags.json names the arm, its builder and, for the sensor arms (D2, R), the thresholds file's sha256.
Paths in omega_run.json and flags.json that lie inside the run folder are stored relative to it.
Recorded environment overrides (wmtm_env_overrides) keep their names; a value that is a host path outside the run
folder is stored as "<host path, not recorded>" (WMTM_PATH: the checkout is identified by wmtm_commit).
Agents and referee: deepseek-v4-flash on the hive endpoint. Vendored RAG recall: local bge-small. Refuses a used out
dir (fix 2a).

--mock [v2_native|reference]: offline, $0, no network (tests and reproducible mock runs only): the fake OpenAI
clients with the cue-phrase agent (tests/dthin_golden.CueChat, key="stable": the filler hashes no clock- or
host-dependent text), the extractor MockLLM, hash embeddings, and the given drive core for D2 and R. The arm's
builder is the same; tests/s1_mock.py supplies the mock parts (flags.json "mock" names them).
M1 options (docs/MEMGEN_SPEC.md section 7; omega_harness/memgen.py, tools/memgen/plan.py); without them the run is
as before:
--plan PLAN.json: planted fact/callback pairs. The plan is checked before the run (tools/memgen/plan.check over
--plan-range LO,HI, default 40,190; any problem refuses the run before its folder is made). A planted reply that
fails the section 7 check, or fewer than 80 records between a fact and its callback, stops the run (status failed,
error "PlantRefused: <reason>"). A planned run writes memgen.json (record numbers, no text) and plants.json (for
tools/memgen/replay.py --generated). flags.json records plan_sha256 (of the file's bytes). Not with --resume.
--length short|long: the word-limit line in every agent's system prompt and the reply cap LENGTHS[...]["max_tokens"]
(not with --max-tokens); after the run the median words per agent record is checked against the group's limit
(short <= 80, long >= 250); a run outside it gets status failed ("length check: ...") and flags.json length_check.
--mock-memory recency|wmtm (with --mock): the memory of C, D, D2 and R in a mock run. recency (default) is
deterministic, so the run is byte-reproducible on any host. wmtm is the real WMTM with hash recall; it reads the
wall clock, so its runs are not byte-reproducible. The bounded_stimulus requirement applies to real runs and to
wmtm mock runs.
"""
import argparse
import json
import os
import sys
import time

# The vendored llm_clients builds its OpenAI/DeepSeek clients at import and needs some key string. S1-DS is $0
# on the hive endpoint only: a dummy key here means any accidental call to api.openai.com fails (401) instead
# of spending. A real OPENAI_API_KEY in the environment is dropped for the same reason.
os.environ["OPENAI_API_KEY"] = "s1-ds-no-openai"
os.environ.setdefault("DEEPSEEK_API_KEY", "s1-ds-unused")

from . import patch as _patch  # noqa: F401  (puts the vendored scaffold on sys.path)
from .config import arm_config
from . import hive_endpoint as he
from . import runmeta

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WMTM_ARMS = ("C", "D", "D2", "R")
SENSOR_ARMS = ("D2", "R")


def _commit():
    """HEAD (+dirty for tracked code changes outside results/); see runmeta.code_commit."""
    return runmeta.code_commit(REPO)


from .arms import (LazyC, ARMS, build, r_drive_config, _plain, _build_c, _build_d, _build_d2,  # noqa: F401
                   _build_r, _mkdirs_at_first_call)  # moved to omega_harness/arms.py (side-effect-free import)


# ───────────────────────── metadata ─────────────────────────
def relativize(obj, root):
    """Every string that is an absolute path inside root becomes a path relative to root (posix form)."""
    root = os.path.normpath(root)
    if isinstance(obj, dict):
        return {k: relativize(v, root) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [relativize(v, root) for v in obj]
    if isinstance(obj, str) and os.path.isabs(obj):
        p = os.path.normpath(obj)
        if p == root:
            return "."
        if p.startswith(root + os.sep):
            return os.path.relpath(p, root).replace(os.sep, "/")
    return obj


def absolute_paths(obj, found=None):
    """Absolute host paths left anywhere in a JSON value (flags.json lists them; none are expected)."""
    found = [] if found is None else found
    if isinstance(obj, dict):
        for v in obj.values():
            absolute_paths(v, found)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            absolute_paths(v, found)
    elif isinstance(obj, str) and obj.startswith("/") and (not any(c in obj for c in " \n\t")
                                                            or os.path.exists(obj)):
        found.append(obj)            # a host path with whitespace in it is caught when it exists on this host
    return found


HOST_PATH = "<host path, not recorded>"


def scrub_env_overrides(obj, root):
    """Environment overrides recorded in run flags (e.g. WMTMMemory's wmtm_env_overrides: WMTM_PATH, JOURNAL_DIR)
    keep their names, but a value that is an absolute host path outside the run folder becomes HOST_PATH. What
    such a path points at is recorded elsewhere by content (wmtm_commit for WMTM_PATH), so the run metadata holds no
    host path. Paths inside the run folder are made relative as everywhere else."""
    root = os.path.normpath(root)
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if isinstance(k, str) and k.endswith("_env_overrides") and isinstance(v, dict):
                out[k] = {ek: (HOST_PATH if isinstance(ev, str) and os.path.isabs(ev)
                               and relativize(ev, root) == ev else relativize(ev, root))
                          for ek, ev in v.items()}
            else:
                out[k] = scrub_env_overrides(v, root)
        return out
    if isinstance(obj, (list, tuple)):
        return [scrub_env_overrides(v, root) for v in obj]
    return obj


def relativize_omega_run(out):
    """omega_run.json (written by omega_harness.run, for R updated at close): paths relative to the run folder."""
    p = os.path.join(out, "omega_run.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        meta = json.load(f)
    rel = relativize(scrub_env_overrides(meta, out), out)
    rel["paths_relative_to"] = "the run folder (the folder holding this file)"
    with open(p, "w", encoding="utf-8") as f:
        json.dump(rel, f, indent=1)
    return rel


def thresholds_sha256(arm, pf):
    """The sensor thresholds file's sha256 a sensor arm ran with (from its run flags), else None."""
    if arm not in SENSOR_ARMS:
        return None
    ref = (pf or {}).get("sensor_thresholds") or {}
    return ref.get("sha256")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, help=f"one of {', '.join(ARMS)}")
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--rounds", type=int, default=200)
    ap.add_argument("--out", required=True)
    ap.add_argument("--topic", default=None)
    ap.add_argument("--model", default=he.DS_MODEL)
    ap.add_argument("--agents", type=int, default=3, choices=(2, 3, 4, 5), help="number of agents (M1: 2, 3 or 5)")
    ap.add_argument("--max-tokens", type=int, default=None,
                    help="reply cap for agent turns (main + reaction); default = vendored 200 (round 4: 512)")
    ap.add_argument("--mock", nargs="?", const="v2_native", default=None, choices=("v2_native", "reference"),
                    help="offline mock run (tests/s1_mock.py; no network, $0) with this drive core for D2 and R")
    ap.add_argument("--mock-memory", default="recency", choices=("recency", "wmtm"),
                    help="with --mock: memory of C/D/D2/R (recency: deterministic; wmtm: real WMTM, wall-clock dependent)")
    ap.add_argument("--mock-wm-turnover", default="on", choices=("on", "off"),
                    help="with --mock: WMTM wm_turnover in D2/R (off only to test the memory check; real runs: always on)")
    ap.add_argument("--resume", action="store_true", help="continue an existing run dir up to --rounds (vendored CONTINUE_MODE)")
    ap.add_argument("--plan", default=None, help="M1 plan file: planted fact/callback pairs (tools/memgen/plan.py)")
    ap.add_argument("--plan-range", default=None, help="LO,HI rounds for the plan check (default 40,190)")
    ap.add_argument("--length", default=None, choices=("short", "long"), help="M1 message length (MEMGEN_SPEC.md s7)")
    a = ap.parse_args(argv)
    plan = plan_sha = None
    if a.plan_range is not None and not a.plan:
        raise SystemExit("--plan-range needs --plan")
    if a.length and a.max_tokens is not None:
        raise SystemExit("refusing: --length sets the reply cap; do not combine it with --max-tokens")
    if a.plan:
        if a.resume:
            raise SystemExit("refusing: --plan with --resume is not supported (the plan state is not restored)")
        import hashlib
        if REPO not in sys.path:
            sys.path.insert(0, REPO)
        from tools.memgen import plan as _plan
        with open(a.plan, "rb") as f:
            raw = f.read()
        plan_sha = hashlib.sha256(raw).hexdigest()
        try:
            plan = json.loads(raw.decode("utf-8"))
        except ValueError as e:
            raise SystemExit(f"refused: plan file is not JSON ({type(e).__name__})")
        lo, hi = (int(x) for x in a.plan_range.split(",")) if a.plan_range else (_plan.LO, _plan.HI)
        probs = _plan.check(plan, a.agents, lo=lo, hi=hi, rounds=a.rounds)
        if probs:
            raise SystemExit("refused: plan check failed (tools/memgen/plan.py):\n  " + "\n  ".join(probs))
    if a.length:
        from .memgen import LENGTHS
        a.max_tokens = LENGTHS[a.length]["max_tokens"]
    if a.mock_memory != "recency" and not a.mock:
        raise SystemExit("--mock-memory needs --mock")
    if a.mock_wm_turnover != "on" and not a.mock:
        raise SystemExit("--mock-wm-turnover needs --mock")
    arm = a.arm.upper()
    if arm not in ARMS:
        raise SystemExit(f"unknown arm {a.arm!r}: one of {', '.join(ARMS)}")
    out = os.path.abspath(a.out)
    if a.resume:
        if arm == "D":
            raise SystemExit("refusing --resume for arm D: LazyD store resume is not supported on this path")
        if not (os.path.isdir(out) and os.path.exists(os.path.join(out, "transcript.txt"))):
            raise SystemExit(f"refusing --resume: {out} has no transcript.txt to continue")
    elif os.path.lexists(out) and os.listdir(out):
        raise SystemExit(f"refusing: {out} exists and is not empty")
    os.makedirs(out, exist_ok=True)
    mock = None
    if a.mock:
        tests_dir = os.path.join(REPO, "tests")
        if tests_dir not in sys.path:
            sys.path.insert(0, tests_dir)
        import s1_mock as mock
        url = mock.install(memory=a.mock_memory, turnover=a.mock_wm_turnover == "on")
        kw = dict(seed=a.seed, total_rounds=a.rounds, out_dir=out)          # the vendored clients, faked
        if a.agents != 3:
            kw["agent_models"] = ("gpt-4o-mini",) * a.agents                  # the vendored default id, faked
        kw["max_tokens"] = a.max_tokens
    else:
        he.STATS_PATH = os.path.join(out, "chat_stats.json")
        if a.resume and os.path.exists(he.STATS_PATH):   # keep usage counts of the killed part across a resume
            prev = json.load(open(he.STATS_PATH))
            for k, v in prev.items():
                if k in he.STATS and isinstance(v, (int, float)):   # counters only; the 't' timestamp is not summed
                    he.STATS[k] = he.STATS.get(k, 0) + v
        url = he.install_chat()
        kw = dict(seed=a.seed, total_rounds=a.rounds, out_dir=out, agent_models=(a.model,) * a.agents,
                  referee_model=a.model, embed_fn=he.bge_embed_fn)
        kw["max_tokens"] = a.max_tokens
        if a.resume:
            kw["resume"] = True
    cfg, lazy, builder = build(arm, a, out, kw, mock)
    if plan is not None:
        cfg.plan = plan
    if a.length:
        cfg.length = a.length
    zero = 0
    start_commit = _commit()          # the code this run starts with (before any round)
    t0 = time.time()
    from . import run as hrun
    import signal

    class Terminated(Exception):
        pass

    def _on_term(signum, frame):                # clean stop: still write gate.json + flags.json (chat_stats)
        raise Terminated(f"signal {signum}")
    signal.signal(signal.SIGTERM, _on_term)
    status, err = "ok", None
    pf = None
    _stdout = sys.stdout   # vendored runner swaps sys.stdout and does not restore it on an exception
    try:
        hrun.run(cfg)
    except Exception as e:                      # includes guard.EmbeddingFailure (zero embedding)
        status, err = "failed", f"{type(e).__name__}: {e}"
        if "EmbeddingFailure" in type(e).__name__:
            zero = 1
    finally:
        sys.stdout = _stdout
        if lazy is not None:
            try:                                # before close: R's drive status asks the live cores
                pf = json.loads(json.dumps(lazy.run_flags() or {}, default=str))
            except Exception as e:  # noqa: BLE001 - recorded; the close below must still run
                pf = {"run_flags_error": f"{type(e).__name__}: {e}"}
            lazy.close()
    meta = relativize_omega_run(out)
    recs, rounds_done = runmeta.transcript_stats(out)
    bounded = pf.get("bounded_stimulus") if pf else None
    wmtm_required = arm in WMTM_ARMS and (mock is None or mock.MEMORY == "wmtm")
    if wmtm_required and status == "ok" and bounded is not True:
        status, err = "failed", f"arm {arm}: WMTM bounded_stimulus is {bounded!r}, required true"
    turnover = pf.get("wm_turnover") if pf else None
    if arm in SENSOR_ARMS and mock is None and status == "ok" and turnover is not True:
        status, err = "failed", f"arm {arm}: WMTM wm_turnover is {turnover!r}, required true"
    memgen_flags = None
    if plan is not None or a.length:
        memgen_flags = {"plan_sha256": plan_sha, "length": a.length}
        recs_m = []
        if os.path.exists(os.path.join(out, "transcript.jsonl")):
            with open(os.path.join(out, "transcript.jsonl"), encoding="utf-8") as f:
                recs_m = [json.loads(x) for x in f if x.strip()]
        if plan is not None:
            from . import memgen
            memgen.RESULT["plan_sha256"] = plan_sha            # of the plan file's bytes, as in flags.json
            memgen_flags["plant_retries"] = memgen.RESULT.get("plant_retries")
        if plan is not None and status == "ok":
            try:
                memgen_flags["plants"] = len(memgen.write_run_files(out, plan, recs_m))
            except ValueError as e:
                status, err = "failed", f"plants: {e}"
        elif plan is not None:
            with open(os.path.join(out, "memgen.json"), "w", encoding="utf-8") as f:
                json.dump({"plan_sha256": memgen.RESULT.get("plan_sha256"), "agents": memgen.RESULT.get("agents"),
                           "pairs": memgen.RESULT.get("pairs"), "plant_retries": memgen.RESULT.get("plant_retries"),
                           "stopped": True}, f, indent=1)
        if a.length:
            from .memgen import length_check
            lc = memgen_flags["length_check"] = length_check(recs_m, a.length)
            if status == "ok" and not lc["ok"]:
                status, err = "failed", (f"length check: median {lc['median_words']} words, group {a.length} "
                                         f"needs {lc['limit']}")
    thr = thresholds_sha256(arm, pf)
    if arm in SENSOR_ARMS and status == "ok" and not thr:
        status, err = "failed", f"arm {arm}: no sensor thresholds sha256 in the run flags"
    # gate.json was written by the harness (omega_harness/gate.py, INTERFACES s6) from the real index counts.
    # Only run-status keys are added; the harness fields are never overwritten. A failed/short run fails
    # pipeline.gate_ok through status/rounds_done. Missing gate.json stays missing.
    runmeta.annotate_gate(out, status=status, rounds_done=rounds_done, rounds_target=a.rounds,
                          transcript_records=recs, driver_embedding_failure=bool(zero))
    flags = {"arm": arm, "arm_label": ARMS[arm][1], "builder": builder, "seed": a.seed, "topic": cfg.topic,
             "agent_models": list(cfg.agent_models) if cfg.agent_models else None,
             "referee_model": cfg.referee_model, "endpoint": url,
             "recall_embedder": mock.EMBEDDER if mock else "BAAI/bge-small-en-v1.5 (local, pinned)",
             "metric_embedder": "WhereIsAI/UAE-Large-V1",
             "max_output_tokens": a.max_tokens if a.max_tokens is not None else 200,
             "start_commit": start_commit, "end_commit": _commit(), "rounds": a.rounds,
             "elapsed_s": round(time.time() - t0, 1),
             "chat_stats": None if mock else dict(he.STATS), "status": status, "error": err,
             "bounded_stimulus": bounded, "wm_turnover": turnover,
             "wmtm_commit": pf.get("wmtm_commit") if pf else None, "sensor_thresholds_sha256": thr,
             "provider_flags": relativize(scrub_env_overrides(pf, out), out) if pf is not None else None,
             "mock": mock.describe(a.mock) if mock else None}
    if memgen_flags is not None:                # M1 options only; absent keys = the run used none of them
        flags["memgen"] = memgen_flags
    flags["absolute_paths_outside_run"] = sorted(set(absolute_paths(meta or {}) + absolute_paths(flags)))
    with open(os.path.join(out, "flags.json"), "w", encoding="utf-8") as f:
        json.dump(flags, f, indent=1, default=str)
    print(json.dumps({"out": out, "arm": arm, "builder": builder, "status": status, "records": recs,
                      "rounds_done": rounds_done, "err": err}))
    return 0 if status == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
