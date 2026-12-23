"""Replays one arm R transcript through the memory and stores each agent's reads (docs/SENSOR_CHECK_PLAN.md, section 6).

Same record loop and fixed clock as tools/memgen/replay.py (credit: OmegaRunner's M1). A read is taken inside
context_for, after the others' past-round turns are written and before the new task is used for recall, so the coming
move can't touch its own "before". Needs PYTHONHASHSEED=0, WMTM_PATH (the frozen M3 commit) and WMTM_WM_TURNOVER=1.
Usage: python -m tools.sensor_check.read_memory RUN_DIR OUT_JSON      (OUT holds word lists: keep it out of the repo)
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

LINE = re.compile(r"^\[round (\d+)\] ([^:]+):\s*(.*)$", re.S)
ROUNDS = 200


def snapshot(residents, turn_of, tokenize, is_open):
    """[(id, content, sti)] -> item dicts. Items that aren't an utterance of the transcript are left out."""
    out = []
    for iid, content, sti in residents:
        m = LINE.match(content.strip())
        key = m and (int(m.group(1)), m.group(2).strip(), " ".join(m.group(3).split())[:80])
        if key in turn_of:
            out.append({"iid": f"{turn_of[key]}", "speaker": key[1], "rnd": key[0], "turn": turn_of[key], "sti": float(sti),
                        "toks": sorted(tokenize(m.group(3))), "is_open": bool(is_open(m.group(3)))})
    return sorted({o["iid"]: o for o in out}.values(), key=lambda o: o["turn"])


def turns(recs):
    out = {}
    for t, r in enumerate(recs):
        out.setdefault((int(r["round"]), r["speaker"], " ".join(r["text"].split())[:80]), t)
    return out


def allowed_kinds(log):
    """(round, agent) -> the kinds arm R could draw, from the run's controller_log.jsonl."""
    from omega_harness.drive import KIND_NAMES
    return {(int(r["round"]), r["agent"]): [KIND_NAMES[k] for k in r.get("admissible") or []]
            for r in log if r.get("event") == "move"}


def read_run(recs, mem, tokenize, is_open, allowed, topic=""):
    agents, turn_of, seen, last, reads = sorted({r["speaker"] for r in recs}), turns(recs), set(), None, []
    now = {}

    def hook(a):
        inner = mem.mem[a].context_for

        def context_for(prompt, *p, **k):
            orch = mem.mem[a].orchestrator
            res = [(i.id, i.content, i.attention.sti) for i in orch.store.get_active_set()] if orch else []
            items = snapshot(res, turn_of, tokenize, is_open)
            reads.append({"agent": a, **now, "n_resident": len(res), "items": items})
            return inner(prompt, *p, **k)
        mem.mem[a].context_for = context_for
    for a in agents:
        hook(a)
    for rec in recs:
        rnd, spk, mv = int(rec["round"]), rec["speaker"], rec.get("move") or {}
        if (rnd, spk) not in seen:
            seen.add((rnd, spk))
            now.update(round=rnd, kind=mv.get("kind"), allowed=allowed.get((rnd, spk), []))
            if mv and mv["kind"] not in now["allowed"]:
                raise SystemExit(f"refused: round {rnd}: the move isn't among the allowed kinds of the controller log")
            q = mv.get("task") or last or topic
            mem.context_for(spk, q, hide_round=rnd) if mv.get("hide_current_round") else mem.context_for(spk, q)
        for a in agents:
            mem.observe(a, rec)
        last = rec["text"]
    if len(reads) != len(seen):
        raise SystemExit(f"refused: {len(reads)} reads for {len(seen)} turns")
    return reads


def main(run_dir, out):
    if os.environ.get("PYTHONHASHSEED") != "0" or os.environ.get("WMTM_WM_TURNOVER") != "1":
        raise SystemExit("refused: set PYTHONHASHSEED=0 and WMTM_WM_TURNOVER=1")
    wpath, run = os.environ["WMTM_PATH"], Path(run_dir)
    os.environ.setdefault("OMEGA_ALLOW_WMTM_DRIFT", "1")
    sys.path.insert(0, wpath)
    git = lambda *a: subprocess.run(["git", "-C", wpath, *a], capture_output=True, text=True, check=True).stdout.strip()
    if git("status", "--porcelain"):
        raise SystemExit("refused: the WMTM checkout is dirty")
    from tools.memgen import replay as m1
    m1.install_clock()
    trips = m1.count_budget_trips()
    from omega_collapse.memgoal.wmtm_memory import WMTMMemory
    from wmtm.recall_bridge import RecallBridge
    from tools.sensor_replay.units import objections, questions
    recs = [json.loads(l) for l in (run / "transcript.jsonl").open(encoding="utf-8") if l.strip()]
    if max(int(r["round"]) for r in recs) < ROUNDS:
        raise SystemExit(f"refused: the run ends before round {ROUNDS}")
    fl = run / "flags.json"
    mem = WMTMMemory(Path(tempfile.mkdtemp(prefix="sensor_check_")), sorted({r["speaker"] for r in recs}))
    reads = read_run(recs, mem, RecallBridge._tokenize, lambda t: questions(t) or objections(t),
                     allowed_kinds(map(json.loads, (run / "controller_log.jsonl").open(encoding="utf-8"))),
                     json.loads(fl.read_text()).get("topic", "") if fl.exists() else "")
    mem.close()
    if trips[0]:
        raise SystemExit(f"refused: {trips[0]} budget trips")
    Path(out).write_text(json.dumps({
        "run": run.name, "wmtm": git("rev-parse", "HEAD"), "agents": len({r["speaker"] for r in recs}),
        "median_words": statistics.median(len(r["text"].split()) for r in recs),
        "transcript_sha256": hashlib.sha256((run / "transcript.jsonl").read_bytes()).hexdigest(), "reads": reads}))
    print(run.name, "reads", len(reads), "mean parsed items", round(sum(len(r["items"]) for r in reads) / len(reads), 1))


if __name__ == "__main__":
    main(*sys.argv[1:3])
