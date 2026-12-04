"""Acceptance 2: a forced embedding failure aborts the run (vendored code would continue
silently with zero vectors and no memory)."""
import os
import random

import pytest

import fake_openai
from omega_harness.guard import EmbeddingFailure, check_vector


def _run(tmp, **fake):
    from simulation import llm_clients, runner
    from omega_harness import patch
    from omega_harness.config import RunConfig
    fake_openai.install(llm_clients, **fake)
    old = os.getcwd(); os.chdir(tmp)
    try:
        random.seed(1)
        patch.install(RunConfig(arm="A0", seed=1, total_rounds=3))
        runner.main()
    finally:
        patch.uninstall(); os.chdir(old)


def test_vendored_failure_is_silent(tmp_path):
    """Documents the defect: unpatched, a failing embedder still completes the run."""
    from simulation import llm_clients, runner
    fake_openai.install(llm_clients, fail=True)
    old = os.getcwd(); os.chdir(tmp_path); saved = runner.TOTAL_ROUND
    try:
        random.seed(1); runner.TOTAL_ROUND = 3
        with pytest.warns(UserWarning, match="Embedding failed"):
            runner.main()
    finally:
        runner.TOTAL_ROUND = saved; os.chdir(old)
    assert (tmp_path / "transcript.txt").exists()


def test_forced_failure_aborts_run(tmp_path):
    with pytest.raises(EmbeddingFailure, match="forced embedding failure"):
        _run(tmp_path, fail=True)


def test_zero_vector_aborts_run(tmp_path):
    with pytest.raises(EmbeddingFailure, match="all-zero"):
        _run(tmp_path, zero=True)


def test_check_vector():
    with pytest.raises(EmbeddingFailure):
        check_vector([])
    with pytest.raises(EmbeddingFailure):
        check_vector([0.0, 0.0])
    with pytest.raises(EmbeddingFailure):
        check_vector([float("nan"), 1.0])
    assert check_vector([0.0, 1.0]) == [0.0, 1.0]


def test_check_vector_accepts_numpy_and_normalizes():
    """Review 1 finding 4: a local embedder returning numpy is validated, not rejected."""
    import numpy as np
    import pytest
    from omega_harness.guard import EmbeddingFailure, check_vector
    out = check_vector(np.array([0.1, -0.2, 0.3], dtype=np.float32))
    assert isinstance(out, list) and all(isinstance(x, float) for x in out) and len(out) == 3
    for bad in (np.zeros(4), np.array([]), np.array([np.nan, 1.0]), None, np.ones((2, 2))):
        with pytest.raises(EmbeddingFailure):
            check_vector(bad)
