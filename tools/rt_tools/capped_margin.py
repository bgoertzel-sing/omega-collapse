"""Run tools/s2_eval/on_topic_margin.py with a code-enforced OpenAI spend cap.
Every embeddings.create is pre-priced with tiktoken (cl100k_base, USD_PER_MTOK from omega_collapse.metrics.embed);
a call whose estimate would take the run total to >= CAP_USD is refused (SpendCapReached) before it is sent.
Actual usage.total_tokens (when returned) replaces the estimate. Key read from KEY_FILE into this process only."""
import json, os, sys, runpy
import tiktoken, openai
from omega_collapse.metrics.embed import USD_PER_MTOK
CAP_USD = float(os.environ.get("CAP_USD", "1.0"))
KEY_FILE = os.environ.get("KEY_FILE", "/home/omegarunner/secrets/openai_key")
LEDGER = os.environ.get("CAP_LEDGER", "/home/omegarunner/work/rt_runs/margin_spend.json")
enc = tiktoken.get_encoding("cl100k_base")
class SpendCapReached(RuntimeError): pass
class Capped:
    def __init__(self, inner): self.inner, self.usd, self.tokens, self.calls = inner, 0.0, 0, 0
    def create(self, model, input, **kw):
        est_tok = sum(len(enc.encode(t)) for t in input)
        est = est_tok / 1e6 * USD_PER_MTOK
        if self.usd + est >= CAP_USD:
            raise SpendCapReached(f"spend {self.usd:.4f} + est {est:.4f} >= cap {CAP_USD}; refusing")
        r = self.inner.create(model=model, input=input, **kw)
        tok = getattr(getattr(r, "usage", None), "total_tokens", None) or est_tok
        self.tokens += tok; self.usd += tok / 1e6 * USD_PER_MTOK; self.calls += 1
        json.dump({"cap_usd": CAP_USD, "usd": self.usd, "tokens": self.tokens, "calls": self.calls}, open(LEDGER, "w"))
        return r
_Real = openai.OpenAI
def _factory(*a, **kw):
    c = _Real(*a, **kw); c.embeddings = Capped(c.embeddings); return c
openai.OpenAI = _factory
if "--fake-embed" not in sys.argv and "--local-model" not in sys.argv:
    kenv = sys.argv[sys.argv.index("--key-env") + 1] if "--key-env" in sys.argv else "OPENAI_API_KEY"
    os.environ[kenv] = open(KEY_FILE).read().strip()
sys.argv[0] = "tools/s2_eval/on_topic_margin.py"
runpy.run_path("tools/s2_eval/on_topic_margin.py", run_name="__main__")
