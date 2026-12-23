"""Replays one arm R transcript through the memory and stores each agent's reads (docs/SENSOR_CHECK_PLAN.md, section 6).

Same record loop and fixed clock as tools/memgen/replay.py (credit: OmegaRunner's M1). The memory takes new
turns into its store only inside context_for, in the same pass that recalls items for the new task. So each read is a side
read: a forked copy of the agent's memory gets a fixed neutral prompt and is thrown away. It holds everything up to the
previous round, the coming move can't touch its own "before", and the replay itself goes on unchanged.
Needs PYTHONHASHSEED=0, WMTM_PATH (the frozen M3 commit) and WMTM_WM_TURNOVER=1.
Usage: python -m tools.sensor_check.read_memory RUN_DIR OUT_JSON      (OUT holds word lists: keep it out of the repo)
"""
from __future__ import annotations

import hashlib
import json
import os
import pickle
import re
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

LINE = re.compile(r"^\[round (\d+)\] ([^:]+):\s*(.*)$", re.S)
ROUNDS = 200
MAX_STALE = 0.01         # of a run's reads that may lack a turn of the round before
NEUTRAL = "Please continue the conversation."      # the side read's prompt, the same for every read
MAX_UNMAPPED = 0.01      # of a run's resident items, summed over its reads


def unesc(s):
    """Undo WMTM's escaping of stored contents (backslash and double quote; esc() in tools/memgen/replay.py)."""
    return re.sub(r'\\(["\\])', r"\1", s)


def start(text):
    return " ".join(text.split())[:80]


def snapshot(residents, turn_of, tokenize, is_open, asked=()):
    """[(id, content, sti)] -> (item dicts, counts). An item is matched to its turn unescaped first, then as stored.
    Not matched: "bare" = a turn's text without the "[round N] speaker:" line (an agent's own turn is also held so);
    "task" = a prompt this agent was given earlier (asked; the memory also holds its queries); "unmapped" = anything else."""
    out, texts, n = [], {k[2] for k in turn_of}, {"bare": 0, "task": 0, "unmapped": 0}
    asked = {start(q) for q in asked}
    for iid, content, sti in residents:
        for c in (unesc(content), content):
            m = LINE.match(c.strip())
            key = m and (int(m.group(1)), m.group(2).strip(), start(m.group(3)))
            if key in turn_of:
                out.append({"iid": f"{turn_of[key]}", "speaker": key[1], "rnd": key[0], "turn": turn_of[key],
                            "sti": float(sti), "toks": sorted(tokenize(m.group(3))), "is_open": bool(is_open(m.group(3)))})
                break
        else:
            forms = {start(unesc(content)), start(content)}
            n["bare" if forms & texts else "task" if forms & asked else "unmapped"] += 1
    return sorted({o["iid"]: o for o in out}.values(), key=lambda o: o["turn"]), n


def coverage(reads):
    """Share of the resident items, over all reads of a run, that are bare copies, task prompts or unmapped; refuses a mapping gap."""
    total = sum(r["n_resident"] for r in reads)
    if not total:
        raise SystemExit("refused: the memory held nothing in any read")
    out = {"resident": total, **{f"{k}_share": sum(r[k] for r in reads) / total for k in ("bare", "task", "unmapped")}}
    if out["unmapped_share"] > MAX_UNMAPPED:
        raise SystemExit(f"refused: {out['unmapped_share']:.1%} of the resident items match no turn, copy or task prompt (limit {MAX_UNMAPPED:.0%})")
    return out


def side_read(w, inner, n_agents, trips=(0,)):
    """[(id, content, sti)] that agent memory w holds once it has taken in the past rounds; w and its files stay as they were."""
    state = Path(w.state_dir)
    with tempfile.TemporaryDirectory(prefix="side_read_") as tmp:
        shutil.copytree(state, Path(tmp) / "state")
        rd, wr = os.pipe()
        pid = os.fork()
        if pid == 0:
            code = 1
            try:
                os.close(rd)
                signal.alarm(600)       # a hung child dies, and the run is refused
                before = trips[0]
                os.environ["WMTM_WM_TURNOVER_RECENT"] = str(n_agents)     # default 3: too few for a round of 5
                inner(NEUTRAL)
                orch = w.orchestrator
                res = [(i.id, i.content, float(i.attention.sti)) for i in orch.store.get_active_set()] if orch else []
                with os.fdopen(wr, "wb") as f:
                    pickle.dump((res, trips[0] - before), f)
                code = 0
            finally:
                os._exit(code)
        os.close(wr)
        with os.fdopen(rd, "rb") as f:
            data = f.read()
        status = os.waitpid(pid, 0)[1]
        shutil.rmtree(state)
        shutil.copytree(Path(tmp) / "state", state)
    if status or not data:
        raise SystemExit("refused: a side read failed")
    res, tripped = pickle.loads(data)
    if tripped:
        raise SystemExit("refused: a budget trip in a side read")
    return res


def fresh(reads, recs):
    """Shares of the reads after round 1 that lack the agent's own turn, or any turn, of the round before; refuses a stale run."""
    prev = {}
    for t, r in enumerate(recs):
        prev.setdefault(int(r["round"]), {})[t] = r["speaker"]
    own = anyone = n = 0
    for x in reads:
        want = prev.get(x["round"] - 1)
        if not want:
            continue
        n += 1
        missing = set(want) - {i["turn"] for i in x["items"]}
        anyone += bool(missing)
        own += any(want[t] == x["agent"] for t in missing)
    out = {"own_previous_missing_share": own / max(n, 1), "previous_round_missing_share": anyone / max(n, 1)}
    if out["previous_round_missing_share"] > MAX_STALE:
        raise SystemExit(f"refused: {anyone} of {n} reads lack a turn of the round before (limit {MAX_STALE:.0%})")
    return out


def turns(recs):
    out = {}
    for t, r in enumerate(recs):
        out.setdefault((int(r["round"]), r["speaker"], start(r["text"])), t)
    return out


def allowed_kinds(log):
    """(round, agent) -> the kinds arm R could draw, from the run's controller_log.jsonl."""
    from omega_harness.drive import KIND_NAMES
    return {(int(r["round"]), r["agent"]): [KIND_NAMES[k] for k in r.get("admissible") or []]
            for r in log if r.get("event") == "move"}


def read_run(recs, mem, tokenize, is_open, allowed, topic="", trips=(0,)):
    agents, turn_of, seen, last, reads = sorted({r["speaker"] for r in recs}), turns(recs), set(), None, []
    now, asked = {}, {a: {NEUTRAL} for a in agents}

    def hook(a):
        inner = mem.mem[a].context_for

        def context_for(prompt, *p, **k):
            res = side_read(mem.mem[a], inner, len(agents), trips)
            items, n = snapshot(res, turn_of, tokenize, is_open, asked[a])
            reads.append({"agent": a, **now, "n_resident": len(res), **n, "items": items})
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
            asked[spk].add(q)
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
                     json.loads(fl.read_text()).get("topic", "") if fl.exists() else "", trips)
    mem.close()
    if trips[0]:
        raise SystemExit(f"refused: {trips[0]} budget trips")
    cover = {**coverage(reads), **fresh(reads, recs)}
    Path(out).write_text(json.dumps({
        "run": run.name, "wmtm": git("rev-parse", "HEAD"), "agents": len({r["speaker"] for r in recs}),
        "median_words": statistics.median(len(r["text"].split()) for r in recs),
        "transcript_sha256": hashlib.sha256((run / "transcript.jsonl").read_bytes()).hexdigest(), "coverage": cover,
        "reads": reads}))
    print(run.name, "reads", len(reads), "mean parsed items", round(sum(len(r["items"]) for r in reads) / len(reads), 1),
          "unmapped share", round(cover["unmapped_share"], 4), "bare copies", round(cover["bare_share"], 4),
          "task prompts", round(cover["task_share"], 4),
          "reads lacking a turn of the round before", round(cover["previous_round_missing_share"], 4))


if __name__ == "__main__":
    main(*sys.argv[1:3])
