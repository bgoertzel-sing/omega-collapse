# S0a harness: how sections 1-3 reach the vendored scaffold (S0a, ProtomegaTron, 2026-12-04)
Sections 1-3 of docs/INTERFACES.md are the shared contract; S0a changed no signature. Code: omega_harness/shared.py,
test: tests/test_shared_contract.py (a provider and hook written only to s2/s3 run end to end, offline).

RunConfig (omega_harness/config.py) fields used by S0b/S0c:
| field | meaning |
|---|---|
| arm, seed, topic | arm id; python `random` seed; run seed topic (None for A0) |
| prompt_suffix | B, P, C, D: Ben's goal sentence + paper prompt "B. Diversified" (SI Table S6) |
| packer | "standard" (paper) or "diversity" (arm P, SI 2.5, omega_harness/diversity_pack.py) |
| memory_provider | s2 MemoryProvider object (observe/context_for/run_flags) |
| move_hook | s3 MoveHook object (after_utterance/choose_move/check) |
| write_jsonl | default True: s1 transcript.jsonl next to the paper-format transcript.txt |
| agent_models, referee_model, embed_fn | model ids (A,B,C) and referee; embedder text -> 1-D vector (list or numpy) |
| total_rounds, out_dir | None = vendored 200; per-run directory |
| memory_store_factory | LOW LEVEL, normally unused: agent_name -> replacement for the vendored MemoryStore (see below) |
| message_hook | LOW LEVEL: (FreeAgent, round, messages) -> messages, main turn, just before generation |

Call order per utterance (wrapping vendored FreeAgent.decide_next / decide_reaction; vendored files untouched):
- main turn: `mv = move_hook.choose_move(agent, round)`; `ctx = memory_provider.context_for(agent, mv.task if mv else last utterance text, or the topic)`.
  The system prompt (vendored text + topic line + prompt_suffix) gets a `Context:` block with ctx and `mv.context_items`.
  If mv is set, the final user turn becomes `mv.task` (only `Move.model_visible()` reaches the model); otherwise it stays the vendored `Describe what you do next.`.
  After the draft, `move_hook.check(agent, draft)` runs; if it returns a Move, ONE redo with that move, and only the final text is logged.
- reaction turns: vendored prompt + topic/suffix. No move, no context_for.
- after every utterance (main and reaction): the s1 record is appended to transcript.jsonl (`move` = the final Move's to_dict() or null), then `observe(a, record)` for every agent a, then `after_utterance(record)`.
- hide_current_round: satisfied by construction. Vendored main-turn prompts read only rounds <= round-1 (agents.py short window and prev_dialog, RAG cutoff), so others' current-round turns never reach a main turn.
- Topic/suffix go to BOTH main and reaction system prompts.

Vendored MemoryStore surface (only for memory_store_factory, simulation/memory.py): `add(record: dict)` with keys round/type/content;
`search_top_m(q_embedding, *, cur_round, n_results, where_extra=None, include_content=True, mode="normal") -> list[dict]`;
`bump_used_count(ids)`; `get_recent_by_round(round, limit)`; `get_recent_by_token(...)`; attribute `txt_path`.
Arm P's embedding lookup also reads the store's `_col` (chromadb collection). A WMTM provider should use memory_provider, not this.

Outputs per run: transcript.txt (paper format, unchanged; read by the vendored metric), transcript.jsonl (s1),
<NAME>_log.txt, rag_database/, omega_run.json (arm, seed, topic, packer, suffix, models, provider/hook class names, run_flags(), vendored sha).

Guarantees: with A0 defaults, transcript.txt and every LLM request are byte-identical to the unpatched scaffold (tests/test_noop.py; transcript.jsonl writing does not change them, tests/test_shared_contract.py).
An embedding error or an empty/non-finite/all-zero vector raises omega_harness.guard.EmbeddingFailure and aborts the run (tests/test_guard.py).
Operator note: this includes an empty LLM reply (embedding "" is rejected by OpenAI), so one empty reply aborts a whole run. There is no resume path; rerun the seed.

Setup and tests: `python3 -m venv venv && venv/bin/pip install -r requirements.txt`, then
`env -u PYTHONPATH TMPDIR=/tmp venv/bin/python -m pytest -q --basetemp=/dev/shm/oc_bt tests/`. Keep basetemp and run dirs on tmpfs:
on network or disk mounts each chromadb add takes about 0.6-0.8 s and the suite can take more than 10 min. tests/test_wmtm_memory.py needs the pinned WMTM checkout (docs/PINS.md).

A0 gate: `OPENAI_API_KEY=... sh scripts/run_a0.sh` or `sh scripts/run_a0.sh --key-file PATH` (the key is exported to every step, including the vendored metric). Interpreter: `.venv/bin/python` (the repo venv: `sh scripts/setup_bge_venv.sh` then `.venv/bin/pip install -r requirements.txt`), or `PY=/path/to/python`.
It runs 3 seeds x 200 rounds of gpt-4o-mini, then the vendored within-run similarity metric. It refuses (exit 2) without a key or without pandas/matplotlib/scikit-learn.
Compare runs/a0_s*/metrics/*.csv with SI 2.7 / ED1.
