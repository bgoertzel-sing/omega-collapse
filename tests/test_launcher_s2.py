"""S2 launcher pre-flight refusals: missing topic file, manifest mismatch, missing cap; 5-arm plan + machine split."""
import json

import pytest

from tools.launcher import launcher as L


def _topic(tmp_path, text="How do migratory birds find their way?\n"):
    p = tmp_path / "topic.txt"; p.write_text(text); return str(p)


def _manifest(tmp_path, sha):
    p = tmp_path / "m.json"; p.write_text(json.dumps({"manifest_sha": sha})); return str(p)


def _argv(tmp_path, **kw):
    a = {"--out-root": str(tmp_path / "out"), "--cap-total": "10", "--cap-run": "1",
         "--topic-file": _topic(tmp_path), "--manifest": _manifest(tmp_path, "x")}
    a.update(kw)
    return [t for k, v in a.items() if v is not None for t in (k, v)]


def test_refuses_missing_topic_file(tmp_path):
    with pytest.raises(L.Refuse, match="topic file missing"):
        L.main(_argv(tmp_path, **{"--topic-file": str(tmp_path / "nope.txt")}))
    assert not (tmp_path / "out").exists()


def test_topic_list_format(tmp_path):
    assert L.read_topics(_topic(tmp_path, "# S2 topics\na\n\n  b  \n")) == ["a", "b"]
    with pytest.raises(L.Refuse, match="no topic line"):
        L.read_topics(_topic(tmp_path, "# only a comment\n"))
    with pytest.raises(L.Refuse, match="repeats a topic"):
        L.read_topics(_topic(tmp_path, "a\na\n"))


def test_plan_topics_x_seeds_x_arms():
    j = L.plan_jobs(["t0", "t1", "t2"], [0, 1, 2], list(L.ARMS5), 200, 1.5, "all")
    assert len(j) == 45 and len({x["name"] for x in j}) == 45
    assert {x["topic"] for x in j if x["name"].startswith("D2_t1_")} == {"t1"}
    one = L.plan_jobs(["t"], [0], ["B"], 20, 1.0, "all")
    assert one[0]["name"] == "B_s0"


def test_refuses_manifest_mismatch(tmp_path):
    with pytest.raises(L.Refuse, match="manifest mismatch"):
        L.main(_argv(tmp_path, **{"--manifest": _manifest(tmp_path, "0" * 64)}))
    assert not (tmp_path / "out").exists()


def test_refuses_missing_manifest(tmp_path):
    with pytest.raises(L.Refuse, match="manifest file missing"):
        L.check_manifest(str(tmp_path / "none.json"))


def test_manifest_match_passes(tmp_path):
    fake = lambda: {"manifest_sha": "abc", "start_commit": "c0"}
    assert L.check_manifest(_manifest(tmp_path, "abc"), build=fake) == ("abc", "c0")


def test_refuses_missing_cap_run(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "check_manifest", lambda p: ("abc", "c0"))
    with pytest.raises(L.Refuse, match="per-run USD cap"):
        L.main(_argv(tmp_path, **{"--cap-run": None}))
    with pytest.raises(L.Refuse, match="per-run USD cap"):
        L.plan_jobs("t", [0], ["B"], 20, 0, "all")


def test_refuses_missing_cap_total(tmp_path):
    with pytest.raises(SystemExit):
        L.main(_argv(tmp_path, **{"--cap-total": None}))


def test_refuses_unknown_arm():
    with pytest.raises(L.Refuse, match="unknown arms"):
        L.plan_jobs("t", [0], ["B", "A0"], 20, 1.0, "all")


def test_plan_five_arms_and_split():
    allj = L.plan_jobs("t", [0, 1], list(L.ARMS5), 200, 1.5, "all")
    assert sorted(j["name"] for j in allj) == sorted(f"{a}_s{s}" for a in L.ARMS5 for s in (0, 1))
    assert all(j["topic"] == "t" and j["budget_usd"] == 1.5 and j["driver"] == "s1_oa" for j in allj)
    vm3 = L.plan_jobs("t", [0, 1], list(L.ARMS5), 200, 1.5, "vm3")
    tron = L.plan_jobs("t", [0, 1], list(L.ARMS5), 200, 1.5, "tron")
    assert {j["arm"] for j in tron} == {"D2"} and "D2" not in {j["arm"] for j in vm3}
    assert len(vm3) + len(tron) == len(allj)


def test_mock_plan_needs_no_cap():
    j = L.plan_jobs("t", [0], ["B"], 20, None, "all", driver="s1_run", mock="m")
    assert j[0]["mock"] == "m" and not L.is_paid(j[0])
    with pytest.raises(L.Refuse, match="per-run USD cap"):     # s1_oa mock still needs a cap (Meter)
        L.plan_jobs("t", [0], ["B"], 20, None, "all", mock="m")


def test_own_cgroup_uses_service_cgroup(tmp_path, monkeypatch):
    monkeypatch.delenv("LAUNCHER_CGROUP", raising=False)
    svc = tmp_path / "system.slice" / "x.service"; svc.mkdir(parents=True)
    (svc / "memory.events").write_text("oom_kill 0\n")
    proc = tmp_path / "cg"; proc.write_text("0::/system.slice/x.service\n")
    assert L.own_cgroup(str(proc), str(tmp_path)) == str(svc)
    proc.write_text("0::/elsewhere\n")
    assert L.own_cgroup(str(proc), str(tmp_path)) == str(tmp_path)
