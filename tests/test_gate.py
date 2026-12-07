"""runs/<run_id>/gate.json (docs/INTERFACES.md s6): the harness writes it at the end of every run, the backfill
derives it from disk, and omega_collapse.eval.pipeline.gate_ok reads it. Offline: fake chat + stub embedder."""
import json

import numpy as np
import pytest

import fake_openai
from omega_collapse import gate as G
from omega_collapse.eval.pipeline import gate_ok

ROUNDS = 3


def stub_embed(text):
    """Deterministic stub embedder (no API): unit vector from a hash of the text."""
    rng = np.random.default_rng(fake_openai._h(text or ""))
    v = rng.normal(size=64)
    return (v / np.linalg.norm(v)).tolist()


def _run(tmp_path, name="A_s4", embed_fn=stub_embed, rounds=ROUNDS, **kw):
    from simulation import llm_clients
    from omega_harness.config import arm_config
    from omega_harness.run import run
    fake_openai.install(llm_clients)
    cfg = arm_config("A", seed=4, topic="How do birds navigate?", total_rounds=rounds,
                     out_dir=str(tmp_path / name), embed_fn=embed_fn, **kw)
    run(cfg)
    return tmp_path / name


def _gate(d):
    return json.loads((d / "gate.json").read_text())


def test_healthy_run_passes_and_backfill_agrees(tmp_path):
    d = _run(tmp_path)
    g = _gate(d)
    assert set(g) == set(G.FIELDS)
    assert g["seed"] == 4 and g["zero_embeddings"] == 0
    assert g["records_written"] > 0 and g["records_indexed"] == g["records_written"]
    assert gate_ok(d) == (True, "ok")
    # the backfill derives the same fields from disk alone
    (d / "gate.json").rename(d / "gate.live.json")
    assert G.main(["--backfill", str(d)]) == 0
    assert _gate(d) == g
    assert G.main(["--backfill", str(d)]) == 2            # never overwrites without --force


def test_backfill_counts_from_the_index(tmp_path):
    """The backfill queries the index, it does not trust the logs: with one stored record deleted it no longer
    finds every written record and refuses (it cannot tell whether that vector was zero), writing no file."""
    d = _run(tmp_path)
    g = _gate(d)
    from chromadb import PersistentClient
    from chromadb.api.shared_system_client import SharedSystemClient
    SharedSystemClient.clear_system_cache()
    col = PersistentClient(path=str(d / "rag_database")).list_collections()[0]
    col = col if not isinstance(col, str) else PersistentClient(path=str(d / "rag_database")).get_collection(col)
    col.delete(ids=[col.get()["ids"][0]])
    SharedSystemClient.clear_system_cache()
    (d / "gate.json").unlink()
    assert G.main(["--backfill", str(d)]) == 2            # refuses: cannot tell why the record is missing
    assert not (d / "gate.json").exists()
    assert gate_ok(d) == (False, "no gate.json")
    assert g["records_written"] > 0


def test_zeroed_vector_fails(tmp_path):
    from omega_harness.guard import EmbeddingFailure
    calls = {"n": 0}

    def zero_on_fifth(text):
        calls["n"] += 1
        return [0.0] * 64 if calls["n"] == 5 else stub_embed(text)
    with pytest.raises(EmbeddingFailure):
        _run(tmp_path, name="A_s4z", embed_fn=zero_on_fifth)
    d = tmp_path / "A_s4z"
    g = _gate(d)                                          # written although the run stopped early
    assert g["zero_embeddings"] == 1
    ok, why = gate_ok(d)
    assert not ok and why.startswith("zero_embeddings=1")


def test_zeroed_query_vector_fails(tmp_path):
    """A zero vector on the retrieval path (no memory add in progress) is counted too, and the backfill
    refuses such a run because its transcript stops before total_rounds (review 1, finding 1)."""
    from omega_harness import gate as HG
    from omega_harness.guard import EmbeddingFailure
    seen = {"query": 0}

    def zero_first_query(text):
        if HG._COUNTER is not None and HG._COUNTER._in_add is None:
            seen["query"] += 1
            if seen["query"] == 1:
                return [0.0] * 64
        return stub_embed(text)
    with pytest.raises(EmbeddingFailure):
        _run(tmp_path, name="A_s4q", embed_fn=zero_first_query, rounds=12)
    assert seen["query"] >= 1
    d = tmp_path / "A_s4q"
    g = _gate(d)
    assert g["zero_embeddings"] == 1 and g["records_indexed"] == g["records_written"]
    ok, why = gate_ok(d)
    assert not ok and why.startswith("zero_embeddings=1")
    (d / "gate.json").unlink()
    with pytest.raises(G.GateRefused, match="transcript"):
        G.backfill(d)
    assert not (d / "gate.json").exists()


def test_backfill_completion_marker(tmp_path):
    """Review 2: completion is read from transcript.txt end-of-round logs, not from turn counts. A complete run whose
    last round is short (no reactions) is backfilled; a run whose last end-of-round log is missing is refused;
    total_rounds=None resolves to the vendored default (200), so this 3-round run then counts as incomplete."""
    d = _run(tmp_path, name="A_s4c")
    live = _gate(d)
    (d / "gate.json").unlink()
    txt = d / "transcript.txt"
    full = txt.read_text(encoding="utf-8").splitlines(keepends=True)
    assert any(l.startswith(f"[Round {ROUNDS}] (REACTION)") for l in full)
    txt.write_text("".join(l for l in full if not l.startswith(f"[Round {ROUNDS}] (REACTION)")), encoding="utf-8")
    assert G.backfill(d) == live                          # short final round, run complete: not refused
    txt.write_text("".join(l for l in full if not l.startswith(f"[Round {ROUNDS}] (")), encoding="utf-8")
    with pytest.raises(G.GateRefused, match=f"first missing round {ROUNDS}"):
        G.backfill(d)
    txt.write_text("".join(full), encoding="utf-8")
    meta_p = d / "omega_run.json"
    meta = json.loads(meta_p.read_text())
    meta_p.write_text(json.dumps(dict(meta, total_rounds=None)))
    with pytest.raises(G.GateRefused, match=f"{ROUNDS} of 200 rounds"):
        G.backfill(d)
    meta_p.write_text(json.dumps(dict(meta, total_rounds=None, vendored_sha="unknown")))
    with pytest.raises(G.GateRefused, match="default round count is not known"):
        G.backfill(d)
    assert not (d / "gate.json").exists()


def test_vendored_default_rounds_match_vendor():
    import inspect
    from simulation import config as vcfg
    from omega_harness import run as hrun
    src = inspect.getsource(hrun)
    for sha, n in G.VENDORED_TOTAL_ROUND.items():
        assert sha in src and n == vcfg.TOTAL_ROUND


class _DropOne:
    """Index proxy that silently loses the 3rd add (the store still returns an id)."""
    def __init__(self, col):
        self._c, self.n = col, 0

    def add(self, **kw):
        self.n += 1
        if self.n != 3:
            return self._c.add(**kw)

    def __getattr__(self, k):
        return getattr(self._c, k)


def test_unindexed_record_fails(tmp_path):
    from simulation.memory import MemoryStore

    def factory(name):
        s = MemoryStore(name)
        s._col = _DropOne(s._col)
        return s
    d = _run(tmp_path, name="A_s4u", memory_store_factory=factory)
    g = _gate(d)
    assert g["zero_embeddings"] == 0
    assert g["records_indexed"] == g["records_written"] - 3   # one lost add per agent (3 agents)
    ok, why = gate_ok(d)
    assert not ok and why.startswith("indexed ")


def test_missing_or_unreadable_gate_fails(tmp_path):
    d = tmp_path / "X_s1"
    d.mkdir()
    assert gate_ok(d) == (False, "no gate.json")
    good = {"seed": 1, "zero_embeddings": 0, "records_written": 5, "records_indexed": 5}
    (d / "gate.json").write_text(json.dumps(good))
    assert gate_ok(d) == (True, "ok")
    for bad in ("{not json", json.dumps([1]), json.dumps({k: v for k, v in good.items() if k != "records_written"}),
                json.dumps(dict(good, records_indexed="5")), json.dumps(dict(good, zero_embeddings=None)),
                json.dumps(dict(good, records_written=-1))):
        (d / "gate.json").write_text(bad)
        ok, why = gate_ok(d)
        assert not ok and why.startswith("gate.json unreadable"), (bad, why)


def test_write_gate_refuses_missing_field(tmp_path):
    with pytest.raises(G.GateRefused):
        G.write_gate(tmp_path, {"seed": 1, "zero_embeddings": 0, "records_written": 2})
    assert not (tmp_path / "gate.json").exists()


def test_indexable_matches_vendored_filter():
    assert G.indexable({"type": "main_output", "content": "x"})
    assert not G.indexable({"type": "referee", "content": "x"})
    assert not G.indexable({"type": "incoming_msg", "content": "Bob: (ref note) y"})
    assert G.indexable({"type": "incoming_msg", "content": "Bob: hello"})
