"""Arm C: one isolated WMTM per agent, as a MemoryProvider (docs/INTERFACES.md s2). Order Do 1.

Isolation (no shared files, no shared in-process state):
- state_dir = <run_dir>/agents/<agent>/wmtm; the journal is passed explicitly (PettaJournal(<state_dir>/_journal)),
  so the JOURNAL_DIR env var cannot redirect two agents to one journal;
- flags (recall_semantic on) are written to each agent's own <state_dir>/_wmtm_flags.json;
- the embedding ranker is injected per agent. WMTM's default ranker is a module-global EmbedIndex whose cache is
  <wmtm>/memory/_wmtm_embed_cache.npz, shared by every instance in the process, so it is never used here: with
  bge each agent gets its own EmbedIndex(cache_path=<state_dir>/_embed_cache.npz); with a test embedder, a ranker
  over that embedder.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

PINNED_WMTM = "8bfbef9a9771656d21e4eb87347ab376ff534a68"
DEFAULT_WMTM_PATH = Path(__file__).resolve().parents[3] / "deps" / "wmtm"


def wmtm_path() -> Path:
    return Path(os.environ.get("WMTM_PATH", str(DEFAULT_WMTM_PATH)))


def wmtm_commit(path=None) -> str:
    try:
        return subprocess.run(["git", "-C", str(path or wmtm_path()), "rev-parse", "HEAD"], capture_output=True,
                              text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


def pin_check(path=None) -> str:
    c = wmtm_commit(path)
    if c != PINNED_WMTM and os.environ.get("OMEGA_ALLOW_WMTM_DRIFT") != "1":
        raise RuntimeError(f"WMTM at {path or wmtm_path()} is {c or 'unknown'}, pinned {PINNED_WMTM} (docs/PINS.md)")
    return c


def _import_wmtm(path):
    p = str(path)
    if p not in sys.path:
        sys.path.insert(0, p)
    from wmtm.api import WMTM, WMTMConfig
    from wmtm.journal import PettaJournal
    return WMTM, WMTMConfig, PettaJournal


def _embedder_ranker(embedder):
    def rank(query, clusters, k=50):
        if not clusters:
            return []
        mat = embedder.embed([c.event_note or c.text for c in clusters])
        sims = mat @ embedder.embed([query])[0]
        order = sorted(range(len(clusters)), key=lambda i: (-sims[i], clusters[i].id))[:k]
        return [(clusters[i].id, float(sims[i])) for i in order]
    return rank


def _bge_ranker(state_dir, wpath):
    _import_wmtm(wpath)
    from wmtm import embed_index
    if embed_index._model is None and not embed_index._model_failed:
        from .embed import shared_model
        try:                                      # same model and revision as WMTM would load itself, one copy
            embed_index._model = shared_model(embed_index.MODEL_NAME, embed_index.MODEL_REVISION)
        except Exception:  # noqa: BLE001 - WMTM's own loader then tries, and records the failure
            pass
    if not embed_index.available():
        return None
    return embed_index.EmbedIndex(cache_path=Path(state_dir) / "_embed_cache.npz")


class WMTMMemory:
    """MemoryProvider for arms C and D. embedder=None means the real local bge model (WMTM's pinned one)."""

    def __init__(self, run_dir, agents, embedder=None, capacity=60, reasoner="off", semantic=True,
                 min_sim=0.6, path=None, check_pin=True, allow_keyword_only=False, bounded_stimulus=True,
                 wm_turnover=False):
        # Order 2026-12-14 Do 2: a memory run without WMTM bounded_stimulus is refused. Without it the relevance
        # stimulus feeds STI back into itself (STI ~1e39 by round 400) and eviction drops new items (pilot finding).
        # composite_eviction stays off (pre-M-05 eviction rules, as in every earlier run).
        if bounded_stimulus is not True:
            raise RuntimeError("WMTM memory run refused: bounded_stimulus must be true (order 2026-12-14 Do 2)")
        env_bs = os.environ.get("WMTM_BOUNDED_STIMULUS", "").strip().lower()
        env_ce = os.environ.get("WMTM_COMPOSITE_EVICTION", "").strip().lower()
        if env_bs in ("0", "false", "no", "off") or env_ce in ("1", "true", "yes", "on"):
            # WMTM env variables win over _wmtm_flags.json (runtime_config.py source order), so they could undo the flags
            raise RuntimeError(f"WMTM memory run refused: env WMTM_BOUNDED_STIMULUS={env_bs!r} / "
                               f"WMTM_COMPOSITE_EVICTION={env_ce!r} would override bounded_stimulus=true/composite_eviction=false")
        self.bounded_stimulus, self.composite_eviction = True, False
        self.wm_turnover = bool(wm_turnover)      # WMTM memory fix; on in arms R and D2 (docs/DIRECT_TEST_PLAN.md)
        self.path = Path(path or wmtm_path())
        self.commit = pin_check(self.path) if check_pin else wmtm_commit(self.path)
        WMTM, WMTMConfig, PettaJournal = _import_wmtm(self.path)
        self.run_dir = Path(run_dir)
        self.agents = list(agents)
        self.capacity, self.reasoner, self.semantic, self.min_sim = capacity, reasoner, semantic, min_sim
        self.embedder_name = getattr(embedder, "name", "bge-small-en-v1.5" if embedder is None else type(embedder).__name__)
        self._last_heard = {a: "" for a in self.agents}
        # S0d Do 1a: others' turns are queued per agent and written to its WMTM lazily, so that in collapse mode
        # (context_for(..., hide_round=r)) no round-r turn of another agent can be recalled before the agent's own
        # round-r turn is observed (it has committed). Without hide_round the queue is flushed before every read,
        # so recall is the same as writing immediately.
        self._pending = {a: [] for a in self.agents}
        self._hold = {a: None for a in self.agents}
        # S1 fix 2d: the provider enforces hide_current_round itself. _latest_round = newest round heard by
        # anyone; _spoke = each agent's newest own round. Until an agent has spoken in the latest round, others'
        # turns of that round stay queued, also when the caller passes no hide_round (agent without a move).
        self._latest_round = None
        self._spoke = {a: None for a in self.agents}

        class _AgentWMTM(WMTM):
            ranker = None

            def _ensure_journal_ready(self):          # inject the per-agent ranker into every rebuilt recall bridge
                super()._ensure_journal_ready()
                if self._recall_bridge is not None and self.ranker is not None:
                    self._recall_bridge._semantic_ranker = self.ranker

            def context_for(self, *a, **k):
                # refresh interval 0: every use parses the journal again first, so the parsed copy only costs memory
                try:
                    return super().context_for(*a, **k)
                finally:
                    self._recall_bridge = self._journal_clusters = None

        self.mem, self.state_dirs, self._indices = {}, {}, {}
        for a in self.agents:
            sd = self.run_dir / "agents" / a / "wmtm"
            sd.mkdir(parents=True, exist_ok=True)
            (sd / "_wmtm_flags.json").write_text(json.dumps(
                {"recall_semantic": bool(semantic), "recall_semantic_min_sim": float(min_sim),
                 "bounded_stimulus": True, "composite_eviction": False, "wm_turnover": self.wm_turnover}))
            cfg = WMTMConfig(state_dir=sd, journal=PettaJournal(sd / "_journal"), capacity=capacity,
                             reasoner=reasoner, journal_refresh_interval=0.0)
            m = _AgentWMTM(cfg)
            idx = _bge_ranker(sd, self.path) if semantic and embedder is None else None
            if idx is not None:
                self._indices[a] = idx                # per-agent vector cache, saved to <state_dir> in close()
            m.ranker = (_embedder_ranker(embedder) if embedder is not None else (idx.rank if idx else None)) \
                if semantic else None
            if semantic and m.ranker is None and not allow_keyword_only:
                # WMTM itself would silently fall back to keyword-only recall; arm C requires embedding recall on
                raise RuntimeError("recall_semantic is on but bge-small is not available locally (install "
                                   "sentence-transformers and run deps/wmtm/scripts/cache_embed_model.py), "
                                   "or pass allow_keyword_only=True and record it")
            self.mem[a], self.state_dirs[a] = m, sd
        # Do 2: check what WMTM itself resolves (defaults < flags file < env), not just what we wrote
        from wmtm import runtime_config as _rc
        self.wmtm_effective = {}
        want = {"bounded_stimulus": True, "composite_eviction": False, "wm_turnover": self.wm_turnover}
        for a, sd in self.state_dirs.items():
            eff = _rc.resolve(str(sd))
            self.wmtm_effective[a] = {k: bool(eff[k]) for k in want}
            if self.wmtm_effective[a] != want:
                raise RuntimeError(f"WMTM memory run refused: agent {a} resolves {self.wmtm_effective[a]}")

    @staticmethod
    def _line(utt):
        return f"[round {utt['round']}] {utt['speaker']}: {utt['text']}"

    def observe(self, agent, utt):
        """Agent `agent` hears utterance `utt` (its own or another's). Only that agent's store is touched.
        Another agent's turn is queued; the agent's own turn ends any hold and flushes the queue first."""
        if self._latest_round is None or utt["round"] > self._latest_round:
            self._latest_round = utt["round"]
        if utt["speaker"] != agent:
            self._pending[agent].append(utt)
            return
        self._hold[agent] = None
        self._spoke[agent] = utt["round"]
        self._flush(agent)
        self._write(agent, utt)

    def _flush(self, agent):
        keep = []
        for u in self._pending[agent]:
            if self._hold[agent] is not None and u["round"] == self._hold[agent]:
                keep.append(u)
            else:
                self._write(agent, u)
        self._pending[agent] = keep

    def _write(self, agent, utt):
        m = self.mem[agent]
        line = self._line(utt)
        m.journal.append(line, about=["self" if utt["speaker"] == agent else "heard"])
        if utt["speaker"] == agent:
            m.observe({"user": self._last_heard[agent] or line, "assistant": utt["text"]})
        else:
            self._last_heard[agent] = line
            m.observe({"user": line})

    def observe_all(self, utt):
        for a in self.agents:
            self.observe(a, utt)

    def context_for(self, agent, prompt, hide_round=None):
        """hide_round=r (collapse mode, move.hide_current_round): others' round-r turns stay out of the agent's
        WMTM, hence out of recall and items(), until the agent's own round-r turn is observed."""
        if hide_round is None and self._latest_round is not None and self._spoke[agent] != self._latest_round:
            hide_round = self._latest_round      # S1 fix 2d: agent has not committed in the current round yet
        self._hold[agent] = hide_round
        self._flush(agent)
        return self.mem[agent].context_for(prompt)

    def items(self, agent):
        """The agent's WMTM working-memory items as [(text, utility)] (used by new(t) and the far-recall move)."""
        # no flush here: the controller reads items() in choose_move, before the harness calls context_for with
        # hide_round, so a flush here would write others' current-round turns before a collapse hold is set.
        # Queued turns are written at the agent's next context_for or its own turn.
        orch = self.mem[agent].orchestrator
        if orch is None:
            return []
        return [(it.content, float(it.utility)) for it in orch.store.get_active_set()]

    def run_flags(self):
        return {"memory": "wmtm-per-agent", "wmtm_commit": self.commit, "capacity": self.capacity,
                "reasoner": self.reasoner, "recall_semantic": self.semantic, "recall_semantic_min_sim": self.min_sim,
                "embedder": self.embedder_name,
                "bounded_stimulus": self.bounded_stimulus, "composite_eviction": self.composite_eviction,
                "wm_turnover": self.wm_turnover,
                "wmtm_effective": self.wmtm_effective,
                "state_dirs": {a: str(p) for a, p in self.state_dirs.items()},
                "wmtm_env_overrides": {k: v for k, v in os.environ.items() if k.startswith("WMTM_") or k == "JOURNAL_DIR"}}

    def close(self):
        for a in self.agents:
            self._hold[a] = None
            self._flush(a)
        for m in self.mem.values():
            try:
                m.save(); m.close()
            except Exception:
                pass
        for idx in self._indices.values():           # EmbedIndex.rank only fills memory; persist it per agent
            idx.save()
