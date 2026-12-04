# usage: python3 tools/live_check/semantic_canary.py OUT_DIR PREPRINT_TXT   (preprint = the paper text, pdftotext; not in the repo)
# then: python3 -m omega_collapse.eval.pipeline --runs-dir OUT_DIR --cache-dir C --out live_uae_sem.json \
#        --cross-check-model WhereIsAI/UAE-Large-V1 --dim 1024 --base-url $EMBEDDING_BASE_URL --key-env EMBEDDING_API_KEY
# Real-embedding canary: same layout as omega_collapse.eval.canary, but fresh words are REAL English
# words (from the preprint text, in first-seen order), so novelty is semantic, not just lexical.
import json, random, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
words = []
seen = set()
for w in re.findall(r"[a-z]{4,14}", open(sys.argv[2]).read().lower()):
    if w not in seen:
        seen.add(w); words.append(w)
POOL = "forest river walk tree light stone path bird water wind quiet morning shade grass hill cloud".split()
print('vocab', len(words))
root = Path(sys.argv[1]); rng0 = random.Random(0)
def run(rid, arm, seed, nov, gate=True, q=3.5):
    d = root / rid; d.mkdir(parents=True, exist_ok=True)
    rng = random.Random(rid); turn = 0
    vocab = words[:]; random.Random(seed * 7 + len(arm)).shuffle(vocab); k = 0
    with open(d / 'transcript.jsonl', 'w') as fh:
        for r in range(1, 201):
            for sp in rng.sample(['Ana', 'Ben', 'Cy'], 3):
                nf = round(12 * nov)
                toks = []
                for _ in range(nf):
                    toks.append(vocab[k % len(vocab)]); k += 1
                toks += [rng.choice(POOL) for _ in range(12 - nf)]
                rng.shuffle(toks)
                fh.write(json.dumps({'run_id': rid, 'arm': arm, 'round': r, 'turn': turn, 'speaker': sp, 'text': ' '.join(toks), 'move': None}) + '\n'); turn += 1
    if gate:
        (d / 'gate.json').write_text(json.dumps({'seed': seed, 'zero_embeddings': 0, 'records_written': turn, 'records_indexed': turn}))
    if arm != 'A0':
        (d / 'judge.json').write_text(json.dumps({'quality': 3.4 if arm == 'D' else q, 'ideas': 3}))
run('A0_s0', 'A0', 0, 0.1)
for arm, nov in (('A', .1), ('B', .1), ('P', .1), ('D', .6)):
    for s in (0, 1):
        run(f'{arm}_s{s}', arm, s, nov)
