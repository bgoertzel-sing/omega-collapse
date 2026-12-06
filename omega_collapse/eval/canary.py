"""Known-answer canary for the S0c pipeline (docs/EXPERIMENT_SANITY_GATE.md):
synthetic transcript.jsonl runs whose diversity is set by construction, so
the GO rule's outcome is known before the pipeline runs.

Each utterance is 12 words: a share `novelty(window)` of them is fresh
words never used before in the run (unique per run, window and position),
the rest is drawn from a fixed 40-word topic pool. Collapsing arms have
novelty high in windows 1-2 and low afterwards; the D arm keeps it high.
With the bag-of-words fake embedder, more fresh words means larger
within-run distance, higher Vendi and no lexical plateau.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Callable

POOL = [f"topic{i}" for i in range(40)]
SPEAKERS = ("Ana", "Ben", "Cy")


def _alpha(key: str) -> str:
    import hashlib
    h = int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "little")
    out = ""
    for _ in range(12):
        h, d = divmod(h, 26)
        out += chr(97 + d)
    return out


def make_run(run_dir: Path, arm: str, seed: int, novelty: Callable[[int], float], rounds: int = 200,
             gate: bool = True, words: int = 12) -> Path:
    rng = random.Random(f"{arm}:{seed}")
    run_dir.mkdir(parents=True, exist_ok=True)
    turn = 0
    with open(run_dir / "transcript.jsonl", "w") as fh:
        for r in range(1, rounds + 1):
            w = (r - 1) // 10 + 1
            order = list(SPEAKERS)
            rng.shuffle(order)
            for sp in order:
                nf = round(words * novelty(w))
                # fresh words must survive the paper's lexical tokeniser ([a-z]+, 2-20 chars):
                # encode the unique id in letters, not digits.
                toks = ["n" + _alpha(f"{arm}.{seed}.{turn}.{j}") for j in range(nf)]
                toks += [rng.choice(POOL) for _ in range(words - nf)]
                rng.shuffle(toks)
                fh.write(json.dumps({"run_id": run_dir.name, "arm": arm, "round": r, "turn": turn,
                                     "speaker": sp, "text": " ".join(toks), "move": None}) + "\n")
                turn += 1
    if gate:
        (run_dir / "gate.json").write_text(json.dumps({"seed": seed, "zero_embeddings": 0,
                                                       "records_written": turn, "records_indexed": turn}))
    return run_dir


def collapsing(late: float, early: float = 0.6) -> Callable[[int], float]:
    return lambda w: early if w <= 2 else late


def judge_file(run_dir: Path, quality: float, ideas: float = 3.0) -> None:
    (run_dir / "judge.json").write_text(json.dumps({"quality": quality, "ideas": ideas}))


def const(v: float) -> Callable[[int], float]:
    return lambda w: v


# scenario -> (novelty per arm, D-arm judge quality, drop gate of run, expected outcome)
SCENARIOS = {
    "go": ({"A0": 0.2, "A": 0.2, "B": 0.2, "P": 0.2, "D": 0.5}, 3.4, None, "GO"),
    "d_equals_p": ({"A0": 0.2, "A": 0.2, "B": 0.2, "P": 0.2, "D": 0.2}, 3.4, None, "NO_GO_D_EQUALS_P"),
    "judge_worse": ({"A0": 0.2, "A": 0.2, "B": 0.2, "P": 0.2, "D": 0.5}, 2.9, None, "NO_GO"),
    "gate_missing": ({"A0": 0.2, "A": 0.2, "B": 0.2, "P": 0.2, "D": 0.5}, 3.4, "D_s1", "STOP_HARNESS"),
}
# Review 1: a dropped turn leaves a 29-utterance window (< Vendi m = 30).
# (run, rounds that lose their first turn) -> expected outcome on the "go" layout.
SHORT_SCENARIOS = {
    "one_short_window": ("D_s0", [150], "GO"),                     # window 15 skipped, listed, run still scored
    "three_short_windows": ("B_s1", [125, 145, 165], "STOP_HARNESS"),  # > 2 short windows: run unscorable
}


def drop_turns(run_dir: Path, rounds) -> None:
    """Remove the first utterance of each given round (as a harness that lost a turn)."""
    lines = (run_dir / "transcript.jsonl").read_text().splitlines()
    out, gone = [], set()
    for ln in lines:
        r = json.loads(ln)["round"]
        if r in rounds and r not in gone:
            gone.add(r)
            continue
        out.append(ln)
    (run_dir / "transcript.jsonl").write_text("\n".join(out) + "\n")
    g = run_dir / "gate.json"
    if g.exists():
        d = json.loads(g.read_text())
        d["records_written"] = d["records_indexed"] = len(out)
        g.write_text(json.dumps(d))


def build_pilot(root: Path, novelty: dict, d_quality: float, drop_gate: str | None = None) -> Path:
    """The pilot layout of design v2 s4: A0 x 1 + (A, B, P, D) x 2 seeds."""
    make_run(root / "A0_s0", "A0", 0, const(novelty["A0"]))
    for arm in ("A", "B", "P", "D"):
        for s in (0, 1):
            rid = f"{arm}_s{s}"
            p = make_run(root / rid, arm, s, const(novelty[arm]), gate=(rid != drop_gate))
            judge_file(p, d_quality if arm == "D" else 3.5)
    return root


def main(argv=None) -> int:
    import argparse
    import shutil
    from .pipeline import main as pipeline_main
    ap = argparse.ArgumentParser(description="S0c known-answer canary through the production CLI")
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--only", default=None)
    a = ap.parse_args(argv)
    ok = True
    plan = [(n, nov, dq, drop, None, want) for n, (nov, dq, drop, want) in SCENARIOS.items()]
    go_nov, go_dq = SCENARIOS["go"][0], SCENARIOS["go"][1]
    plan += [(n, go_nov, go_dq, None, (rid, rs), want) for n, (rid, rs, want) in SHORT_SCENARIOS.items()]
    for name, nov, dq, drop, short, want in plan:
        if a.only and name != a.only:
            continue
        root = a.work / name
        shutil.rmtree(root, ignore_errors=True)
        build_pilot(root / "runs", nov, dq, drop)
        if short:
            drop_turns(root / "runs" / short[0], set(short[1]))
        out = root / "metrics.json"
        pipeline_main(["--runs-dir", str(root / "runs"), "--cache-dir", str(a.work / "cache"),
                       "--out", str(out), "--fake-embed"])
        got = json.loads(out.read_text())["decision"]["outcome"]
        print(f"CANARY {name}: expected {want}, got {got}: {'PASS' if got == want else 'FAIL'}", flush=True)
        ok &= got == want
    print("CANARY", "ALL PASS" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
