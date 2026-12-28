"""State-dependence check: embed | plant | real. See core.py for the rule and REPORT.md for the result.

  python run.py embed --root WORK --cache DIR   embed the 12 runs once (bge-small, CPU); vectors stay outside the repo
  python run.py plant --root WORK --cache DIR   planted effects on shifted states -> planted.json
  python run.py real  --root WORK --cache DIR   the one real test -> result.json; needs the script and planted.json
                                               committed, and refuses to overwrite a result
Outcome definitions and the embedding model follow cos's step-1 script (2026-12-28-step1-move-effects.py).
"""
import argparse, hashlib, json, subprocess, time
from pathlib import Path
import numpy as np
import core as C

HERE = Path(__file__).resolve().parent
MODEL, REV = "BAAI/bge-small-en-v1.5", "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
SEED = 20261228
GAINS, SETS, PLANT_SHUFFLES, SHUFFLES = (0.0, 0.05, 0.10, 0.20), 100, 200, 2000


def snake(s):
    return "".join("_" + c.lower() if c.isupper() else c for c in s).lstrip("_")


def read_run(root, meta):
    p = Path(root) / meta["path"]
    raw = p.read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta["sha256"]:
        raise SystemExit(f"sha256 mismatch: {meta['path']}")
    recs = [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]
    ev = [json.loads(l) for l in (p.parent / "controller_log.jsonl").open(encoding="utf-8") if l.strip()]
    log = [e for e in ev if e.get("event") == "move" and e.get("kind")]
    topic = json.loads((p.parent / "flags.json").read_text())["topic"]
    return recs, log, topic


def cache_file(cache, meta):
    return Path(cache) / f"{meta['sha256'][:16]}.npy"


def embed(root, cache, metas):
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer(MODEL, revision=REV, device="cpu")
    Path(cache).mkdir(parents=True, exist_ok=True)
    for m in metas:
        recs, _, topic = read_run(root, m)
        t0 = time.time()
        E = model.encode([r["text"] or "" for r in recs] + [topic], batch_size=32, normalize_embeddings=True,
                         show_progress_bar=False)
        np.save(cache_file(cache, m), np.asarray(E, dtype=np.float64))
        print(m["path"], len(E), f"{time.time() - t0:.0f}s", flush=True)


def build_run(recs, log, E, topic):
    """One run's analysed turns, raw outcomes included. Kinds and admissible sets come from the controller log."""
    turns = [i for i, r in enumerate(recs) if r.get("move") and r["move"].get("kind")]
    a = [(int(recs[i]["round"]), recs[i]["speaker"], snake(recs[i]["move"]["kind"])) for i in turns]
    if a != [(int(e["round"]), e["agent"], e["kind"]) for e in log]:
        raise SystemExit("transcript moves and controller log differ")
    since = C.since_recall([(r, k) for r, _, k in a])
    nov, by_round = C.novelty(E), {}
    for i, r in enumerate(recs):
        by_round.setdefault(int(r["round"]), []).append(i)
    rows, every = [], []
    for j, i in enumerate(turns):
        rnd, who, kind = a[j]
        nxt = [q for q in by_round.get(rnd + 1, []) if recs[q]["speaker"] != who]
        N, T = nov[i], float(E[i] @ topic)
        U = float((E[nxt] @ E[i]).max()) if nxt else np.nan
        every.append((kind, N, T, U))
        s, adm = C.state_features(E, topic, i, nov), log[j].get("admissible") or []
        if s is None or not adm or np.isnan([N, T, U]).any():
            continue
        if kind not in adm:
            raise SystemExit("kind used is not admissible")
        rows.append((C.KINDS.index(kind), [k in adm for k in C.KINDS], [rnd / 200, since[j]], s, [N, T, U]))
    kind, adm, t, s, o = zip(*rows)
    o = np.array(o, float)
    return {"kind": np.array(kind), "adm": np.array(adm, bool), "t": np.array(t, float), "s": np.array(s, float),
            "o": o, "y": C.combine(*o.T)}, every


def load(root, cache, metas):
    runs, every = [], []
    for m in metas:
        recs, log, _ = read_run(root, m)
        E = np.load(cache_file(cache, m))
        if len(E) != len(recs) + 1 or len(recs) != m["records"] or len(log) != m["moves"]:
            raise SystemExit(f"counts differ: {m['path']}")
        r, e = build_run(recs, log, E[:-1], E[-1])
        r.update(fold=m["dev"], name=f"dev{m['dev']}_s{m['seed']}")
        runs.append(r)
        every.append(e)
    return runs, every


def step1_check(every, ref):
    """Known answer: the per-kind raw means of N, T, U must match cos's step-1 result. Largest difference."""
    worst = 0.0
    for q, key in enumerate("NTU", start=1):
        rows = [e for run in every for e in run if not np.isnan(e[q])]
        if len(rows) != ref[key]["n"]:
            raise SystemExit(f"step-1 count differs for {key}: {len(rows)} vs {ref[key]['n']}")
        for k, v in ref[key]["mean_raw"].items():
            worst = max(worst, abs(np.mean([e[q] for e in rows if e[0] == snake(k)]) - v))
    if worst > 1e-4:
        raise SystemExit(f"step-1 means differ by {worst}")
    return float(worst)


def draw_check(root, metas, sims=2000):
    """Are the kinds used consistent with an even draw among the admissible ones? Per dev round, all moves."""
    rng, out = np.random.default_rng(SEED + 1), {}
    for dev in sorted({m["dev"] for m in metas}):
        log = [e for m in metas if m["dev"] == dev for e in read_run(root, m)[1]]
        A = np.array([[k in e["admissible"] for k in C.KINDS] for e in log], bool)
        obs = np.bincount([C.KINDS.index(e["kind"]) for e in log], minlength=C.K)
        exp = (A / A.sum(1, keepdims=True)).sum(0)

        def stat(c):
            return float(((c - exp) ** 2 / exp).sum())
        null = [stat(np.bincount(np.where(A, rng.random(A.shape), -1).argmax(1), minlength=C.K)) for _ in range(sims)]
        out[f"dev{dev}"] = {"moves": len(log), "used": dict(zip(C.KINDS, obs.tolist())),
                            "expected": dict(zip(C.KINDS, exp.round(1).tolist())),
                            "p": (1 + sum(x >= stat(obs) for x in null)) / (1 + sims)}
    return out


def planted(runs, sets=SETS, shuffles=PLANT_SHUFFLES):
    pr, out = C.Problem(C.scaled(runs)), []
    for gi, gain in enumerate(GAINS):
        res, sds = [], []
        for k in range(sets):
            rng = np.random.default_rng([SEED, gi, k])
            S = C.shift_states([r["s"] for r in pr.runs], rng)
            Y, _ = C.plant(pr, S, C.random_weights(rng), gain)
            sds.append(np.mean([y.std() for y in Y]))
            res.append(C.test_state(pr, rng, shuffles, S, Y))
        G = np.array([r["G"] for r in res])
        out.append({"planted_gain": gain, "sets": sets, "yes": sum(r["verdict"] == "YES" for r in res),
                    "p_below_05": sum(r["p"] < 0.05 for r in res), "G_at_least_05": int((G >= 0.05).sum()),
                    "runs_ok": sum(r["runs_positive"] >= 8 for r in res), "G_mean": float(G.mean()),
                    "G_sd": float(G.std(ddof=1)), "outcome_sd_after_planting": float(np.mean(sds))})
        print(out[-1], flush=True)
    return out


def thirds(runs):
    out = {}
    kind, y = np.concatenate([r["kind"] for r in runs]), np.concatenate([r["y"] for r in runs])
    S = np.vstack([r["s"] for r in runs])
    for j in range(3):
        cut = np.quantile(S[:, j], [1 / 3, 2 / 3])
        b = np.searchsorted(cut, S[:, j])
        out[f"s{j + 1}"] = {"cuts": cut.tolist()}
        for q, name in enumerate(("low", "middle", "high")):
            means = {k: float(y[(b == q) & (kind == i)].mean()) for i, k in enumerate(C.KINDS)}
            out[f"s{j + 1}"][name] = {"best": max(means, key=means.get), "mean_C": means}
    return out


def git(*a):
    return subprocess.run(["git", "-C", str(HERE), *a], capture_output=True, text=True, check=True).stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["embed", "plant", "real"])
    ap.add_argument("--root", required=True)
    ap.add_argument("--cache", required=True)
    a = ap.parse_args()
    ref = json.loads((HERE / "inputs.json").read_text())
    metas = ref["runs"]
    if a.mode == "embed":
        return embed(a.root, a.cache, metas)
    out = HERE / ("planted.json" if a.mode == "plant" else "result.json")
    if out.exists():
        raise SystemExit(f"{out.name} exists; not overwriting")
    if a.mode == "real":
        files = ["core.py", "run.py", "inputs.json", "planted.json"]
        if set(git("ls-files", *files).split()) != set(files) or git("status", "--porcelain", "--", *files):
            raise SystemExit("commit the script and planted.json first")
    t0 = time.time()
    runs, every = load(a.root, a.cache, metas)
    res = {"commit": git("rev-parse", "HEAD"), "seed": SEED, "step1_max_diff": step1_check(every, ref["step1"]),
           "turns": {r["name"]: len(r["y"]) for r in runs}}
    if a.mode == "plant":
        res["draw_check"] = draw_check(a.root, metas)
        res["planted"] = planted(runs)
    else:
        sc = C.scaled(runs)
        res["primary"] = C.test_state(C.Problem(sc), np.random.default_rng(SEED), SHUFFLES)
        d = res["description"] = {}
        for q, key in enumerate("NTU"):
            alt = [dict(r, y=C.zscore(r["o"][:, q])) for r in sc]
            t = C.test_state(C.Problem(alt), np.random.default_rng(SEED), SHUFFLES)
            d[key] = {k: t[k] for k in ("G", "p", "runs_positive")}
        d["timetable_dropped_from_fixed_only"] = float(C.Problem(sc, fixed_time=False).gains().mean())
        none = [dict(r, t=r["t"][:, :0]) for r in sc]
        d["timetable_dropped_from_both"] = float(C.Problem(none).gains().mean())
        d["best_kind_by_third"] = thirds(runs)
    res["seconds"] = round(time.time() - t0)
    out.write_text(json.dumps(res, indent=1) + "\n")
    print("wrote", out.name)


if __name__ == "__main__":
    main()
