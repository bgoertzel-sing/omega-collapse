"""Pre-registered continuity measure (omega-collapse T0; goal 2026-12-04-omega-collapse, declared revision).

Definition (pre-registered; this module implements it as written, nothing more):
- Embedder: WhereIsAI/UAE-Large-V1, rows L2-normalised, the same embedder and cache as Vendi
  (metrics.embed.embed_utterances through a CachedEmbeddings). Input: transcript.jsonl, fields round, turn, text.
- Utterances are taken in turn order. Every agent utterance counts, main turns and reactions alike. Text is
  whitespace-normalised as for Vendi (utterances.normalize_message_text; empty texts dropped, as Vendi drops them).
- For utterance t with at least 9 predecessors, c_t = cos(e_t, mean(e_{t-9..t-1})), the mean vector re-normalised.
- C_run = the mean of c_t over rounds 101 to 200. Arm continuity = the mean of C_run over the arm's valid runs.
- Jump: for each late utterance t, and each other valid run s of the same arm and topic,
  n_t,s = cos(e_t, mean of the 9 utterances preceding the first utterance of round(t) in run s), and n_t = the mean
  over s. t is a jump when c_t <= n_t.
- J_run = the share of late utterances that are jumps. The arm value is the mean over runs.

Structural checks (refuse, never guess): a run whose late rounds are not all present, a late utterance with fewer
than 9 predecessors, a null run s lacking round(t) or with fewer than 9 utterances before it, duplicate turns, or a
record without round/turn/text all raise ValueError. J is None (not 0) for a run with no other valid run of its arm
and topic, since the null is then undefined.

numpy + stdlib only; the embedder is injected.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from .utterances import normalize_message_text

WINDOW = 9
LATE = (101, 200)


@dataclass
class Turns:
    """One run's utterances in turn order."""
    rounds: List[int]
    turns: List[int]
    texts: List[str]


def turns_from_records(records: Sequence[dict], where: str = "transcript") -> Turns:
    """Records (dicts with round, turn, text) -> utterances sorted by turn, whitespace-normalised, empty dropped."""
    rows: List[Tuple[int, int, str]] = []
    for n, rec in enumerate(records, 1):
        for k in ("round", "turn", "text"):
            if k not in rec:
                raise ValueError(f"{where}:{n}: missing {k!r}")
        t = normalize_message_text(str(rec["text"] or ""))
        if t:
            rows.append((int(rec["turn"]), int(rec["round"]), t))
    turns = [r[0] for r in rows]
    if len(set(turns)) != len(turns):
        raise ValueError(f"{where}: duplicate turn numbers")
    rows.sort(key=lambda r: r[0])
    rr = [r[1] for r in rows]
    if any(b < a for a, b in zip(rr, rr[1:])):
        raise ValueError(f"{where}: round decreases along turn order")
    return Turns([r[1] for r in rows], [r[0] for r in rows], [r[2] for r in rows])


def read_turns(path) -> Turns:
    with open(path, "r", encoding="utf-8") as fh:
        recs = [json.loads(l) for l in fh if l.strip()]
    return turns_from_records(recs, str(path))


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    if not n > 0:
        raise ValueError("zero mean vector")
    return v / n


def continuity_values(E: np.ndarray, window: int = WINDOW) -> np.ndarray:
    """c_t for every utterance (NaN where t has fewer than WINDOW predecessors). E: rows in turn order."""
    E = np.asarray(E, dtype=np.float64)
    c = np.full(E.shape[0], np.nan)
    for t in range(window, E.shape[0]):
        c[t] = float(E[t] @ _unit(E[t - window:t].mean(axis=0)))
    return c


def round_null_vectors(rounds: Sequence[int], E: np.ndarray, window: int = WINDOW) -> Dict[int, Optional[np.ndarray]]:
    """round r -> re-normalised mean of the WINDOW utterances preceding the first utterance of round r
    (None when that first utterance has fewer than WINDOW predecessors)."""
    E = np.asarray(E, dtype=np.float64)
    out: Dict[int, Optional[np.ndarray]] = {}
    for i, r in enumerate(rounds):
        if r not in out:
            out[r] = _unit(E[i - window:i].mean(axis=0)) if i >= window else None
    return out


def late_mask(rounds: Sequence[int], late: Tuple[int, int] = LATE) -> np.ndarray:
    r = np.asarray(rounds)
    return (r >= late[0]) & (r <= late[1])


@dataclass
class RunEmb:
    run_id: str
    arm: str
    topic: str
    rounds: List[int]
    E: np.ndarray          # L2-normalised rows, turn order


def score_runs(runs: Sequence[RunEmb], window: int = WINDOW, late: Tuple[int, int] = LATE) -> dict:
    """C_run and J_run per run and the arm means. runs must be the valid runs only (the null uses every OTHER
    run of the same arm and topic in this list)."""
    need = set(range(late[0], late[1] + 1))
    pre = {}
    for r in runs:
        if r.E.shape[0] != len(r.rounds):
            raise ValueError(f"{r.run_id}: {r.E.shape[0]} embeddings vs {len(r.rounds)} utterances")
        miss = sorted(need - set(r.rounds))
        if miss:
            raise ValueError(f"{r.run_id}: late rounds missing ({miss[:5]}...)")
        c = continuity_values(r.E, window)
        m = late_mask(r.rounds, late)
        if np.isnan(c[m]).any():
            raise ValueError(f"{r.run_id}: a late utterance has fewer than {window} predecessors")
        pre[r.run_id] = (c, m, round_null_vectors(r.rounds, r.E, window))
    per_run = {}
    for r in runs:
        c, m, _ = pre[r.run_id]
        idx = np.flatnonzero(m)
        others = [s for s in runs if s.run_id != r.run_id and s.arm == r.arm and s.topic == r.topic]
        row = {"run_id": r.run_id, "arm": r.arm, "topic": r.topic, "n_utterances": int(len(r.rounds)),
               "n_late": int(len(idx)), "C_run": float(np.mean(c[idx])), "null_runs": [s.run_id for s in others]}
        if not others:
            row.update({"J_run": None, "n_jumps": None, "mean_n_late": None})
        else:
            E = np.asarray(r.E, dtype=np.float64)
            n = np.zeros(len(idx))
            for s in others:
                nv = pre[s.run_id][2]
                for j, t in enumerate(idx):
                    v = nv.get(r.rounds[t])
                    if v is None:
                        raise ValueError(f"null run {s.run_id}: round {r.rounds[t]} missing or has fewer than "
                                         f"{window} preceding utterances")
                    n[j] += float(E[t] @ v)
            n /= len(others)
            jumps = c[idx] <= n
            row.update({"J_run": float(np.mean(jumps)), "n_jumps": int(jumps.sum()), "mean_n_late": float(np.mean(n))})
        per_run[r.run_id] = row
    arms = {}
    for a in sorted({r.arm for r in runs}):
        rows = [per_run[r.run_id] for r in runs if r.arm == a]
        js = [x["J_run"] for x in rows]
        arms[a] = {"n_runs": len(rows), "C": float(np.mean([x["C_run"] for x in rows])),
                   "J": None if any(j is None for j in js) else float(np.mean(js)),
                   "runs": [x["run_id"] for x in rows]}
    return {"runs": per_run, "arms": arms, "window": window, "late": list(late)}
