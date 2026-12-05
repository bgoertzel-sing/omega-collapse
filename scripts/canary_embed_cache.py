"""Canary (cos answer-2): cached BgeEmbedder must give bit-equal vectors to uncached encoding
on a real D_s0 transcript sample, replaying controller-style growing-prefix calls."""
import json, sys, time, numpy as np
from omega_collapse.memgoal.embed import BgeEmbedder
src = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
texts = [json.loads(l)["text"] for l in open(src) if l.strip()][:n]
cached, raw = BgeEmbedder(), BgeEmbedder()
calls = [texts[:k] for k in range(1, len(texts) + 1)]   # growing history, as controller.check re-embeds
tc = tu = 0.0; nbit = nall = 0; maxdiff = 0.0; olddiff = 0.0
for c in calls:
    t0 = time.time(); a = cached.embed(c); tc += time.time() - t0
    t0 = time.time(); b = np.stack([raw._encode([t])[0] for t in c]); tu += time.time() - t0
    old = raw._encode(c); olddiff = max(olddiff, float(np.max(np.abs(a - old))))   # vs pre-cache batched path
    nall += len(c); nbit += int(sum(np.array_equal(x, y) for x, y in zip(a, b)))
    maxdiff = max(maxdiff, float(np.max(np.abs(a - b))))
print(f"CANARY texts={len(texts)} calls={len(calls)} vectors={nall} bit_equal={nbit} max_abs_diff={maxdiff:.3e} "
      f"t_cached={tc:.1f}s t_uncached={tu:.1f}s max_diff_vs_old_batched_path={olddiff:.3e}")
print("CANARY", "PASS" if nbit == nall else "FAIL")
