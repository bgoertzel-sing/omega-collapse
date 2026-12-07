"""runs/<run_id>/gate.json: the S0 sanity gate (docs/INTERFACES.md section 6).

    {"seed": int, "zero_embeddings": int, "records_written": int, "records_indexed": int}

The harness writes it at the end of every run from its own counters (omega_harness/gate.py).
For runs that finished without one:

    python3 -m omega_collapse.gate --backfill runs/<run_id>

derives the same fields from what the run left on disk:
- records_written: records in the agents' memory logs (<NAME>_log.txt, one JSON record per add) that the
  vendored MemoryStore.add would index (same type/prefix filter as simulation/memory.py);
- records_indexed: those records found again in the run's index (rag_database/, one chromadb collection per
  agent), matched by (round, type, content), never copied from records_written;
- zero_embeddings: all-zero vectors stored in the index.
A field that cannot be derived truthfully means no file is written and the reason is printed (exit 2).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

FIELDS = ("seed", "zero_embeddings", "records_written", "records_indexed")

# simulation/memory.py (vendored sha 39f2c712): which records MemoryStore.add embeds and indexes.
ALLOWED_TYPES = {"main_output", "reaction_output", "incoming_msg"}
SKIP_PREFIXES = ("(ref note)", "(group step1)", "(group invitation)", "(group upgrade)", "(fallback)")


class GateRefused(RuntimeError):
    """A gate field cannot be derived truthfully; no gate.json is written."""


def indexable(record: dict) -> bool:
    """True iff the vendored MemoryStore.add goes on to embed and index this record."""
    rtype = record.get("type", "")
    if rtype not in ALLOWED_TYPES:
        return False
    if rtype == "incoming_msg":
        raw = (record.get("content") or "").strip()
        body = raw.split(":", 1)[1].strip() if ":" in raw else raw
        if body.lower().startswith(SKIP_PREFIXES):
            return False
    return True


def record_key(rec: dict) -> tuple:
    """Identity of a written record in the index: the vendored add stores the record's own round/type/content
    in the chromadb metadata (round defaults to 0)."""
    return (int(rec.get("round", 0) or 0), str(rec.get("type", "")), str(rec.get("content", "")))


def is_zero(vec) -> bool:
    if vec is None:
        return True
    vals = vec.tolist() if hasattr(vec, "tolist") else list(vec)
    return (not vals) or not any(float(x) != 0.0 for x in vals)


def check_fields(g: dict) -> dict:
    """Return g with exactly FIELDS as ints >= 0; raise GateRefused otherwise (never fill a default)."""
    out = {}
    for k in FIELDS:
        v = g.get(k)
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            raise GateRefused(f"field {k} is {v!r}, not a non-negative int")
        out[k] = v
    return out


def write_gate(run_dir, g: dict) -> Path:
    g = check_fields(g)
    p = Path(run_dir) / "gate.json"
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(g) + "\n", encoding="utf-8")
    os.replace(tmp, p)
    return p


def match_index(col, written_keys) -> tuple:
    """Query one chromadb collection. Returns (records_indexed, zero_embeddings): how many of written_keys
    (a multiset) are found in the collection by record_key, and how many stored vectors are all zeros."""
    got = col.get(include=["metadatas", "embeddings"])
    metas = got.get("metadatas") or []
    embs = got.get("embeddings")
    embs = [] if embs is None else list(embs)
    if len(embs) != len(metas):
        raise GateRefused(f"collection {col.name}: {len(metas)} metadatas but {len(embs)} embeddings")
    in_index = Counter(record_key(m or {}) for m in metas)
    want = Counter(written_keys)
    found = sum(min(n, in_index[k]) for k, n in want.items())
    return found, sum(1 for e in embs if is_zero(e))


def read_log(path: Path) -> list:
    recs = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError as e:
                raise GateRefused(f"{path.name} line {i} is not JSON ({e.msg})") from None
            if not isinstance(r, dict):
                raise GateRefused(f"{path.name} line {i} is not a record")
            recs.append(r)
    return recs


# Vendored config.TOTAL_ROUND at the sha the harness records in omega_run.json; a run started without --rounds
# stores total_rounds=None and ran this many rounds (tests/test_gate.py checks it against simulation.config).
VENDORED_TOTAL_ROUND = {"39f2c712a0808b2a13912705eb4c4a279b74ac25": 200}
_ROUND_DONE = re.compile(r"^\[Round (\d+)\] \(")


def resolve_total_rounds(meta: dict) -> int:
    tr = meta.get("total_rounds")
    if tr is None:
        sha = meta.get("vendored_sha")
        if sha not in VENDORED_TOTAL_ROUND:
            raise GateRefused(f"zero_embeddings: omega_run.json has total_rounds=None and vendored_sha={sha!r}, "
                              "whose default round count is not known, so an early stop cannot be ruled out")
        return VENDORED_TOTAL_ROUND[sha]
    if isinstance(tr, bool) or not isinstance(tr, int) or tr < 1:
        raise GateRefused(f"zero_embeddings: omega_run.json has total_rounds={tr!r}, so an early stop cannot be "
                          "ruled out")
    return tr


def check_transcript_complete(run_dir: Path, total_rounds: int) -> None:
    """zero_embeddings also counts retrieval-query vectors, which leave nothing on disk. The guard aborts a run on
    the first zero vector, so a run that stopped early may have hit one; refuse it (never guess).
    Completion marker: the vendored runner (runner.py:171) calls env.print_log() only after a round completes, so
    transcript.txt has "[Round N] (" lines exactly for completed rounds. Complete = rounds 1..total_rounds all there.
    (Turn counts per round vary in real runs, e.g. no reactions after a non-interaction, so they are not used.)"""
    path = run_dir / "transcript.txt"
    if not path.exists():
        raise GateRefused("zero_embeddings: transcript.txt is missing, so an early stop (possibly on a zero "
                          "retrieval-query vector) cannot be ruled out")
    done = set()
    try:
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                m = _ROUND_DONE.match(line)
                if m:
                    done.add(int(m.group(1)))
    except (OSError, UnicodeDecodeError) as e:
        raise GateRefused(f"zero_embeddings: transcript.txt unreadable ({e})") from None
    missing = sorted(set(range(1, total_rounds + 1)) - done)
    if missing:
        raise GateRefused(f"zero_embeddings: the run did not complete ({total_rounds - len(missing)} of "
                          f"{total_rounds} rounds have their end-of-round log in transcript.txt; first missing "
                          f"round {missing[0]}), and the disk does not record whether it stopped on an all-zero "
                          "retrieval-query vector (such a run fails the gate)")


def backfill(run_dir) -> dict:
    """Derive gate fields from disk. Raises GateRefused with the reason if any field is not derivable."""
    import shutil
    import tempfile
    run_dir = Path(run_dir)
    if not run_dir.is_dir():
        raise GateRefused(f"{run_dir} is not a directory")
    meta = run_dir / "omega_run.json"
    if not meta.exists():
        raise GateRefused("seed: omega_run.json is missing")
    try:
        meta_d = json.loads(meta.read_text(encoding="utf-8"))
        seed = meta_d.get("seed")
    except (json.JSONDecodeError, OSError, AttributeError) as e:
        raise GateRefused(f"seed: omega_run.json unreadable ({e})") from None
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise GateRefused(f"seed: omega_run.json has seed={seed!r}")
    check_transcript_complete(run_dir, resolve_total_rounds(meta_d))
    logs = sorted(run_dir.glob("*_log.txt"))
    if not logs:
        raise GateRefused("records_written: no <NAME>_log.txt memory logs in the run directory")
    written = {p.name[:-len("_log.txt")]: [record_key(r) for r in read_log(p) if indexable(r)] for p in logs}
    rag = run_dir / "rag_database"
    if not rag.is_dir():
        raise GateRefused("records_indexed: rag_database/ (the index) is missing")
    from chromadb import PersistentClient
    from chromadb.api.shared_system_client import SharedSystemClient
    indexed = zeros = 0
    with tempfile.TemporaryDirectory(prefix="gate_bf_") as td:
        copy = Path(td) / "rag_database"          # never open (or migrate) the run's own index
        shutil.copytree(rag, copy)
        SharedSystemClient.clear_system_cache()
        try:
            client = PersistentClient(path=str(copy))
            names = {c if isinstance(c, str) else c.name for c in client.list_collections()}
            for agent, keys in written.items():
                if agent not in names:
                    if keys:
                        raise GateRefused(f"records_indexed: no index collection for {agent} "
                                          f"({len(keys)} records written)")
                    continue
                f, z = match_index(client.get_collection(agent), keys)
                indexed += f
                zeros += z
            for extra in sorted(names - set(written)):   # vectors stored without a log still count for zeros
                zeros += match_index(client.get_collection(extra), [])[1]
        finally:
            SharedSystemClient.clear_system_cache()
    n_written = sum(len(k) for k in written.values())
    if indexed < n_written:
        # The guard aborts a run on its first all-zero (or failed) memory vector, and such a record is logged but
        # never indexed. Disk does not say which it was, so zero_embeddings is not derivable for this run.
        raise GateRefused(f"zero_embeddings: {n_written - indexed} of {n_written} written records are not in the "
                          "index, and the disk does not record whether their vectors were all zeros or the "
                          "embedding call failed (the run fails the gate either way)")
    return {"seed": seed, "zero_embeddings": zeros, "records_written": n_written, "records_indexed": indexed}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m omega_collapse.gate", description=__doc__.split("\n")[0])
    ap.add_argument("--backfill", metavar="RUN_DIR", required=True,
                    help="derive runs/<run_id>/gate.json from what a finished run left on disk")
    ap.add_argument("--force", action="store_true", help="overwrite an existing gate.json")
    a = ap.parse_args(argv)
    run_dir = Path(a.backfill)
    if (run_dir / "gate.json").exists() and not a.force:
        print(f"REFUSED {run_dir}: gate.json already exists (the harness wrote it; --force to overwrite)")
        return 2
    try:
        g = backfill(run_dir)
    except GateRefused as e:
        print(f"REFUSED {run_dir}: no gate.json written. {e}")
        return 2
    p = write_gate(run_dir, g)
    print(f"WROTE {p} {json.dumps(g)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
