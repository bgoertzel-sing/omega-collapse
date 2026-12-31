import csv

from omega_collapse.paper_way.analysis import analyse
from omega_collapse.paper_way.synth import conversation
from test_paper_way_analysis import encode, fake_create
from tools.paper_way.run import write_set


def test_tables_and_few_run_warning(tmp_path):
    runs = {f"{a}_{s}": conversation("varied", 10 * i + s) for i, a in enumerate("BP") for s in range(3)}
    arm = {n: n[0] for n in runs}
    res = analyse(runs, arm, fake_create, lambda ts: [len(t.split()) for t in ts], encode)
    write_set(tmp_path, "x", res, arm)
    reg = list(csv.DictReader(open(tmp_path / "x/regression.csv")))
    assert reg and all("3 runs per arm: supports no conclusion" in r["note"] or "not run" in r["note"] for r in reg)
    assert {"result.json", "runs.csv", "curves.csv", "curves_equal_length.png", "curves_equal_utterance.png"} <= \
        {p.name for p in (tmp_path / "x").iterdir()}


def test_the_note_gives_the_real_number_of_runs(tmp_path):
    runs = {f"{a}_{s}": conversation("varied", 10 * i + s) for i, a in enumerate("BP") for s in range(3 + 2 * i)}
    arm = {n: n[0] for n in runs}
    res = analyse(runs, arm, fake_create, lambda ts: [len(t.split()) for t in ts], encode)
    write_set(tmp_path, "x", res, arm)
    notes = {r["note"] for r in csv.DictReader(open(tmp_path / "x/regression.csv")) if "not run" not in r["note"]}
    assert notes == {"3 to 5 runs per arm: supports no conclusion"}
