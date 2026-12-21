# Pre-freeze run records (numbers, ids and hashes only)

## New DeepSeek B/P runs (pilot topic, 200 rounds, seeds 0,1)
Started by run1.sh (this folder) from queue.txt with xargs -P3, deepseek/deepseek-v4-flash-0731 on the hive endpoint (all agents and the referee), `--max-tokens 512`, bge sensors. The manifest --check (results/s2_ready/manifest.json) ran right before each run and passed (91e70716). The structural check is tools/launcher/check_run.py. P_s1 started after commit 5e5f537, which only adds results/prefreeze/SHA256SUMS_m and m_order.json (no code change: `git diff --name-only c4016a8 5e5f537`).

| run | arm | seed | rounds | start commit | manifest | max_output_tokens | exit | max RSS MB | structural check ok | transcript.jsonl sha256[:12] |
|---|---|---|---|---|---|---|---|---|---|---|
| B_s0 | B | 0 | 200 | c4016a8 | 91e70716 | 512 | 0 | 1178 | True | f118511dfc6a |
| B_s1 | B | 1 | 200 | c4016a8 | 91e70716 | 512 | 0 | 1433 | True | 1b6c4fa30c85 |
| P_s0 | P | 0 | 200 | c4016a8 | 91e70716 | 512 | 0 | 1133 | True | ce7ecbd820f8 |
| P_s1 | P | 1 | 200 | 5e5f537 | 91e70716 | 512 | 0 | 1130 | True | be34ae10f8df |

The redacted logs (tools/rt_tools/redact_run_logs.py) are in B_s0/ B_s1/ P_s0/ P_s1/. bp_transcripts.sha256 lists the full transcripts, which stay on vm3 (work/pf_runs) because they hold dialogue text.

## Why the existing results/s1_ds B/P runs were not reused (order item 2)
results/s1_ds/transcripts/{B,P}_s{0,1} (commit 28884bf, 2026-12-07) are DeepSeek runs on the pilot topic with 200 rounds, but their flags.json has no max_output_tokens field (no reply cap) and no start_commit. The cap (`--max-tokens`, commit 0354cbb, 2026-12-18) is 512 in the dev-round-6 R/D2g runs used in this look, so those runs are not at the same settings. That is why the four runs above were made new.

## R/D2g inputs (dev round 6)
dev6_sources.sha256 hashes the copies used (work/pf_eval), taken from work/dev6_runs, for transcript.jsonl and controller_log.jsonl. To tie them to committed data, I re-ran redact_run_logs on each copy. For R_s0, R_s1, D2g_s0 and D2g_s1, the output (flags.json, gate.json, omega_run.json, controller_log.jsonl) is byte-identical to the committed results/dev_round_6/run_logs/<run>/. One difference: for D2g, s2_eval reads controller_log.jsonl at the run root, so I copied d2/controller_log.jsonl there unchanged, and its redaction equals the committed d2/controller_log.jsonl. The R/D2g transcripts themselves stay on vm3, as in dev round 6, because they hold dialogue text. They can be checked against their sha256 there.
