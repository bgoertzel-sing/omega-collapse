## Summary
Asked: S1-OpenAI pilot per docs/PREREG.md (gpt-4o-mini + text-embedding-3-large, frozen DeepSeek judge, cap USD 40), A0 gate first, arms A/B/P/D only if the gate passes.
Outcome: **STOP_HARNESS** at the gate. The A0 late slope (rounds 101-200) is 0.0257 (s0) and 0.0386 (s1) per 100 rounds, both above the pre-registered 0.02 limit. A0_s0's within-run distance (0.356) is also outside 0.09-0.20; A0_s1 (0.146) is inside it. Per PREREG step 1, arms A/B/P/D were NOT run. Total OpenAI spend: USD 5.74 (cap 40). Same verdict as S1-DeepSeek (slopes .036/.037): A0 does not plateau by round 200 with either backbone.
Open / for decision: whether to extend A0 (S1-DS A0-400 plateaued near round 350 for s0), or revise the gate. Not changed here because PREREG is frozen.

## Gate numbers (score/gate_score.json, text-embedding-3-large, 0 API calls, 3786 cache hits)
| run | within_late_first | reanchored | late_slope/100 | vendi_late | slope<=0.02 | range 0.09-0.20 |
|---|---|---|---|---|---|---|
| A0_s0 | 0.3561 | 0.3468 | 0.0257 | 0.105 | FAIL | FAIL |
| A0_s1 | 0.1457 | 0.1111 | 0.0386 | 0.097 | FAIL | ok |
Both runs scorable (failed_runs=[]), gate_ok and vendi_qc_ok both True. No zero embeddings.

## Spend per run (spend_ledger.json, USD)
canary_A0 0.0079 (crashed in flags.json metadata, fixed in 7f0221b) | canary_A0b 0.0073 | A0_s0 2.7127 | A0_s1 3.0116 | total 5.7396.

## Disclosures
- Scoring with decide() raised "missing arm A" (decide needs all 5 arms). That was expected because the gate stopped the run. I re-scored with --no-decide and applied the gate thresholds from PREREG/go_rule.Thresholds by hand. The re-score overwrote score/gate_score.json.log, so the first run's traceback is quoted here verbatim (queue.log records `04:04:00 score ... rc=1`): `go_rule.py line 68, in decide: raise ValueError(f"missing arm {need}") -> ValueError: missing arm A`.
- Code change: 7f0221b (flags.json metadata only). PREREG diff vs 344c7ae: 0 lines.
- I left rag_database/ (~74-83 MB per run, a vector store you can rebuild) out of the commit. Transcripts, agent logs, gate.json, flags.json and omega_run.json are committed. SHA256SUMS covers all committed files (40).
