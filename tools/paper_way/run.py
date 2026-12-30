"""The paper's way of looking, from the committed files to all tables and curves (docs/PAPER_WAY_PLAN.md).

made-up conversations:  python -m tools.paper_way.run --synthetic --tokenizer T --cache-dir C --out DIR
the committed runs:     python -m tools.paper_way.run --real-runs --tokenizer T --cache-dir C --out DIR
Needs EMBEDDING_BASE_URL and EMBEDDING_API_KEY (the hive endpoint). Refuses an output folder that exists.
"""
import argparse
import csv
import hashlib
import json
import os
import tarfile
import tempfile
import time
from pathlib import Path

import numpy as np

from omega_collapse.metrics import semantic
from omega_collapse.metrics.embed import CachedEmbeddings
from omega_collapse.metrics.vendi import RAREFACTION_M
from omega_collapse.metrics.utterances import normalize_message_text, read_transcript_jsonl
from omega_collapse.eval.pipeline import render_paper_log
from omega_collapse.paper_way import rules
from omega_collapse.paper_way.alltext import embed_all, load_counter
from omega_collapse.paper_way.analysis import analyse
from omega_collapse.paper_way.blocks import load_encoder
from omega_collapse.paper_way.measures import by_window
from omega_collapse.paper_way.synth import KINDS, conversation
from omega_harness import s2_eval
from tools.direct_test.guard import SCORING_DIM, SCORING_MODEL

DT = "results/direct_test/runs_20261230"
DS, OA = "results/s1_ds/transcripts", "results/s1_oa_arms/runs"
OA2, OA400 = "results/s1_seed2/runs", "results/s1_oa_400/runs"
DS_A0 = {f"A0_s{s}": f"{DS}/A0_s{s}" for s in (0, 1)}
DS_A0_400 = {f"A0_s{s}_long": f"results/s1/a0_400/transcripts/A0_s{s}" for s in (0, 1)}
OA_A0 = {"A0_s0": f"{OA400}/A0_s0", "A0_s1": f"{OA400}/A0_s1", "A0_s2": "results/a0_seed2/runs/A0_s2"}
# set name -> (rounds looked at, {run name: committed place}); arms are contrasted only inside one set
SETS = {
    "direct_test": (200, {f"{a}_s{s}": f"{DT}/archives/{a}_s{s}.tar.xz" for a in ("B", "P", "R", "D2")
                          for s in range(11, 17)}),
    "deepseek_arms": (200, {f"{a}_s{s}": f"{DS}/{a}_s{s}" for a in "ABP" for s in range(3)}),
    "deepseek_no_topic": (200, {**DS_A0, **DS_A0_400}),
    "deepseek_no_topic_to_400": (400, DS_A0_400),
    "openai_arms": (200, {f"{a}_s{s}": f"{OA2 if s == 2 else OA}/{a}_s{s}" for a in "ABP" for s in range(3)}),
    "openai_no_topic": (200, OA_A0),
    "openai_no_topic_to_400": (400, OA_A0),
}
# Addition of 2026-12-30 (section 11): companion sets with our OLDER mechanism, never part of SETS or of answers.json.
# set name -> (older arm, reviewed set whose A, B and P stand beside it, {run name: committed place})
OLDER = "older_mechanism"
OLDER_NOTE = "older mechanism, 3 runs, description only"
BESIDE_NOTE = "stands beside the older mechanism only; this arm's own label is in the set "
COMPANIONS = {
    "deepseek_with_older_D": ("D", "deepseek_arms", {f"D_s{s}": f"{DS}/D_s{s}" for s in range(3)}),
    "openai_with_older_Dthin": ("Dthin", "openai_arms",
                                {f"Dthin_s{s}": f"{OA2 if s == 2 else OA}/Dthin_s{s}" for s in range(3)}),
}


def read_run(root, place):
    """Records of one committed run; an archive must match its line in SHA256SUMS."""
    p = Path(root) / place
    if p.suffix == ".xz":
        sums = dict(reversed(x.split()) for x in (p.parent.parent / "SHA256SUMS").read_text().splitlines() if x.strip())
        if sums.get(f"./archives/{p.name}") != hashlib.sha256(p.read_bytes()).hexdigest():
            raise ValueError(f"{place}: checksum differs")
        with tarfile.open(p) as t:
            lines = t.extractfile(f"{p.name.split('.')[0]}/transcript.jsonl").read().decode("utf-8").splitlines()
    else:
        lines = (p / "transcript.jsonl").read_text(encoding="utf-8").splitlines()
    recs = [json.loads(x) for x in lines if x.strip()]
    recs = [{**r, "text": normalize_message_text(str(r["text"] or ""))} for r in recs]
    rounds = sorted({int(r["round"]) for r in recs})
    if rounds != list(range(1, rounds[-1] + 1)):
        raise ValueError(f"{place}: rounds are not contiguous from 1")
    return recs


def main_score_all_text(recs_by_run, create, count):
    """Sensitivity check: the direct test's main score, equal-utterance view, with every window read in full."""
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        dirs = []
        for n, recs in recs_by_run.items():
            d = Path(tmp) / "in" / n
            d.mkdir(parents=True)
            (d / "transcript.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
            dirs.append(d)
        k = s2_eval.equal_k(dirs)
        eq = [s2_eval.write_equalized(d, Path(tmp) / "eq", k) for d in dirs]
        s2_eval.check_equalized(eq, k)
        for d in eq:
            utts, rounds = read_transcript_jsonl(d / "transcript.jsonl")
            parsed = semantic.parse_rounds_within(render_paper_log(utts, rounds))
            wins = semantic.make_windows(len(parsed))
            W = embed_all(create, semantic.build_window_texts([t for _, t in parsed], wins), count)
            rows = [{"round_start": parsed[s][0], "round_end": parsed[e - 1][0]} for s, e in wins]
            out[d.name] = semantic.late_window(rows, semantic.reanchored(W, 2))
    return out


def sensitivity(root, scores):
    """Beside the committed values. It does not change Q1 or Q2, whatever it shows."""
    old = json.loads((Path(root) / DT / "decision.json").read_text())
    arm = lambda a: [v for n, v in sorted(scores.items()) if n.startswith(a + "_")]
    return {"label": "sensitivity check only: does not change Q1 or Q2", "runs": scores,
            "contrasts": {n: {"all_text": rules.welch(arm(x), arm(y), 0.95), "committed": old[q]["equal"]["difference"]}
                          for q, n, x, y in (("Q1", "R - B", "R", "B"), ("Q2", "D2g - R", "D2", "R"))}}


class Patient:
    """Waits out the endpoint's rate limit: one request at a time, 5 s to 2 min between tries, then gives up."""
    def __init__(self, client, waits=(5, 10, 20, 40, 80, 120, 120), sleep=time.sleep):
        self.client, self.waits, self.sleep, self.waited = client, waits, sleep, 0

    def create(self, **kw):
        from openai import RateLimitError
        for w in self.waits:
            try:
                return self.client.create(**kw)
            except RateLimitError:
                self.waited += w
                print(f"rate limit, waiting {w} s", flush=True)
                self.sleep(w)
        return self.client.create(**kw)


def _csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def companion_runs(root, base, places, rounds=200):
    """Usable runs of a companion set, and the reason for every run left out. Nothing is replaced."""
    runs, left_out = {}, {}
    for n, place in {**SETS[base][1], **places}.items():
        try:
            recs = [r for r in read_run(root, place) if int(r["round"]) <= rounds]
            if max(int(r["round"]) for r in recs) < rounds:
                raise ValueError(f"ends before round {rounds}")
            fewest = min(map(len, by_window([r for r in recs if r["text"].strip()]).values()))
            if fewest < RAREFACTION_M:
                raise ValueError(f"an interval has {fewest} messages, under {RAREFACTION_M}")
            runs[n] = recs
        except (OSError, ValueError, KeyError, IndexError) as e:
            left_out[n] = f"{type(e).__name__}: {e}".replace(str(root), "")
    return runs, left_out


def older_mechanism(root, out, create, count, encode):
    """The companion sets, in their own folder. Called after the reviewed sets and answers.json are on disk."""
    answers = {}
    for name, (older, base, places) in COMPANIONS.items():
        runs, left_out = companion_runs(root, base, places)
        arm = {n: n.split("_")[0] for n in runs}
        size = {a: sum(x == a for x in arm.values()) for a in (older, "A", "B", "P")}
        ans = {"note": OLDER_NOTE, "runs_left_out": left_out}
        answers[name] = ans
        if not size[older]:
            ans["not_run"] = f"no usable run of {older}"
            continue
        bases = [b for b in "ABP" if min(size[b], size[older]) >= rules.MIN_RUNS]
        res = analyse(runs, arm, create, count, encode, 200, ours=(older,), bases=bases)
        a, b = res.pop("question_A"), res.pop("question_B")
        ans["runs"] = {n: x for n, x in a["runs"].items() if arm[n] == older}
        ans["runs_first_100_rounds"] = {n: x for n, x in a["runs_first_100_rounds"].items() if arm[n] == older}
        ans["arm"] = a["arms"][older]
        ans["arm_first_100_rounds"] = a["arms_first_100_rounds"][older]
        ans["contrasts"] = b["contrasts"]
        ans["contrasts_not_run"] = [f"{older}-{x}: fewer than 3 usable runs" for x in "ABP" if x not in bases]
        res["older_mechanism"] = ans
        write_set(Path(out) / OLDER, name, res, arm,
                  {x: OLDER_NOTE if x == older else BESIDE_NOTE + base for x in size})
        print(OLDER, name, len(runs), "runs, left out", len(left_out), flush=True)
    (Path(out) / OLDER).mkdir(exist_ok=True)
    (Path(out) / OLDER / "labels_older_mechanism.json").write_text(json.dumps(answers, indent=1))


def write_set(out, name, res, arm, notes=None):
    """result.json has everything; the CSV files are the same numbers as flat tables; one figure per view.
    notes (companion sets only): arm -> remark, put on every row."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = Path(out) / name
    d.mkdir(parents=True)
    (d / "result.json").write_text(json.dumps(res, indent=1))
    curves, runs, reg, con = [], [], [], []
    for view, v in res["views"].items():
        for n, c in v["curves"].items():
            curves += [{"view": view, "run": n, "arm": arm[n], "measure": m, "interval": i + 1, "value": x}
                       for m, ys in c.items() for i, x in enumerate(ys)]
        curves += [{"view": view, "run": "all pairs", "arm": a, "measure": "cross_run", "interval": i + 1, "value": x}
                   for a, ys in v["cross_run"].items() for i, x in enumerate(ys)]
        for n, s in v["runs"].items():
            t = s["equal_token_vendi"]
            runs.append({"view": view, "run": n, **{k: x for k, x in s.items() if k != "equal_token_vendi"},
                         **{f"equal_token_vendi_{k}": x for k, x in t.items()}})
        n_runs = sorted({sum(x == a for x in arm.values()) for a in arm.values()})
        note = f"{' to '.join(map(str, n_runs[::max(1, len(n_runs) - 1)]))} runs per arm: supports no conclusion" \
            if n_runs[0] < 6 else ""
        for key, rows in v["regression"].items():
            reg += [{"view": view, "measure/span": key, "note": rows}] if isinstance(rows, str) else \
                [{"view": view, "measure/span": key, "note": note, **r} for r in rows]
        con += [{"view": view, "contrast": k, "label": c["label"], **{f"{m}_{x}": c[m][x] for m in ("late_rise", "low")
                 for x in ("gap", "low", "high")}} for k, c in v["contrasts"].items()]
        ms = list(next(iter(v["curves"].values()))) + ["cross_run"]
        fig, axes = plt.subplots(3, 4, figsize=(18, 10))
        arms = sorted(set(arm.values()))
        for ax, m in zip(axes.flat, ms):
            for i, a in enumerate(arms):
                ys = [v["cross_run"][a]] if m == "cross_run" and a in v["cross_run"] else \
                    [c[m] for n, c in v["curves"].items() if arm[n] == a] if m != "cross_run" else []
                for y in ys:
                    ax.plot(range(1, len(y) + 1), y, color=f"C{i}", lw=.6, alpha=.5)
                if ys:
                    ax.plot(range(1, len(ys[0]) + 1), np.mean(ys, axis=0), color=f"C{i}", lw=2, label=a)
            ax.set_title(m)
            ax.set_xlabel("10-round interval")
        axes.flat[0].legend()
        for ax in list(axes.flat)[len(ms):]:
            ax.axis("off")
        fig.suptitle(f"{name}, {view} view" + (f" ({OLDER_NOTE})" if notes else ""))
        fig.tight_layout()
        fig.savefig(d / f"curves_{view}.png", dpi=90)
        plt.close(fig)
    if notes:
        curves = [{**r, "remark": notes[r["arm"]]} for r in curves]
        runs = [{**r, "remark": notes[r["arm"]]} for r in runs]
        con = [{**r, "remark": OLDER_NOTE} for r in con]
        reg = [{**r, "remark": OLDER_NOTE} for r in reg]
    for f, rows in (("curves", curves), ("runs", runs), ("contrasts" if notes else "contrasts_B", con)):
        if rows:
            _csv(d / f"{f}.csv", rows)
    if reg:
        full = max(reg, key=len)
        _csv(d / "regression.csv", [{k: r.get(k, "") for k in full} for r in reg])


def main(argv=None, client=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--synthetic", action="store_true")
    g.add_argument("--real-runs", action="store_true", help="step 2 only: computes on the committed runs")
    ap.add_argument("--seeds", default="0,1,2", help="made-up conversations only")
    ap.add_argument("--root", default=".")
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--cache-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    if out.exists():
        raise SystemExit(f"{out} exists")
    if client is None:
        from openai import OpenAI
        url = os.environ["EMBEDDING_BASE_URL"]
        if "api.openai.com" in url:
            raise SystemExit("the hive endpoint only, no OpenAI call")
        client = OpenAI(base_url=url, api_key=os.environ["EMBEDDING_API_KEY"], timeout=60, max_retries=1).embeddings
    cache = CachedEmbeddings(Patient(client), a.cache_dir, dim=SCORING_DIM, served_model=SCORING_MODEL)
    create = lambda texts: [d.embedding for d in cache.create(model=cache.model, input=texts).data]
    count, encode = load_counter(a.tokenizer), load_encoder(a.tokenizer)
    if a.synthetic:
        sets = {"made_up": (200, {f"{k}_{s}": conversation(k, s) for k in KINDS for s in map(int, a.seeds.split(","))})}
    else:
        sets = {n: (r, {k: read_run(a.root, p) for k, p in places.items()}) for n, (r, places) in SETS.items()}
    answers = {}
    for name, (rounds, runs) in sets.items():
        t = time.time()
        arm = {n: n.split("_")[0] for n in runs}
        res = analyse(runs, arm, create, count, encode, rounds)
        write_set(out, name, res, arm)
        answers[name] = {"question_A": res["question_A"], "question_B": res["question_B"]}
        print(name, len(runs), "runs", round(time.time() - t), "s, embedded texts so far", cache.api_texts, flush=True)
    if a.real_runs:
        (out / "sensitivity_main_score.json").write_text(
            json.dumps(sensitivity(a.root, main_score_all_text(sets["direct_test"][1], create, count)), indent=1))
    (out / "answers.json").write_text(json.dumps(answers, indent=1))
    if a.real_runs:
        older_mechanism(a.root, out, create, count, encode)
    if a.synthetic:
        wrong = [k for k, want in KINDS.items() if answers["made_up"]["question_A"]["arms"][k] != want]
        print("made-up conversations:", "WRONG " + ", ".join(wrong) if wrong else "all labelled as intended")
        return 1 if wrong else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
