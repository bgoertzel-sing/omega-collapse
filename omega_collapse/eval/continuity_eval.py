"""Continuity measure on a results folder (S2 evaluation path; omega-collapse T0).

Kept in omega_collapse/eval (not omega_harness/) so the S2 freeze manifest (results/s2_ready/manifest.json, which
covers omega_harness/*) is unchanged by this addition.

The measure itself is omega_collapse.metrics.continuity (pre-registered definition in its docstring). This module
feeds it the way omega_harness.s2_eval feeds the other S2 metrics:
- runs: s2_eval.find_runs; topic: s2_eval.run_topic; arm: the transcript's "arm" field (one per run, else refused);
- valid runs: s2_eval.score_one(...)["valid"] (gate, Vendi QC, engine-failure rule), so "the arm's valid runs" are
  the same runs the S2 rule uses; invalid and unscorable runs are listed and left out (also out of the jump null);
- embeddings: metrics.embed.embed_utterances through the same CachedEmbeddings / embedder choice as s2_eval
  (s2_eval.make_embedder: --local-model WhereIsAI/UAE-Large-V1, or the endpoint with --cross-check-model), i.e. the
  embedder and cache Vendi uses; texts are those of continuity.read_turns, in turn order;
- equal-utterance view: s2_eval.equal_k over all runs evaluated, s2_eval.write_equalized + check_equalized, then
  validity and the measure recomputed on the thinned transcripts (nothing copied from the full view).

CLI:
  python -m omega_collapse.eval.continuity_eval --results DIR --cache-dir C --local-model WhereIsAI/UAE-Large-V1 --out res.json
      [--runs A_s0,B_s0,...] [--validity s2|gate_vendi] [--no-equal-utterance] [--fake-embed | --cross-check-model M --dim N --base-url U --key-env K]
Writes res.json and res.txt (per run C_run, J_run; per arm C, J; full and equal-utterance) plus input/code hashes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import numpy as np

from omega_collapse.metrics import continuity
from omega_collapse.metrics.embed import embed_utterances

from omega_harness import s2_eval

CODE_FILES = ("omega_collapse/metrics/continuity.py", "omega_collapse/eval/continuity_eval.py", "omega_harness/s2_eval.py",
              "omega_collapse/metrics/embed.py", "omega_collapse/metrics/utterances.py",
              "omega_collapse/eval/pipeline.py", "tools/s2_eval/local_embed.py")
ROOT = Path(__file__).resolve().parents[2]


def sha256_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run_arm(run_dir: Path) -> str:
    arms = set()
    for line in (run_dir / "transcript.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            arms.add(str(json.loads(line).get("arm", "")))
    if len(arms) != 1:
        raise ValueError(f"{run_dir.name}: mixed or missing arms {arms}")
    return arms.pop()


def embed_run(run_dir: Path, embedder) -> continuity.RunEmb:
    t = continuity.read_turns(run_dir / "transcript.jsonl")
    E = embed_utterances(embedder, t.texts)
    return continuity.RunEmb(run_dir.name, run_arm(run_dir), str(s2_eval.run_topic(run_dir)), t.rounds, E)


VALIDITY_MODES = ("s2", "gate_vendi")


def validity(run_dirs: Sequence[Path], embedder, rule: s2_eval.S2Rule, mode: str = "s2") -> Dict[str, dict]:
    """mode "s2": s2_eval.score_one's valid flag (gate, Vendi QC, engine-failure rule). mode "gate_vendi": gate and
    Vendi QC only, for runs made before controller failed-turn logging existed (the S1 D-thin runs carry arm "D" but
    no controller_log.jsonl, so the engine rule cannot be evaluated on them); the engine note is still recorded."""
    if mode not in VALIDITY_MODES:
        raise ValueError(f"validity mode {mode!r} not in {VALIDITY_MODES}")
    out = {}
    for d in run_dirs:
        try:
            s = s2_eval.score_one(d, embedder, None, rule)
        except ValueError as e:
            out[d.name] = {"valid": False, "reasons": [f"unscorable: {e}"], "engine_note": None}
            continue
        if mode == "s2":
            ok, why = bool(s["valid"]), s["invalid_reasons"]
        else:
            ok = bool(s["gate_ok"]) and bool(s["vendi_qc_ok"])
            why = [] if ok else [r for r in s["invalid_reasons"] if r.startswith("gate:") or r.startswith("Vendi")]
        out[d.name] = {"valid": ok, "reasons": why, "engine_note": s["engine_note"], "s2_valid": bool(s["valid"])}
    return out


def evaluate_set(run_dirs: Sequence[Path], embedder, rule: s2_eval.S2Rule, mode: str = "s2") -> dict:
    val = validity(run_dirs, embedder, rule, mode)
    valid = [d for d in run_dirs if val[d.name]["valid"]]
    res = continuity.score_runs([embed_run(d, embedder) for d in valid])
    res["validity"] = val
    res["validity_mode"] = mode
    res["excluded"] = {k: v["reasons"] for k, v in val.items() if not v["valid"]}
    return res


def evaluate(results: Path, embedder, runs: Optional[List[str]] = None, equal_utterance: bool = True,
             rule: s2_eval.S2Rule = s2_eval.S2Rule(), mode: str = "s2") -> dict:
    dirs = s2_eval.find_runs(results)
    if runs:
        by = {d.name: d for d in dirs}
        missing = [r for r in runs if r not in by]
        if missing:
            raise ValueError(f"runs not found under {results}: {missing}")
        dirs = [by[r] for r in runs]
    if not dirs:
        raise ValueError(f"no runs under {results}")
    out = {"results": str(results), "run_dirs": [d.name for d in dirs],
           "inputs_sha256": {f"{d.name}/{f}": sha256_file(d / f) for d in dirs
                             for f in ("transcript.jsonl", "gate.json", "flags.json", "omega_run.json")
                             if (d / f).exists()}}
    out["full"] = evaluate_set(dirs, embedder, rule, mode)
    if equal_utterance:
        k = s2_eval.equal_k(dirs)
        with tempfile.TemporaryDirectory(prefix="cont_eq_") as tmp:
            eq = [s2_eval.write_equalized(d, Path(tmp), k) for d in dirs]
            s2_eval.check_equalized(eq, k)
            e = evaluate_set(eq, embedder, rule, mode)
            e["equalized_transcripts_sha256"] = {d.name: sha256_file(d / "transcript.jsonl") for d in eq}
        e["k_per_interval"] = {str(w): n for w, n in k.items()}
        out["equal_utterance"] = e
    return out


def code_hashes() -> Dict[str, str]:
    return {f: sha256_file(ROOT / f) for f in CODE_FILES}


def model_info(served_model: str) -> dict:
    info = {"served_model": served_model}
    if served_model.startswith("local:"):
        try:
            import sentence_transformers
            import torch
            from huggingface_hub import try_to_load_from_cache
            p = Path(try_to_load_from_cache(served_model[len("local:"):], "config.json")).parent
            info.update({"revision": p.name, "sentence_transformers": sentence_transformers.__version__,
                         "torch": torch.__version__,
                         "model_safetensors_sha256": sha256_file(p / "model.safetensors")
                         if (p / "model.safetensors").exists() else None})
        except Exception as e:      # noqa: BLE001 (record, never hide)
            info["revision_error"] = repr(e)
    return info


def _f(v, nd=4):
    return "-" if v is None else f"{v:.{nd}f}"


def report(res: dict) -> str:
    L = [f"Continuity (pre-registered: window 9, late rounds 101-200, jump null = other valid runs of the same arm "
         f"and topic) on {res['results']}; embedder {res.get('model', {}).get('served_model')}"]
    for tag in ("full", "equal_utterance"):
        b = res.get(tag)
        if b is None:
            continue
        L.append("")
        L.append(f"[{tag}]" + (f" k per interval {sorted(set(b['k_per_interval'].values()))}" if tag != "full" else ""))
        L.append("  run        arm    n_late  C_run   J_run   jumps  mean_n_late  null_runs")
        for rid, r in sorted(b["runs"].items()):
            L.append(f"  {rid:10} {r['arm']:6} {r['n_late']:6d}  {_f(r['C_run'])}  {_f(r['J_run'])}  "
                     f"{'-' if r['n_jumps'] is None else r['n_jumps']:>5}  {_f(r['mean_n_late'])}       {r['null_runs']}")
        L.append("  arm    n_runs  C       J")
        for a, r in b["arms"].items():
            L.append(f"  {a:6} {r['n_runs']:6d}  {_f(r['C'])}  {_f(r['J'])}")
        L.append(f"  validity mode: {b['validity_mode']}")
        if b["excluded"]:
            L.append(f"  excluded (invalid/unscorable): {b['excluded']}")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--cache-dir", type=Path, required=True)
    ap.add_argument("--runs", default="", help="comma-separated run ids (default: every run under --results)")
    ap.add_argument("--no-equal-utterance", action="store_true")
    ap.add_argument("--validity", choices=VALIDITY_MODES, default="s2",
                    help="s2: the S2 rule's validity (default); gate_vendi: gate + Vendi QC only (pre-controller runs)")
    ap.add_argument("--fake-embed", action="store_true")
    ap.add_argument("--local-model", default="", help="e.g. WhereIsAI/UAE-Large-V1 (sentence-transformers, CPU)")
    ap.add_argument("--cross-check-model", default="")
    ap.add_argument("--dim", type=int, default=3072)
    ap.add_argument("--base-url", default="")
    ap.add_argument("--key-env", default="OPENAI_API_KEY")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    emb = s2_eval.make_embedder(a)
    res = evaluate(a.results, emb, [r for r in a.runs.split(",") if r] or None, not a.no_equal_utterance,
                   mode=a.validity)
    res["model"] = model_info(emb.served_model)
    if not (a.fake_embed or a.local_model):
        res["model"]["base_url"] = a.base_url or None      # endpoint-served (no revision exposed); key never stored
    res["embedding"] = {"api_calls": emb.api_calls, "cache_hits": emb.hits}
    res["code_sha256"] = code_hashes()
    txt = report(res)
    print(txt, end="")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1, sort_keys=True))
    a.out.with_suffix(".txt").write_text(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
