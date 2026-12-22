"""Local vs endpoint UAE-Large-V1 cross-check for the continuity reference values (T0).

The reference values in this folder were embedded with WhereIsAI/UAE-Large-V1 served by the hive endpoint (local CPU
on vm2 measured 0.41 utterances/s, about 8.5 h for the 12.5k utterances). This script embeds one consecutive block
of a run locally (sentence-transformers, CPU, the revision in the HF cache) and compares with the endpoint vectors in
the evaluation cache: per-utterance cosine(local, endpoint) and the c_t values of the block under both.

  python results/continuity_ref/local_vs_endpoint.py --run results/s1_oa_arms/runs/A_s0 --round 150 --n 30 \
      --cache-dir <endpoint cache> --out results/continuity_ref/local_vs_endpoint.json
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from omega_collapse.metrics import continuity as C          # noqa: E402
from omega_collapse.metrics.embed import CachedEmbeddings, embed_utterances   # noqa: E402


class _NoAPI:
    def create(self, **kw):
        raise RuntimeError("endpoint vector not in cache (cross-check reads the cache only)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--round", type=int, default=150)
    ap.add_argument("--n", type=int, default=30, help="c_t positions compared (block = n + 9 utterances)")
    ap.add_argument("--cache-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    from sentence_transformers import SentenceTransformer
    from huggingface_hub import try_to_load_from_cache
    t = C.read_turns(a.run / "transcript.jsonl")
    i0 = t.rounds.index(a.round)
    lo, hi = i0 - C.WINDOW, i0 + a.n
    texts = t.texts[lo:hi]
    ep = embed_utterances(CachedEmbeddings(_NoAPI(), a.cache_dir, dim=1024, served_model="WhereIsAI/UAE-Large-V1"), texts)
    m = SentenceTransformer("WhereIsAI/UAE-Large-V1", device="cpu")
    loc = m.encode(texts, batch_size=8, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
    loc = loc / np.linalg.norm(loc, axis=1, keepdims=True)
    cos = np.sum(ep.astype(np.float64) * loc.astype(np.float64), axis=1)
    c_ep, c_loc = C.continuity_values(ep)[C.WINDOW:], C.continuity_values(loc)[C.WINDOW:]
    rev = Path(try_to_load_from_cache("WhereIsAI/UAE-Large-V1", "config.json")).parent.name
    out = {"run": a.run.name, "turns": [t.turns[lo], t.turns[hi - 1]], "rounds": [t.rounds[lo], t.rounds[hi - 1]],
           "n_utterances": len(texts), "local_revision": rev,
           "cos_local_endpoint": {"min": float(cos.min()), "mean": float(cos.mean()), "max": float(cos.max())},
           "c_t_abs_diff": {"max": float(np.max(np.abs(c_ep - c_loc))), "mean": float(np.mean(np.abs(c_ep - c_loc)))},
           "c_t_mean": {"endpoint": float(c_ep.mean()), "local": float(c_loc.mean())}}
    a.out.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
