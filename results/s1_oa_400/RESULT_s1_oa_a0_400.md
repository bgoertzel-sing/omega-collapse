# S1-OpenAI diagnostic: A0 to 400 rounds, setup audit, decide() gate-first
## Summary
Asked (t-2026-12-09-omega-collapse-s1-oa-a0-400): extend both A0 runs (gpt-4o-mini, text-embedding-3-large) from 200 to 400 rounds; run the frozen A0 checks at window ends 200/250/300/350/400 (exploratory); audit our setup against the paper/SI to explain A0_s0 = 0.356; make decide() gate-first with a test; account all spend.

RESULT: A0_s1 plateaus. From window end 250 to 400 it stays in range at 0.155-0.157 with |slope| <= 0.0094 (passes in-range and slope at 250/300/350/400). A0_s0 does not plateau by 400. It rises 0.356 -> 0.395, is never in [0.09, 0.20], and its slope is above 0.02 at 350 (0.0248) and 400 (0.0228). Running longer fixes the s1 slope problem but not the s0 level problem. The frozen A0 gate therefore still fails on s0 at every window end (exploratory; the PREREG gate is unchanged).

Setup audit: all 7 audited items match the paper/SI or are consistent with it (agent prompt verbatim, referee, 3 agents, sampling, memory, embedding input, within-run formula). Most likely reasons for A0_s0 = 0.356 are not a setup error: (1) the A0 range 0.09-0.20 is anchored on Llama-3-8B (0.144), while the paper's GPT-4-mini standard condition implies about 0.12-0.28; (2) seed variance: A0_s1 with the identical config gives 0.146; (3) content drift in s0 from an abstract opening to concrete project planning, which inflates 1-cos vs the first interval. Exploratory only; PREREG unchanged.

Spend: metered ledger before this task USD 5.7395. This task: resume canary 0.0131 + A0_s0 2.9231 + A0_s1 3.0761 (generation) + windows scoring 0.0927 = USD 6.1050 metered. Metered ledger total USD 11.8446 (committed copy: results/s1_oa/spend_ledger.json). Two costs were not metered: (1) the pilot's gate scoring through score.sh, estimated at USD 0.15-0.26; (2) the 12-08 crashed canary, at most about USD 0.008. Pilot including scoring: about USD 5.89-6.01, consistent with the order's ~6.01. Cumulative including these: about USD 12.00-12.11 of the USD 40 cap, which Meter enforces in code. The OpenAI usage dashboard is the authoritative figure.
Open / for decision: (a) Whether to treat A0's [0.09, 0.20] range as a Llama-3-8B anchor and re-derive it for gpt-4o-mini, or keep STOP_HARNESS. (b) Optionally run a third seed (~USD 3 for 200 rounds) to separate seed variance from a systematic offset. Not run: outside this order.

## 1. 400-round runs
Serial queue (s1_oa_400/queue.sh), one run at a time; the resume path was checked first with canary_resume_r4 (rc=0, 05:54).
| Run | Start | Rounds | Status | gate.json | Elapsed | Run USD | Ledger total USD | Commit |
|---|---|---|---|---|---|---|---|---|
| A0_s0 | resumed from round 200 (CONTINUE_MODE; RNG reseeded, see note) | 400/400 | ok | 3409/3409 records, 0 zero embeddings | 14509 s | 2.923083 | 8.675732 | 4f4e09b |
| A0_s1 | resumed from round 200 (CONTINUE_MODE; RNG reseeded, see note) | 400/400 | ok | 3591/3591 records, 0 zero embeddings | 16527 s | 3.0761 | 11.751823 | 4f4e09b+dirty (see note below the table) |

Dirty flag (corrected in rev 2): _commit() runs `git status --porcelain --untracked-files=no`, so untracked files cannot set +dirty. My rev-1 explanation was wrong. A tracked file had uncommitted edits when A0_s1 wrote flags.json at the end of its run (14:32). The only candidates are tracked results files (the report draft or audit notes) that I was editing while the run was going. I cannot now prove which one. `git diff --stat 4f4e09b bb7ade7 -- . ':!results'` is empty, so no code changed between the A0_s0 commit and this report. Both flags.json files are now committed (runs/A0_s*/flags.json).
Resume disclosure: at resume the runner calls random.seed(seed) again. Rounds 201-400 are therefore not bit-identical to what an uninterrupted 400-round run would produce, because agent order and topic draws restart from the seed. LLM sampling is nondeterministic anyway, but treat rounds 201-400 as a continuation run, not as an exact extension.

## 2. Frozen A0 windows (EXPLORATORY)
Script scripts/s1_oa_windows.py (2a1915a). Canary: end=200 on the 200-round runs reproduces gate_score.json bit-equal (s0 0.35610424876213076 / slope 0.025689049200578188; s1 0.14572744369506835 / 0.03857426209883255), $0.
| run | window end | within (late mean) | slope /100r | in range | slope ok | all-interval mean 1..end (SI-3.7 style) |
|---|---|---|---|---|---|---|
| A0_s0 | 200 (101-200) | 0.3561 | 0.0257 | False | False | 0.2412 |
| A0_s0 | 250 (151-250) | 0.3671 | 0.0278 | False | False | 0.2679 |
| A0_s0 | 300 (201-300) | 0.3737 | -0.0097 | False | True | 0.2854 |
| A0_s0 | 350 (251-350) | 0.3812 | 0.0248 | False | False | 0.3003 |
| A0_s0 | 400 (301-400) | 0.3954 | 0.0228 | False | False | 0.3129 |
| A0_s1 | 200 (101-200) | 0.1457 | 0.0386 | True | False | 0.1043 |
| A0_s1 | 250 (151-250) | 0.1553 | 0.0067 | True | True | 0.1147 |
| A0_s1 | 300 (201-300) | 0.1573 | 0.0086 | True | True | 0.1220 |
| A0_s1 | 350 (251-350) | 0.1553 | -0.0046 | True | True | 0.1263 |
| A0_s1 | 400 (301-400) | 0.1565 | 0.0094 | True | True | 0.1306 |

Curve: plot_400.png. Canary holds: the end=200 rows match the stored 200-round gate values (s0 0.3561 / slope 0.0257; s1 slope 0.0386).
Reading (exploratory, not a gate): A0_s1 settles. From window end 250 onward it is in range and has |slope| <= 0.02 (0.155-0.157), so it looks like a plateau after round ~200. A0_s0 keeps climbing (0.356 -> 0.395) and is never in range. Its slope passes only at 300 (-0.0097) and goes back above 0.02 at 350 and 400. Seed 0 therefore does not plateau by 400 rounds, and its level is about 2x the [0.09, 0.20] band. That points to a level offset specific to s0, not to too few rounds. See §3.
Windows scoring cost USD 0.0927 (shared cache, metered). Ledger total after windows: USD 11.8446.
First windows launch failed (rc=1, ModuleNotFoundError omega_harness: PYTHONPATH was unset). Fixed by setting PYTHONPATH to the worktree. The failed output is kept in s1_oa_400/failed/. No spend.
## 3. Setup audit vs paper/SI
| Item | Ours (source) | Paper (source) | Verdict |
|---|---|---|---|
| Topic / seed prompt | A0 topic=None (harness config.py L46-47); system prompt vendor agents.py L237-247; user turn "Describe what you do next." | Topic-free triadic; SI Table S6 A "Default" | Match (verbatim, incl. "along or with others") |
| Referee prompt + cadence | referee.py L55-56 gpt-4o-mini T=0 max 150, every utterance, routing only | Methods L518-560, SN1.2/Table S1: GPT-4-mini deterministic, routing only | Match |
| Agent count | 3 agents, MODEL_A/B/C gpt-4o-mini (config.py) | Triadic | Match |
| Temperature / sampling | TEMPERATURE 0.9, LLM_MAX_TOKENS 200 (config.py L18-19) | temp 0.9, 200 tokens | Match |
| Context truncation / memory | MAX_ROUNDS_MEMORY 3, RECENT_TOKEN_LIMIT 0, RAG budget 5000 tokens fixed (retrieval.py L14-16, L99-104) | SN1.4 short-term buffer + relevance-ranked RAG; no numbers given | Consistent; can't check numbers (vendored = authors' release) |
| Embedding input | semantic.py L39-77: all "said:" events (MAIN/GROUP/REACTION), referee "->" lines dropped; 300k chars, 25k chunks, mean-pool, L2 (L34, L102-108) | SN1.5 L1193-1200 same chunking; "valid utterances concatenated" (event types not stated) | Match on chunking; event set plausible |
| Within-run formula | 1-cos(e_t, e_1) (pipeline.py L111), summarised as mean of the late window 101-200 | 1-cos(e_t, e_1); curves/regressions, no late-window summary | Formula match; the summary statistic is ours |

Most likely explanation of A0_s0 = 0.356 (ranked):
1. Reference mismatch. go_rule.py L27 range (0.09, 0.20) is built on "0.144 baseline (SI 3.7)". SI 3.7 (L2763, L2850-2852) is Meta-Llama-3-8B-Instruct, averaged over all 20 intervals, including interval 1 (distance 0). For GPT-4-mini, the paper reports 0.11 at temp 0 (L270-274) and Table S9 temperature coefficients that imply a standard (0.9) value of about 0.12-0.28. A late-window mean excludes the early near-zero intervals, so it is systematically higher than an all-interval mean.
2. Seed variance: A0_s1 with the identical config = 0.146 (inside the range).
3. Content drift in s0: the round-1 opening is abstract ("In this infinite space ... tapestry"); by round 150 it is concrete numbered project plans (community garden, volunteer drives). That gives a large one-off displacement from e_1 rather than ongoing exploration.
4. Statistic mismatch (measured, $0, from the r1-200 curves): averaged over all 20 intervals like SI 3.7, A0_s0 = 0.241 (late window 0.356, first 10 intervals 0.126) and A0_s1 = 0.104 (late 0.146). A0_s0 jumps at intervals 8-11 (0.149 -> 0.346), then stays flat at ~0.33-0.39. That is a one-off genre shift, not continued drift.
No setup error was found.
## 4. decide() gate-first, spend, code commit
decide() gate-first + test_gate_first_a0_only in cf9e251; flags.json records code commit (cf9e251); --resume (536c90a).
Re-run 2026-12-09 14:18 in this worktree: `pytest -q -k gate_first` -> `1 passed, 166 deselected in 98.49s`.

Spend detail: see the Summary. Ledger s1_oa/spend_ledger.json total_usd 11.844562. The cap is enforced in Meter (omega_harness/s1_oa.py) with a USD 2 reserve.

Crashed canary note: s1_oa/logs/canary_A0_crash1.log (2026-12-08 19:18, worktree wt-s1-openai). The first A0 canary crashed with TypeError at s1_oa.py:125 while building flags.json, because cfg.agent_models was None ("'NoneType' object is not iterable"). It crashed in main() before the meter wrote a ledger entry, so the ledger has no entry for it. Its log shows only the "Fresh mode: randomly created 3 Agents, running 2 rounds..." banner and no generated rounds. Any spend from it is therefore at most a few setup calls and is not in the ledger. We could not prove it was zero; the upper bound is on the order of one canary, about USD 0.008. The fixed reruns canary_A0 (USD 0.0079) and canary_A0b (USD 0.0073) are in the ledger and are included in the USD 5.7395 pre-task total.
Ledger entries (s1_oa/spend_ledger.json): canary_A0 0.0079, canary_A0b 0.0073, A0_s0@200 2.7127, A0_s1@200 3.0116, canary_resume_r4 0.0131, windows_canary200 0.0000 (x2, cache hits), A0_s0 200->400 2.9231, A0_s1 200->400 3.0761, windows_400 0.0927. Total 11.8446.

## Revision 2 (after review 1)
1. Run dirs are now committed. results/s1_oa_400/runs/{A0_s0,A0_s1,canary_resume_r4} were force-added (runs/ is gitignored), as in the pilot. rag_database was not copied. SHA256SUMS regenerated over all files; `sha256sum -c` passes for all of them.
2. Updated metered ledger (total 11.844562) copied to results/s1_oa/spend_ledger.json.
3. A cumulative spend figure that includes the unmetered pilot scoring and the crashed-canary bound is now in the Summary.
4. Dirty-flag explanation corrected (see the note under the §1 table).
5. RNG reseed at resume is disclosed in §1.
No code or science changes.
