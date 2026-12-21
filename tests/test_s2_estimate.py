"""s2_estimate: pricing math and DS->OA calibration (no API calls)."""
import json
from tools.estimate import s2_estimate as e


def test_usd_prices():
    assert abs(e.usd({"gpt-4o-mini": [1_000_000, 1_000_000]}) - 0.75) < 1e-9
    assert abs(e.usd({"text-embedding-3-large": [1_000_000, 0]}) - 0.13) < 1e-9


def test_ratio_scales_dev_tokens(tmp_path):
    ds = tmp_path / "B_s0"; ds.mkdir()
    (ds / "chat_stats.json").write_text(json.dumps({"prompt_tokens": 100, "completion_tokens": 10}))
    s1 = {"B": [{"tokens": {"gpt-4o-mini": [250, 20]}}]}
    rp, rc, nds, noa = e.ds_oa_ratio(s1, str(tmp_path / "B_s*/chat_stats.json"))
    assert (rp, rc, nds, noa) == (2.5, 2.0, 1, 1)


def test_hand_booked_and_dupes_skipped(tmp_path):
    p = tmp_path / "l.json"
    r = {"run": "B_s0", "usd": 1.0, "utc": "x", "tokens": {}}
    p.write_text(json.dumps({"runs": [r, r, dict(r, run="P_s0", hand_booked=True), dict(r, run="score_all")]}))
    by = e.s1_costs([str(p)])
    assert list(by) == ["B"] and len(by["B"]) == 1
