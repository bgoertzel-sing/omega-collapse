"""Embed every replay unit of the six allowed s1_ds A/B runs with local bge-small (batch-1, as the repo pins it)
and cache vectors per run in an .npz outside the repository. $0: no network, no LLM.

usage: python -m tools.sensor_replay.embed_cache CACHE_DIR [RUN ...]
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time

import numpy as np

from omega_collapse.memgoal.embed import BgeEmbedder
from tools.sensor_replay import units as u


def unit_texts(d: dict) -> list[str]:
    texts = [d["topic"]]
    for t in d["turns"]:
        texts.append(t["text"])
        texts.extend(u.atoms(t["text"]))
        texts.extend(u.questions(t["text"]))
        texts.extend(u.objections(t["text"]))
    return list(dict.fromkeys(texts))


def main(argv):
    cache, runs = argv[0], (argv[1:] or list(u.RUNS))
    os.makedirs(cache, exist_ok=True)
    emb = BgeEmbedder()
    for r in runs:
        out = os.path.join(cache, f"{r}.npz")
        t0 = time.time()
        d = u.load_run(r)
        texts = unit_texts(d)
        keys = [hashlib.sha256(t.encode()).hexdigest() for t in texts]
        have = {}
        if os.path.exists(out):
            z = np.load(out)
            have = {k: z["vecs"][i] for i, k in enumerate(z["keys"])}
        todo = [i for i, k in enumerate(keys) if k not in have]
        if todo:
            new = emb.embed([texts[i] for i in todo]).astype(np.float32)
            for j, i in enumerate(todo):
                have[keys[i]] = new[j]
        elif os.path.exists(out):
            print(r, "cached", flush=True)
            continue
        vecs = np.stack([have[k] for k in keys])
        keys = np.array(keys)
        np.savez(out + ".tmp.npz", keys=keys, vecs=vecs)
        os.replace(out + ".tmp.npz", out)
        print(r, len(texts), "units", len(todo), "new", round(time.time() - t0), "s", flush=True)
    print("OPENED", json.dumps(u.OPENED), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
