"""Live counters for runs/<run_id>/gate.json (docs/INTERFACES.md section 6; format in omega_collapse/gate.py).

install(cfg, agents, memory) wraps the memory store factory and the memory-write embedding:
- records_written: MemoryStore.add calls that went on to embed the record (the vendored type/prefix filter
  passed), counted whether or not the add then succeeded;
- zero_embeddings: memory/RAG vectors (memory writes and retrieval queries) that came back empty or all zeros
  (the vendored embedder returns [0.0]*3072 when the call fails). The zero-embedding guard then aborts the run,
  so such a vector is never stored or used; it is counted here, under the guard, before the guard raises.
  Vectors found in the index at the end that are all zeros are added;
- records_indexed: at the end, each store's chromadb collection is queried and the written records are matched
  by (round, type, content). It is never copied from records_written.
finish(cfg, out_dir) writes gate.json; run.py calls it in a finally block, so a run that stops early gets one.
"""
from __future__ import annotations

import sys

from omega_collapse import gate as G


class GateCounter:
    def __init__(self):
        self.stores = []          # (agent name, store, [record_key of written records])
        self.zero_embeddings = 0
        self._in_add = None       # per-add flag dict while an add is running

    def wrap_factory(self, factory):
        def make(name, *a, **kw):
            store = factory(name, *a, **kw)
            keys = []
            self.stores.append((name, store, keys))
            orig_add = store.add

            def add(record, *aa, **kk):
                flag = {"embedded": False}
                prev, self._in_add = self._in_add, flag
                try:
                    return orig_add(record, *aa, **kk)
                finally:
                    self._in_add = prev
                    if flag["embedded"]:
                        keys.append(G.record_key(record))
            store.add = add
            return store
        return make

    def wrap_embedding(self, base):
        """Sits UNDER the strict guard on every embedding path; marks the running add as embedded."""
        def counted(text, *a, **kw):
            flag = self._in_add
            if flag is not None:
                flag["embedded"] = True
            emb = base(text, *a, **kw)
            # counted on every path: memory writes AND retrieval queries (no add in progress)
            if G.is_zero(emb):
                self.zero_embeddings += 1
            return emb
        counted.__wrapped__ = base
        return counted

    def counts(self, seed: int) -> dict:
        written = indexed = 0
        zeros = self.zero_embeddings
        for name, store, keys in self.stores:
            written += len(keys)
            col = getattr(store, "_col", None)
            if col is None:
                raise G.GateRefused(f"records_indexed: store for {name} has no chromadb collection to query")
            f, z = G.match_index(col, keys)
            indexed += f
            zeros += z
        return {"seed": int(seed), "zero_embeddings": zeros, "records_written": written, "records_indexed": indexed}


_COUNTER = None


def install(cfg, agents, llm_clients, memory, retrieval):
    """Called by patch.install after the guard is in place (all three bindings = strict_embedding(base))."""
    global _COUNTER
    _COUNTER = GateCounter()
    agents.MemoryStore = _COUNTER.wrap_factory(agents.MemoryStore)
    from .guard import strict_embedding
    for mod in (llm_clients, memory, retrieval):
        base = getattr(mod._get_embedding, "__wrapped__", None)
        if base is None:
            raise RuntimeError(f"gate: {mod.__name__}._get_embedding is not the strict guard")
        mod._get_embedding = strict_embedding(_COUNTER.wrap_embedding(base))
    return _COUNTER


def finish(cfg, out_dir) -> str:
    """Write <out_dir>/gate.json from the live counters. Never raises: a gate that cannot be counted is left
    missing (the pipeline then fails the run), with the reason on stderr."""
    global _COUNTER
    c, _COUNTER = _COUNTER, None
    try:
        if c is None:
            raise G.GateRefused("the gate counters were never installed")
        return str(G.write_gate(out_dir, c.counts(cfg.seed)))
    except Exception as e:  # noqa: BLE001 - must not mask the run's own exception
        print(f"[gate] no gate.json written for {out_dir}: {e}", file=sys.stderr)
        return ""
