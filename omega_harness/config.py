"""Per-run configuration for arms A0/A/B/P/C/D (scoping-design-v2.md section 2)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional

# Paper prompt "B. Diversified" (arXiv 2605.17193v3, SI Table S6, p.~40), appended verbatim
# after the Default system prompt.  Kept in prompts/diversified.txt so it is diffable.
import os
_HERE = os.path.dirname(__file__)


def _read(name: str) -> str:
    with open(os.path.join(_HERE, "prompts", name), encoding="utf-8") as f:
        return f.read().strip("\n")


# Ben's goal sentence, verbatim (cos answer 2, protobots msg 1717).
BEN_GOAL_SENTENCE_FILE = "ben_goal.txt"


@dataclass
class RunConfig:
    arm: str = "A0"                 # A0 | A | B | P | C | D
    seed: int = 0                   # python `random` seed (agent names, order, shuffles)
    topic: Optional[str] = None     # run seed topic (open research question); None for A0
    prompt_suffix: str = ""         # extra system-prompt text (B, P, C, D)
    packer: str = "standard"        # standard (paper baseline) | diversity (arm P, SI 2.5)
    memory_provider: Optional[object] = None     # INTERFACES.md s2 MemoryProvider (observe/context_for/run_flags)
    move_hook: Optional[object] = None           # INTERFACES.md s3 MoveHook (after_utterance/choose_move/check)
    memory_store_factory: Optional[Callable] = None  # low level: agent_name -> object with the vendored MemoryStore surface
    message_hook: Optional[Callable] = None      # low level: (agent, round, messages) -> messages, main turn, pre-gen
    write_jsonl: bool = True                     # INTERFACES.md s1 transcript.jsonl next to transcript.txt
    total_rounds: Optional[int] = None           # None = vendored config TOTAL_ROUND (200)
    out_dir: str = "runs/tmp"
    resume: bool = False         # S1-OA-400: continue an existing run dir (vendored CONTINUE_MODE) up to total_rounds
    overwrite: bool = False      # S1 fix 2a: True = delete an existing out_dir first; False = refuse
    agent_models: Optional[tuple] = None         # (A, B, C) model ids; None = vendored gpt-4o-mini x3
    referee_model: Optional[str] = None          # None = vendored gpt-4o-mini
    max_tokens: Optional[int] = None             # reply cap for agent turns (main + reaction); None = vendored LLM_MAX_TOKENS (200)
    embed_fn: Optional[Callable] = None          # text -> list[float]; None = vendored text-embedding-3-large
    plan: Optional[dict] = None                  # M1 planted fact/callback pairs (tools/memgen/plan.py; omega_harness/memgen.py)
    length: Optional[str] = None                 # M1 message length: None | "short" | "long" (omega_harness/memgen.LENGTHS)
    extra: dict = field(default_factory=dict)


def arm_config(arm: str, *, seed: int = 0, topic: Optional[str] = None, **kw) -> RunConfig:
    """Arm presets. Only what the arm table fixes; S0b supplies memory_provider/move_hook for C/D."""
    arm = arm.upper()
    if arm == "A0":
        return RunConfig(arm="A0", seed=seed, topic=None, **kw)
    if topic is None:
        raise ValueError(f"arm {arm} needs the run seed topic")
    b_suffix = _read(BEN_GOAL_SENTENCE_FILE) + "\n" + _read("diversified.txt")
    if arm == "A":
        return RunConfig(arm="A", seed=seed, topic=topic, **kw)
    if arm == "B":
        return RunConfig(arm="B", seed=seed, topic=topic, prompt_suffix=b_suffix, **kw)
    if arm == "P":
        return RunConfig(arm="P", seed=seed, topic=topic, prompt_suffix=b_suffix, packer="diversity", **kw)
    if arm in ("C", "D", "D2"):   # D2 = drive-led arm (GoalChainer v2 picks the move kind; memgoal/drive_controller)
        return RunConfig(arm=arm, seed=seed, topic=topic, prompt_suffix=b_suffix, **kw)
    raise ValueError(f"unknown arm {arm}")
