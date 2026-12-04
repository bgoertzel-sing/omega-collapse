"""Utterance-level transcript parser (port of the paper's Vendi parser).

Source: Kong & Lai, semantic-collapse-replication (MIT),
metrics/compute_embedding_diversity_vendi.py::parse_agent_messages.
Keeps agent ``said:`` records, drops referee/system/etc. records and
``->`` metadata lines, joins continuation lines, normalizes whitespace.
Pure stdlib; no pandas.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

ROUND_ORDER_RE = re.compile(r"^=+\s*Round\s+(\d+)\s+order", re.IGNORECASE)
ROUND_BRACKET_RE = re.compile(r"^\[Round\s+(\d+)\]", re.IGNORECASE)
SAID_LINE_RE = re.compile(
    r"^\[Round\s+(\d+)\]\s*(?:\(([^)]*)\)\s*)?(.*?)\s+said:\s*(.*)$",
    re.IGNORECASE,
)
NON_AGENT_MARKERS = (
    "referee", "system", "routing", "router", "classifier", "classification",
    "summary", "metadata", "moderator", "judge", "evaluator",
)


@dataclass(frozen=True)
class Utterance:
    round_id: int
    speaker: str
    tag: str
    text: str

    @property
    def text_hash(self) -> str:
        return text_hash(self.text)


def normalize_message_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def text_hash(text: str) -> str:
    return hashlib.sha256(normalize_message_text(text).encode("utf-8")).hexdigest()


def _strip_quotes(content: str) -> str:
    content = content.strip()
    if content.startswith("'"):
        content = content[1:]
    if content.endswith("'"):
        content = content[:-1]
    return content.strip()


def _is_non_agent(tag: str, speaker: str) -> bool:
    probe = f"{tag} {speaker}".lower()
    return any(m in probe for m in NON_AGENT_MARKERS)


def parse_utterances(text: str) -> Tuple[List[Utterance], List[int]]:
    """Return (agent utterances in order, sorted list of rounds seen)."""
    out: List[Utterance] = []
    rounds_seen: set = set()
    cur_round: Optional[int] = None
    cur: Optional[Dict[str, object]] = None

    def finalize() -> None:
        nonlocal cur
        if cur is None:
            return
        chunks = [normalize_message_text(str(c)) for c in cur["chunks"]]  # type: ignore[index]
        value = normalize_message_text(" ".join(c for c in chunks if c))
        if value:
            out.append(Utterance(int(cur["round"]), str(cur["speaker"]), str(cur["tag"]), value))  # type: ignore[arg-type]
        cur = None

    for raw in text.splitlines():
        line = raw.rstrip("\n")
        if not line.strip():
            continue
        m = ROUND_ORDER_RE.match(line)
        if m:
            finalize()
            cur_round = int(m.group(1))
            rounds_seen.add(cur_round)
            continue
        m = SAID_LINE_RE.match(line)
        if m:
            finalize()
            cur_round = int(m.group(1))
            rounds_seen.add(cur_round)
            tag = (m.group(2) or "").strip()
            speaker = normalize_message_text(m.group(3) or "")
            content = _strip_quotes(m.group(4) or "")
            if _is_non_agent(tag, speaker):
                cur = None
                continue
            cur = {"round": cur_round, "speaker": speaker or "unknown", "tag": tag, "chunks": []}
            if content:
                cur["chunks"].append(content)  # type: ignore[union-attr]
            continue
        m = ROUND_BRACKET_RE.match(line)
        if m:
            finalize()
            cur_round = int(m.group(1))
            rounds_seen.add(cur_round)
            continue
        stripped = line.lstrip()
        if stripped.startswith("->"):
            continue
        if stripped.startswith("=====") or stripped.startswith("[Round "):
            finalize()
            continue
        if cur_round is None or cur is None:
            continue
        cont = stripped
        if cont.endswith("'"):
            cont = cont[:-1].rstrip()
        if cont:
            cur["chunks"].append(cont)  # type: ignore[union-attr]
    finalize()
    return out, sorted(rounds_seen)


def window_of(round_id: int, window_rounds: int = 10) -> int:
    """1-based interval id of a round (rounds 1..10 -> 1)."""
    return (round_id - 1) // window_rounds + 1


def read_transcript_jsonl(path) -> Tuple[List[Utterance], List[int]]:
    """Read runs/<run_id>/transcript.jsonl (docs/INTERFACES.md s1): one JSON
    object per utterance with round, speaker, text. Same output shape as
    parse_utterances; whitespace normalized; empty texts dropped. Refuses
    records without round/speaker/text (structural check)."""
    import json
    out: List[Utterance] = []
    rounds: set = set()
    with open(path, "r", encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            rec = json.loads(line)
            for k in ("round", "speaker", "text"):
                if k not in rec:
                    raise ValueError(f"{path}:{n}: missing {k!r}")
            r = int(rec["round"])
            rounds.add(r)
            t = normalize_message_text(str(rec["text"] or ""))
            if t:
                out.append(Utterance(r, str(rec["speaker"]), str(rec.get("arm", "")), t))
    return out, sorted(rounds)
