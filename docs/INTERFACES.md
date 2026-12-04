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
- `zero_embeddings`: memory/RAG vectors the run stored that were all zeros (design s4 sanity gate).
- `records_written` / `records_indexed`: utterances written to memory vs found in the index.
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
