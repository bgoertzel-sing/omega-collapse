"""M1 generation options (docs/MEMGEN_SPEC.md section 7) on the vendored scaffold: planted facts, MODERATOR callbacks
and the message length. Installed by omega_harness.run only when RunConfig.plan or RunConfig.length is set; with
neither, nothing here is imported or installed and the run is the harness's as before.

Plan (tools/memgen/plan.py format; s1_run --plan checks it before the run starts):
- fact: at round r_i the fact's speaker (plan index into the run's agents, creation order) gets, in its MAIN turn, the
  line "Begin your message with this exact sentence: <fact>" appended to the last user message of its request (after
  any move task; a move-hook redo gets it too). The model writes the message; nothing here edits it. The reply is
  then checked: it must start with the fact sentence and the code word must lie inside WMTM's head on the record's
  line (tools/memgen/plant.py in_head). Otherwise the same request is asked again (the same prompt, memory context
  and move as the first try; the model's new reply is never edited), up to PLANT_TRIES tries in all; a failed try is
  never recorded (only the vendored per-agent log keeps it, as main_output). memgen.json counts the tries per pair
  and plant_retries per run. When all tries fail the run stops with PlantRefused and a technical reason (pair, round,
  which check failed, tries; never the text), before any reply of that turn is recorded (cos note 12-23 on M2a).
- callback: at the END of round r_c (after every agent's turns of that round) the harness appends one transcript
  record with speaker MODERATOR and the callback text, through the same record path as every turn (transcript.jsonl,
  memory_provider.observe for every agent, move_hook.after_utterance), puts it into every agent's vendored memory as
  an incoming message ("MODERATOR: <text>", as other agents' turns arrive) and prints it in transcript.txt (type
  MODERATOR). Every agent hears it before its next main turn (round r_c + 1). Before writing it, the records between
  the fact's record and the callback are counted: fewer than 80 (MEMGEN_SPEC.md s7) stops the run with PlantRefused.
- memgen.json in the run folder: the plan's sha256, the agents, and per pair the fact and callback record numbers and
  the records between them (no text). s1_run then writes plants.json (tools/memgen/plan.plants_from_transcript), the
  plants that tools/memgen/replay.py --generated scores without any overlay.
Length (--length short|long): LENGTHS[...]["instruction"] is added to every agent's system prompt (main and reaction
turns, as the topic line), and s1_run sets the reply token cap to LENGTHS[...]["max_tokens"]; after the run s1_run
checks the median words per agent record (MODERATOR records excluded) against the group's limit (s6/s7).
"""
from __future__ import annotations

import json
import os
import statistics
import sys
from types import SimpleNamespace

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:            # the run chdirs into its folder; tools.memgen must still import
    sys.path.insert(0, REPO)

from tools.memgen.plan import MIN_RECORDS, MODERATOR  # noqa: E402
from tools.memgen.plant import in_head  # noqa: E402

FACT_INSTRUCTION = "Begin your message with this exact sentence: "
# --length long only (cos note 12-23 22:5xZ on M2a): in the live trial the long-mode replies kept the fact's words but
# replaced its final full stop with a comma or dash and ran on (openings logged in the task scratch), so the check
# refused them. The long wording asks for the sentence as written, full stop included, before anything else.
# Short runs keep FACT_INSTRUCTION byte for byte (their output must not change).
FACT_INSTRUCTION_LONG = ("Begin your message with this exact sentence, copied word for word and ending with its full "
                         "stop; do not continue it with a comma, dash or clause, and start your own text as a new "
                         "sentence after it: ")
PLANT_TRIES = 3            # tries of one planted main turn before PlantRefused (cos note 12-23 on M2a)
# Token caps: about 1.3 tokens per English word (an assumption, not measured on the endpoint) plus headroom, so the cap
# does not cut a message that keeps to the word limit; the pilot reads chat_stats.json length_cut to check it.
LENGTHS = {
    "short": {"instruction": "Length: write at most 60 words in each message.", "max_tokens": 160,
              "median_max": 80},
    "long": {"instruction": "Length: write 250 to 350 words in each message.", "max_tokens": 640,
             "median_min": 250},
}

_S: dict = {}
RESULT: dict = {}           # kept after uninstall: s1_run reads it for memgen.json / plants.json


class PlantRefused(RuntimeError):
    """A planted pair failed its generation-time check; the run stops (its reason names no text)."""


def check_planted(text, rnd, speaker, pair, k):
    """None if the reply text carries the planted fact as section 7 requires, else the technical reason."""
    if not text.lstrip().startswith(pair["fact"]):
        return (f"pair {k}: round {rnd} agent {pair['speaker']}: the reply does not start with the plan's fact "
                f"sentence (missing or changed)")
    if not in_head({"round": rnd, "speaker": speaker, "text": text}, pair["code"]):
        return (f"pair {k}: round {rnd} agent {pair['speaker']}: the code word is outside the head WMTM shows on the "
                f"record's line (plant.in_head)")
    return None


def length_check(recs, length):
    """Median words per agent record (MODERATOR records excluded) against the group's limit (MEMGEN_SPEC.md s6)."""
    spec = LENGTHS[length]
    words = [len(r["text"].split()) for r in recs if r["speaker"] != MODERATOR]
    med = statistics.median(words) if words else None
    if "median_max" in spec:
        ok, limit = med is not None and med <= spec["median_max"], f"<= {spec['median_max']}"
    else:
        ok, limit = med is not None and med >= spec["median_min"], f">= {spec['median_min']}"
    return {"length": length, "records": len(words), "median_words": med, "limit": limit, "ok": bool(ok)}


def system_line(cfg):
    length = getattr(cfg, "length", None)
    return LENGTHS[length]["instruction"] if length else ""


def install(cfg, agents, environment):
    """Hooks for cfg.plan (fact instruction and check, MODERATOR callbacks). Must run after patch.install and BEFORE
    shared.install, so that shared's decide_next and call_llm wrap these (the check runs before shared records the
    reply; a redo goes through the instruction too). Length needs no hook here (patch.system_extra, s1_run)."""
    _S.clear()
    RESULT.clear()
    plan = getattr(cfg, "plan", None)
    if not plan:
        return
    if not cfg.write_jsonl:
        raise ValueError("a plan needs transcript.jsonl (write_jsonl)")
    from . import shared
    FA, Env = agents.FreeAgent, environment.Environment
    pairs = plan["pairs"]
    fact_instruction = FACT_INSTRUCTION_LONG if getattr(cfg, "length", None) == "long" else FACT_INSTRUCTION
    facts = {(p["r_i"], p["speaker"]): k for k, p in enumerate(pairs)}
    calls = {}
    for k, p in enumerate(pairs):
        calls.setdefault(p["r_c"], []).append(k)
    state = [{"pair": k, "fact_turn": None, "callback_turn": None, "records_between": None, "tries": None}
             for k in range(len(pairs))]
    RESULT.update(plan_sha256=None, pairs=state, agents=None, plant_retries=0)      # s1_run sets plan_sha256 (the file's bytes)
    _S.update(orig_next=FA.decide_next, orig_llm=agents.call_llm, orig_round=Env.run_round, active=None, env=None,
              agents_mod=agents, env_cls=Env)

    def llm(model, messages, *a, **kw):
        k = _S["active"]
        if k is not None:
            msgs = list(messages)               # a copy: callers may compare their own list by identity
            last = msgs[-1]
            msgs[-1] = type(last)(content=last.content + "\n" + fact_instruction + pairs[k]["fact"])
            messages = msgs
        return _S["orig_llm"](model, messages, *a, **kw)

    def decide_next(self, current_round, context_info):
        names = [ag.name for ag in _S["env"].agents]
        k = facts.get((int(current_round), names.index(self.name)))
        if k is None:
            return _S["orig_next"](self, current_round, context_info)
        pending = shared._STATE.get("pending")
        first = dict(pending) if pending is not None else None      # the request as shared prepared it, before a try
        for t in range(1, PLANT_TRIES + 1):
            if t > 1:
                RESULT["plant_retries"] += 1
                if first is not None:                               # the same request again: same move, same context
                    shared._STATE["pending"] = dict(first)
            _S["active"] = k
            try:
                text = _S["orig_next"](self, current_round, context_info)
            finally:
                _S["active"] = None
            state[k]["tries"] = t
            why = check_planted(text, current_round, self.name, pairs[k], k)
            if not why:
                break
        else:
            raise PlantRefused(f"{why} ({PLANT_TRIES} tries)")
        state[k]["fact_turn"] = shared._STATE["turn"]      # shared records this reply next, as this turn number
        return text

    def run_round(env):
        _S["env"] = env
        if RESULT["agents"] is None:
            RESULT["agents"] = [ag.name for ag in env.agents]
        _S["orig_round"](env)
        rnd = env.round_number
        for k in calls.get(rnd, []):
            st, p = state[k], pairs[k]
            if st["fact_turn"] is None:
                raise PlantRefused(f"pair {k}: no planted fact record before its callback round {rnd}")
            turn = shared._STATE["turn"]
            between = turn - st["fact_turn"] - 1
            st["records_between"] = between
            if between < MIN_RECORDS:
                raise PlantRefused(f"pair {k}: {between} records between the fact and the callback at round {rnd} "
                                   f"(needs {MIN_RECORDS}, MEMGEN_SPEC.md s7)")
            for ag in env.agents:
                ag.receive_message(rnd, from_agent=MODERATOR, content=p["callback"])
            env.action_log.append({"round": rnd, "type": "moderator", "actor": MODERATOR, "raw_text": p["callback"],
                                   "action_name": "Callback", "is_interaction": True, "valence": "neutral",
                                   "description": "moderator callback (MEMGEN_SPEC.md s7)"})
            shared._STATE["record"](SimpleNamespace(name=MODERATOR), rnd, p["callback"], None)
            st["callback_turn"] = turn

    FA.decide_next = decide_next
    agents.call_llm = llm
    Env.run_round = run_round


def uninstall():
    """Restore what install replaced. Call after shared.uninstall (which restores shared's own wrappers to these)."""
    if not _S:
        return
    _S["agents_mod"].FreeAgent.decide_next = _S["orig_next"]
    _S["agents_mod"].call_llm = _S["orig_llm"]
    _S["env_cls"].run_round = _S["orig_round"]
    _S.clear()


def write_run_files(out, plan, recs):
    """memgen.json (no text) and plants.json for a planned run; returns the plants (or raises ValueError if a planned
    record is missing, e.g. a run that stopped early)."""
    from tools.memgen.plan import plants_from_transcript
    meta = {"plan_sha256": RESULT.get("plan_sha256"), "agents": RESULT.get("agents"),
            "pairs": RESULT.get("pairs"), "plant_retries": RESULT.get("plant_retries"), "moderator": MODERATOR}
    with open(os.path.join(out, "memgen.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    plants = plants_from_transcript(recs, plan, RESULT["agents"])
    with open(os.path.join(out, "plants.json"), "w", encoding="utf-8") as f:
        json.dump(plants, f, indent=1)
    return plants
