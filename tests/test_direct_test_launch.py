"""Run list, launcher and version check of the direct test. No model and no harness run: a stand-in script is started."""
import json
import sys

import pytest

from tools.direct_test import guard, launch as L, versions

GB = 1000 ** 3


def test_run_list_covers_the_plan_once():
    for b in (1, 2):
        runs = [r for (m, bb), s in L.SEEDS.items() if bb == b for r in L.run_list(s)]
        assert len(runs) == len(set(runs)) == 12
    assert {s for (m, _), ss in L.SEEDS.items() if m == "vm2" for s in ss} == {13, 16}
    assert all(sorted(o) == sorted(guard.ARMS) for o in L.ORDER.values())


def test_first_r_run_is_measured_before_a_second_memory_arm():
    runs = L.run_list(L.SEEDS[("vm3", 1)])
    assert runs[0] == ("R", 11) and runs[1][0] in ("B", "P")
    pend = [("D2", 12), ("B", 12)]
    assert L.next_run(pend, ["R"], 2, 9 * GB, 12 * GB, None) == ("B", 12)
    assert L.next_run([("D2", 12)], ["R"], 2, 9 * GB, 12 * GB, None) is None
    assert L.next_run(pend, ["R"], 2, 9 * GB, 12 * GB, 2 * GB) == ("D2", 12)
    assert L.next_run([("D2", 12)], ["R"], 2, 9 * GB, 12 * GB, 5 * GB) is None        # two such peaks do not fit
    assert L.next_run([("D2", 12)], ["B"], 2, 9 * GB, 12 * GB, None) == ("D2", 12)


def test_slots_and_free_memory():
    assert L.next_run([("B", 11)], [], 1, 3 * GB - 1, 12 * GB, None) is None
    assert L.next_run([("B", 11)], [], 1, 3 * GB, 12 * GB, None) == ("B", 11)
    assert L.next_run([("B", 11)], ["P"], 1, 9 * GB, 12 * GB, None) is None


def test_free_bytes_counts_reclaimable_cache(tmp_path):
    (tmp_path / "memory.max").write_text("1000\n")
    (tmp_path / "memory.current").write_text("900\n")
    (tmp_path / "memory.stat").write_text("anon 500\ninactive_file 300\n")
    assert L.free_bytes(tmp_path) == (400, 1000)
    (tmp_path / "memory.max").write_text("max\n")
    with pytest.raises(SystemExit):
        L.free_bytes(tmp_path)


def test_memory_of_a_run_includes_workers_in_their_own_session():
    import subprocess
    import time
    worker = "x = bytearray(60_000_000); print('up', flush=True); import time; time.sleep(30)"
    code = (f"import subprocess, sys; w = subprocess.Popen([sys.executable, '-c', {worker!r}], "
            "start_new_session=True, stdout=subprocess.PIPE); w.stdout.readline(); print(w.pid, flush=True); w.wait()")
    p = subprocess.Popen([sys.executable, "-c", code], start_new_session=True, stdout=subprocess.PIPE)
    w = int(p.stdout.readline())
    try:
        assert L.run_rss(p.pid) > 60_000_000 + 5_000_000
    finally:
        import os
        os.kill(w, 9)
        p.wait()
        p.stdout.close()
    time.sleep(0.1)
    assert L.run_rss(p.pid) == 0


def test_command_has_the_fixed_settings(tmp_path):
    c = L.command("D2", 11, tmp_path, False, L.ROUNDS)
    assert c[c.index("--max-tokens") + 1] == "512" and c[c.index("--rounds") + 1] == "200" and "--mock" not in c
    assert set(L.MALLOC) == {"MALLOC_ARENA_MAX", "MALLOC_TRIM_THRESHOLD_", "MALLOC_MMAP_THRESHOLD_"}


@pytest.fixture
def quick(monkeypatch):
    """Runs are a short stand-in script; checks pass unless the run is named in the returned set."""
    failing = set()
    monkeypatch.setattr(L, "command", lambda arm, seed, out, mock, rounds: [
        sys.executable, "-c", "import pathlib,sys,time; time.sleep(0.3); pathlib.Path(sys.argv[1]).mkdir()", str(out)])

    def check(root, name, arm, rounds):
        bad = ["made up"] if name in failing else []
        (root / f"{name}.check").write_text(json.dumps({"ok": not bad, "bad": bad}))
        return bad
    monkeypatch.setattr(L, "run_check", check)
    monkeypatch.setattr(L, "free_bytes", lambda: (9 * GB, 12 * GB))
    monkeypatch.setattr(versions, "differences", lambda: [])
    return failing


def go(root, *extra):
    return L.main(["--machine", "vm3", "--batch", "1", "--out-root", str(root), "--poll", "0.05", *extra])


def test_whole_batch_runs_and_a_second_start_repeats_nothing(quick, tmp_path, capsys):
    assert go(tmp_path) == 0
    assert len(list(tmp_path.glob("*.check"))) == 8 and capsys.readouterr().out.count("START") == 8
    assert go(tmp_path) == 0 and "START" not in capsys.readouterr().out


def test_failed_check_ends_all_starts(quick, tmp_path, capsys):
    quick.add("R_s11")
    assert go(tmp_path) == 5                            # the stand-in leaves no gate.json, so it counts as killed
    started = capsys.readouterr().out.count("START")
    assert started < 8
    assert go(tmp_path) == 5 and "START" not in capsys.readouterr().out


@pytest.mark.parametrize("arm,bad,done,ends", [
    ("R", "gate: x", 200, True), ("B", "gate: x", 200, True), ("D2", "engine", 200, False), ("P", "gate: x", 200, False),
    ("D2", "memory: ada: x", 200, True), ("D2", "unreadable: x", 200, True), ("P", "gate: short run", 50, True)])
def test_which_failed_checks_end_all_starts(tmp_path, arm, bad, done, ends):
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "gate.json").write_text(json.dumps({"status": "ok", "rounds_done": done, "rounds_target": 200}))
    assert L.stops(tmp_path, "x", arm, [bad]) is ends
    assert not L.stops(tmp_path, "x", arm, []) or done < 200


def test_stop_file_ends_all_starts(quick, tmp_path, capsys):
    (tmp_path / "stop").touch()
    assert go(tmp_path) == 0 and "START" not in capsys.readouterr().out


@pytest.mark.parametrize("content", [None, {"decision": "stop", "arms": {"R": {"jumps": 0.2}}},
                                     {"decision": "run batch 2", "arms": {"R": {"jumps": 0.2}}}])
def test_batch_2_needs_the_guard_step(quick, tmp_path, content):
    g = tmp_path / "g.json"
    if content:
        g.write_text(json.dumps(content))
    with pytest.raises(SystemExit, match="batch 2 needs"):
        L.main(["--machine", "vm2", "--batch", "2", "--out-root", str(tmp_path / "o"), "--guard", str(g)])
    assert not (tmp_path / "o").exists()


def test_refuses_other_versions_and_wrong_seeds(quick, tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="not all in batch"):
        go(tmp_path, "--seeds", "14")
    monkeypatch.setattr(versions, "differences", lambda: ["torch: want 1, have 2"])
    with pytest.raises(SystemExit, match="torch"):
        go(tmp_path)
    assert not list(tmp_path.iterdir())


def test_restart_keeps_the_old_folder_and_stops_after_two(tmp_path):
    def stopped_run(status="failed", done=50):
        d = tmp_path / "B_s11"
        d.mkdir()
        (d / "gate.json").write_text(json.dumps({"status": status, "rounds_done": done, "rounds_target": 200}))
        (tmp_path / "B_s11.pid").write_text("999999999")
    for n in (1, 2):
        stopped_run()
        L.restart(tmp_path, "B_s11")
        assert (tmp_path / f"stopped{n}_B_s11").is_dir() and not (tmp_path / "B_s11.pid").exists()
    stopped_run()
    with pytest.raises(SystemExit, match="already restarted"):
        L.restart(tmp_path, "B_s11")
    (tmp_path / "B_s11" / "gate.json").write_text('{"status": "ok", "rounds_done": 200, "rounds_target": 200}')
    with pytest.raises(SystemExit, match="finished"):
        L.restart(tmp_path, "B_s11")


def test_versions_differences():
    a = {"python": "3.10.12", "packages": {"torch": "1", "numpy": "2"}}
    assert versions.compare(a, a) == []
    b = {"python": "3.11.2", "packages": {"torch": "1", "extra": "3"}}
    assert versions.compare(a, b) == ["packages extra: want None, have 3", "packages numpy: want 2, have None",
                                      "python: want 3.10.12, have 3.11.2"]


def test_a_killed_run_gives_5_and_a_failed_finished_run_4(quick, tmp_path):
    quick.add("R_s11")
    assert go(tmp_path) == 5                            # no gate.json: it died
    (tmp_path / "R_s11" / "gate.json").write_text('{"status": "ok", "rounds_done": 200, "rounds_target": 200}')
    assert go(tmp_path) == 4


def test_missing_pid_file_is_explained(quick, tmp_path):
    d = tmp_path / "R_s11"
    d.mkdir()
    for extra in ((), ("--restart", "R_s11")):
        with pytest.raises(SystemExit, match="R_s11.pid is missing or holds no process number"):
            go(tmp_path, *extra)
    (tmp_path / "R_s11.pid").write_text("0")
    L.restart(tmp_path, "R_s11")
    assert (tmp_path / "stopped1_R_s11").is_dir()


def test_vm2_gives_up_a_seed_that_does_not_fit(quick, tmp_path, monkeypatch, capsys):
    assert L.GIVE_UP == {"vm3": None, "vm2": 3600}
    monkeypatch.setattr(L, "free_bytes", lambda: (2 * GB, 10 * GB))
    monkeypatch.setitem(L.GIVE_UP, "vm2", 0.2)
    args = ["--machine", "vm2", "--batch", "1", "--out-root", str(tmp_path), "--poll", "0.05"]
    assert L.main(args) == 6 and "START" not in capsys.readouterr().out
    assert not list(tmp_path.glob("*.pid"))
    (tmp_path / "R_s13.pid").write_text("0")            # the seed has begun: it stays here
    assert not L.nothing_ran(tmp_path, L.run_list((13,)))
