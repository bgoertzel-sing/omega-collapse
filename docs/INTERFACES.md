# Interfaces between S0a (harness), S0b (memory + goal controller) and S0c (metrics + judge)

First writer: S0b (protomega2), 2026-12-04. Others extend; change a signature only with a note here.
All code is Python 3.11. Paths are relative to the repo root.

## 1. Transcript record (written by the harness, read by everyone)
One JSON object per utterance, `runs/<run_id>/transcript.jsonl`:
```
{"run_id": str, "arm": "A0|A|B|P|C|D|...", "round": int (1-based), "turn": int (global, 0-based),
 "speaker": str (agent name), "text": str, "move": dict | null (D only: the chosen Move.to_dict())}
```
`turn_id` across runs = `f"{run_id}:{turn}"`. Inside one run the agenda atoms use the run-local `"T{turn}"`
(docs/S0b.md). A record may also carry `"redo_of": {"draft", "move"} | null` (D: the discarded first draft).

## 2. Memory provider hook (S0a calls, S0b/P implement)
```python
class MemoryProvider(Protocol):
    def observe(self, agent: str, utt: dict) -> None      # every utterance, for every agent (utt = transcript record)
    def context_for(self, agent: str, prompt: str, hide_round: int | None = None) -> str | None
                                                          # before agent's turn; text placed in the context slot
    def run_flags(self) -> dict                           # recorded in runs/<run_id>/flags.json
```
- Arm A/B: the paper's RAG provider. Arm P: packing provider. Arm C/D: `omega_collapse.memgoal.wmtm_memory.WMTMMemory`
  (one isolated WMTM state dir per agent: `runs/<run_id>/agents/<agent>/wmtm/`).

## 3. Pre-generation move hook (S0a calls, S0b implements; arms D, G, D1)
```python
class MoveHook(Protocol):
    def after_utterance(self, utt: dict) -> None           # extract atoms, update scores/agenda/bandit
    def choose_move(self, agent: str, round: int) -> Move | None   # None = no goal policy (arms A..C)
    def check(self, agent: str, draft: str) -> Move | None  # step 5: next-ranked move for ONE redo, else None
```
`Move` (`omega_collapse.memgoal.moves`): `kind`, `target_ids`, `task` (the literal user-turn task, e.g. "Develop P7: ..."),
`context_items` (atom/memory texts placed in the context slot), `scores`. The harness builds the prompt with ONE template
for every arm: system prompt (arm's prompt, identical for B/P/C/D) + context slot + user turn. For D the context slot =
memory context + `move.context_items`, and the user turn = `move.task`; for C the user turn is the harness default.
No other field of a Move may reach the model (`Move.model_visible()` returns exactly task + context_items).
If `move.hide_current_round` is true (collapse mode, scoping s2 step 4), the harness leaves other agents'
current-round turns out of that agent's transcript tail AND calls `context_for(agent, query, hide_round=round)`, so
memory recall cannot carry them either (`WMTMMemory` queues others' turns and writes round-r turns to an agent's store
only after that agent's own round-r turn is observed; tests `TestCollapseHold`, `test_collapse_mode_memory_recall_*`). For D the memory query is the move's task.
Reference wiring: `omega_collapse/memgoal/smoke.py` (`build_prompt`, `run`).

## 4. Embeddings and LLM (injectable, mockable)
- `Embedder.embed(texts: list[str]) -> np.ndarray` (rows L2-normalised). Real: local bge-small-en-v1.5
  (`BgeEmbedder`); tests: `HashEmbedder` (deterministic). Controller scores use this; S0c metrics use 3-large + bge cross-check.
- `LLM.complete(prompt: str, **opts) -> str`. Real: gpt-4o-mini via the harness client; tests: `MockLLM`.

## 5. Pins
WMTM: see docs/PINS.md. Every run records the WMTM commit in flags.json.

## 6. Run-directory files for the metrics and the GO rule (S0c, 2026-12-04)
Written by S0c (protomega2). Read by `omega_collapse.eval.pipeline` and `omega_collapse.eval.judge_runs`.

**`runs/<run_id>/gate.json`: written by the harness (S0a)** at the end of every run, from its own counters:
```
{"seed": int, "zero_embeddings": int, "records_written": int, "records_indexed": int}
```
- `zero_embeddings`: memory/RAG vectors the run stored that were all zeros (design s4 sanity gate). Counted
  (2026-12-07, omega_harness/gate.py) under the zero-embedding guard, on every embedding path: memory writes AND
  retrieval queries (a query vector is counted although no memory add is in progress; tests/test_gate.py
  test_zeroed_query_vector_fails). The guard aborts the run on such a vector, so it is never actually stored; counting only stored
  vectors would always give 0. All-zero vectors found in the index at the end are added.
- `records_written` / `records_indexed`: utterances written to memory vs found in the index. records_written = the
  vendored `MemoryStore.add` calls that went on to embed the record (its type/prefix filter passed), counted even
  if the add then failed; records_indexed = those records found again by querying each agent's chromadb
  collection, matched on (round, type, content). It is never copied from records_written.
- The harness writes gate.json in a `finally`, so a run that stops early (e.g. EmbeddingFailure) has one too. If
  the counters cannot be read, no file is written and the reason goes to stderr (a missing file fails the gate).
- Backfill for a finished run without gate.json: `python3 -m omega_collapse.gate --backfill runs/<run_id>`
  (seed from omega_run.json, records from `<NAME>_log.txt`, index from `rag_database/`, opened on a copy). If a
  field cannot be derived truthfully it writes no file and prints why (exit 2). It refuses when a written record
  is missing from the index (whether its vector was zero is unknown), and when the run did not complete (a zero
  retrieval-query vector leaves nothing on disk, so an early stop may have been one). Completion is read from
  transcript.txt: the vendored runner prints a round's `[Round N] (...)` log lines only after the round finished,
  so the run is complete when rounds 1..total_rounds all have them. Turn counts per round are not used (they vary:
  no reactions after a non-interaction). total_rounds=None in omega_run.json (run started without --rounds) means
  the vendored default, 200 at the recorded vendored_sha; an unknown sha is refused. Such a run reaches the pipeline as "no gate.json" (STOP_HARNESS), not with an "indexed < written"
  reason.
- Arms C/D: only the vendored RAG store that every arm writes is counted; the WMTM provider's own store is not
  (to be added here before arm C runs count toward a decision).
- `omega_collapse.eval.pipeline.gate_ok` fails a gate.json that is unreadable or lacks any of the four fields as
  a non-negative int; no field gets a default.
- No gate.json, `zero_embeddings > 0` or `records_indexed < records_written` => the run fails the gate and the
  pilot decision is STOP_HARNESS. A missing file is never assumed OK.
- `run_id` ends in `_s<seed>` (e.g. `D_s1`), one directory per run, transcript as in section 1.
- Every round of a run must have one MAIN turn per agent: Vendi needs >= 30 utterances in each 10-round window
  (3 agents x 10 rounds = exactly 30). A window with a missing turn is left out of Vendi and listed; more than 2 such
  late windows make the run unscorable (STOP_HARNESS, with the run named).

**`runs/<run_id>/judge.json`: written by `python3 -m omega_collapse.eval.judge_runs`** (S0c), never by hand:
```
{"quality": float, "ideas": float, "coherence": float, "interesting": float, "n_judgments": int, "windows": [int]}
```
`quality` = mean(coherence, interesting) on 1-5, the scale of the design's 0.3 non-inferiority margin.
`runs/judge_repeatability.json` (from `judge_runs --repeat-check N`) holds the judge self-agreement numbers.

**Outputs**: `pipeline --out metrics.json` = per-run metrics, `failed_runs` (with reasons), `cross_run` per arm,
the frozen thresholds and the decision (`outcome`, `checks`, `reasons`).

## 7. S0a harness: how sections 1-3 reach the vendored scaffold (S0a, ProtomegaTron, 2026-12-04)
Sections 1-3 above are the shared contract; S0a changed no signature. Code: omega_harness/shared.py,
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
- hide_current_round: the transcript tail is satisfied by construction. Vendored main-turn prompts read only rounds <= round-1 (agents.py short window and prev_dialog, RAG cutoff), so others' current-round turns never reach a main turn.
  For memory recall the harness calls `context_for(agent, query, hide_round=round)` when the move sets `hide_current_round` (s3; merge with S0d), and the two-argument form otherwise.
- Topic/suffix go to BOTH main and reaction system prompts.

Vendored MemoryStore surface (only for memory_store_factory, simulation/memory.py): `add(record: dict)` with keys round/type/content;
`search_top_m(q_embedding, *, cur_round, n_results, where_extra=None, include_content=True, mode="normal") -> list[dict]`;
`bump_used_count(ids)`; `get_recent_by_round(round, limit)`; `get_recent_by_token(...)`; attribute `txt_path`.
Arm P's embedding lookup also reads the store's `_col` (chromadb collection). A WMTM provider should use memory_provider, not this.

Outputs per run: transcript.txt (paper format, unchanged; read by the vendored metric), transcript.jsonl (s1),
<NAME>_log.txt, rag_database/, omega_run.json (arm, seed, topic, packer, suffix, models, provider/hook class names, run_flags(), vendored sha), gate.json (s6).

Guarantees: with A0 defaults, transcript.txt and every LLM request are byte-identical to the unpatched scaffold (tests/test_noop.py; transcript.jsonl writing does not change them, tests/test_shared_contract.py).
An embedding error or an empty/non-finite/all-zero vector raises omega_harness.guard.EmbeddingFailure and aborts the run (tests/test_guard.py).
Operator note: this includes an empty LLM reply (embedding "" is rejected by OpenAI), so one empty reply aborts a whole run. There is no resume path; rerun the seed.

Setup and tests: `python3 -m venv venv && venv/bin/pip install -r requirements.txt`, then
`env -u PYTHONPATH TMPDIR=/tmp venv/bin/python -m pytest -q --basetemp=/dev/shm/oc_bt tests/`. Keep basetemp and run dirs on tmpfs:
on network or disk mounts each chromadb add takes about 0.6-0.8 s and the suite can take more than 10 min. tests/test_wmtm_memory.py needs the pinned WMTM checkout (docs/PINS.md).

A0 gate: `OPENAI_API_KEY=... sh scripts/run_a0.sh` or `sh scripts/run_a0.sh --key-file PATH` (the key is exported to every step, including the vendored metric).
It runs 3 seeds x 200 rounds of gpt-4o-mini, then the vendored within-run similarity metric. It refuses (exit 2) without a key or without pandas/matplotlib/scikit-learn.
Compare runs/a0_s*/metrics/*.csv with SI 2.7 / ED1.
