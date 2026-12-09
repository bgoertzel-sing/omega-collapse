"""Run metadata shared by the S1 drivers (s1_oa.py, s1_run.py).

- code_commit(): HEAD of the repo plus "+dirty" if a TRACKED file OUTSIDE results/ has uncommitted
  changes. Results files edited while a run is going do not mark the code dirty; untracked files never do.
  The drivers call it once BEFORE the run (flags.json start_commit = the code the run started with) and
  once after (end_commit, informational).
- annotate_gate(out, ...): adds the driver's run-status fields to the gate.json that the harness
  (omega_harness/gate.finish) wrote from the real vector-store counts. The harness fields
  (seed, zero_embeddings, records_written, records_indexed) are NEVER changed here. A missing gate.json stays
  missing (the pipeline then fails the run). A failed or short run fails the pipeline gate via
  status / rounds_done (omega_collapse.eval.pipeline.gate_ok), not via rewritten counts.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _find_git():
    """OMEGA_GIT, else git on PATH, else <repo>/../bin/git (this container has no git on PATH)."""
    g = os.environ.get("OMEGA_GIT") or shutil.which("git")
    if g:
        return g
    alt = os.path.join(os.path.dirname(REPO), "bin", "git")
    return alt if os.path.exists(alt) else "git"


GIT = _find_git()
HARNESS_FIELDS = ("seed", "zero_embeddings", "records_written", "records_indexed")


def code_commit(repo: str = REPO):
    """'<sha>' or '<sha>+dirty' (tracked changes outside results/); None if git is unavailable."""
    try:
        h = subprocess.run([GIT, "-C", repo, "rev-parse", "HEAD"], capture_output=True, text=True,
                           timeout=10).stdout.strip()
        if not h:
            return None
        d = subprocess.run([GIT, "-C", repo, "status", "--porcelain", "--untracked-files=no", "--", ".",
                            ":(exclude)results"], capture_output=True, text=True, timeout=10).stdout.strip()
        return h + ("+dirty" if d else "")
    except Exception:
        return None


def transcript_stats(out: str):
    """(records, max round) of <out>/transcript.jsonl; (0, 0) if absent."""
    jp = os.path.join(out, "transcript.jsonl")
    if not os.path.exists(jp):
        return 0, 0
    rounds = [json.loads(l)["round"] for l in open(jp) if l.strip()]
    return len(rounds), max(rounds, default=0)


def annotate_gate(out: str, *, status: str, rounds_done: int, rounds_target: int, transcript_records: int,
                  driver_embedding_failure: bool = False):
    """Add run-status keys to the harness gate.json; return the dict, or None if there is no gate.json."""
    gp = os.path.join(out, "gate.json")
    if not os.path.exists(gp):
        return None
    gate = json.load(open(gp))
    before = {k: gate.get(k) for k in HARNESS_FIELDS}
    gate.update({"status": status, "rounds_done": int(rounds_done), "rounds_target": int(rounds_target),
                 "transcript_records": int(transcript_records),
                 "driver_embedding_failure": bool(driver_embedding_failure)})
    assert {k: gate.get(k) for k in HARNESS_FIELDS} == before   # harness fields untouched
    tmp = gp + ".tmp"
    with open(tmp, "w") as f:
        json.dump(gate, f, indent=1)
    os.replace(tmp, gp)
    return gate
