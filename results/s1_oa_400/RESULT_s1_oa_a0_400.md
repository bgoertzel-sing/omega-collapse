# S1-OpenAI diagnostic: A0 to 400 rounds, setup audit, decide() gate-first
## Summary
Asked (t-2026-12-09-omega-collapse-s1-oa-a0-400): extend both A0 runs (gpt-4o-mini, text-embedding-3-large) from 200 to 400 rounds; run the frozen A0 checks at window ends 200/250/300/350/400 (exploratory); audit our setup against the paper/SI to explain A0_s0 = 0.356; make decide() gate-first with a test; account all spend.

RESULT: __PENDING_400__

Setup audit: all 7 audited items match the paper/SI or are consistent with it (agent prompt verbatim, referee, 3 agents, sampling, memory, embedding input, within-run formula). Most likely reasons for A0_s0 = 0.356 are not a setup error: (1) the A0 range 0.09-0.20 is anchored on Llama-3-8B (0.144), while the paper's GPT-4-mini standard condition implies about 0.12-0.28; (2) seed variance: A0_s1 with the identical config gives 0.146; (3) content drift in s0 from an abstract opening to concrete project planning, which inflates 1-cos vs the first interval. Exploratory only; PREREG unchanged.

Spend: __PENDING_SPEND__ (cap USD 40 enforced in code).
Open / for decision: __PENDING_OPEN__

## 1. 400-round runs
__PENDING__
## 2. Frozen A0 windows (EXPLORATORY)
Script scripts/s1_oa_windows.py (2a1915a). Canary: end=200 on the 200-round runs reproduces gate_score.json bit-equal (s0 0.35610424876213076 / slope 0.025689049200578188; s1 0.14572744369506835 / 0.03857426209883255), $0.
__PENDING_TABLE__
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
