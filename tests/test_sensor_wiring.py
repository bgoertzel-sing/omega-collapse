"""D2 and R runs use the calibrated sensors (order t-2026-12-17-omega-collapse-sensor-wiring).

A1: make_sensors builds NeedSensors with the params of the committed thresholds file (every key of its "params"; an
unknown key is an error; a missing one keeps the default and is logged); run metadata names the file's sha256 and the
params. A test here fails if the default SensorParams are used while a thresholds file is present.
Do 2: real runs embed with the calibration's model and revision; mocks keep hash embeddings and say so.
A2: arm R (drive_hook.DriveHook via dthin.LazyR) wires the same sensors and logs the same sensor records as D2's
controller (drive_controller.DriveD2); R's kind choice stays blind to them.
Offline: no LLM, no network (the real-embedder tests load the local bge-small files only).
"""
import dataclasses
import hashlib
import json
import logging
import os
import random

import numpy as np
import pytest

import dthin_golden as G
from omega_collapse.memgoal import drive_controller as DC
from omega_collapse.memgoal.agenda import Agenda
from omega_collapse.memgoal.embed import BgeEmbedder, HashEmbedder
from omega_collapse.memgoal.extractor import AgendaExtractor, MockLLM
from omega_collapse.memgoal.sensors import NeedSensors, SensorParams
from omega_harness import drive as D
from omega_harness import drive_hook as H
from test_arm_r import Mem, _drive, _utts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THR = os.path.join(ROOT, "results", "sensor_calib", "thresholds.json")
TOPIC = "How do migratory birds find their way?"
WMTM = os.environ.get("WMTM_PATH") or "/home/openclaw/research-agent/projects/omegaclaw/d2/deps/wmtm"
FIELDS = [f.name for f in dataclasses.fields(SensorParams)]


def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _file_params(path=THR):
    """SensorParams from the file, built independently of the code under test."""
    raw = json.load(open(path))["params"]
    d = SensorParams()
    return SensorParams(**{k: tuple(v) if isinstance(getattr(d, k), tuple) else v for k, v in raw.items()})


def _write(tmp_path, mutate, name="thr.json"):
    cfg = json.load(open(THR))
    mutate(cfg)
    p = tmp_path / name
    p.write_text(json.dumps(cfg))
    return str(p)


# ── A1: params from the thresholds file ──

def test_sensor_params_are_the_files_params():
    p, ref = DC.sensor_params()
    raw = json.load(open(THR))["params"]
    assert p == _file_params()
    # stale since round 1 (defaults == file): the file-vs-default check is ref['defaulted'] below
    assert ref["sha256"] == _sha(THR) and ref["path"] == "results/sensor_calib/thresholds.json"
    assert ref["from_file"] == sorted(raw) and ref["defaulted"] == [k for k in FIELDS if k not in raw]
    for k, v in raw.items():
        assert ref["params"][k] == v
    assert set(ref["params"]) == set(FIELDS)


def test_unknown_param_is_an_error(tmp_path):
    path = _write(tmp_path, lambda c: c["params"].update(bogus_gain=1.0))
    with pytest.raises(ValueError, match="bogus_gain"):
        DC.sensor_params(path)


def test_missing_param_keeps_default_and_is_logged(tmp_path, caplog):
    path = _write(tmp_path, lambda c: c["params"].pop("echo_cos"))
    with caplog.at_level(logging.WARNING, logger=DC.__name__):
        p, ref = DC.sensor_params(path)
    assert p.echo_cos == SensorParams().echo_cos and ref["defaulted"] == ["echo_cos"]
    assert any("echo_cos" in r.getMessage() for r in caplog.records)
    assert p.coh_lo == json.load(open(path))["params"]["coh_lo"]          # the rest still from the file


def test_file_without_params_is_refused(tmp_path):
    path = _write(tmp_path, lambda c: c.pop("params"))
    with pytest.raises(ValueError, match="params"):
        DC.make_sensors(None, HashEmbedder().embed([TOPIC])[0], path)


def test_make_sensors_default_uses_the_files_params(tmp_path):
    """Fails if NeedSensors is built with SensorParams() while a thresholds file is present."""
    v = HashEmbedder().embed([TOPIC])[0]
    s = DC.make_sensors(None, v)
    assert isinstance(s, NeedSensors) and s.p == _file_params() and s.params_ref['defaulted'] == [k for k in FIELDS if k not in json.load(open(THR))['params']]
    assert s.params_ref["sha256"] == _sha(THR)
    path = _write(tmp_path, lambda c: c["params"].update(coh_lo=0.123, rate=[0.2, 0.2, 0.2, 0.2]))
    s2 = DC.make_sensors(None, v, path)
    assert s2.p.coh_lo == 0.123 and s2.p.rate == (0.2, 0.2, 0.2, 0.2) and s2.params_ref["sha256"] == _sha(path)


def test_make_sensors_needs_a_topic():
    with pytest.raises(ValueError, match="topic"):
        DC.make_sensors(None, None)


# ── Do 2: the calibration's embedder ──

def test_calibration_embedder_is_what_the_calibration_used():
    """tools/sensor_replay/embed_cache.py embeds with BgeEmbedder(); the thresholds file names no embedder today."""
    spec = DC.calibration_embedder()
    assert (spec["model"], spec["revision"]) == ("BAAI/bge-small-en-v1.5", BgeEmbedder.REVISION)
    emb = DC.calibration_bge()
    assert (emb.model_name, emb.revision) == (spec["model"], spec["revision"])
    assert DC.require_calibration_embedder(emb)["matches_calibration"] is True
    with pytest.raises(RuntimeError, match="not the calibration"):
        DC.require_calibration_embedder(HashEmbedder())
    with pytest.raises(RuntimeError):
        DC.require_calibration_embedder(BgeEmbedder(revision="0" * 40))
    ref = DC.embedder_ref(HashEmbedder())
    assert ref["matches_calibration"] is False and "hash" in ref["note"]


def test_thresholds_file_embedder_entry_wins(tmp_path):
    path = _write(tmp_path, lambda c: c.update(embedder={"model": "BAAI/bge-small-en-v1.5", "revision": "abc"}))
    spec = DC.calibration_embedder(path)
    assert spec["revision"] == "abc" and DC.calibration_bge(path).revision == "abc"


# ── A2: R wires the same sensors and logs the same records as D2 ──

def _push(path=None, emb=None):
    emb = emb or HashEmbedder()
    return DC.make_sensors(None, emb.embed([TOPIC])[0], path), emb


def _hook(arm, sensors, emb, seed=5, thresholds=None):
    return H.DriveHook(["a", "b", "c"], AgendaExtractor(MockLLM(), Agenda(), embedder=emb), memory=Mem(), arm=arm,
                       seed=seed, sensors=sensors, core=D.ReferenceCore(), thresholds=thresholds)


def _sensor_events(log):
    return [x for x in log if x["event"] in ("observe", "sensor")]


def test_r_logs_the_same_sensor_records_as_d2_controller():
    """The D2 controller (DriveD2) and arm R's hook (DriveHook, push mode) see the same utterances: they must log
    identical observe/sensor records and read identical levels at each decision."""
    emb = HashEmbedder()
    d2 = DC.DriveD2(["a", "b", "c"], emb, AgendaExtractor(MockLLM(), Agenda(), embedder=emb),
                    core_config={"core": "reference"}, topic=TOPIC, seed=5)
    assert isinstance(d2.sensors, NeedSensors) and d2.sensors.p == _file_params()
    for r in range(1, 7):
        for u in [u for u in _utts(6) if u["round"] == r]:
            d2.after_utterance(u)
        for a in "abc":
            d2.choose_move(a, r + 1)
    hr = _hook("R", *_push())
    _drive(hr, 6)
    ev_d2, ev_r = _sensor_events(d2.log), _sensor_events(hr.log)
    assert len(ev_d2) == 2 * len(_utts(6)) and ev_d2 == ev_r
    assert [x["agent"] for x in ev_r if x["event"] == "sensor"] == [u["speaker"] for u in _utts(6)]
    sens = [x for x in ev_r if x["event"] == "sensor"]
    assert all({"levels", "fired", "off_topic", "sat", "level_after", "thresholds_sha256"} <= set(x) for x in sens)
    assert {x["thresholds_sha256"] for x in sens} == {_sha(THR)}
    lv_d2 = [x["levels"] for x in d2.log if x["event"] == "move"]
    lv_r = [x["levels"] for x in hr.log if x["event"] == "move"]
    assert lv_d2 == lv_r and len(lv_r) == 18
    assert not [x for x in hr.log if x["event"] in H.FAIL_EVENTS]


def test_d2_hook_and_r_hook_log_identical_sensor_records():
    hd, hr = _hook("D2", *_push()), _hook("R", *_push())
    _drive(hd, 6)
    _drive(hr, 6)
    assert _sensor_events(hd.log) == _sensor_events(hr.log) and _sensor_events(hr.log)
    assert hr.sensors_ref()["params"]["sha256"] == _sha(THR) and hr.sensors_ref()["interface"] == "push"


def test_r_kind_choice_blind_to_calibrated_sensor_levels(monkeypatch, tmp_path):
    """Useless-if 2 with the real sensors: two R runs whose sensors run on different params (so their levels differ)
    draw the same kinds; the chooser gets only (admissible tuple, rng)."""
    seen = []
    real = H.choose_kind_uniform

    def spy(*args, **kw):
        seen.append((args, kw))
        return real(*args, **kw)
    monkeypatch.setattr(H, "choose_kind_uniform", spy)
    other = _write(tmp_path, lambda c: c["params"].update(rate=[0.4, 0.4, 0.4, 0.4], gain=[0.05, 0.05, 0.05, 0.05]))
    runs = []
    for path in (None, other):
        h = _hook("R", *_push(path))
        _drive(h, 6)
        runs.append([x for x in h.log if x["event"] == "move"])
    assert [x["levels"] for x in runs[0]] != [x["levels"] for x in runs[1]]      # the sensors did differ
    assert [x["kind"] for x in runs[0]] == [x["kind"] for x in runs[1]]
    assert seen and all(len(a) == 2 and not kw and isinstance(a[0], tuple) and isinstance(a[1], random.Random)
                        for a, kw in seen)


class _MeterMock(MockLLM):
    usage = {"prompt_tokens": 0, "completion_tokens": 0}


def test_lazy_r_default_wires_calibrated_sensors_end_to_end(tmp_path):
    """A real-shaped R run (vendored scaffold, mock LLM, reference core): dthin.LazyR with no sensors argument logs
    D2's sensor records, one per utterance, and its metadata names the params, the file sha256 and the mock embedder."""
    from simulation import llm_clients
    from omega_harness.dthin import LazyR, drive_arm_config
    from omega_harness.run import run
    G.install_cue_chat(llm_clients)
    out = tmp_path / "R_run"
    lazy = LazyR(out, "mock-model", llm_factory=lambda m: _MeterMock(), seed=3, embedder_factory=HashEmbedder,
                 memory_factory=lambda d, n: G.RecencyMemory(n), drive_config={"core": "reference"})
    cfg, lazy = drive_arm_config("R", seed=3, topic=TOPIC, total_rounds=4, out_dir=str(out), lazy=lazy)
    try:
        run(cfg)
        flags = lazy.run_flags()
    finally:
        lazy.close()
    assert lazy.topic == TOPIC and isinstance(lazy.hook.sensors, NeedSensors)
    assert lazy.hook.sensors.p == _file_params() and lazy.hook.sensors.params_ref["sha256"] == _sha(THR)
    log = [json.loads(x) for x in (out / "controller_log.jsonl").read_text().splitlines()]
    sens = [x for x in log if x["event"] == "sensor"]
    obs = [x for x in log if x["event"] == "observe"]
    assert sens and len(sens) == len(obs) == flags["sensor_observations"]
    assert [(x["turn"], x["agent"]) for x in sens] == [(x["turn"], x["speaker"]) for x in obs]
    assert all("off_topic" in x and set(x["levels"]) == set(D.NEEDS) for x in sens)
    assert not [x for x in log if x["event"] in H.FAIL_EVENTS]
    assert flags["sensors"] == "NeedSensors" and flags["sensor_interface"] == "push"
    assert flags["sensor_params"]["sha256"] == flags["sensor_thresholds"]["sha256"] == _sha(THR)
    assert flags["sensor_params"]["params"]["coh_lo"] == json.load(open(THR))["params"]["coh_lo"]
    assert flags["sensor_embedder"]["model"] == "hash-bow" and "hash" in flags["sensor_embedder"]["note"]
    meta = json.loads((out / "omega_run.json").read_text())
    assert meta["memory_flags"]["sensor_params"]["sha256"] == _sha(THR)


def test_lazy_r_without_topic_refuses(tmp_path, monkeypatch):
    from omega_harness import shared
    from omega_harness.dthin import LazyR
    monkeypatch.setitem(shared._STATE, "names", ["a", "b", "c"])
    lazy = LazyR(tmp_path, "m", llm_factory=lambda m: _MeterMock(), embedder_factory=HashEmbedder,
                 memory_factory=lambda d, n: G.RecencyMemory(n), drive_config={"core": "reference"})
    with pytest.raises(RuntimeError, match="topic"):
        lazy._build()


def _bge_ok():
    try:
        import sentence_transformers  # noqa: F401
        BgeEmbedder().embed(["probe"])
        return True
    except Exception:   # noqa: BLE001 - no local model files: skip, named in the suite output
        return False


@pytest.mark.parametrize("arm", ["R", "D2"])
def test_real_dthin_runs_embed_with_the_calibration_model(tmp_path, monkeypatch, arm):
    """Real path (no embedder_factory): the hook's embedder is the calibration's BgeEmbedder; the sensors' topic vector
    comes from it; the params are the file's."""
    if not _bge_ok():
        pytest.skip("local bge-small files not on this host")
    from omega_harness import shared
    from omega_harness.dthin import LazyD2, LazyR
    monkeypatch.setitem(shared._STATE, "names", ["a", "b", "c"])
    cls = {"R": LazyR, "D2": LazyD2}[arm]
    lazy = cls(tmp_path, "m", llm_factory=lambda m: _MeterMock(), memory_factory=lambda d, n: G.RecencyMemory(n),
               drive_config={"core": "reference"}, topic=TOPIC)
    lazy._build()
    try:
        spec = DC.calibration_embedder()
        assert isinstance(lazy.emb, BgeEmbedder) and (lazy.emb.model_name, lazy.emb.revision) == (
            spec["model"], spec["revision"])
        assert lazy.hook.emb is lazy.emb and lazy.hook.sensors.p == _file_params()
        assert np.allclose(lazy.hook.sensors.s.topic, lazy.emb.embed([TOPIC])[0], atol=1e-6)
        f = lazy.run_flags()
        assert f["sensor_embedder"]["matches_calibration"] is True and "note" not in f["sensor_embedder"]
    finally:
        lazy.close()


@pytest.mark.skipif(not os.path.isdir(WMTM), reason="pinned WMTM checkout not on this host")
def test_real_memgoal_lazyd2_embeds_with_the_calibration_model(tmp_path, monkeypatch):
    """s1_run's D2 (memgoal LazyD2) on the real path: calibration BgeEmbedder, calibrated NeedSensors."""
    if not _bge_ok():
        pytest.skip("local bge-small files not on this host")
    monkeypatch.setenv("WMTM_PATH", WMTM)
    from omega_harness import shared
    monkeypatch.setitem(shared._STATE, "names", ["a", "b", "c"])
    lazy = DC.LazyD2(tmp_path, "m", llm_factory=lambda m: _MeterMock(), core_config={"core": "reference"},
                     topic=TOPIC)
    lazy._build()
    try:
        spec = DC.calibration_embedder()
        assert (lazy.hook.emb.model_name, lazy.hook.emb.revision) == (spec["model"], spec["revision"])
        assert isinstance(lazy.hook.sensors, NeedSensors) and lazy.hook.sensors.p == _file_params()
        f = lazy.hook.run_flags()
        assert f["sensor_embedder"]["matches_calibration"] is True
        assert f["sensor_params"]["sha256"] == f["sensor_thresholds"]["sha256"] == _sha(THR)
    finally:
        lazy.close()


@pytest.mark.skipif(not os.path.isdir(WMTM), reason="pinned WMTM checkout not on this host")
def test_d2_mock_run_uses_the_files_params(tmp_path, monkeypatch):
    """mock_run (the 200-round mock's code path): calibrated params, metadata sha256 + params, mock embedder named;
    a different thresholds file changes the params and the sha256 the records carry."""
    monkeypatch.setenv("WMTM_PATH", WMTM)
    r = DC.mock_run(2, str(tmp_path / "a"), 3, core_config={"core": "reference"})
    assert r["hook"].sensors.p == _file_params() and r["hook"].sensors.params_ref["sha256"] == _sha(THR)
    f = json.loads((tmp_path / "a" / "flags.json").read_text())
    assert f["sensor_params"]["sha256"] == _sha(THR) and f["sensor_params"]["params"]["clo_hi"] == \
        json.load(open(THR))["params"]["clo_hi"]
    assert f["sensor_embedder"]["model"] == "hash-bow" and f["sensor_embedder"]["matches_calibration"] is False
    path = _write(tmp_path, lambda c: c["params"].update(clo_hi=7.0))
    r2 = DC.mock_run(2, str(tmp_path / "b"), 3, core_config={"core": "reference"}, thresholds=path)
    assert r2["hook"].sensors.p.clo_hi == 7.0
    assert {x["thresholds_sha256"] for x in r2["hook"].log if x["event"] == "sensor"} == {_sha(path)}
