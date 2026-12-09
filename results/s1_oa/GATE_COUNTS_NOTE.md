# Note on gate.json counts (added by t-2026-12-09-omega-collapse-harness-fixes, review 1)

The `records_written` / `records_indexed` values in this directory's runs/*/gate.json, and the
"N/N records" / "gate_ok True" statements in the RESULT file, were NOT read from the vector index.
The old s1_oa driver overwrote the harness counts with the transcript.jsonl line count. By the harness
definition (omega_collapse.gate.indexable over the *_log.txt files), the records written are about 2.3x
that number (see results/harness_fixes/recheck_gates.txt). No rag_database/ was committed or kept, so
records_indexed for these runs is unverified and cannot be checked now.

"No zero embeddings" still holds, for a different reason: the strict guard (omega_harness/guard.py) raises
EmbeddingFailure on any all-zero or failed vector and aborts the run, and every run here reached its
round target with status ok. The DS verdicts (A0 slope, STOP_HARNESS) are computed from the
transcripts. These counts only feed the per-run gate_ok flag, which was True for every run (written == indexed
by construction). A run with a truly incomplete index would have failed gate_ok, and that can no longer be checked.
So the verdicts stand only on the assumption that the index was complete. The guard abort path makes a
missing embedding unlikely, but a silently dropped add would not have tripped the guard. The fixed driver (commit on hive/t-2026-12-09-omega-collapse-harness-fixes)
keeps the harness counts for future runs.
