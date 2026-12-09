"""S1-OpenAI run driver: one arm x seed on the paper's setup (gpt-4o-mini agents+referee,
text-embedding-3-large), with a cross-run spend ledger and a hard cap. Writes gate.json + flags.json.

usage: python -m omega_harness.s1_oa --arm A0 --seed 0 --rounds 200 --out DIR [--topic T]
       --key-file F --ledger L [--cap 40] [--reserve 2]
The key is read from --key-file into the environment only; it is never printed or written.
Spend = usage tokens x list prices below (USD per 1M tokens). Before every API call the driver checks
ledger_total + this_run >= cap - reserve and stops with SpendCapReached (status 'spend_cap').
"""
import argparse, json, os, subprocess, sys, time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _commit():
    """HEAD of the worktree the driver runs from (+ dirty flag), recorded in flags.json."""
    try:
        h = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip()
        d = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True, timeout=10).stdout.strip()
        return (h + ("+dirty" if d else "")) or None
    except Exception:
        return None

PRICES = {"gpt-4o-mini": (0.15, 0.60), "text-embedding-3-large": (0.13, 0.0)}


class SpendCapReached(RuntimeError):
    pass


class Meter:
    def __init__(self, ledger, cap, reserve):
        self.ledger, self.cap, self.reserve = ledger, cap, reserve
        self.prior = self._ledger_total()
        self.usd, self.calls, self.tok = 0.0, {}, {}

    def _ledger_total(self):
        if not os.path.exists(self.ledger):
            return 0.0
        return sum(r["usd"] for r in json.load(open(self.ledger))["runs"])

    def check(self):
        if self.prior + self.usd >= self.cap - self.reserve:
            raise SpendCapReached(f"spend {self.prior + self.usd:.4f} >= cap {self.cap} - reserve {self.reserve}")

    def add(self, model, pin, pout):
        key = next((k for k in PRICES if model.startswith(k)), None)
        if key is None:
            raise SpendCapReached(f"unpriced model {model}; refusing")
        pi, po = PRICES[key]
        self.usd += (pin * pi + pout * po) / 1e6
        self.calls[key] = self.calls.get(key, 0) + 1
        t = self.tok.setdefault(key, [0, 0]); t[0] += pin; t[1] += pout

    def wrap(self, resource, kind):
        orig = resource.create
        def create(*a, **kw):
            self.check()
            r = orig(*a, **kw)
            u = getattr(r, "usage", None)
            pin = getattr(u, "prompt_tokens", 0) or 0
            pout = getattr(u, "completion_tokens", 0) or 0 if kind == "chat" else 0
            self.add(kw.get("model", "?"), pin, pout)
            return r
        resource.create = create

    def commit(self, run_id):
        d = json.load(open(self.ledger)) if os.path.exists(self.ledger) else {"runs": []}
        d["runs"].append({"run": run_id, "usd": round(self.usd, 6), "calls": self.calls, "tokens": self.tok,
                          "utc": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())})
        d["total_usd"] = round(sum(r["usd"] for r in d["runs"]), 6)
        tmp = self.ledger + ".tmp"; json.dump(d, open(tmp, "w"), indent=1); os.replace(tmp, self.ledger)
        return d["total_usd"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True); ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--rounds", type=int, default=200); ap.add_argument("--out", required=True)
    ap.add_argument("--topic", default=None); ap.add_argument("--key-file", required=True)
    ap.add_argument("--ledger", required=True); ap.add_argument("--cap", type=float, default=40.0)
    ap.add_argument("--reserve", type=float, default=2.0)
    ap.add_argument("--resume", action="store_true", help="continue an existing run dir up to --rounds (vendored CONTINUE_MODE)")
    a = ap.parse_args(argv)
    arm, out = a.arm.upper(), os.path.abspath(a.out)
    if a.resume:
        if not (os.path.isdir(out) and os.path.exists(os.path.join(out, "transcript.txt"))):
            raise SystemExit(f"refusing --resume: {out} has no transcript.txt to continue")
    elif os.path.lexists(out) and os.listdir(out):
        raise SystemExit(f"refusing: {out} exists and is not empty")
    with open(a.key_file) as f:
        os.environ["OPENAI_API_KEY"] = f.read().strip()
    meter = Meter(os.path.abspath(a.ledger), a.cap, a.reserve)
    meter.check()
    os.makedirs(out, exist_ok=True)
    from . import patch as _patch  # noqa: F401  (vendored scaffold on sys.path)
    from simulation import llm_clients as lc
    meter.wrap(lc.GPT_CLIENT.chat.completions, "chat")
    meter.wrap(lc.client_embed.embeddings, "embed")
    from .config import arm_config
    from . import run as hrun
    kw = dict(seed=a.seed, topic=None if arm == "A0" else a.topic, total_rounds=a.rounds,
              out_dir=out, write_jsonl=True, resume=a.resume)
    if arm == "D":   # D-thin: extractor = the agent model (gpt-4o-mini) on api.openai.com, metered
        from .dthin import LazyD, HiveChatLLM

        def metered_llm(model):
            llm = HiveChatLLM(model, base_url="https://api.openai.com/v1", key_env="OPENAI_API_KEY",
                              no_reasoning=False)
            orig = llm.complete

            def complete(prompt, **k):
                meter.check()
                before = dict(llm.usage)
                r = orig(prompt, **k)
                meter.add(model, llm.usage["prompt_tokens"] - before["prompt_tokens"],
                          llm.usage["completion_tokens"] - before["completion_tokens"])
                return r
            llm.complete = complete
            return llm
        lazy = LazyD(out, "gpt-4o-mini", llm_factory=metered_llm)
        kw.update(memory_provider=lazy, move_hook=lazy)
    cfg = arm_config(arm, **kw)
    t0, status, err, zero = time.time(), "ok", None, 0
    try:
        hrun.run(cfg)
    except Exception as e:
        status, err = "failed", f"{type(e).__name__}: {e}"
        if isinstance(e, SpendCapReached):
            status = "spend_cap"
        if "EmbeddingFailure" in type(e).__name__:
            zero = 1
    total = meter.commit(os.path.basename(out))
    jp = os.path.join(out, "transcript.jsonl")
    recs = sum(1 for _ in open(jp)) if os.path.exists(jp) else 0
    rounds_done = max((json.loads(l)["round"] for l in open(jp)), default=0) if recs else 0
    gate = {"seed": a.seed, "zero_embeddings": zero, "records_written": recs,
            "records_indexed": recs if status == "ok" and rounds_done >= a.rounds else 0,
            "status": status, "rounds_done": rounds_done, "rounds_target": a.rounds}
    json.dump(gate, open(os.path.join(out, "gate.json"), "w"), indent=1)
    flags = {"arm": arm, "seed": a.seed, "commit": _commit(), "topic": cfg.topic, "agent_models": list(cfg.agent_models) if cfg.agent_models else ["gpt-4o-mini (vendored default)"] * 3,
             "referee_model": cfg.referee_model or "gpt-4o-mini (vendored default)", "embedder": "text-embedding-3-large (vendored)",
             "rounds": a.rounds, "elapsed_s": round(time.time() - t0, 1), "status": status, "error": err,
             "spend_run_usd": round(meter.usd, 6), "spend_total_usd": total, "calls": meter.calls,
             "tokens": meter.tok, "cap": a.cap, "reserve": a.reserve}
    json.dump(flags, open(os.path.join(out, "flags.json"), "w"), indent=1, default=str)
    print(json.dumps({"out": out, "status": status, "rounds_done": rounds_done, "run_usd": round(meter.usd, 4),
                      "total_usd": total, "err": err}))
    return 0 if status == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
