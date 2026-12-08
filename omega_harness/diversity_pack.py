"""Arm P: the paper's diversity-oriented RAG packing controller, re-implemented from
Kong et al., arXiv 2605.17193v3, Supplementary Note 2.5 (PDF p.56). The released repo ships
only the relevance-ranked baseline (vendored retrieval.pack_context), so this is a
re-implementation from the text. Each rule cites the SI sentence it implements ([SI 2.5 ...]).

Interpretations (the SI leaves these open; the choices are documented here and in docs/ARM_P.md):
  I1 the backfill formula is typeset as an image and is not machine-readable in the PDF; its
     terms are given in the text (selected set S, relevance r, recency term, usage count u).
     We use  score = r(c) - LAMBDA * max_{s in S} cos(c, s) + BETA * rec(c) - GAMMA * log(1 + u(c))
     with rec = exp(-delta / REC_TAU).
  I2 "small set of topic clusters": k = min(K_MAX, n) with K_MAX = 4.
  I3 "two complementary items from the same recent round" in the near layer = two items of
     different type from that round.
  I4 the relaxed backfill lets mid and far draw on budget left unused by any layer; near stays
     at its 45% quota ("without collapsing ... into near-only retrieval").
  I5 the budget is the vendored one (T_RETR = B_MAX * (1 - T_OVERHEAD_PCT)), as the SI says
     the "same fixed effective retrieval budget used in the Standard condition".
"""
from __future__ import annotations

import math
from typing import Callable, Dict, List, Optional

import numpy as np

# [SI 2.5 para 3] "near-range memories (delta <= 4), mid-range memories (5 <= delta <= 15),
# and far-range memories (delta >= 16)"
NEAR_MAX, MID_MAX = 4, 15
# [SI 2.5 para 3] "token allocation is stratified across these layers as 45% (near),
# 30% (mid), and 25% (far)"
SHARES = {"near": 0.45, "mid": 0.30, "far": 0.25}
# [SI 2.5 para 4] "greedy near-duplicate removal with a cosine-similarity threshold of 0.93"
DEDUP_COS = 0.93
# [SI 2.5 para 4] "excludes candidates whose maximum cosine similarity to the already
# selected set exceeds 0.80"
MAXSIM_COS = 0.80
# [SI 2.5 para 5] "if an item was selected in two successive rounds, it became temporarily
# ineligible for the next two rounds"
STREAK_LEN, COOLDOWN_ROUNDS = 2, 2   # STREAK_LEN=2 is "two successive rounds" (round_sel & prev_round_sel)
# [SI 2.5 para 6] "farthest-first seed initialization, and two rounds of Lloyd-style
# assignment and centroid update"
LLOYD_ITERS = 2
K_MAX = 4                                  # I2
LAMBDA, BETA, GAMMA, REC_TAU = 0.5, 0.1, 0.1, 20.0   # I1


def layer_of(delta: int) -> str:
    if delta <= NEAR_MAX:
        return "near"
    if delta <= MID_MAX:
        return "mid"
    return "far"


def _unit(v) -> np.ndarray:
    a = np.asarray(v, dtype=float)
    n = np.linalg.norm(a)
    return a / n if n > 0 else a


def _tokens(it: Dict) -> int:
    t = it.get("tokens_est")
    if t is None:
        t = len(it.get("content", "") or "")
    return int(t)


def dedup(cands: List[Dict], cur_round: int, thr: float = DEDUP_COS) -> List[Dict]:
    """[SI 2.5 para 4] greedy near-duplicate removal; priority "favors stronger reranking
    scores and, among near-duplicates, more recent, shorter, and less repeatedly used items"."""
    order = sorted(cands, key=lambda c: (-float(c.get("rel", 0.0)),
                                         cur_round - int(c.get("round", 0)),
                                         _tokens(c), int(c.get("used_count", 0))))
    kept: List[Dict] = []
    for c in order:
        if all(float(_unit(c["emb"]) @ _unit(k["emb"])) < thr for k in kept):
            kept.append(c)
    return kept


def farthest_first_clusters(embs: np.ndarray, k: int, iters: int = LLOYD_ITERS) -> np.ndarray:
    """[SI 2.5 para 6] normalized embeddings, farthest-first seeds, `iters` Lloyd rounds.
    Returns a cluster label per row. Deterministic: the first seed is row 0 (highest priority)."""
    n = len(embs)
    if n == 0:
        return np.zeros(0, dtype=int)
    X = np.stack([_unit(e) for e in embs])
    k = max(1, min(k, n))
    seeds = [0]
    dmin = 1.0 - X @ X[0]
    while len(seeds) < k:
        j = int(np.argmax(dmin))
        seeds.append(j)
        dmin = np.minimum(dmin, 1.0 - X @ X[j])
    C = X[seeds].copy()
    labels = np.argmax(X @ C.T, axis=1)
    for _ in range(iters):
        labels = np.argmax(X @ C.T, axis=1)
        for c in range(k):
            m = X[labels == c]
            if len(m):
                C[c] = _unit(m.mean(axis=0))
    return np.argmax(X @ C.T, axis=1)


class DiversityPacker:
    """Stateful per agent (cooldown streaks). Drop-in for vendored pack_context."""

    def __init__(self, emb_lookup: Optional[Callable[[str, List[str]], Dict[str, list]]] = None):
        self.emb_lookup = emb_lookup
        self.round_sel: Dict[str, set] = {}       # agent -> ids picked in its latest round (all calls)
        self.prev_round_sel: Dict[str, set] = {}  # agent -> ids picked in the round before that, if r-1
        self.cool_until: Dict[str, Dict[str, tuple]] = {}  # agent -> id -> (first, last) ineligible round
        self.last_round: Dict[str, int] = {}

    # -- candidate embeddings: the vendored search_top_m does not return them --
    def _attach_embeddings(self, agent: str, cands: List[Dict]) -> List[Dict]:
        missing = [c["id"] for c in cands if "emb" not in c]
        if missing:
            if self.emb_lookup is None:
                raise RuntimeError("DiversityPacker needs candidate embeddings (emb_lookup)")
            got = self.emb_lookup(agent, missing)
            for c in cands:
                if "emb" not in c:
                    c["emb"] = got[c["id"]]
        return cands

    def _cooldown_update(self, agent: str, cur_round: int, picked: List[str]):
        """[SI 2.5 para 5] "if an item was selected in two successive rounds, it became temporarily
        ineligible for the next two rounds". S1 fix 2c: a round's selection is the UNION of all pack
        calls in that round (main turn and reaction turns), so a same-round reaction call neither breaks
        nor extends a streak; several calls in one round count as one round."""
        prev_round = self.last_round.get(agent)
        if prev_round == cur_round:
            self.round_sel[agent] |= set(picked)
        else:
            self.prev_round_sel[agent] = self.round_sel.get(agent, set()) if prev_round == cur_round - 1 else set()
            self.round_sel[agent] = set(picked)
            self.last_round[agent] = cur_round
        cu = self.cool_until.setdefault(agent, {})
        for i in self.round_sel[agent] & self.prev_round_sel[agent]:     # selected in rounds r-1 and r
            cu[i] = (cur_round + 1, cur_round + COOLDOWN_ROUNDS)         # ineligible in rounds r+1..r+2 only

    def pack_context(self, agent: str, cur_round: int, cands: List[Dict], cfg, q_emb) -> Dict:
        from simulation.retrieval import _token_budget_for_round
        T_TOTAL = _token_budget_for_round(cur_round, cfg)
        T_RETR = int(T_TOTAL * (1.0 - getattr(cfg, "T_OVERHEAD_PCT", 0.15)))   # I5
        quota = {L: int(T_RETR * s) for L, s in SHARES.items()}
        used = {"near": 0, "mid": 0, "far": 0}

        cu = self.cool_until.get(agent, {})
        def cooling(i):   # [SI 2.5 para 5] "ineligible for the next two rounds" (not the rest of round r)
            lo, hi = cu.get(i, (1, 0))
            return lo <= cur_round <= hi
        pool = [dict(c) for c in cands if not cooling(c.get("id"))]              # [SI 2.5 para 5]
        pool = [c for c in pool if _tokens(c) > 0]
        pool = self._attach_embeddings(agent, pool)
        pool = dedup(pool, cur_round)                                            # [SI 2.5 para 4]

        selected: List[Dict] = []
        per_round: Dict[int, List[str]] = {}   # round -> types taken

        def round_ok(c) -> bool:
            # [SI 2.5 para 3] "at most one memory item is drawn from any historical round and at
            # most one item of a given type is drawn from that round; ... relaxed only in the
            # near layer, where up to two complementary items from the same recent round" (I3)
            r = int(c.get("round", 0))
            taken = per_round.get(r, [])
            if not taken:
                return True
            if layer_of(cur_round - r) == "near" and len(taken) < 2:
                return c.get("type", "") not in taken
            return False

        def sim_ok(c) -> bool:
            # [SI 2.5 para 4] second-pass 0.80 max-similarity filter against the selected set
            e = _unit(c["emb"])
            return all(float(e @ _unit(s["emb"])) <= MAXSIM_COS for s in selected)

        def fits(c, relaxed=False) -> bool:
            L = layer_of(cur_round - int(c.get("round", 0)))
            t = _tokens(c)
            if sum(used.values()) + t > T_RETR:
                return False
            if used[L] + t <= quota[L]:
                return True
            return relaxed and L in ("mid", "far")                               # I4

        def take(c):
            L = layer_of(cur_round - int(c.get("round", 0)))
            selected.append(c)
            used[L] += _tokens(c)
            per_round.setdefault(int(c.get("round", 0)), []).append(c.get("type", ""))

        # stage 1: one representative per topic cluster [SI 2.5 para 6]
        if pool:
            labels = farthest_first_clusters([c["emb"] for c in pool], min(K_MAX, len(pool)))
            for lab in sorted(set(labels.tolist())):
                members = [c for c, l in zip(pool, labels) if l == lab]
                members.sort(key=lambda c: -float(c.get("rel", 0.0)))
                for c in members:
                    if fits(c) and round_ok(c) and sim_ok(c):
                        take(c)
                        break

        # stage 2: diversity-aware backfill on the residual pool [SI 2.5 para 6] (I1)
        def score(c) -> float:
            e = _unit(c["emb"])
            ms = max((float(e @ _unit(s["emb"])) for s in selected), default=0.0)
            rec = math.exp(-(cur_round - int(c.get("round", 0))) / REC_TAU)
            return (float(c.get("rel", 0.0)) - LAMBDA * ms + BETA * rec
                    - GAMMA * math.log1p(int(c.get("used_count", 0))))

        for relaxed in (False, True):   # second pass = "controlled backfill" (I4)
            while True:
                chosen_ids = {id(s) for s in selected}
                resid = [c for c in pool if id(c) not in chosen_ids
                         and fits(c, relaxed) and round_ok(c) and sim_ok(c)]
                if not resid:
                    break
                take(max(resid, key=score))

        ids = [c.get("id") for c in selected]
        self._cooldown_update(agent, cur_round, ids)
        out = [{k: v for k, v in c.items() if k != "emb"} for c in selected]
        rounds = [int(c.get("round", cur_round)) for c in out]
        E = [_unit(c["emb"]) for c in selected]
        sims = [float(E[i] @ E[j]) for i in range(len(E)) for j in range(i + 1, len(E))]
        stats = {
            "picked_count": len(out),
            "pack_tokens": int(sum(used.values())),
            "time_layers": {L: sum(1 for c in out if layer_of(cur_round - int(c.get("round", 0))) == L)
                            for L in ("near", "mid", "far")},
            "memory_depth_rounds": int(cur_round - min(rounds)) if rounds else 0,
            "oldest_round_in_pack": min(rounds) if rounds else None,
            "core_ids": ids[:8],
            "selected_ids": ids,
            "pairwise_sim_mean": float(np.mean(sims)) if sims else 0.0,
            "pairwise_sim_min": float(np.min(sims)) if sims else 0.0,
            "rounds_covered": len(set(rounds)),
            "mmr_params": {"lambda": LAMBDA, "beta": BETA, "gamma": GAMMA, "rec_tau": REC_TAU,
                           "k_max": K_MAX},
        }
        return {"selected": out, "selected_ids": ids, "stats": stats}


def chroma_emb_lookup(agent_memories: Dict[str, object]):
    """emb_lookup over the vendored MemoryStore chroma collections (agent -> MemoryStore)."""
    def look(agent: str, ids: List[str]) -> Dict[str, list]:
        got = agent_memories[agent]._col.get(ids=ids, include=["embeddings"])
        return {i: list(e) for i, e in zip(got["ids"], got["embeddings"])}
    return look
