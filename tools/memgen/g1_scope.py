"""Item 6: do G1 rows 1 and 3 apply with 2 and 5 agents and with short messages? ($0, no LLM calls)

Derives transcripts from committed development runs (never a sealed one) and replays them through the real WMTM with
wmtm's own g1b_replay.py code, then scores them with wmtm's unchanged g1b_needs.py / g1_analyze.py.
  derive OUT_DIR --agents {2,3,5} --words {0,N} --rounds R   (0 = full text; N = first N words, on one line)
     3 agents = D_s0; 2 = D_s0 without its last-named speaker; 5 = D_s0 plus two speakers of D_s1, merged by round
  replay RUN_DIR OUT_JSONL SCRATCH --wmtm CHECKOUT           fixed clock (+1 ms per call), so machine load has no effect
The derived dialogues are proxies: the speakers did not react to the changed group. They show how the fixed sensors
and the residency count scale, not whether arm R would pass.
"""
import argparse, json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "results/s1_ds/transcripts"


def load(run):
    return [json.loads(l) for l in open(SRC / run / "transcript.jsonl", encoding="utf-8")]


def derive(out, agents, words, rounds):
    a, b = load("D_s0"), load("D_s1")
    na, nb = sorted({t["speaker"] for t in a}), sorted({t["speaker"] for t in b})
    keep = {2: na[:2], 3: na, 5: na + nb[:2]}[agents]
    src = a + (b if agents == 5 else [])
    rows = [t for r in range(1, rounds + 1) for t in src if t["round"] == r and t["speaker"] in keep]
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    with open(out / "transcript.jsonl", "w", encoding="utf-8") as f:
        for k, t in enumerate(rows):
            t = dict(t, turn=k)
            if words:
                t["text"] = " ".join(t["text"].split()[:words])
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    topic = json.loads((SRC / "D_s0/flags.json").read_text())["topic"]
    (out / "omega_run.json").write_text(json.dumps({"topic": topic}))
    print(out.name, len(rows), keep)


def replay(run, out, scratch, wmtm):
    if os.environ.get("PYTHONHASHSEED") != "0":        # set order changes the last digit of float sums between processes
        sys.exit("set PYTHONHASHSEED=0: without it two replays of the same run are not byte-identical")
    wmtm = Path(wmtm).resolve()
    os.environ["WMTM_PATH"], os.environ["OMEGA_ALLOW_WMTM_DRIFT"] = str(wmtm), "1"
    sys.path.insert(0, str(wmtm))
    import importlib.util as u
    s = u.spec_from_file_location("t2", wmtm / "tools/omega_turnover_replay.py")
    t2 = u.module_from_spec(s); s.loader.exec_module(t2); t2._install_fixed_clock()
    p = wmtm / "tools/g1b_replay.py"
    code = p.read_text()                               # only its two hardcoded vm3 folders are replaced
    for old, new in (("/home/omegarunner2/work/wmtm_eb34fb6", wmtm), ("/home/omegarunner2/work/omega-collapse", ROOT)):
        assert code.count(f'Path("{old}")') == 1, old
        code = code.replace(f'Path("{old}")', f'Path("{new}")')
    ns = {"__name__": "g1b_replay", "__file__": str(p)}
    exec(compile(code, str(p), "exec"), ns)
    ns["main"](run, out, scratch)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    d = sp.add_parser("derive"); d.add_argument("out")
    for x in ("agents", "words", "rounds"):
        d.add_argument("--" + x, type=int, required=True)
    r = sp.add_parser("replay")
    for x in ("run", "out", "scratch"):
        r.add_argument(x)
    r.add_argument("--wmtm", required=True)
    v = ap.parse_args()
    derive(v.out, v.agents, v.words, v.rounds) if v.cmd == "derive" else replay(v.run, v.out, v.scratch, v.wmtm)
