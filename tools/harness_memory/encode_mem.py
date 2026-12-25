"""Memory of bge-small encoding one text per call, as BgeEmbedder does (texts of varied length, no repeats).
Usage: encode_mem.py N_TEXTS EVERY  -> TSV: texts, rss_mb"""
import random, sys, os
import psutil
from sentence_transformers import SentenceTransformer
n, every = int(sys.argv[1]), int(sys.argv[2])
rng = random.Random(0)
W = "exam course lab data shared rule fair student record storage policy access backup review grade team note plan cost time".split()
m = SentenceTransformer("BAAI/bge-small-en-v1.5", device="cpu", revision="5c38ec7c405ec4b44b94cc5a9bb96e735b38267a", local_files_only=True)
p = psutil.Process()
print("0\t%.0f" % (p.memory_info().rss / 2**20), flush=True)
for i in range(1, n + 1):
    t = " ".join(rng.choice(W) for _ in range(rng.randint(5, 400)))
    m.encode([t], normalize_embeddings=True, show_progress_bar=False)
    if i % every == 0:
        print("%d\t%.0f" % (i, p.memory_info().rss / 2**20), flush=True)
