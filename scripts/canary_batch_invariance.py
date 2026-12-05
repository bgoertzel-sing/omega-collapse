"""Diagnose canary FAIL: is BGE encoding of a text batch-invariant (uncached path vs itself)?"""
import json, sys, numpy as np
from omega_collapse.memgoal.embed import BgeEmbedder
texts = [json.loads(l)["text"] for l in open(sys.argv[1]) if l.strip()][:10]
e = BgeEmbedder()
ref = e._encode(texts[:1])[0]
batched = [e._encode(texts[:k])[0] for k in range(1, 11)]
print("BATCHINV text0 across batch sizes 1..10 bit_equal:", sum(np.array_equal(ref, b) for b in batched), "/10",
      "max_diff=%.3e" % max(float(np.max(np.abs(ref - b))) for b in batched))
s1 = [e._encode([t])[0] for t in texts]; s2 = [e._encode([t])[0] for t in texts]
print("BATCHINV single-text encode repeat bit_equal:", sum(np.array_equal(a, b) for a, b in zip(s1, s2)), "/10")
