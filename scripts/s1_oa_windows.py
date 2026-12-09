"""EXPLORATORY (t-2026-12-09-omega-collapse-s1-oa-a0-400): frozen A0 range + slope checks on
100-round windows ending at 200/250/300/350/400, with the production embedder text-embedding-3-large
(dim 3072, shared s1_oa cache) metered into the s1_oa spend ledger under the same cap.
Production pipeline functions unchanged; only (lo, hi) moves. Canary: end=200 must equal gate LATE value.
usage: python scripts/s1_oa_windows.py --key-file F --ledger L --cache C --run-id ID RUN_DIR... > out.json
Key is read into memory only; never printed."""
import argparse, json, math, sys
from pathlib import Path
from omega_harness.s1_oa import Meter
from omega_collapse.eval import pipeline as P
from omega_collapse.eval.go_rule import Thresholds
from omega_collapse.metrics import semantic
from omega_collapse.metrics.embed import CachedEmbeddings
from omega_collapse.metrics.utterances import read_transcript_jsonl

def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("--key-file", "--ledger", "--cache", "--run-id"):
        ap.add_argument(k, required=True)
    ap.add_argument("--cap", type=float, default=40.0); ap.add_argument("--reserve", type=float, default=2.0)
    ap.add_argument("dirs", nargs="+")
    a = ap.parse_args(argv)
    meter = Meter(str(Path(a.ledger).resolve()), a.cap, a.reserve); meter.check()
    from openai import OpenAI
    c = OpenAI(api_key=open(a.key_file).read().strip(), max_retries=8)
    meter.wrap(c.embeddings, "embed")
    E = CachedEmbeddings(c.embeddings, Path(a.cache), dim=3072, served_model=None)
    th = Thresholds()
    out = {"label": "EXPLORATORY", "embedder": "text-embedding-3-large",
           "thresholds": {"range": th.a0_within_range, "max_abs_slope": th.a0_max_abs_late_slope}, "runs": {}}
    try:
        for d in map(Path, a.dirs):
            utts, rounds = read_transcript_jsonl(d / "transcript.jsonl")
            assert rounds == list(range(1, rounds[-1] + 1)), f"{d}: rounds not contiguous"
            rows = semantic.within_run(P.render_paper_log(utts, rounds), E, d.name)["rows"]
            first = [1.0 - r["sim_vs_first"] for r in rows]
            res = {}
            for e in (200, 250, 300, 350, 400):
                if e > rounds[-1]:
                    continue
                lo, hi = e - 99, e
                wf = semantic.late_window(rows, first, lo, hi)
                sl = P._late_slope_per100(rows, first, lo, hi)
                res[e] = {"window": [lo, hi], "within_first": wf, "slope_per100": sl,
                          "range_ok": th.a0_within_range[0] <= wf <= th.a0_within_range[1],
                          "slope_ok": (not math.isnan(sl)) and abs(sl) <= th.a0_max_abs_late_slope}
            out["runs"][d.name] = {"n_rounds": rounds[-1], "curve_within_first": first, "windows": res}
    finally:
        out["score_usd"] = round(meter.usd, 6); out["total_usd"] = meter.commit(a.run_id)
    json.dump(out, sys.stdout, indent=1)

if __name__ == "__main__":
    main()
