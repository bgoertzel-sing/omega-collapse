## Summary
Asked: make every harness run leave a truthful `runs/<run_id>/gate.json` (docs/INTERFACES.md section 6) that the S0c pipeline reads, add a backfill for runs that finished without one, and test that a healthy run passes the gate while a broken one fails it.

Answer: done, on branch hive/t-2026-12-07-omega-collapse-s0-gate-json (from main 04477a6, local in work/omega-collapse). omega_harness/run.py writes gate.json in a `finally`, so a run that stops early also gets one. The counts come from live counters on the memory store and the embedding path. records_indexed is counted by querying each agent's chromadb collection, never copied from records_written. `python3 -m omega_collapse.gate --backfill runs/<run_id>` derives the same four fields from disk and refuses, with the reason, when a field can't be derived. On a 200-round offline stub run the harness wrote `{"seed": 1, "zero_embeddings": 0, "records_written": 4200, "records_indexed": 4200}`, and the pipeline scored it with gate_ok=True. A copy without gate.json got gate_ok=False ("no gate.json"). The four test cases (healthy, zeroed vector, unindexed record, missing file) each give the expected verdict. The full suite passes.

Revision 2 (after review 2): the backfill no longer guesses completeness from per-round turn counts, which refused complete real runs whose last round was short. It now reads the end-of-round log lines that the vendored runner writes only after a round finishes. A run started without --rounds now resolves to the vendored default of 200 rounds instead of being refused. Details are in section 7.

Revision 1 (after review 1): a zero vector on the retrieval-query path was not counted, so a run that aborted on one wrote a passing gate.json. The harness now counts zero vectors on every embedding path, with a new test that the old code fails (0 == 1). The backfill now also refuses a run whose transcript stops before the last turn of round total_rounds, because a zero query vector leaves nothing on disk. The suite has 128 passed, 1 skipped.

Open, for review: (1) zero_embeddings now also counts all-zero RAG query vectors, not only stored ones. The guard aborts the run on any zero vector before it is stored, so a count of stored zeros alone would always be 0. Section 6 is updated to say so. (2) The backfill refuses, and writes no file, when a written record is missing from the index (the disk does not show whether that vector was zero) or when the transcript stops early. The pilot pipeline then reports such a run as "no gate.json" (STOP_HARNESS), not with an "indexed < written" reason. (3) No pilot run directory is reachable on this host, so the backfill was shown on a stub run made with the unchanged main harness. (4) Arms C/D: the WMTM provider's own store is not counted, only the vendored RAG store that every arm writes.

Task: t-2026-12-07-omega-collapse-s0-gate-json (goal 2026-12-04-omega-collapse). Commits: 417d0a2 (code + tests), 87cae4d (INTERFACES s6, tools/gate_stub_run.py), and this report.

## 1. What the harness counts (omega_harness/gate.py, called from patch.install and run.py)
- records_written: `MemoryStore.add` calls that went on to embed the record (the vendored type/prefix filter passed). The count includes adds that then failed. The store factory is wrapped, so a `memory_store_factory` replacement is counted too.
- zero_embeddings: a counting layer sits under the zero-embedding guard on all three embedding bindings (llm_clients, memory, retrieval). It counts every vector that comes back empty or all zeros before the guard raises. Note that the vendored embedder returns [0.0]*3072 when the API call fails. All-zero vectors found in the index at the end are added.
- records_indexed: at the end of the run, each agent store's chromadb collection is read with `get(include=[metadatas, embeddings])`. The written records are matched as a multiset on (round, type, content), which the vendored add stores as metadata.
- `finish()` never raises, so it can't mask the run's own exception. If the counters can't be read (e.g. a replacement store has no `_col`), it writes no file and prints the reason to stderr. A missing file fails the gate.
- No field meaning changed except zero_embeddings, which now also covers query vectors (see Summary). INTERFACES.md section 6 now spells out how each field is counted, the backfill and the gate_ok rule. Section 7 lists gate.json among the run outputs.

## 2. Backfill (omega_collapse/gate.py)
`python3 -m omega_collapse.gate --backfill runs/<run_id> [--force]`
- seed comes from omega_run.json. Written records come from `<NAME>_log.txt` (one JSON line per add), using the same filter as the vendored add. The index is rag_database/, opened on a temporary copy so the run's own files are never touched or migrated. Each log is matched against its collection the same way as above.
- It refuses (exit 2, no file) when: omega_run.json is missing or unreadable or has no int seed; there are no logs; rag_database/ is missing; a log line is not JSON; a collection is missing for an agent with written records; or a written record is not in the index (zero_embeddings is then unknowable). It never overwrites an existing gate.json without --force.
- Run on a stub run (20 rounds, seed 2) made with the unchanged main 04477a6 harness, which wrote no gate.json: `WROTE .../A_s2/gate.json {"seed": 2, "zero_embeddings": 0, "records_written": 420, "records_indexed": 420}`.
- The same run with one entry deleted from one agent's collection: `REFUSED ...: no gate.json written. zero_embeddings: 1 of 420 written records are not in the index, and the disk does not record whether their vectors were all zeros or the embedding call failed (the run fails the gate either way)`.
- Live and backfill agree: on a healthy run, the backfill reproduces the harness-written file exactly (test_healthy_run_passes_and_backfill_agrees). On the 20-round main-harness run it gives 420/420, the same as the live counters on a 20-round run with the new harness.

## 3. Pipeline reading (omega_collapse/eval/pipeline.py)
Before this change, gate_ok filled missing fields with defaults: a missing records_written became 0, which passed whenever records_indexed was present, and an unreadable file crashed the command. Now gate_ok uses `omega_collapse.gate.check_fields`. An unreadable file, a non-dict, or any of the four fields missing, non-int, bool or negative gives `(False, "gate.json unreadable: ...")`. The per-run seed read in score_run no longer crashes on an unreadable file either; it falls back to the run_id as before.

## 4. Tests (tests/test_gate.py, offline: fake chat client + hash stub embedder, 3 rounds, no API calls)
| test | verdict |
|---|---|
| test_healthy_run_passes_and_backfill_agrees | gate.json has exactly the 4 fields, seed 4, 0 zeros, indexed == written > 0; gate_ok (True, "ok"); backfill reproduces it; a 2nd backfill refuses to overwrite |
| test_zeroed_vector_fails | 5th embedding returns zeros: the run aborts (EmbeddingFailure), gate.json is still written with zero_embeddings=1; gate_ok False "zero_embeddings=1" |
| test_unindexed_record_fails | an index proxy silently drops the 3rd add per agent while the store still returns an id: records_indexed = written - 3; gate_ok False "indexed ... < written ..." |
| test_missing_or_unreadable_gate_fails | no file -> False "no gate.json"; bad JSON, a list, a missing field, "5" as a string, null, -1 -> False "gate.json unreadable" |
| test_zeroed_query_vector_fails (rev 1) | 12 rounds; the first retrieval-query embedding (no add in progress) returns zeros: the run aborts, gate.json has zero_embeddings=1 with indexed == written; gate_ok False; with gate.json removed the backfill refuses ("the transcript stops early") and writes no file. On the pre-fix harness this test fails with zero_embeddings 0 == 1 (canary run) |
| test_backfill_counts_from_the_index | one index entry deleted -> backfill refuses, no file, gate fails |
| test_write_gate_refuses_missing_field, test_indexable_matches_vendored_filter | units |

The unindexed test is what catches a copied count: if records_indexed were taken from records_written, it would report written == indexed and pass.

## 5. Acceptance
1. Pipeline on an offline stub run: `tools/gate_stub_run.py RUN --rounds 200` (arm A, seed 1, fake chat, stub embedder; 251 s, 1800 utterances). The harness wrote `{"seed": 1, "zero_embeddings": 0, "records_written": 4200, "records_indexed": 4200}`. Command: `python3 -m omega_collapse.eval.pipeline --runs-dir acc/runs --cache-dir acc/cache --out acc/pipeline.json --fake-embed --no-decide`. Result: A_s1 seed 1, gate_ok True "ok"; A_s2 (a copy with gate.json removed) seed 2 from run_id, gate_ok False "no gate.json"; no failed runs. The four cases: section 4.
2. Full suite on the final code (revision 2): `130 passed, 1 skipped` (main has 120 tests + 10 new; the skip is test_bge_smoke, bge-small not installed here, same as on main). Command: `TMPDIR=<disk dir> .venv/bin/python -m pytest -q --basetemp=<disk dir>/f3 tests/` (on disk: /dev/shm is only 64M here).
3. Backfill: no pilot run directory is reachable here (ProtomegaTron's runs are on its host). Shown on the main-harness stub run instead (section 2). It needs only the run directory: `python3 -m omega_collapse.gate --backfill runs/<run_id>`.
4. No keys and no transcript text in the repo or this report. The stub runs live in work/tmp, outside the repo. The tests use only fake text.

Environment note: on this host the suite needs azure-ai-inference and tiktoken (pip --target outside the repo, on PYTHONPATH). Without them, 18 tests fail on import on main too. /dev/shm is only 64 MB here, so run directories went on disk.

## 6. Revision 1 (review 1, reviewer.claude)
Finding 1: `omega_harness/gate.py` counted a zero vector only while a `MemoryStore.add` was running, so a zero on the vendored `rag_retrieve` query path was missed and a run that died on it wrote a passing gate.json. That contradicted section 6.
- Fix: `GateCounter.wrap_embedding` counts every empty or all-zero vector, whether or not an add is in progress. The add flag is still used, but only to decide whether a record counts as written.
- Backfill: a zero query vector leaves nothing on disk, so the backfill now also reads transcript.jsonl. It refuses when the transcript is missing or unreadable, when omega_run.json has no valid total_rounds, or when the transcript stops before round total_rounds or that round has fewer turns than the fullest round. This also covers the case the review named, a failure on the last turn of round 200.
- Checks: the new test passes, and fails on the pre-fix harness (canary). Full suite: 128 passed, 1 skipped. The backfill still reproduces the harness file on the 200-round run, and still gives 420/420 on the 20-round main-harness run.
- Smaller observations: the refusal outcome ("no gate.json", STOP_HARNESS) and the Arms C/D scope are now written in INTERFACES section 6. The stdout redirect left after an early abort is pre-existing and was not changed.

## 7. Revision 2 (review 2, reviewer.claude)
Finding 1: the revision-1 completeness check compared the turn count of the last round with the fullest round. Real runs vary per round (no reactions after a non-interaction, referee fallback, target subsets), so a complete run with a short last round was refused with a false reason, and a uniformly short aborted round could pass.
- Fix: `check_transcript_complete` now reads the completion marker the vendored runner leaves. `runner.py:171` calls `env.print_log()` only after `run_round()` returns, so transcript.txt has `[Round N] (...)` lines exactly for completed rounds. A run is complete when rounds 1..total_rounds all have them. Turn counts are no longer used, and transcript.jsonl is no longer read by the backfill.
- Finding 2: `total_rounds=None` (a run started without `--rounds`) now resolves to the vendored default, `VENDORED_TOTAL_ROUND = {"39f2c712...": 200}`, keyed by the `vendored_sha` that omega_run.json records. An unknown sha is refused with the reason. `test_vendored_default_rounds_match_vendor` checks the table against `simulation.config.TOTAL_ROUND` and the sha that `omega_harness/run.py` writes.
- New test `test_backfill_completion_marker`: a complete run with all last-round REACTION lines removed is backfilled to the same values as the live file; with the last round's log lines removed it is refused ("first missing round 3"); with total_rounds=None the 3-round run is refused as "3 of 200 rounds"; with an unknown sha it is refused. No gate.json is written by any refusal.
- Smaller observation: a zero-on-add abort is still refused for the incomplete transcript first, not for the unindexed record. Both are refusals; left as is.
