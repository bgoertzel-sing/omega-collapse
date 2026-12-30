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
print("model", SCORING_MODEL, "lengths", len(A), len(mix(1500)))
v1, v2, v3, vb = (emb([t])[0] for t in (A, A[:1500], mix(1500), B))
again = emb([A])[0]
print(f"cos(1,2)={v1@v2:.6f} cos(1,3)={v1@v3:.6f} cos(2,3)={v2@v3:.6f} | same text twice={v1@again:.6f} | A vs B={v1@vb:.6f}")
def scan(ns):
    ns = sorted(set(ns)); m = emb([mix(n) for n in ns]); p = emb([A[:n] for n in ns])
    for n, x, y in zip(ns, m @ v1, p @ v1): print(f"n={n}: first n of A then B vs A: {x:.6f}; only first n of A vs A: {y:.6f}")
    return ns, m @ v1
ns, x = scan([250, 500, 1000, 1500, 2000, 2500, 3000, 4000, 8000, 12000, 16000, 19000])
same = [n for n, y in zip(ns, x) if y > 0.99999]
if same and min(same) > ns[0]:
    hi = min(same); lo = max(n for n in ns if n < hi); scan(np.linspace(lo, hi, 12).astype(int).tolist())
try:
    from transformers import AutoTokenizer
    t = AutoTokenizer.from_pretrained("WhereIsAI/UAE-Large-V1")
    o = t(A, return_offsets_mapping=True, truncation=True, max_length=512)["offset_mapping"]
    print("512-token limit (incl. 2 special) falls at character", o[-2][1])
except Exception as e: print("tokenizer not available locally:", type(e).__name__)
print("requests", nreq, "done")
