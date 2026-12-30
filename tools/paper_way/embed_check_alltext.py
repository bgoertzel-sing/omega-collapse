"""Made-up text only: does the all-text embedding notice text after the endpoint's 512-token limit?"""
import os
import random
import sys

import numpy as np
from openai import OpenAI

from omega_collapse.paper_way.alltext import embed_all, load_counter, pieces
from tools.direct_test.guard import SCORING_MODEL

url = os.environ["EMBEDDING_BASE_URL"]
assert "api.openai.com" not in url
client = OpenAI(base_url=url, api_key=os.environ["EMBEDDING_API_KEY"], max_retries=1, timeout=30).embeddings
used = []


def create(texts):
    r = client.create(model=SCORING_MODEL, input=texts)
    used.append(r.usage.prompt_tokens)
    return [d.embedding for d in sorted(r.data, key=lambda d: d.index)]


def make(seed, who, verb, what, n=12000):
    g, s = random.Random(seed), ""
    while len(s) < n:
        s += f"The {g.choice(who)} {g.choice(verb)} {g.randint(2, 90)} {g.choice(what)}. "
    return s[:n]


A = make(1, ["gardener", "farmer", "florist"], ["planted", "watered", "moved"], ["tulips", "ferns", "rose bushes"])
B = make(2, ["captain", "engineer", "sailor"], ["repaired", "loaded", "painted"], ["steel cables", "brass valves", "crates"])
count = load_counter(sys.argv[1])
T = {"A": A, "B": B, "A first quarter, rest B": A[:3000] + B[3000:], "A first half, rest B": A[:6000] + B[6000:],
     "A, last quarter B": A[:9000] + B[9000:]}
new = embed_all(create, list(T.values()), count)
want = sum(n for t in T.values() for _, n in pieces(t, count))
print("tokens in the pieces", want, "tokens the endpoint says it read", sum(used))
old = np.array(create(list(T.values())))
old /= np.linalg.norm(old, axis=1, keepdims=True)
for i, k in enumerate(T):
    print(f"{k}: similarity to A, sent whole {old[i] @ old[0]:.4f}, all-text {new[i] @ new[0]:.4f}")
print("done")
