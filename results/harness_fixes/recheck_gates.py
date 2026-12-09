"""Re-check committed S1-OA gate.json counts against the harness definition (omega_collapse.gate.indexable)."""
import json, glob, os, sys
sys.path.insert(0, os.getcwd())
from omega_collapse.gate import indexable, read_log
from pathlib import Path
print("run | gate written | gate indexed | zero | jsonl lines | indexable log records | rag_database")
for d in sorted(glob.glob("results/s1_oa*/runs/*")):
    g = json.load(open(os.path.join(d, "gate.json")))
    jl = sum(1 for _ in open(os.path.join(d, "transcript.jsonl")))
    n = 0
    for lp in glob.glob(os.path.join(d, "*_log.txt")):
        n += sum(1 for r in read_log(Path(lp)) if indexable(r))
    print(f"{d[8:]} | {g.get('records_written')} | {g.get('records_indexed')} | {g.get('zero_embeddings')} | {jl} | {n} | {os.path.isdir(os.path.join(d,'rag_database'))}")
