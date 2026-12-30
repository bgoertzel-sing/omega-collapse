"""Made-up neutral text only: how much of a long text does the hive endpoint's scoring model read?"""
import os, random
import numpy as np
from openai import OpenAI
from tools.direct_test.guard import SCORING_MODEL, SCORING_DIM
url = os.environ["EMBEDDING_BASE_URL"]; assert "api.openai.com" not in url
c = OpenAI(base_url=url, api_key=os.environ["EMBEDDING_API_KEY"], max_retries=2, timeout=60).embeddings
nreq = 0
def emb(texts):
    global nreq; nreq += 1
    r = c.create(model=SCORING_MODEL, input=texts)
    v = np.array([d.embedding for d in sorted(r.data, key=lambda d: d.index)], dtype=float)
    assert v.shape == (len(texts), SCORING_DIM) and np.isfinite(v).all() and (np.linalg.norm(v, axis=1) > 0).all()
    print("request", nreq, "inputs", len(texts), "usage", r.usage and r.usage.prompt_tokens)
    return v / np.linalg.norm(v, axis=1, keepdims=True)
def make(seed, who, verb, what, where, n=20000):
    g = random.Random(seed); s = ""
    while len(s) < n:
        s += f"The {g.choice(who)} {g.choice(verb)} {g.randint(2, 90)} {g.choice(what)} {g.choice(where)}. "
    return s[:n]
A = make(1, ["gardener", "farmer", "florist", "neighbour", "botanist"], ["planted", "watered", "trimmed", "counted", "moved"],
         ["tulips", "tomato plants", "rose bushes", "apple seedlings", "ferns"],
         ["beside the old wall", "near the pond", "in the greenhouse", "before breakfast", "after the rain"])
B = make(2, ["captain", "engineer", "harbour pilot", "sailor", "mechanic"], ["repaired", "loaded", "inspected", "painted", "ordered"],
         ["steel cables", "diesel pumps", "cargo crates", "brass valves", "radio sets"],
         ["on the lower deck", "in the shipyard", "at the northern port", "during the storm", "under the crane"])
mix = lambda n: A[:n] + B[n:]

ns = list(range(2300, 2801, 50))
v = emb([A] + [mix(n) for n in ns])
for n, y in zip(ns, v[1:] @ v[0]): print(f"n={n}: first n of A then B vs A, same batch: {y:.6f}")
print("done")
