"""Within-run, divergence and cross-run semantic metrics: a faithful port of the paper's code.

Source: github.com/TeerryKkkk/semantic-collapse-replication (MIT, (c) 2026 Weiyi Kong and Shiyang Lai), files
metrics/compute_within_run_semantic_similarity.py (embedding mode, W=10, hop=10, keep tail) and
metrics/compute_cross_run_semantic_similarity.py (VECTOR_MODE="embed_openai", W=10, no cutoff). Paper SI 1.5-1.6.

Every step keeps the paper's quirks on purpose, because the point is comparability:
- the two scripts parse the log differently (within-run joins a round's lines with " " and windows by position in
  the list of parsed rounds; cross-run joins with "\n" and windows by round number 1..max);
- within-run sends all <=15 x 25k-char chunks of a window in ONE request, mean-pools in float32, then L2-normalizes
  with +1e-12; cross-run sends one request per chunk, mean-pools only if >1 chunk, normalizes with clip(1e-8);
- cross-run's random-pair baseline uses np.random.default_rng(42).permutation(n) per pair.
No pandas: rows are plain dicts; write_csv() reproduces pandas.DataFrame.to_csv(index=False) text for these tables.

`embedder` is anything with .create(model=..., input=[str, ...]) -> obj.data[i].embedding (the OpenAI client's
`client.embeddings`, a caching wrapper of it, or fake_embed.FakeEmbeddingsClient). Paper distance = 1 - cosine.

Additions that are NOT in the paper (scoping-design-v2 s2 "Measures"): reanchored() = similarity to interval 2
instead of interval 1, and late_window() = the mean over windows whose rounds lie in 101-200.
"""
from __future__ import annotations

import itertools
import math
import re
from typing import Dict, List, Tuple

import numpy as np

MODEL = "text-embedding-3-large"
WINDOW_SIZE = 10
HOP = WINDOW_SIZE
DROP_INCOMPLETE_TAIL = False
MAX_CHARS, CHUNK_CHARS, MAX_PARTS = 300_000, 25_000, 15
CROSS_RAND_SEED = 42


# ───────────────────────── within-run (compute_within_run_semantic_similarity.py) ─────────────────────────
def parse_rounds_within(text: str) -> List[Tuple[int, str]]:
    rg_order = re.compile(r"^===== Round (\d+) order:")
    rg_bracket = re.compile(r"^\[Round (\d+)\]")
    round_text: Dict[int, List[str]] = {}
    cur = None
    for raw_line in text.splitlines():
        line = raw_line.rstrip("\n")
        if not line.strip():
            continue
        m = rg_order.match(line)
        if m:
            cur = int(m.group(1))
            round_text.setdefault(cur, [])
            continue
        m = rg_bracket.match(line)
        if m:
            cur = int(m.group(1))
            round_text.setdefault(cur, [])
            if "said:" in line:
                content = line.split("said:", 1)[1].strip()
                if content.startswith("'"):
                    content = content[1:]
                if content.endswith("'"):
                    content = content[:-1]
                if content:
                    round_text[cur].append(content)
            continue
        stripped = line.lstrip()
        if stripped.startswith("->") or stripped.startswith("=====") or stripped.startswith("[Round "):
            continue
        if cur is None:
            continue
        clean = stripped
        if clean.endswith("'"):
            clean = clean[:-1].rstrip()
        if clean:
            round_text.setdefault(cur, [])
            round_text[cur].append(clean)
    return sorted({r: " ".join(c) for r, c in round_text.items()}.items(), key=lambda x: x[0])


def make_windows(n_items: int, size: int = WINDOW_SIZE, hop: int = HOP, drop_tail: bool = DROP_INCOMPLETE_TAIL):
    windows, i = [], 0
    while i < n_items:
        s, e = i, i + size
        if e > n_items and drop_tail:
            break
        windows.append((s, min(e, n_items)))
        i += hop
    return windows


def build_window_texts(corpus: List[str], windows) -> List[str]:
    out = []
    for s, e in windows:
        pieces = [t.strip() for t in corpus[s:e] if t is not None and t.strip()]
        out.append("\n".join(pieces) if pieces else " ")
    return out


def _embed_within(embedder, text: str) -> np.ndarray:
    text = text[:MAX_CHARS]
    parts = []
    for i in range(0, min(len(text), MAX_CHARS), CHUNK_CHARS):
        parts.append(text[i:i + CHUNK_CHARS])
        if len(parts) >= MAX_PARTS:
            break
    resp = embedder.create(model=MODEL, input=parts)
    vecs = [np.array(d.embedding, dtype="float32") for d in resp.data]
    return np.mean(vecs, axis=0)


def embed_windows_within(embedder, window_texts: List[str]) -> np.ndarray:
    E = np.vstack([_embed_within(embedder, t) for t in window_texts]).astype("float32")
    return E / (np.linalg.norm(E, axis=1, keepdims=True) + 1e-12)


def within_run(text: str, embedder, name: str = "run") -> dict:
    """Paper's within-run table + summary. Distance from interval 1 = 1 - sim_vs_first."""
    rounds = parse_rounds_within(text)
    round_nums = [r for r, _ in rounds]
    corpus = [c for _, c in rounds]
    windows = make_windows(len(corpus))
    if len(windows) < 2:
        raise ValueError("Need at least 2 windows to compare against previous. Adjust WINDOW_SIZE/HOP.")
    W = embed_windows_within(embedder, build_window_texts(corpus, windows))
    n = W.shape[0]
    prev = np.full(n, np.nan, dtype=float)
    for i in range(1, n):
        prev[i] = float(np.dot(W[i], W[i - 1]))
    first = np.full(n, np.nan, dtype=float)
    for i in range(n):
        first[i] = float(np.dot(W[i], W[0]))
    first_last = float((W[0] * W[-1]).sum()) if n >= 2 else float("nan")
    rows = [{"window_index": i + 1, "round_start": round_nums[s], "round_end": round_nums[e - 1], "num_rounds": e - s,
             "sim_vs_prev": prev[i], "sim_vs_first": first[i], "source": name} for i, (s, e) in enumerate(windows)]
    adj = float(np.nanmean(prev[1:])) if len(prev) > 1 else float("nan")
    summary = {"W": WINDOW_SIZE, "hop": HOP, "n_windows": len(windows), "cosine_first_last": first_last,
               "adjacent_mean": adj}
    return {"rows": rows, "summary": summary, "vectors": W}


def divergence(rows: List[dict]) -> List[float]:
    """Divergence degree (SI 1.6) = distance between consecutive intervals = 1 - sim_vs_prev (NaN for interval 1)."""
    return [1.0 - r["sim_vs_prev"] for r in rows]


def reanchored(vectors: np.ndarray, anchor: int = 2) -> np.ndarray:
    """NOT in the paper: distance of every interval from interval `anchor` (1-based), 1 - cos; the RL lesson
    (SI 3.3) re-anchors to interval 2. Uses the within-run window vectors unchanged."""
    a = vectors[anchor - 1]
    return np.array([1.0 - float(np.dot(vectors[i], a)) for i in range(vectors.shape[0])])


def late_window(rows: List[dict], values, lo: int = 101, hi: int = 200) -> float:
    """Mean of `values` over windows whose rounds lie wholly inside [lo, hi] (scoping s2: rounds 101-200)."""
    sel = [float(v) for r, v in zip(rows, values) if r["round_start"] >= lo and r["round_end"] <= hi]
    sel = [v for v in sel if not math.isnan(v)]
    return float(np.mean(sel)) if sel else float("nan")


# ───────────────────────── cross-run (compute_cross_run_semantic_similarity.py) ─────────────────────────
_rg_order_x = re.compile(r"^=+\s*Round\s+(\d+)\s+order", re.IGNORECASE)
_rg_bracket_x = re.compile(r"^\[Round\s+(\d+)\]", re.IGNORECASE)
_tok_re = re.compile(r"(?u)\b\w+\b")


def parse_round_texts_cross(text: str) -> Dict[int, str]:
    """Paper parse_round_texts(); takes the file CONTENT (the paper reads lines with errors='ignore')."""
    round_texts: Dict[int, List[str]] = {}
    cur = None
    for raw in text.splitlines(keepends=True):
        line = raw.rstrip("\n")
        m1 = _rg_order_x.search(line)
        if m1:
            cur = int(m1.group(1))
            round_texts.setdefault(cur, [])
            continue
        m2 = _rg_bracket_x.search(line)
        if m2:
            cur = int(m2.group(1))
            round_texts.setdefault(cur, [])
            idx = line.find("said:")
            if idx != -1:
                payload = line[idx + len("said:"):].strip()
                if len(payload) >= 2 and payload[0] == payload[-1] and payload[0] in ("'", '"'):
                    payload = payload[1:-1].strip()
                if payload and payload[0] in ("'", '"'):
                    payload = payload[1:].lstrip()
                if payload and payload[-1] in ("'", '"'):
                    payload = payload[:-1].rstrip()
                if payload:
                    round_texts[cur].append(payload)
            continue
        if cur is None:
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith("->") or stripped.startswith("=====") or stripped.startswith("```"):
            continue
        stripped = stripped.rstrip("'\"").rstrip()
        if stripped:
            round_texts[cur].append(stripped)
    return {r: "\n".join(t) for r, t in round_texts.items()}


def compute_windows_cross(max_round: int, window: int = WINDOW_SIZE):
    wins, wid, s = [], 1, 1
    while s <= max_round:
        e = min(s + window - 1, max_round)
        wins.append((wid, s, e))
        wid += 1
        s = e + 1
    return wins


def _window_text(rt, s, e):
    return "\n".join(rt.get(r, "") for r in range(s, e + 1)).strip()


def _toks(text):
    return _tok_re.findall(text.lower())


def _jac(a, b):
    A, B = set(a), set(b)
    U = len(A | B)
    return float(len(A & B) / U) if U > 0 else math.nan


def _jac2(a, b):
    Ab = set(zip(a, a[1:])) if len(a) > 1 else set()
    Bb = set(zip(b, b[1:])) if len(b) > 1 else set()
    U = len(Ab | Bb)
    return float(len(Ab & Bb) / U) if U > 0 else math.nan


def _embed_cross(embedder, text: str) -> np.ndarray:
    if not text:
        text = " "
    text = text[:MAX_CHARS]
    parts = [text[i:i + CHUNK_CHARS] for i in range(0, len(text), CHUNK_CHARS)][:MAX_PARTS]
    vecs = [np.array(embedder.create(model=MODEL, input=[p]).data[0].embedding, dtype=np.float32) for p in parts]
    return vecs[0] if len(vecs) == 1 else np.mean(vecs, axis=0)


def cross_run(runs: Dict[str, str], embedder, round_cutoff=None) -> dict:
    """runs: {file name: log text}, in the order the paper's --input-files would list them. Returns the paper's
    pairwise_curves rows, weighted_mean_auxiliary rows and perfile_vocab_growth rows."""
    names = list(runs)
    parsed, max_g = {}, 0
    for p in names:
        rt = parse_round_texts_cross(runs[p])
        if round_cutoff is not None:
            rt = {r: t for r, t in rt.items() if r <= round_cutoff}
        parsed[p] = rt
        max_g = max(max_g, max(rt) if rt else 0)
    if round_cutoff is not None:
        max_g = min(max_g, round_cutoff)
    windows = compute_windows_cross(max_g)
    docs = {p: [] for p in names}
    toks = {p: [] for p in names}
    nrs = {p: [] for p in names}
    for wid, s, e in windows:
        for p in names:
            d = _window_text(parsed[p], s, e)
            docs[p].append(d)
            toks[p].append(_toks(d) if d else [])
            nrs[p].append(sum(1 for r in range(s, e + 1) if r in parsed[p] and parsed[p][r].strip()))
    master, index = [], {}
    for p in names:
        for (wid, s, e), d in zip(windows, docs[p]):
            index[(p, wid)] = len(master)
            master.append(d if d else " ")
    store = np.asarray([_embed_cross(embedder, t).tolist() for t in master], dtype=np.float32)
    rows = []
    for pi, pj in itertools.combinations(names, 2):
        pair = f"{pi}||{pj}"
        n = len(docs[pi])
        Ai = np.asarray([store[index[(pi, w)]] for w, _, _ in windows], dtype=np.float32)
        Bj = np.asarray([store[index[(pj, w)]] for w, _, _ in windows], dtype=np.float32)
        Ai = Ai / np.clip(np.linalg.norm(Ai, axis=1, keepdims=True), 1e-8, None)
        Bj = Bj / np.clip(np.linalg.norm(Bj, axis=1, keepdims=True), 1e-8, None)
        perm = np.random.default_rng(CROSS_RAND_SEED).permutation(n)
        for (wid, s, e), di, dj, ti, tj, ni, nj, k in zip(windows, docs[pi], docs[pj], toks[pi], toks[pj],
                                                         nrs[pi], nrs[pj], range(n)):
            weight = int(min(ni, nj))
            base = dict(weight=weight, window_id=wid, round_start=s, round_end=e, pair=pair, file_i=pi, file_j=pj)
            if not di or not dj:
                vals = [math.nan] * 6
            else:
                tjr = toks[pj][perm[k]]
                vals = [float(np.dot(Ai[k], Bj[k])), _jac(ti, tj), _jac2(ti, tj),
                        float(np.dot(Ai[k], Bj[perm[k]])), _jac(ti, tjr), _jac2(ti, tjr)]
            for metric, v in zip(("embed_cosine", "jaccard_unigram", "jaccard_bigram", "embed_cosine_rand",
                                  "jaccard_unigram_rand", "jaccard_bigram_rand"), vals):
                rows.append({"metric": metric, "value": v, **base})
    wm = []
    for wid in sorted({r["window_id"] for r in rows if r["metric"] == "embed_cosine"}):
        g = [r for r in rows if r["metric"] == "embed_cosine" and r["window_id"] == wid]
        v = np.array([r["value"] for r in g], dtype=float)
        w = np.array([r["weight"] for r in g], dtype=float)
        W = np.nansum(w)
        wm.append({"window_id": int(wid), "weighted_mean": float(np.nansum(v * w) / W) if W > 0 else math.nan})
    growth = []
    for p in names:
        pu, pb = set(), set()
        for (wid, s, e), ti in zip(windows, toks[p]):
            u = set(ti)
            b = set(zip(ti, ti[1:])) if len(ti) > 1 else set()
            nu, nb = u - pu, b - pb
            growth.append(dict(file=p, window_id=wid, round_start=s, round_end=e, vocab_unigram=len(u),
                               vocab_bigram=len(b), new_unigram=len(nu),
                               new_unigram_ratio=(len(nu) / len(u)) if len(u) > 0 else math.nan,
                               new_bigram=len(nb), new_bigram_ratio=(len(nb) / len(b)) if len(b) > 0 else math.nan))
            pu, pb = u, b
    return {"pairwise": rows, "weighted_mean": wm, "growth": growth, "windows": windows}


# ───────────────────────── CSV text identical to pandas.DataFrame.to_csv(index=False) ─────────────────────────
def _cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, (bool, np.bool_)):
        return str(bool(v))
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, (float, np.floating)):
        return "" if math.isnan(v) else repr(float(v))
    s = str(v)
    return '"' + s.replace('"', '""') + '"' if any(c in s for c in ',"\n\r') else s


def to_csv_text(rows: List[dict], columns=None) -> str:
    cols = columns or (list(rows[0]) if rows else [])
    return "\n".join([",".join(cols)] + [",".join(_cell(r.get(c)) for c in cols) for r in rows]) + "\n"
