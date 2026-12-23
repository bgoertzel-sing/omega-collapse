"""Hand check of the line-based 'shown' matching (cos answer 3): for chosen reads, every context line next to the
record it was matched to, so a person can check each pair. Usage: shown_check.py RUN N CTX_DIR PLANTS TURN... > out.md"""
import json, sys
from pathlib import Path
sys.path[:0] = ['/hive/protocosmo/work/omega-collapse-memgen']
import tools.memgen.replay as R
from tools.memgen.plant import overlay
RUN, N, D, PL = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
turns = [int(x) for x in sys.argv[5:]]
T = Path('/hive/protocosmo/work/dev6-check/results/dev_round_6/runs') / RUN / 'transcript.jsonl'
recs = [json.loads(l) for l in T.open() if l.strip()][:N]
plants = [p for p in json.load(open(PL)) if p['callback'] < len(recs) - 8]
recs = overlay(recs, plants)
full, clipped = R.tables(recs); rf = [full[('', i)] for i in range(len(recs))]
E = R.ELL
print(f"## {RUN}, first {N} records (overlay plants), context files {D.name}\n")
for t in turns:
    ctx = (D / f'ctx_{t}.txt').read_text()
    new, amb, unm = R.map_shown_lines(ctx, rf, t)
    v1 = R.map_shown(ctx, clipped, set())
    print(f"### read at turn {t} (agent {recs[t]['speaker']}, round {recs[t]['round']}): {len(R.ctx_lines(ctx))} lines, "
          f"matched {len(new)}, ambiguous {amb}, unmatched {unm}; d9e1821 matcher found {len(v1)}\n")
    for k, c in enumerate(R.ctx_lines(ctx)):
        c = R.norm(c)
        fit = [i for i in range(t) if any(R.line_fits(c, f) for f in rf[i])]
        head, mid, win = c.partition(' ' + E + ' ')
        kind = 'head…window' if mid and win else ('prefix…' if c.endswith(E) else 'whole')
        print(f"{k+1}. [{kind}] line: `{head[:90]}`" + (f" … `{win[:50]}`" if mid and win else ""))
        if len(fit) == 1:
            i = fit[0]
            L = next(f for f in sorted(rf[i], key=len, reverse=True) if R.line_fits(c, f))   # the form that fits
            j = L.find(win[:50].rstrip(E), len(head)) if mid and win else -1
            print(f"   -> record {i} (round {recs[i]['round']}, {recs[i]['speaker']}): `{L[:90]}`" +
                  (f"; window found at char {j}: `{L[j:j+50]}`" if j >= 0 else "") +
                  ("; in d9e1821 set" if i in v1 else "; NOT in d9e1821 set"))
        else:
            print(f"   -> {'AMBIGUOUS ' + str(fit) if fit else 'UNMATCHED (no record fits)'}")
    print()
