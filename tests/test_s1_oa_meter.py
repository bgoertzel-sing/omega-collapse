import types
import pytest
from omega_harness.s1_oa import Meter, SpendCapReached


class _R:
    def create(self, **kw):
        u = types.SimpleNamespace(prompt_tokens=1_000_000, completion_tokens=1_000_000)
        return types.SimpleNamespace(usage=u)


def test_cap_within_and_across_runs(tmp_path):
    L = str(tmp_path / "ledger.json")
    m = Meter(L, 1.0, 0.1); r = _R(); m.wrap(r, "chat")
    r.create(model="gpt-4o-mini"); assert abs(m.usd - 0.75) < 1e-9
    r.create(model="gpt-4o-mini")            # check is before the call: 0.75 < 0.9
    with pytest.raises(SpendCapReached):
        r.create(model="gpt-4o-mini")
    assert m.commit("t1") == 1.5
    with pytest.raises(SpendCapReached):
        Meter(L, 1.0, 0.1).check()


def test_unpriced_model_refused(tmp_path):
    m = Meter(str(tmp_path / "l.json"), 40, 2); r = _R(); m.wrap(r, "chat")
    with pytest.raises(SpendCapReached):
        r.create(model="gpt-4o")


def test_flags_json_records_bounded_stimulus(tmp_path):
    """Review 3 finding 2: the OpenAI run's flags.json must carry WMTM bounded_stimulus (from LazyD after build)."""
    from omega_harness.s1_oa import memory_flags_for
    from omega_harness.dthin import LazyD
    from omega_collapse.memgoal.wmtm_memory import WMTMMemory
    from omega_collapse.memgoal.embed import HashEmbedder
    assert memory_flags_for(None)["bounded_stimulus"] is None
    lazy = LazyD(tmp_path, "gpt-4o-mini")
    lazy.mem = WMTMMemory(tmp_path / "dthin", ["a", "b"], embedder=HashEmbedder())
    try:
        f = memory_flags_for(lazy)
        assert f["bounded_stimulus"] is True and f["composite_eviction"] is False
        assert f["provider_flags"]["wmtm_effective"]["a"] == {"bounded_stimulus": True, "composite_eviction": False,
                                                             "wm_turnover": False}
    finally:
        lazy.mem.close()
