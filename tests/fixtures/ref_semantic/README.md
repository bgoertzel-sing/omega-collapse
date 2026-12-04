# Reference outputs of the paper's semantic metric scripts

`paper_out/` was produced by running, UNCHANGED, `metrics/compute_within_run_semantic_similarity.py` and
`metrics/compute_cross_run_semantic_similarity.py` from github.com/TeerryKkkk/semantic-collapse-replication
(codeload HEAD tarball fetched 2026-12-04) on `synth/*.txt` (tools/ref_diff/make_synth.py, 200 rounds, 3 runs),
with the stub `openai` package in tools/ref_diff/stub (offline fake embeddings, omega_collapse/metrics/fake_embed.py).
Environment: Python 3.10, numpy 2.2.6, pandas 2.3.3. Command: tools/ref_diff/run_ref_semantic.sh.
tests/test_semantic.py requires our port to reproduce these CSV files byte for byte.
