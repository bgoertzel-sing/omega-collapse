"""S1-OA arms: score runs with the production pipeline (score_run, cross_by_arm, text-embedding-3-large, shared cache,
metered into the shared ledger), then the pre-registered decide() (thresholds unchanged, go_rule.Thresholds /
RevisedA0Thresholds). A0 = the 3 committed 400-round A0 runs (windows_3seeds.json, previous task): revised gate on their
40-interval curves, frozen gate on rounds 101-200 (exactly as decide3.py). Never prints the key.
usage: score_decide.py --runs-dir D --out F (--fake | --key-file K --ledger L --run-id ID) [--cache C]"""
import argparse, dataclasses, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from omega_collapse.eval import pipeline as P
from omega_collapse.eval.go_rule import A0Curve, RunSummary, Thresholds, decide, revised_a0_gate
from omega_collapse.metrics.embed import CachedEmbeddings
A0W = Path(__file__).resolve().parents[1] / "a0_seed2" / "windows_3seeds.json"

def a0_inputs():
    w = json.load(open(A0W))["runs"]; curves, summ = [], []
    for n in ("A0_s0", "A0_s1", "A0_s2"):
        r = w[n]; s = int(n[-1]); c = r["curve_within_first"]; assert len(c) == 40 and r["n_rounds"] == 400, n
        curves.append(A0Curve(s, [(10 * i + 1, 10 * i + 10, v) for i, v in enumerate(c)]))
        x = r["windows"]["200"]
        summ.append(RunSummary("A0", s, 0.0, x["within_first"], x["slope_per100"], 0.0, False, None, True))
    return curves, summ

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", type=Path, required=True); ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--fake", action="store_true"); ap.add_argument("--key-file"); ap.add_argument("--ledger")
    ap.add_argument("--run-id"); ap.add_argument("--cache", default="/hive/protomega/work/omega-collapse/s1_oa/cache")
    ap.add_argument("--cap", type=float, default=40.0); ap.add_argument("--reserve", type=float, default=2.0)
    a = ap.parse_args(argv); meter = None
    if a.fake:
        from omega_collapse.metrics.fake_embed import FakeEmbeddingsClient
        client, cache = FakeEmbeddingsClient(), a.out.with_suffix(".fakecache")
    else:
        from omega_harness.s1_oa import Meter
        from openai import OpenAI
        meter = Meter(str(Path(a.ledger).resolve()), a.cap, a.reserve); meter.check()
        c = OpenAI(api_key=open(a.key_file).read().strip(), max_retries=8); meter.wrap(c.embeddings, "embed")
        client, cache = c.embeddings, Path(a.cache)
    E = CachedEmbeddings(client, cache, dim=3072, served_model=None)
    out = {"fake": a.fake, "thresholds": dataclasses.asdict(Thresholds())}
    try:
        runs = sorted(p.parent for p in a.runs_dir.glob("*/transcript.jsonl"))
        scored = [P.score_run(r, E) for r in runs]
        cross = P.cross_by_arm(scored, E)
        out["runs"] = [{k: v for k, v in s.items() if not k.startswith("_")} for s in scored]; out["cross_run"] = cross
    finally:
        if meter: out["score_usd"] = round(meter.usd, 6); out["total_usd"] = meter.commit(a.run_id)
    curves, a0s = a0_inputs(); summ = a0s + P.to_summaries(scored)
    out["revised_gate_pooled"] = revised_a0_gate(curves)
    fz = decide(a0s, {}); out["frozen_gate"] = {"outcome": fz.outcome, "reasons": fz.reasons, "gates": fz.gates}
    try:
        d = decide(summ, cross, a0_curves=curves)
        out["decision"] = {"outcome": d.outcome, "checks": d.checks, "reasons": d.reasons, "gates": d.gates}
    except ValueError as e:
        out["decision"] = {"outcome": "UNDECIDED", "error": str(e)}
    a.out.write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out["decision"])[:1500])

if __name__ == "__main__":
    main()
