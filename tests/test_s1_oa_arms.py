"""s1_oa (paid OpenAI driver) builds every arm through omega_harness.arms, as s1_run does (cos answer 2026-12-20):
C/R/D2 get their memory provider / move hook (not plain B), the metered llm_factory reaches the lazy hook, and an
unknown arm is refused before the key file is read. No network: nothing is built past the lazy constructors."""
import os
import types
import pytest
from omega_harness import arms

TOPIC = "How do migratory birds find their way?"


def _args(arm, factory):
    return types.SimpleNamespace(arm=arm, seed=0, topic=TOPIC, model="gpt-4o-mini", mock=None, llm_factory=factory)


def _kw(out):
    return dict(seed=0, total_rounds=2, out_dir=str(out))


@pytest.mark.parametrize("arm", ["B", "P", "C", "R", "D2"])
def test_arm_gets_its_provider_and_hook(arm, tmp_path):
    factory = lambda model: None   # noqa: E731  (identity checked, never called)
    cfg, lazy, builder = arms.build(arm, _args(arm, factory), str(tmp_path), _kw(tmp_path))
    mp, hook = getattr(cfg, "memory_provider", None), getattr(cfg, "move_hook", None)
    if arm in ("B", "P"):
        assert lazy is None and mp is None and hook is None
    else:
        assert lazy is not None and mp is lazy, f"{arm} would run as plain B"
        if arm in ("R", "D2"):
            assert hook is lazy
            assert lazy.llm_factory is factory, f"{arm}: metered llm_factory not passed on"
        else:                                # C: WMTM memory only, no LLM of its own
            assert not hasattr(lazy, "llm_factory")
    assert builder == arms.ARMS[arm][0]


def test_no_factory_keeps_s1_run_default(tmp_path):
    cfg, lazy, _ = arms.build("D2", _args("D2", None), str(tmp_path), _kw(tmp_path))
    assert lazy.llm_factory is None          # s1_run: the hook's default HiveChatLLM, unchanged


def test_arms_import_sets_no_key():
    import subprocess, sys
    env = {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}
    r = subprocess.run([sys.executable, "-c", "import os, omega_harness.arms; print('OPENAI_API_KEY' in os.environ)"],
                       capture_output=True, text=True, env=env, cwd=os.path.dirname(os.path.dirname(__file__)))
    assert r.stdout.strip() == "False", r.stderr


def test_unknown_arm_refused_before_key_read(tmp_path):
    from omega_harness import s1_oa
    with pytest.raises(SystemExit, match="unknown arm"):
        s1_oa.main(["--arm", "Z", "--seed", "0", "--out", str(tmp_path / "o"), "--key-file", str(tmp_path / "missing"),
                    "--ledger", str(tmp_path / "l.json")])
    assert not (tmp_path / "o").exists()
