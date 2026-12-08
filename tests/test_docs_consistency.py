"""S1 fix 2e: docs must state the judge's real max_tokens default (read from the code, not hard-coded)."""
import inspect
import os
import re

from omega_collapse.eval import judge_runs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_judge_repeatability_doc_states_real_default():
    default = inspect.signature(judge_runs.openai_compatible_llm).parameters["max_tokens"].default
    src = inspect.getsource(judge_runs)
    cli = int(re.search(r'"--max-tokens", type=int, default=(\d+)', src).group(1))
    assert default == cli
    doc = open(os.path.join(ROOT, "tools", "live_check", "JUDGE_REPEATABILITY.md")).read()
    stated = [int(n) for n in re.findall(r"(\d+) (?:is the )?default", doc)]
    assert stated, "doc should state the default"
    assert all(n == default for n in stated), (stated, default)
