"""Final analysis of the direct test (docs/DIRECT_TEST_PLAN.md sections 2-5), run once after the last run has finished.

usage: python -m tools.direct_test.decide --results DIR --guard guard.json --cache-dir C
           --base-url U --key-env K --out decision.json

guard.json is the batch-1 guard step's output. If it says "run batch 2", all 24 runs must be there and the rules of
rules.py give the answers; runs may be missing only if an invalid run stopped the launches
(guard.ends_launches). If it says "stop", only the 12 batch-1 runs may be there; the answers are the fixed ones for
a stopped test and the scores are descriptive. It refuses to run if the output file exists. A run that is invalid or
cannot be scored is left out, and every question that uses its arm gets "no answer".
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

from omega_collapse.eval import continuity_eval, pipeline
from omega_collapse.metrics import continuity, vendi
from omega_collapse.metrics.embed import embed_utterances
from omega_harness import s2_eval

from . import guard, rules

SEEDS = (11, 12, 13, 14, 15, 16)
TRIM_WORDS = 250                        # lower quartile (249) of R and D2g utterance lengths in the 12-21 look
EARLY, LATE = (2, 3, 4, 5), (17, 18, 19, 20)
QUESTIONS = {"Q1": ("R", "B"), "Q2": ("D2", "R")}
SECONDARY = (("R", "P"), ("D2", "P"), ("B", "P"), ("D2", "B"))


def collect(results, seeds):
    """({(arm, seed): folder}, [planned runs not there]); ValueError for doubled or unplanned runs."""
    seen, bad = {}, []
    for d in s2_eval.find_runs(Path(results)):
        key = (continuity_eval.run_arm(d), json.loads((d / "flags.json").read_text(encoding="utf-8"))["seed"])
        if key in seen:
            bad.append(f"two folders for {key[0]} seed {key[1]}")
        seen[key] = d
    want = {(a, s) for a in guard.ARMS for s in seeds}
    bad += [f"not a planned run: {a} seed {s}" for a, s in sorted(set(seen) - want)]
    if bad:
        raise ValueError("; ".join(bad))
    return seen, sorted(want - set(seen))


def trim(run_dir, dest_root, words=TRIM_WORDS):
    """Copy of an equal-utterance folder with every utterance cut to its first `words` words."""
    d = Path(dest_root) / run_dir.name
    d.mkdir(parents=True)
    with open(run_dir / "transcript.jsonl", encoding="utf-8") as f, \
            open(d / "transcript.jsonl", "w", encoding="utf-8") as g:
        for line in f:
            r = json.loads(line)
            r["text"] = " ".join(str(r["text"]).split()[:words])
            g.write(json.dumps(r, ensure_ascii=False) + "\n")
    return d


def score(run_dir, embedder):
    s = pipeline.score_run(run_dir, embedder)
    if not s["vendi_qc_ok"]:
        raise ValueError("Vendi quality check failed")
    return {"primary": float(s["within_late_reanchored"]), "vendi_late": s["vendi_late"],
            "lexical_plateau": bool(s["lexical"]["plateau"]), "ngram4_repetition_late": s["ngram4_repetition_late"]}


def vendi_decline(run_dir, embedder):
    """Section 4: normalized Vendi, mean of windows 2-5 minus mean of windows 17-20."""
    utts, _ = pipeline.read_transcript_jsonl(run_dir / "transcript.jsonl")
    wins = [(u.round_id - 1) // 10 + 1 for u in utts]
    rows = vendi.vendi_by_interval([(run_dir.name, wins, embed_utterances(embedder, [u.text for u in utts]))],
                                   windows=EARLY + LATE)
    v = {r["window_id"]: r["mean_norm_vendi"] for r in rows}
    return float(np.mean([v[w] for w in EARLY]) - np.mean([v[w] for w in LATE]))


def measure(runs, embedder, tmp):
    """Every number the rules need. runs: {(arm, seed): folder}. An invalid or unscorable run is left out."""
    invalid = {}
    for (arm, seed), d in runs.items():
        bad = guard.run_problems(d, arm)
        if bad:
            invalid[(arm, seed)] = bad
    full, equal, trimmed, decline, cont = {}, {}, {}, {}, None
    while True:                         # leaving a run out changes the equal-utterance counts, so start again
        valid = {k: d for k, d in runs.items() if k not in invalid}
        step = Path(tempfile.mkdtemp(dir=tmp))
        k = s2_eval.equal_k(list(valid.values()))
        eq = {key: s2_eval.write_equalized(d, step / "equal", k) for key, d in valid.items()}
        s2_eval.check_equalized(list(eq.values()), k)
        new = {}
        for key, d in valid.items():
            try:
                full[key] = score(d, embedder)
                equal[key] = score(eq[key], embedder)
                trimmed[key] = score(trim(eq[key], step / "trimmed"), embedder)["primary"]
            except ValueError as e:
                new[key] = [f"cannot be scored: {e}"]
        if not new:
            break
        invalid.update(new)
    decline_error = None
    try:
        decline = {key: vendi_decline(d, embedder) for key, d in eq.items() if key[0] == "B"}
    except ValueError as e:
        decline_error = str(e)
    if valid:
        cont = continuity.score_runs([continuity_eval.embed_run(d, embedder) for d in eq.values()])
    keep = set(valid)
    return {"invalid": invalid, "full": {k: v for k, v in full.items() if k in keep},
            "equal": {k: v for k, v in equal.items() if k in keep},
            "trimmed": {k: v for k, v in trimmed.items() if k in keep},
            "decline": decline, "decline_error": decline_error,
            "guards": {a: {"jumps": cont["arms"][a]["J"], "continuity": cont["arms"][a]["C"]}
                       for a in guard.ARMS if cont and a in cont["arms"]}}


def _arm(values, arm, field=None):
    return [v if field is None else v[field] for (a, _), v in sorted(values.items()) if a == arm]


def _compare(m, x, y):
    return {view: rules.compare(_arm(m[view], x, "primary"), _arm(m[view], y, "primary")) for view in ("equal", "full")}


def answers(m):
    """The answers from measure()'s numbers; no file is read here."""
    out = {"arms": {a: dict(g, **rules.guards(g["jumps"], g["continuity"], m["guards"]["B"]["continuity"]))
                    for a, g in m["guards"].items() if "B" in m["guards"] and g["jumps"] is not None}}
    try:
        out["B_decline"] = rules.declines(list(m["decline"].values()))
    except ValueError as e:
        out["B_decline"] = {"declines": False, "not_measured": m["decline_error"] or str(e)}
    for q, (x, y) in QUESTIONS.items():
        bad = {f"{a} seed {s}": why for (a, s), why in m["invalid"].items() if a in (x, y)}
        if bad:
            memory = any(w.startswith("memory: ") for why in bad.values() for w in why)
            reason = "memory did not work as intended" if memory else "a run is invalid or cannot be scored"
            out[q] = {"headline": f"{q}: {rules.NO_ANSWER}: {reason}.", "runs": bad}
            continue
        c = _compare(m, x, y)
        v = rules.with_views(c["equal"], c["full"], out["arms"][x]["ok"])
        t = rules.compare(_arm(m["trimmed"], x), _arm(m["trimmed"], y))
        if q == "Q1":
            h = rules.q1_headline(v["conclusion"], out["B_decline"]["declines"], t["difference"])
        else:
            h = rules.q2_headline(v["conclusion"], (c["equal"], rules.compare(
                _arm(m["equal"], y, "primary"), _arm(m["equal"], x, "primary"))))
        if v["note"]:
            h += f" ({v['note']})"
        out[q] = {"headline": h, **v, **c, f"trimmed_to_{TRIM_WORDS}_words": t}
    out["secondary"] = {}
    for x, y in SECONDARY:
        try:
            out["secondary"][f"{x} - {y}"] = _compare(m, x, y)
        except ValueError as e:
            out["secondary"][f"{x} - {y}"] = {"not_computed": str(e)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--guard", type=Path, required=True)
    ap.add_argument("--cache-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    guard.add_embedder_args(ap)
    a = ap.parse_args(argv)
    guard.check_embedder_args(ap, a)
    if a.out.exists():
        print(f"refused: {a.out} exists; scores are computed once")
        return 2
    try:
        g = json.loads(a.guard.read_text(encoding="utf-8"))
        if g["decision"] != guard.decide(g["arms"]["R"]["jumps"]):
            raise ValueError("guard.json: the decision does not follow from its jump rate")
        stop = g["decision"] == "stop"
        runs, missing = collect(a.results, guard.BATCH1 if stop else SEEDS)
        ended = any(guard.ends_launches(arm, guard.run_problems(d, arm)) for (arm, _), d in runs.items())
        if missing and not ended:
            raise ValueError("missing " + ", ".join(f"{x} seed {s}" for x, s in missing))
    except (ValueError, OSError, KeyError) as e:
        print(f"refused, nothing computed: {e}")
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        m = measure(runs, s2_eval.make_embedder(a), tmp)
    m["invalid"].update({k: ["not run: an invalid run had stopped the launches"] for k in missing})
    if stop:
        res = {"stopped_after_batch_1": True, "answers": rules.stopped(),
               "note": "scores below are descriptive only", "arms": m["guards"]}
    else:
        res = {"stopped_after_batch_1": False, **answers(m)}
    res["runs"] = {f"{x} seed {s}": {"full": m["full"].get((x, s)), "equal": m["equal"].get((x, s)),
                                     "trimmed": m["trimmed"].get((x, s)), "invalid": m["invalid"].get((x, s))}
                   for x, s in sorted(set(runs) | set(missing))}
    a.out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("\n".join(res["answers"].values() if stop else [res["Q1"]["headline"], res["Q2"]["headline"]]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
