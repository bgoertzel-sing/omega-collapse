"""Every S2 arm through one CLI (order t-2026-12-17-omega-collapse-arm-cli).

omega_harness.s1_run --arm X builds each arm with its own module's builder (s1_run.ARMS), refuses an unknown arm, and
names the arm, the builder and (D2, R) the thresholds sha256 in flags.json. Each test is offline (--mock: fake OpenAI
clients with the cue-phrase agent, MockLLM extractor, hash embeddings; no network, no LLM, $0).
- per arm: a 3-round mock run through the CLI completes and its flags.json / omega_run.json are right;
- per arm: the CLI run is byte-identical (transcript.jsonl, controller log) to the same arm built directly by its own
  module with the same mock parts (Useless-if 1);
- R: the kind choice gets only (admissible kinds, rng) inside a CLI run (Useless-if 2);
- R mock: the first 20 rounds give the same digest under two PYTHONHASHSEED values (and the cue agent's stable
  filler ignores WMTM's clock-dependent context). Reproducible mock runs use the deterministic mock memory
  (--mock-memory recency, the default); the WMTM mock memory is run per arm too (bounded_stimulus), but WMTM reads the
  wall clock, so its runs are not compared byte for byte.
"""
import hashlib
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path

import pytest

import dthin_golden as G
import s1_mock
from omega_harness import drive as D
from omega_harness import s1_run

ROOT = Path(__file__).resolve().parents[1]
THR = ROOT / "results" / "sensor_calib" / "thresholds.json"
TOPIC = "How do migratory birds find their way?"     # the mock topic (not an S2 topic)
S2_ARMS = ("B", "P", "C", "R", "D2", "D")
V2_OK = os.path.exists(os.environ.get("GC_V2_PYTHON", D.DEFAULT_V2_PYTHON))
WMTM_DIR = os.path.abspath(os.environ.get("WMTM_PATH", str(ROOT.parent / "deps" / "wmtm")))
WMTM_OK = os.path.isdir(WMTM_DIR)
needs_wmtm = pytest.mark.skipif(not WMTM_OK, reason="pinned WMTM checkout not on this host")


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _cli(out, arm, rounds=3, seed=7, core="reference", env=None, topic=TOPIC, memory="recency"):
    cmd = [sys.executable, "-m", "omega_harness.s1_run", "--mock", core, "--mock-memory", memory, "--arm", arm,
           "--seed", str(seed), "--rounds", str(rounds), "--out", str(out)] + (["--topic", topic] if topic else [])
    e = dict(os.environ, PYTHONPATH=str(ROOT), **(env or {}))
    return subprocess.run(cmd, cwd=str(ROOT), env=e, capture_output=True, text=True, timeout=900)


ABS = re.compile(r'"(/[^"\s]*)"')


# ── the table ──
def test_table_has_every_s2_arm_with_its_own_builder():
    assert set(S2_ARMS) <= set(s1_run.ARMS)
    b = {arm: s1_run.ARMS[arm][0] for arm in S2_ARMS}
    assert b["B"] == b["P"] == "omega_harness.config.arm_config"
    assert b["D"].endswith("omega_harness.dthin.LazyD")
    assert b["D2"].endswith("omega_collapse.memgoal.drive_controller.LazyD2")
    assert b["R"] == "omega_harness.dthin.arm_r_config"
    assert b["C"].endswith("omega_harness.s1_run.LazyC")


def test_unknown_arm_is_an_error(tmp_path):
    out = tmp_path / "Z_run"
    with pytest.raises(SystemExit, match="unknown arm"):
        s1_run.main(["--arm", "Z", "--seed", "0", "--rounds", "1", "--out", str(out), "--topic", TOPIC])
    assert not out.exists()
    with pytest.raises(ValueError, match="unknown arm"):
        s1_run.build("D3", None, str(out), {})
    r = _cli(tmp_path / "Z2", "Q")
    assert r.returncode != 0 and "unknown arm" in r.stderr and not (tmp_path / "Z2").exists()


def test_relativize_keeps_only_paths_inside_the_run():
    root = "/x/runs/R_s0"
    got = s1_run.relativize({"a": "/x/runs/R_s0/armr/v2", "b": ["/x/runs/R_s0"], "c": "/x/runs/R_s01/y",
                             "d": "text /x/runs/R_s0", "e": 3}, root)
    assert got == {"a": "armr/v2", "b": ["."], "c": "/x/runs/R_s01/y", "d": "text /x/runs/R_s0", "e": 3}
    assert s1_run.absolute_paths(got) == ["/x/runs/R_s01/y"]


def test_env_override_host_paths_are_not_recorded():
    root = "/x/runs/R_s0"
    got = s1_run.scrub_env_overrides({"memory_flags": {"wmtm_env_overrides": {
        "WMTM_PATH": "/home/someone/deps/wmtm", "JOURNAL_DIR": "/x/runs/R_s0/j", "WMTM_CAPACITY": "7"},
        "wmtm_commit": "007ca48"}, "other": "/kept/for/the/check"}, root)
    assert got["memory_flags"]["wmtm_env_overrides"] == {"WMTM_PATH": s1_run.HOST_PATH, "JOURNAL_DIR": "j",
                                                         "WMTM_CAPACITY": "7"}
    assert got["memory_flags"]["wmtm_commit"] == "007ca48"
    assert s1_run.absolute_paths(got) == ["/kept/for/the/check"]     # anything else still shows in the check


def test_absolute_paths_catches_an_existing_host_path_with_a_space(tmp_path):
    d = tmp_path / "a dir"
    d.mkdir()
    assert s1_run.absolute_paths({"p": str(d), "q": "/not a path at all"}) == [str(d)]


# ── a 3-round mock run per arm through the CLI ──
PER_ARM = [(arm, "recency") for arm in S2_ARMS] + [(arm, "wmtm") for arm in ("C", "R", "D2", "D")]


@pytest.mark.parametrize("arm,memory", PER_ARM)
def test_three_round_mock_run_per_arm(tmp_path, arm, memory):
    if memory == "wmtm" and not WMTM_OK:
        pytest.skip("pinned WMTM checkout not on this host")
    out = tmp_path / f"{arm}_run"
    # WMTM runs always set WMTM_PATH to an absolute path, as docs/RUNTIME_VM3.md does on vm3 (review 1, finding 1):
    # the override is recorded by name only, so no host path reaches omega_run.json or flags.json.
    r = _cli(out, arm, memory=memory, env={"WMTM_PATH": WMTM_DIR} if memory == "wmtm" else None)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-4000:]
    f = json.loads((out / "flags.json").read_text())
    if memory == "wmtm":
        assert f["provider_flags"]["wmtm_env_overrides"]["WMTM_PATH"] == s1_run.HOST_PATH
    assert f["arm"] == arm and f["builder"] == s1_run.ARMS[arm][0] and f["status"] == "ok" and f["error"] is None
    assert f["rounds"] == 3 and f["topic"] == TOPIC and f["seed"] == 7
    assert f["mock"]["chat"].startswith("tests/dthin_golden.CueChat(key='stable')") and f["mock"]["memory"] == memory
    has_memory = arm in ("C", "D", "D2", "R")
    wmtm = has_memory and memory == "wmtm"
    assert f["bounded_stimulus"] is (True if wmtm else None)
    if has_memory:
        assert f["provider_flags"]["memory"] == ("wmtm-per-agent" if wmtm else "recency-4")
    assert f["sensor_thresholds_sha256"] == (_sha(THR) if arm in ("D2", "R") else None)
    assert f["absolute_paths_outside_run"] == []
    meta_text = (out / "omega_run.json").read_text()
    meta = json.loads(meta_text)
    assert meta["arm"] == arm and meta["total_rounds"] == 3
    assert not ABS.findall(meta_text), ABS.findall(meta_text)
    assert not ABS.findall(json.dumps(f["provider_flags"]))
    recs = [json.loads(x) for x in (out / "transcript.jsonl").read_text().splitlines()]
    assert {x["arm"] for x in recs} == {arm} and max(x["round"] for x in recs) == 3
    gate = json.loads((out / "gate.json").read_text())
    assert gate["status"] == "ok" and gate["rounds_done"] == 3
    if arm in ("D", "D2", "R"):
        assert any(x.get("move") for x in recs)
    if arm == "R":
        assert meta["memory_flags"]["drive_config"]["store_dir"] == "armr/v2"
        if wmtm:
            assert meta["memory_flags"]["state_dirs"] and all(not v.startswith("/")
                                                               for v in meta["memory_flags"]["state_dirs"].values())
        assert {x["chosen_by"] for x in json.loads("[" + ",".join(
            (out / "controller_log.jsonl").read_text().splitlines()) + "]") if x["event"] == "move" and x["move"]} \
            == {"uniform"}
    if arm == "P":
        assert meta["packer"] == "diversity"
    if arm in ("B", "P", "C", "D", "D2", "R"):
        assert meta["prompt_suffix"]                      # B's prompt for every S2 arm


# ── Useless-if 1: the CLI run equals the arm built by its own module ──
def _module_run(arm, out, core="reference", memory="recency"):
    """The arm as its own module builds it (s1_mock.module_run, not through s1_run), in a fresh interpreter."""
    e = dict(os.environ, PYTHONPATH=str(ROOT))
    return subprocess.run([sys.executable, str(ROOT / "tests" / "s1_mock.py"), "module", arm, str(out), core, memory],
                          cwd=str(ROOT), env=e, capture_output=True, text=True, timeout=900)


@pytest.mark.parametrize("arm", S2_ARMS)
def test_cli_run_equals_the_arms_own_module(tmp_path, arm):
    cli, mod = tmp_path / "cli" / f"{arm}_run", tmp_path / "mod" / f"{arm}_run"    # same run_id
    r = _cli(cli, arm)
    assert r.returncode == 0, r.stderr[-4000:]
    m = _module_run(arm, mod)
    assert m.returncode == 0, m.stderr[-4000:]
    files = ["transcript.jsonl", "transcript.txt"] + [p for p in s1_mock.CONTROLLER_LOGS if (cli / p).exists()]
    if arm in ("D2", "R"):
        assert len(files) == 3
    for name in files:
        if name.endswith("controller_log.jsonl"):     # D2's log carries wall-clock decide_s; nothing else differs
            strip = lambda p: [{k: v for k, v in json.loads(x).items() if k not in s1_mock.TIMING_KEYS}  # noqa: E731
                               for x in p.read_text().splitlines()]
            assert strip(cli / name) == strip(mod / name), name
        else:
            assert (cli / name).read_bytes() == (mod / name).read_bytes(), name
    assert s1_mock.run_digest(cli) == s1_mock.run_digest(mod)
    mc, mm = (json.loads((d / "omega_run.json").read_text()) for d in (cli, mod))
    for k in ("arm", "seed", "topic", "packer", "prompt_suffix", "memory_provider", "move_hook"):
        assert mc[k] == mm[k], k


# ── Useless-if 2: R's kind choice through the CLI sees only the admissible kinds and its rng ──
def test_r_kind_choice_blind_in_a_cli_run(tmp_path, monkeypatch):
    from omega_harness import drive_hook as H
    seen = []
    real = H.choose_kind_uniform

    def spy(*args, **kw):
        seen.append((args, kw))
        return real(*args, **kw)
    monkeypatch.setattr(H, "choose_kind_uniform", spy)
    out = tmp_path / "R_run"
    rc = s1_run.main(["--mock", "reference", "--arm", "R", "--seed", "7", "--rounds", "3", "--out", str(out),
                      "--topic", TOPIC])
    assert rc == 0
    assert seen and all(len(a) == 2 and not kw and isinstance(a[0], tuple) and isinstance(a[1], random.Random)
                        and set(a[0]) <= set(D.KINDS) for a, kw in seen)
    log = [json.loads(x) for x in (out / "controller_log.jsonl").read_text().splitlines()]
    assert any(x["event"] == "sensor" for x in log)                      # the sensors ran, the chooser never saw them


# ── reproducibility of the R mock across hosts / hash seeds ──
def test_stable_filler_ignores_wmtm_clock_context():
    import fake_openai
    texts = [("You are AAAAA. ...\nContext:\n[WMTM Active Working Memory (1 items, showing top 1, cycle 1)]\n"
              f"  [recalled from=ep-note-20261217T0931{s}Z age=0m rel=1.00] [round 1] BBBBB: I propose X.\n"
              "Describe what you do next.") for s in ("50", "10")]
    replies = {}
    for key in ("stable", "prompt"):
        for i, t in enumerate(texts):
            cue = G.CueChat(fake_openai.FakeChat(), key=key)
            replies[key, i] = cue.create("gpt-4o-mini", [{"role": "user", "content": t}]).choices[0].message.content
    assert replies["stable", 0] == replies["stable", 1]
    with pytest.raises(ValueError):
        G.CueChat(fake_openai.FakeChat(), key="salted")


@pytest.mark.skipif(not V2_OK, reason="GoalChainer v2 runtime not on this host")
def test_r_mock_first_20_rounds_same_digest_under_two_hash_seeds(tmp_path):
    digests = []
    for hs in ("0", "1"):
        out = tmp_path / f"hs{hs}" / "run"
        r = _cli(out, "R", rounds=20, core="v2_native", env={"PYTHONHASHSEED": hs})
        assert r.returncode == 0, r.stderr[-4000:]
        digests.append(s1_mock.run_digest(out))
    assert digests[0] == digests[1], digests
    # the committed 200-round R mock (results/arm_cli/r_mock_200_seed7) starts with the same 20 rounds
    committed = ROOT / "results" / "arm_cli" / "r_mock_200_seed7" / "run"
    if committed.exists():
        assert s1_mock.run_digest(committed, rounds=20)["digest"] == s1_mock.run_digest(out, rounds=20)["digest"]
