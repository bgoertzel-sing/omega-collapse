"""$0 smoke for order 2026-12-14 Do 2: WMTM bounded_stimulus on vs off, HashEmbedder, synthetic turns, no LLM/API.
usage: smoke_bounded_stimulus.py on|off ROUNDS OUT_DIR [fixed|drift]
fixed: 14-word vocabulary all run long (every item matches every query). drift: topic words slide with the round
(round r draws from a 40-word window starting at 4r), closer to a conversation that moves on.
'off' is the reference only: the harness refuses it, so the smoke builds the memory with the flag on and then sets
WMTM_BOUNDED_STIMULUS=0 in this process (env wins over _wmtm_flags.json in WMTM's per-cycle resolve)."""
import json, os, random, re, sys, time
from pathlib import Path
from omega_collapse.memgoal.embed import HashEmbedder
from omega_collapse.memgoal.wmtm_memory import WMTMMemory

mode, rounds, out = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])
vocab_mode = sys.argv[4] if len(sys.argv) > 4 else "fixed"
assert vocab_mode in ("fixed", "drift")
assert mode in ("on", "off")
random.seed(0)
words = "kestrel garden river lantern harbor orbit meadow cipher violin glacier ember quartz atlas tide".split()
syll = ["ka", "lo", "mi", "ru", "te", "vo", "zen", "pa", "qui", "sor", "bel", "dax"]
big = sorted({a + b + c for a in syll for b in syll for c in syll})
random.Random(1).shuffle(big)


def W(r):
    return words if vocab_mode == "fixed" else big[4 * r: 4 * r + 40]
agents = ["a", "b", "c"]
m = WMTMMemory(out, agents, embedder=HashEmbedder())
if mode == "off":
    os.environ["WMTM_BOUNDED_STIMULUS"] = "0"
from wmtm import runtime_config
eff = runtime_config.resolve(str(m.state_dirs["a"]))["bounded_stimulus"]
assert eff == (mode == "on"), f"structural check: mode {mode} but WMTM resolves bounded_stimulus={eff}"
t0 = time.time()
for r in range(1, rounds + 1):           # harness order per turn: context_for(speaker) then observe_all(turn)
    for s in agents:
        m.context_for(s, f"round {r} {s} prompt: what about the " + " ".join(random.choice(W(r)) for _ in range(4)) + "?")
        txt = f"round {r} {s}: " + " ".join(random.choice(W(r)) for _ in range(12))
        m.observe_all({"round": r, "speaker": s, "text": txt})
orch = m.mem["a"].orchestrator
act = orch.store.get_active_set()
cap = orch.store.capacity
stis = [it.attention.sti for it in act]
rnd = []
for it in act:
    try:
        rnd.append(int(re.match(r"\[round (\d+)\]", str(it.content)).group(1)))   # stored turns: "[round N] speaker: text"
    except Exception:
        pass
res = {"mode": mode, "vocab": vocab_mode, "rounds": rounds, "bounded_stimulus_effective": eff, "active_items": len(act), "capacity": cap,
       "max_sti": max(stis) if stis else None, "median_sti": sorted(stis)[len(stis) // 2] if stis else None,
       "items_from_last_20_rounds": sum(1 for x in rnd if x > rounds - 20), "items_with_round": len(rnd),
       "wall_s": round(time.time() - t0, 1), "usd": 0.0}
m.close()
print(json.dumps(res))
(out / "smoke_result.json").write_text(json.dumps(res, indent=1))
