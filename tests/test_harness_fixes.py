"""Harness fixes: start_commit, gate.json annotated (never overwritten), gate_ok refuses bad runs."""
import json
import os
import subprocess

import pytest

import fake_openai
from omega_harness import runmeta
from omega_collapse.eval.pipeline import gate_ok


def _gate(d, **g):
    base = {"seed": 0, "zero_embeddings": 0, "records_written": 10, "records_indexed": 10}
    base.update(g)
    (d / "gate.json").write_text(json.dumps(base))
    return d


def test_annotate_keeps_harness_fields_and_short_run_fails(tmp_path):
    _gate(tmp_path, records_written=10, records_indexed=10)
    g = runmeta.annotate_gate(str(tmp_path), status="ok", rounds_done=150, rounds_target=200, transcript_records=450)
    assert g["records_indexed"] == 10 and g["records_written"] == 10          # never rewritten
    ok, why = gate_ok(tmp_path)
    assert not ok and "short run" in why


def test_failed_status_fails_gate(tmp_path):
    _gate(tmp_path)
    runmeta.annotate_gate(str(tmp_path), status="spend_cap", rounds_done=200, rounds_target=200, transcript_records=1)
    assert gate_ok(tmp_path) == (False, "run status=spend_cap")


def test_complete_run_passes_and_unannotated_gate_still_works(tmp_path):
    _gate(tmp_path)
    assert gate_ok(tmp_path) == (True, "ok")                                   # old-format gate.json
    runmeta.annotate_gate(str(tmp_path), status="ok", rounds_done=200, rounds_target=200, transcript_records=600)
    assert gate_ok(tmp_path) == (True, "ok")


def test_missing_gate_stays_missing(tmp_path):
    assert runmeta.annotate_gate(str(tmp_path), status="ok", rounds_done=1, rounds_target=1,
                                 transcript_records=1) is None
    assert not (tmp_path / "gate.json").exists()


class _DroppingCol:
    """chromadb collection proxy that silently drops every 2nd add (a broken index)."""
    def __init__(self, col):
        self._c, self.n = col, 0

    def add(self, **kw):
        self.n += 1
        if self.n % 2 == 0:
            return None
        return self._c.add(**kw)

    def __getattr__(self, k):
        return getattr(self._c, k)


def _run(out, rounds=2, zero=False, drop=False):
    from simulation import llm_clients, memory
    from omega_harness import run as hrun
    from omega_harness.config import RunConfig
    fake_openai.install(llm_clients, zero=zero)
    orig = memory.MemoryStore.__init__
    if drop:
        def init(self, *a, **k):
            orig(self, *a, **k)
            self._col = _DroppingCol(self._col)
        memory.MemoryStore.__init__ = init
    try:
        hrun.run(RunConfig(arm="A0", seed=1, total_rounds=rounds, out_dir=out))
    except Exception:
        pass
    finally:
        memory.MemoryStore.__init__ = orig


def test_dropped_records_counted_from_index(tmp_path):
    out = str(tmp_path / "r")
    _run(out, drop=True)
    g = json.load(open(os.path.join(out, "gate.json")))
    assert 0 < g["records_indexed"] < g["records_written"]
    n, rd = runmeta.transcript_stats(out)
    runmeta.annotate_gate(out, status="ok", rounds_done=rd, rounds_target=2, transcript_records=n)
    ok, why = gate_ok(tmp_path / "r")
    assert not ok and "indexed" in why


def test_zero_embedding_counted(tmp_path):
    out = str(tmp_path / "z")
    _run(out, zero=True)
    g = json.load(open(os.path.join(out, "gate.json")))
    assert g["zero_embeddings"] >= 1
    assert gate_ok(tmp_path / "z")[0] is False


def test_start_commit_is_pre_run_and_dirty_flag(tmp_path):
    git = runmeta.GIT
    r = tmp_path / "repo"; r.mkdir()
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t")
    sh = lambda *c: subprocess.run([git, "-C", str(r), *c], check=True, capture_output=True, env=env)
    try:
        sh("init", "-q")
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("no usable git")
    (r / "code.py").write_text("a"); (r / "results").mkdir(); (r / "results" / "x.md").write_text("r")
    sh("add", "."); sh("commit", "-qm", "c1")
    start = runmeta.code_commit(str(r))
    (r / "results" / "x.md").write_text("edited during run")                  # results edits: not dirty
    assert runmeta.code_commit(str(r)) == start and "+dirty" not in start
    sh("commit", "-qam", "c2 during run")                                       # a commit lands mid-run
    end = runmeta.code_commit(str(r))
    assert end != start                                                         # start_commit keeps c1
    (r / "code.py").write_text("b")
    assert runmeta.code_commit(str(r)).endswith("+dirty")


def test_s1_oa_driver_restores_stdout_after_embedding_failure(tmp_path, capsys):
    """Review 1 finding 2: the vendored runner swaps sys.stdout and leaves it on a closed file when a
    round raises; the driver must restore it so its final print works and gate/flags are written."""
    import sys
    from simulation import llm_clients
    from omega_harness import s1_oa
    fake_openai.install(llm_clients, zero=True)
    key = tmp_path / "k"; key.write_text("sk-fake")
    out = tmp_path / "z"
    before = sys.stdout
    rc = s1_oa.main(["--arm", "A0", "--seed", "1", "--rounds", "2", "--out", str(out),
                     "--key-file", str(key), "--ledger", str(tmp_path / "ledger.json")])
    assert sys.stdout is before
    assert rc == 1
    last = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert last["status"] == "failed"
    flags = json.load(open(out / "flags.json"))
    assert flags["status"] == "failed" and flags["start_commit"]
    assert gate_ok(out)[0] is False
