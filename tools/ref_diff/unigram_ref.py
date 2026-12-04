"""Diff omega_collapse.metrics.unigram against the paper's
lexical_unigram_reference/analyze_unigram_baseline.py (run unchanged, imported).
Needs a venv with pandas (the paper's requirements).
usage: PYTHONPATH=. <venv>/bin/python tools/ref_diff/unigram_ref.py <paper_repo_dir>
Inputs: the 3 synthetic fixture logs (200 rounds) + 3 Zipf token streams of
1000 rounds (so the paper's early 1-20 / late 81-100 segments are populated)."""
import importlib.util
import math
import random
import sys
from collections import Counter
from pathlib import Path

from omega_collapse.metrics import lexical, unigram
from omega_collapse.metrics.utterances import parse_utterances

spec = importlib.util.spec_from_file_location(
    "ub", Path(sys.argv[1]) / "lexical_unigram_reference" / "analyze_unigram_baseline.py")
ub = importlib.util.module_from_spec(spec)
sys.modules["ub"] = ub
spec.loader.exec_module(ub)
PAPER_SEG = {"trajectory": tuple(range(1, 101)), "early_1_20": ub.EARLY_INTERVALS, "late_81_100": ub.LATE_INTERVALS}


def streams():
    for f in sorted((Path("tests/fixtures/ref_semantic/synth")).glob("*.txt")):
        per = {}
        for u in parse_utterances(f.read_text())[0]:
            per.setdefault(u.round_id, []).extend(lexical.tokenise(u.text))
        yield f.stem, per
    for s in range(3):
        rng = random.Random(s)
        vocab = ["w" + "".join(rng.choice("abcdefghij") for _ in range(6)) for _ in range(3000)]
        wts = [1.0 / (i + 1) ** 1.1 for i in range(3000)]
        yield f"zipf{s}", {r: rng.choices(vocab, wts, k=rng.randint(20, 60)) for r in range(1, 1001)}


worst = 0.0
n = 0
for rid, per in streams():
    wins = ub.rounds_to_windows(per, ub.WINDOW_SIZE, ub.HOP)
    rd = ub.RunData("fam", rid, Path(rid), "x", 0, per, wins, Counter(t for w in wins.values() for t in w))
    pi, ps = ub.analyze_runs([rd])
    rows, summ = unigram.unigram_reference(lexical.tokens_by_window(
        [(r, " ".join(t)) for r, ts in per.items() for t in [ts]]), rid, PAPER_SEG)
    assert len(rows) == len(pi), (rid, len(rows), len(pi))
    for mine, (_, ref) in zip(rows, pi.iterrows()):
        for k, v in mine.items():
            if k == "run_id":
                continue
            d = abs(float(v) - float(ref[k]))
            worst = max(worst, d)
            n += 1
    for k, v in summ.items():
        if k == "run_id":
            continue
        r = float(ps.iloc[0][k])
        if not (math.isnan(r) and math.isnan(v)):
            worst = max(worst, abs(float(v) - r))
            n += 1
    print(rid, "intervals", len(rows), "ok")
print(f"compared {n} values, max abs diff {worst:.3g}")
sys.exit(0 if worst < 1e-9 else 1)
