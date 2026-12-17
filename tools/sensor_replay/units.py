"""Offline replay units for the D2 sensors (order t-2026-12-16-omega-collapse-sensor-replay).

The s1_ds A/B transcripts carry no agenda atoms (move=None: arms A/B ran no extractor) and the
order forbids LLM calls, so the replay uses a declared lexical/bge proxy:
- a turn's agenda atoms are its sentences with >= 4 words (each embedded with bge); the whole turn
  is also embedded for Coherence/Novelty-region use;
- question atoms: sentences ending in '?' with >= 4 words;
- objection atoms: sentences that open with a contrast marker (But/However/Yet/Still/No/Wait/Hold on)
  or carry an explicit disagreement phrase (OBJECTION_RE).
Only the six allowed transcripts are ever opened; every open is logged in OPENED.
"""
from __future__ import annotations

import json
import os
import re

RUNS = ("A_s0", "A_s1", "A_s2", "B_s0", "B_s1", "B_s2")
TDIR = "results/s1_ds/transcripts"
OPENED: list[str] = []

_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
OBJECTION_RE = re.compile(
    r"^(but|however|yet|still|no[,.!]|wait|hold on)\b|"
    r"\b(i disagree|disagree with|that'?s wrong|you'?re wrong|not convinced|i doubt|"
    r"objection|i object|that can'?t be right|that doesn'?t hold|flawed|i'm not sure that)\b", re.I)


def _open(path: str):
    rel = os.path.relpath(path)
    if rel not in OPENED:
        OPENED.append(rel)
    return open(path, encoding="utf-8")


def sentences(text: str) -> list[str]:
    return [s.strip().strip('"\u201c\u201d').strip() for s in _SPLIT.split(text) if s.strip()]


def atoms(text: str) -> list[str]:
    return [s for s in sentences(text) if len(s.split()) >= 4]


def questions(text: str) -> list[str]:
    return [s for s in sentences(text) if s.endswith("?") and len(s.split()) >= 4]


def objections(text: str) -> list[str]:
    return [s for s in sentences(text) if OBJECTION_RE.search(s) and len(s.split()) >= 4]


def load_run(run: str, root: str = ".") -> dict:
    """Return {'run', 'topic', 'turns': [{'round','speaker','text'}]} for one allowed run."""
    if run not in RUNS:
        raise ValueError(f"run {run!r} is not one of the allowed s1_ds A/B transcripts")
    d = os.path.join(root, TDIR, run)
    with _open(os.path.join(d, "omega_run.json")) as f:
        meta = json.load(f)
    turns = []
    with _open(os.path.join(d, "transcript.jsonl")) as f:
        for line in f:
            t = json.loads(line)
            turns.append({"round": int(t["round"]), "speaker": t["speaker"], "text": t["text"]})
    return {"run": run, "topic": meta["topic"], "turns": turns}
