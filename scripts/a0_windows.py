"""EXPLORATORY (t-2026-12-07-omega-collapse-s1-a0-plateau-v2): frozen A0 range + slope
checks on 100-round windows ending at 200/250/300/350/400. Uses the production
pipeline functions unchanged; only the (lo, hi) window moves. Thresholds = go_rule
Thresholds defaults (frozen). Canary: end=200 must equal the pipeline's LATE result.
same embedder as score_run.sh (UAE-Large-V1 dim 1024, cache A0W_CACHE).
usage: python scripts/a0_windows.py RUN_DIR [RUN_DIR...] > out.json"""
import json, sys, math
from pathlib import Path
from omega_collapse.eval import pipeline as P
from omega_collapse.eval.go_rule import Thresholds
from omega_collapse.metrics import semantic
from omega_collapse.metrics.utterances import read_transcript_jsonl

def main(dirs, ends=(200, 250, 300, 350, 400)):
    th = Thresholds()
    out = {"label": "EXPLORATORY", "thresholds": {"range": th.a0_within_range, "max_abs_slope": th.a0_max_abs_late_slope}, "runs": {}}
    import os
    from openai import OpenAI
    client = OpenAI(base_url=os.environ["EMBEDDING_BASE_URL"], max_retries=8, api_key=os.environ["EMBEDDING_API_KEY"]).embeddings
    E = P.CachedEmbeddings(client, Path(os.environ["A0W_CACHE"]), dim=1024, served_model="WhereIsAI/UAE-Large-V1")
    for d in map(Path, dirs):
        utts, rounds = read_transcript_jsonl(d / "transcript.jsonl")
        assert rounds == list(range(1, rounds[-1] + 1)), f"{d}: rounds not contiguous"
        rows = semantic.within_run(P.render_paper_log(utts, rounds), E, d.name)["rows"]
        first = [1.0 - r["sim_vs_first"] for r in rows]
        res = {}
        for e in ends:
            if e > rounds[-1]:
                continue
            lo, hi = e - 99, e
            wf = semantic.late_window(rows, first, lo, hi)
            sl = P._late_slope_per100(rows, first, lo, hi)
            res[e] = {"window": [lo, hi], "within_first": wf, "slope_per100": sl,
                      "range_ok": th.a0_within_range[0] <= wf <= th.a0_within_range[1],
                      "slope_ok": (not math.isnan(sl)) and abs(sl) <= th.a0_max_abs_late_slope}
        out["runs"][d.name] = {"n_rounds": rounds[-1], "windows": res}
    json.dump(out, sys.stdout, indent=1)

if __name__ == "__main__":
    main(sys.argv[1:])
