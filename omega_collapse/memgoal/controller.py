"""Thin D controller: a Python ranker over the agenda atoms (GoalChainer replaces it in S2). Order Do 3.

Implements the MoveHook of docs/INTERFACES.md s3 and scoping-design-v2 s2 (D loop steps 1-5, Ben's goal atoms):
  (Goal a New)       need = 1 - mean(new) over a's last 5 turns            (clipped to [0, 1]; new is in [0, 2])
  (Goal a Related)   need = share of a's last 5 turns outside the related band (related = 0)
  (Goal a Stimulate) need = 1 - stim (lagged): 1 - mean(stim / 2) over a's last 5 turns whose stim is final
  (Predicts (Move m) g s): priors in moves.PRIORS, updated from each produced turn's final outcome
  rank: Pareto front over u_g = need_g * s(m, g), then the largest sum (need-weighted); ties by menu order, then ids.
With no history a need is 0.5. Moves that would re-open a DeadEnd are vetoed. On a collapse flag every agent gets a
different neglected line (DevelopNeglected / Predict on targets not yet claimed this round), chosen from the agenda
as it stood at the start of the round, and the move asks the harness to withhold others' current-round turns.
Step 5 (check): if a draft's max cos to the speaker's WMTM items and own earlier turns is > 0.85, check() returns
the next-ranked move for ONE redo.
"""
from __future__ import annotations

import copy

import numpy as np

from . import moves as M
from .scores import Scorer


class ThinD:
    def __init__(self, agents, embedder, extractor, scorer: Scorer | None = None, memory=None, priors=None,
                 n0=2.0, redo_floor=0.85, history=5):
        self.agents, self.emb, self.x = list(agents), embedder, extractor
        self.scorer = scorer or Scorer(embedder)
        self.memory = memory                     # optional: .items(agent) -> [(text, utility)]
        self.strength = copy.deepcopy(priors or M.PRIORS)
        self.count = {m: {g: n0 for g in M.GOALS} for m in M.MENU}
        self.redo_floor, self.history = redo_floor, history
        self.cur_round, self.collapsed, self.claimed = 0, False, set()
        self.snapshot = copy.deepcopy(self.x.agenda)
        self.last_ranked, self.redo_used, self.pending_move = {}, set(), {}
        self.log = []

    # ── bookkeeping ──
    def _advance(self, rnd):
        while self.cur_round < rnd:
            done = self.cur_round
            if done >= 1:
                self.x.agenda.tick(done)
                for s in self.scorer.update_stim(done):
                    self._learn(s)
                self.collapsed, vd, dv = self.scorer.detector(done)
                self.log.append({"event": "round_end", "round": done, "collapsed": self.collapsed,
                                 "vendi": vd, "div": dv})
            self.cur_round += 1
            self.claimed = set()
            self.snapshot = copy.deepcopy(self.x.agenda)

    def _learn(self, s):
        if not s.move:
            return
        out = {"New": min(s.new, 1.0), "Related": float(s.related), "Stimulate": s.stim / 2.0}
        for g, y in out.items():
            n = self.count[s.move][g]
            self.strength[s.move][g] = (self.strength[s.move][g] * n + y) / (n + 1)
            self.count[s.move][g] = n + 1

    def after_utterance(self, utt):
        self._advance(utt["round"])
        ex = self.x.extract(utt)
        mem = self.memory.items(utt["speaker"]) if self.memory is not None else ()
        mv = self.pending_move.pop(utt["speaker"], None)
        return self.scorer.score(utt, ex, mem, mv)

    # ── step 4: needs ──
    def needs(self, agent):
        own = [s for s in self.scorer.scores if s.speaker == agent][-self.history:]
        fin = [s for s in own if s.stim_final]
        return {
            "New": float(np.clip(1 - np.mean([s.new for s in own]), 0, 1)) if own else 0.5,
            "Related": float(np.mean([1 - s.related for s in own])) if own else 0.5,
            "Stimulate": float(1 - np.mean([s.stim / 2 for s in fin])) if fin else 0.5,
        }

    # ── step 3: candidate moves ──
    def candidates(self, agent, agenda):
        dead = agenda.dead_targets()
        props = [p for p in agenda.of("Proposal") if p.id not in dead]
        out = []
        if props:
            p = min(props, key=lambda a: (a.sti, a.id))
            out.append(M.make("DevelopNeglected", [p.id], [p.text]))
        if len(props) >= 2:
            vec = self.emb.embed([p.text for p in props])
            sims = vec @ vec.T
            i, j = min(((i, j) for i in range(len(props)) for j in range(i + 1, len(props))),
                       key=lambda ij: (sims[ij], props[ij[0]].id, props[ij[1]].id))
            out.append(M.make("ConnectClusters", [props[i].id, props[j].id], [props[i].text, props[j].text]))
        predicted = {a.target for a in agenda.of("Prediction")}
        unpred = [p for p in props if p.id not in predicted]
        if unpred:
            p = min(unpred, key=lambda a: (a.sti, a.id))
            out.append(M.make("Predict", [p.id], [p.text]))
        objected = {a.target for a in agenda.of("Objection")}
        others = [p for p in props if p.speaker != agent and p.id not in objected]
        if others:
            p = max(others, key=lambda a: (a.sti, a.id))
            out.append(M.make("Objection", [p.id], [p.text]))
        stale = agenda.of("OpenQuestion", "stale")
        if stale:
            q = min(stale, key=lambda a: (a.last_round, a.id))
            out.append(M.make("ReviveStale", [q.id], [q.text]))
        if self.memory is not None and props:
            items = self.memory.items(agent)
            if items:
                med = float(np.median([u for _, u in items]))
                good = [(t, u) for t, u in items if u >= med]
                cen = self.emb.embed([p.text for p in props]).mean(0)
                cos = self.emb.embed([t for t, _ in good]) @ cen
                k = int(np.argmin(cos))
                out.append(M.make("FarRecall", [], [good[k][0]]))
        return [m for m in out if not (set(m.target_ids) & dead)]          # DeadEnd veto

    def rank(self, agent, cands):
        need = self.needs(agent)
        for m in cands:
            m.scores = {"u": {g: need[g] * self.strength[m.kind][g] for g in M.GOALS}, "need": need}
            m.scores["total"] = sum(m.scores["u"].values())

        def dominated(m):
            return any(all(o.scores["u"][g] >= m.scores["u"][g] for g in M.GOALS) and
                       any(o.scores["u"][g] > m.scores["u"][g] for g in M.GOALS) for o in cands if o is not m)
        front = [m for m in cands if not dominated(m)]
        key = lambda m: (-m.scores["total"], M.MENU.index(m.kind), m.target_ids)  # noqa: E731
        return sorted(front, key=key) + sorted([m for m in cands if m not in front], key=key)

    # ── MoveHook ──
    def choose_move(self, agent, rnd):
        self._advance(rnd)
        if self.collapsed:
            cands = [m for m in self.candidates(agent, self.snapshot)
                     if m.kind in ("DevelopNeglected", "Predict") and not set(m.target_ids) & self.claimed]
            if not cands:   # each agent a different neglected line: next-least-attended unclaimed proposal
                dead = self.snapshot.dead_targets()
                free = sorted([p for p in self.snapshot.of("Proposal") if p.id not in dead | self.claimed],
                              key=lambda a: (a.sti, a.id))
                cands = [M.make("DevelopNeglected", [free[0].id], [free[0].text])] if free else []
            for m in cands:
                m.hide_current_round = True
        else:
            cands = self.candidates(agent, self.x.agenda)
        ranked = self.rank(agent, cands)
        self.last_ranked[agent] = ranked
        self.redo_used.discard(agent)
        mv = ranked[0] if ranked else None
        if mv is not None:
            self.claimed |= set(mv.target_ids)
            self.pending_move[agent] = mv
        self.log.append({"event": "move", "round": rnd, "agent": agent, "collapsed": self.collapsed,
                         "move": mv.to_dict() if mv else None, "n_candidates": len(cands)})
        return mv

    def check(self, agent, draft):
        if agent in self.redo_used:
            return None
        v = self.emb.embed([draft])[0]
        pool = [self.scorer.texts[i] for i, s in enumerate(self.scorer.speakers) if s == agent]
        if self.memory is not None:
            pool += [t for t, _ in self.memory.items(agent)]
        mx = float(np.max(self.emb.embed(pool) @ v)) if pool else 0.0
        if not pool or mx <= self.redo_floor:
            return None
        self.redo_used.add(agent)
        ranked = self.last_ranked.get(agent) or []
        nxt = ranked[1] if len(ranked) > 1 else None
        first = self.pending_move.get(agent)
        if nxt is not None:
            self.pending_move[agent] = nxt
        # S0d Do 1c: every redo trigger is logged with the discarded draft, its max cos, the replaced move and
        # whether a next-ranked move existed (redone=False: the draft is kept); the harness writes redo_log.jsonl
        self.log.append({"event": "redo", "round": self.cur_round, "agent": agent, "max_cos": round(mx, 4),
                         "floor": self.redo_floor, "draft": draft, "from_move": first.to_dict() if first else None,
                         "move": nxt.to_dict() if nxt else None, "redone": nxt is not None})
        return nxt
