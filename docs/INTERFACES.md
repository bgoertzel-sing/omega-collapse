# omega-collapse harness interfaces (S0a; shared with S0b / S0c)

The vendored scaffold (`vendor/semantic-collapse-replication`, MIT, sha 39f2c712a0808b2a13912705eb4c4a279b74ac25)
is never edited. `omega_harness.patch.install(cfg)` swaps in hooks at runtime; `uninstall()` restores
every original function (tests/test_noop.py checks identity).

## RunConfig (omega_harness/config.py)
| field | type | meaning |
|---|---|---|
| arm | str | A0 / A / B / P / C / D |
| seed | int | python `random` seed (agent names, order, shuffles) |
| topic | str or None | run seed topic, injected into each main-turn system prompt; None for A0 |
| prompt_suffix | str | appended to the main-turn system prompt (B, P, C, D: Ben goal sentence + diversified prompt) |
| packer | "standard" or "diversity" | memory packer; "diversity" = arm P (SI 2.5), omega_harness/diversity_pack.py |
| memory_provider | callable(agent_name) -> MemoryStore-like, or None | replaces simulation.memory.MemoryStore (S0b WMTM). It must provide `add(round, type, content, ...)` and `query(...)` with the vendored signatures |
| move_hook | callable(agent, round, messages) -> messages, or None | called before every main-turn generation, with the exact chat messages about to be sent; returns them, possibly modified (S0b controller) |
| total_rounds | int or None | None = vendored TOTAL_ROUND (200) |
| out_dir | str | per-run directory; the scaffold writes transcript.txt, <NAME>_log.txt, rag_database/ there |

`arm_config(arm, seed=, topic=, **kw)` gives the presets. C and D get only the B prompt; S0b passes memory_provider/move_hook.

## Outputs per run (out_dir)
- `transcript.txt`: the paper's format, unchanged (`===== Round N order: ...`, `[Round N] NAME: ...`)
- `omega_run.json`: arm, seed, topic, packer, suffix, rounds, hook names, vendored sha
- `rag_database/`: the vendored chroma store (relative to out_dir)

## Guarantees
- With hooks off (A0 defaults), the transcript and every LLM request are byte-identical to the unpatched vendored code (tests/test_noop.py).
- An embedding error, or an empty, non-finite or all-zero embedding, raises `omega_harness.guard.EmbeddingFailure` and aborts the run (tests/test_guard.py). The vendored code would continue silently with zero vectors.
- No API key is ever written: it is read from OPENAI_API_KEY or `--key-file`.

## CLI
`python -m omega_harness.run --arm A0 --seed 1 --rounds 200 --out runs/a0_s1 [--topic "..."] [--key-file F]`

## Running the tests
`env -u PYTHONPATH TMPDIR=/tmp ../venv/bin/python -m pytest -q --basetemp=/tmp/oc_bt tests/`
Keep basetemp on local or tmpfs storage. On the /hive network mount each sqlite commit takes about 0.6 s, (measured: 5 commits in 3.1 s), which is the probable cause of the chromadb "disk I/O error" seen earlier. On /tmp: 19 passed in 4.9 s.

## Models and embedder (for the DeepSeek pilot, a later task)
RunConfig.agent_models=(A,B,C), RunConfig.referee_model, and RunConfig.embed_fn (text -> list[float], wrapped by the zero-embedding guard). On the CLI: --agent-models a,b,c --referee-model m --embedder module:function. Model ids are routed by prefix, as in the vendored llm_clients (gpt*, deepseek*, ...). uninstall() restores the vendored values; tests/test_model_config.py checks this.

## A0 gate
`OPENAI_API_KEY=... sh scripts/run_a0.sh` (or `--key-file PATH`) runs 3 seeds x 200 rounds and then the vendored within-run similarity metric. It refuses to start without a key.
