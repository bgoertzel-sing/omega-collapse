"""Turns memory reads into the rows that judge.py scores (docs/SENSOR_CHECK_PLAN.md, section 3).

A read is one agent's memory just before it speaks: {"agent", "round", "kind", "allowed", "items": [Item]}, in transcript order;
"kind" is the move it is then given. "After" is the same agent's next read; for uptake the one after that, because the
others first see a message one round later. Reads without an "after" give no row.
"""
from __future__ import annotations

from .sensors import CANDIDATES, LAG, as_twin, twin_tokens


def rows_for(run, reads, need, candidate, half, seed=0):
    f = CANDIDATES[need][candidate]
    twin = twin_tokens({i.iid: i.toks for r in reads for i in r["items"]}, seed)
    by_agent = {}
    for r in reads:
        a, now = r["agent"], r["round"]
        by_agent.setdefault(a, []).append((r, f(r["items"], a, now, half), f(as_twin(r["items"], twin), a, now, half)))
    k = LAG[need]
    return [{"run": run, "agent": a, "round": r["round"], "kind": r["kind"],
             "allowed": r["allowed"], "need": need, "before": b, "after": R[i + k][1],
             "twin_before": tb, "twin_after": R[i + k][2]}
            for a, R in by_agent.items() for i, (r, b, tb) in enumerate(R[:-k])]
