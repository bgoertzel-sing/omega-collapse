"""Adapter: serve the shared contract (docs/INTERFACES.md sections 1-3, first writer S0b) on the vendored scaffold.

Installed by patch.install(cfg) only when cfg.memory_provider or cfg.move_hook is set, or cfg.write_jsonl is true
(default true). At A0 defaults only transcript.jsonl is written; prompts and LLM calls are untouched (tests/test_noop.py).

Call order per utterance (vendored FreeAgent.decide_next / decide_reaction):
  main turn:  mv = move_hook.choose_move(agent, round)            (None for arms A..C)
              ctx = memory_provider.context_for(agent, mv.task if mv else <last utterance text, or the topic>)
                    (the same query rule as S0b's smoke.py)
              prompt: vendored system prompt + topic/suffix + "Context:" block (ctx + mv.context_items),
                      user turn = mv.task if mv else the vendored "Describe what you do next."
              draft = LLM; if move_hook.check(agent, draft) returns a Move: ONE redo with that move
  reaction:   vendored prompt (+ topic/suffix); no move, no context_for (reactions are not goal-directed turns)
  after each: record = {run_id, arm, round, turn, speaker, text, move} appended to transcript.jsonl,
              memory_provider.observe(a, record) for every agent a, move_hook.after_utterance(record)
hide_current_round: vendored main-turn prompts only ever contain rounds <= round-1 (agents.py
_build_short_term_window_messages / prev_dialog), so others' current-round turns never reach the transcript tail;
for memory recall the harness passes hide_round=round to context_for when the move sets hide_current_round
(INTERFACES.md s3, main's S0d collapse hold; _context_for below).
"""
from __future__ import annotations

import json
import os

_STATE: dict = {}


def _vendored_user_turn():
    return "Describe what you do next."


def _context_for(mp, agent, query, move, current_round):
    """INTERFACES.md s2/s3 (main, S0d Do 1a): in collapse mode (move.hide_current_round) the harness calls
    context_for(agent, query, hide_round=round), so memory recall cannot carry others' current-round turns either.
    Otherwise the call is the plain two-argument s2 form, so providers written to the older signature still work."""
    if mp is None:
        return None
    if move is not None and getattr(move, "hide_current_round", False):
        return mp.context_for(agent, query, hide_round=current_round)
    return mp.context_for(agent, query)


def _resume_agents(path):
    """Resume with 2, 4 or 5 agents: [(name, model, False), ...] from the last '# agent count' block patch.py wrote to
    the mapping log; None without one (3 agents). The vendored reader accepts only a 3-line last block, so one is
    appended for it; add_free_agents below then puts the full list in place of what it read."""
    pairs, on = None, False
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fp:
            for s in map(str.strip, fp):
                if s.startswith("# agent count "):
                    pairs, on = [], True
                elif not s or s.startswith("#"):
                    on = False
                elif on:
                    name, model = [x.strip() for x in s.split(":", 1)]
                    pairs.append((name, model, False))
    if pairs:
        with open(path, "a", encoding="utf-8") as fp:
            fp.write("# generated at resume, for the 3-line reader only; the agents are in the '# agent count' block\n")
            fp.writelines(f"{n}: {m}\n" for n, m, _ in (pairs * 2)[:3])
            fp.write("\n")
    return pairs


def install(cfg, agents, environment, run_id: str, jsonl_path: str):
    FA = agents.FreeAgent
    _STATE.clear()
    orig_add = environment.Environment.add_free_agents
    resumed = None
    if getattr(cfg, "resume", False):
        from simulation import runner
        resumed = _resume_agents(runner.MAPPING_LOG)

    def add_free_agents(env, agent_configs):
        res = orig_add(env, resumed or agent_configs)
        _STATE["names"][:] = [a.name for a in env.agents]   # after the inner call: patch.py may cut or extend the list
        return res
    environment.Environment.add_free_agents = add_free_agents
    _STATE["orig_add"] = orig_add
    _STATE.update(orig_next=FA.decide_next, orig_react=FA.decide_reaction, orig_main=FA._build_chat_messages_for_main,
                  orig_llm=agents.call_llm, turn=0, pending=None, names=[])
    mp, hook = cfg.memory_provider, cfg.move_hook
    resume = bool(getattr(cfg, "resume", False)) and os.path.exists(jsonl_path)
    if resume:   # continue turn numbering from the existing transcript.jsonl
        with open(jsonl_path, encoding="utf-8") as fp:
            _STATE["turn"] = sum(1 for _ in fp)
    mode = "a" if resume else "w"   # append ONLY under cfg.resume (S1-OA-400); fresh runs still truncate
    jf = open(jsonl_path, mode, encoding="utf-8")
    _STATE["jf"] = jf

    def record(agent, rnd, text, move):
        rec = {"run_id": run_id, "arm": cfg.arm, "round": int(rnd), "turn": _STATE["turn"],
               "speaker": agent.name, "text": text, "move": move.to_dict() if move is not None else None}
        _STATE["turn"] += 1
        _STATE["last_text"] = text
        jf.write(json.dumps(rec, ensure_ascii=False) + "\n"); jf.flush()
        if mp is not None:
            for n in _STATE["names"] or [agent.name]:
                mp.observe(n, rec)
        if hook is not None:
            hook.after_utterance(rec)

    def apply(msgs, move, ctx):
        items = list(move.context_items) if move is not None else []
        block = "\n".join([c for c in ([ctx] if ctx else []) + items if c])
        if block:
            first = msgs[0]
            msgs[0] = type(first)(content=first.content + "\nContext:\n" + block)
        if move is not None:
            last = msgs[-1]
            msgs[-1] = type(last)(content=move.model_visible()["task"])
        return msgs

    def build_main(self, current_round, ctx):
        msgs = _STATE["orig_main"](self, current_round, ctx)
        p = _STATE["pending"]
        if p is not None and p["agent"] is self:
            p["messages"] = msgs = apply(msgs, p["move"], p["ctx"])
        return msgs

    def llm(model, messages, *a, **kw):
        out = _STATE["orig_llm"](model, messages, *a, **kw)
        p = _STATE["pending"]
        if hook is not None and p is not None and p.get("messages") is messages and not p.get("redone"):
            redo = hook.check(p["agent"].name, out)
            if redo is not None:
                p["redone"], p["move"] = True, redo
                ctx = _context_for(mp, p["agent"].name, redo.task, redo, p["round"])
                base = _STATE["orig_main"](p["agent"], p["round"], p["ctx_info"])
                out = _STATE["orig_llm"](model, apply(base, redo, ctx), *a, **kw)
        return out

    def decide_next(self, current_round, context_info):
        mv = hook.choose_move(self.name, current_round) if hook is not None else None
        query = mv.task if mv is not None else (_STATE.get("last_text") or cfg.topic or _vendored_user_turn())
        ctx = _context_for(mp, self.name, query, mv, current_round)
        _STATE["pending"] = {"agent": self, "move": mv, "ctx": ctx, "round": current_round, "ctx_info": context_info}
        try:
            text = _STATE["orig_next"](self, current_round, context_info)
            mv = _STATE["pending"]["move"]
        finally:
            _STATE["pending"] = None
        record(self, current_round, text, mv)
        return text

    def decide_reaction(self, current_round, actor_name, action_name, referee_desc, display_text):
        text = _STATE["orig_react"](self, current_round, actor_name, action_name, referee_desc, display_text)
        record(self, current_round, text, None)
        return text

    _STATE["record"] = record          # the one record path, also for M1's MODERATOR records (omega_harness/memgen.py)
    FA.decide_next, FA.decide_reaction = decide_next, decide_reaction
    if mp is not None or hook is not None:
        FA._build_chat_messages_for_main = build_main
        agents.call_llm = llm


def uninstall(agents, environment):
    if not _STATE:
        return
    FA = agents.FreeAgent
    FA.decide_next, FA.decide_reaction = _STATE["orig_next"], _STATE["orig_react"]
    FA._build_chat_messages_for_main = _STATE["orig_main"]
    agents.call_llm = _STATE["orig_llm"]
    environment.Environment.add_free_agents = _STATE["orig_add"]
    _STATE["jf"].close()
    _STATE.clear()
