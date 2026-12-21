# omega-collapse pre-freeze (t-2026-12-21-omega-collapse-prefreeze): DONE (DEV LOOK)

## Summary
The order asked for two things. The first was the on-topic margin m from the S1-OpenAI A/B runs, committed before any C/R/D2 metric. The second was one look at the S2 eval metrics on DeepSeek, pilot topic, for B, P, R and D2g, seeds 0 and 1. m = 2*sd(B) = 0.0385 (UAE-Large-V1). It was committed in c4016a8/5e5f537, before any metric was computed.

The DEV LOOK verdict is TIER Null. D2 does not beat B, P or R by the 0.03 margin on the primary metric (re-anchored late within-run diversity), in either the full or the equal-utterance view. On that metric D2 is below R (full: diff -0.0468) and close to B and P. Five secondary conditions pass for D2 in both views: cross-run diversity, Vendi, ideas, on-topic and no lexical plateau. The judge condition passes in the equal-utterance view, but in the full view it is not evaluable for D2g_s0 (2 judged pairs, below the floor of 3); see "Judged pairs per run" below and the judge-floor footnote in final/TABLE.md. R scores highest on the primary metric (0.1445 against D2's 0.0977).

Open for the reviewer is the U2 reading. Step 3 ran twice. The first run (rc=3, PENDING_RERUN) printed R/D2 values because the B/P copies lacked gate.json. The rerun was made after cos approved it (ANSWER4) with no code change, and its R/D2g values are identical to the first run's: 204 of 204 values, 0 differences.

## A1 on-topic margin m
- Inputs: results/s1_oa_arms/runs/{A,B}_s{0,1}; sha256 in m_inputs.sha256; code sha in m_code.sha256.
- Embedder: WhereIsAI/UAE-Large-V1 via the hive endpoint. text-embedding-3-large would be an OpenAI call, which the order forbids.
- Formula: m = 2*sd(B) = 0.0385 (m_order.json, M.md).
- Disclosure: the first commit, 0066588, used max(max(0,meanA-meanB),2sd_B) = 0.0528. c4016a8 and 5e5f537 corrected it to 2sd_B. All three commits come before any C/R/D2 metric.

## A2 runs and eval (DEV LOOK)
- New DS runs: B and P, seeds 0 and 1, 200 rounds, pilot topic, deepseek-v4-flash-0731. Canaries ran first. All four runs exited 0.
- R_s0/s1 and D2g_s0/s1 are copies of the dev6 runs (sha in dev6_sources.sha256).
- The judge is deepseek-v4-flash on the hive endpoint, the same model family as the agents (disclosed).
- Path used (README three-step, cos ANSWER3). (1) Equalized copies from attempt 3 (pf_out/equalized). (2) judge_runs --skip-unusable on them: rc 0, 80 calls, 29 of them ended at the token limit (finish=length), 23 calls at max_tokens 16000, 6 pairs skipped (final/step2_step3_attempt1/step2_*). (3) s2_eval once with --judge-dir pf_eval --judge-equal-dir pf_out/equalized.
- Step 3, attempt 1: rc=3, TIER PENDING_RERUN. The B/P copies in pf_eval lacked gate.json, so B/P were marked invalid. R/D2 values were computed and printed, and I saw them. cos ANSWER4: I copied gate.json (sha256 prefixes: B_s0 4fce02663f552826, B_s1 222beae9b75108e9, P_s0 c4f6e5c7126926c7, P_s1 a182a7956e8d53c5; they match the committed run_logs) and ran step 3 once more (step3b), with frozen code and identical settings. Result: rc=0, TIER Null. All 204 R/D2g values in the JSON are identical to attempt 1.
- launch0 at 14:38 was killed by the 5 s shell timeout before any call (final/launch0_killed/NOTE.txt).
- Skipped pairs (each counts against both runs). Full runs (attempt 3): 8 pairs, B_s0 6, D2g_s0 3, R_s0 2, B_s1 2, R_s1 1, P_s0 1, P_s1 1. Equal-utterance: 6 pairs, B_s0 4, D2g_s0 2, R_s1 2, B_s1 2, P_s0 1, R_s0 1.
- Judged pairs per run (floor 3). Full: B_s0 9, B_s1 13, P_s0 4, P_s1 4, R_s0 3, R_s1 4, D2g_s0 **2**, D2g_s1 5. Equal-utterance: every run has 3 or more. Full D2g_s0 is below the floor, so its full judge score (4.625) is NOT evaluable. The equal-utterance judge condition rests only on runs that meet the floor, and it passes.
- Per-run table: final/TABLE.md. Arm means, primary tests and conditions: final/step3b/s2_eval.txt (verbatim). JSON: final/step3b/s2_eval.

## DEV LOOK S2 conditions (full | equal-utterance)
- Primary D2-B: +0.0113 | -0.0154 fail. D2-P: -0.0081 | -0.0276 fail. D2-R: -0.0468 | -0.0352 fail.
- judge: full view not evaluable for D2g_s0 (frozen code prints PASS on a mean that includes it); equal-utterance PASS.
- cross_run, vendi, judge (equal-utterance), ideas, on_topic (m=0.0385), no_lexical_plateau: PASS | PASS.
- Range: n=2 seeds per arm, pilot topic only, same-family judge. This is a development look, not an S2 result.

## A3 frozen code / no OpenAI / pilot only
- manifest --check results/s2_ready/manifest.json: ok 91e70716 (re-run at head, below). The diff from 6384300 touches only results/prefreeze/.
- Every LLM and embedding call went to the hive endpoint. No OpenAI call was made.

## Self-check
- A1 met: m is computed from S1 A/B only, with the files, sha, formula and commit recorded. It was committed before any C/R/D2 metric. The first value, 0.0528, was corrected (disclosed above).
- A2 met with caveats: B, P, R and D2g seeds 0 and 1 were evaluated with frozen code on the pilot topic, labelled DEV LOOK. Full D2g_s0 judge is below the 3-pair floor (2 pairs), so it is not evaluable.
- A3 met: manifest ok 91e70716, no OpenAI, pilot topic only. No file outside results/prefreeze/ changed since 6384300.
- A4 met: everything cited is committed under results/prefreeze/ (final/SHA256SUMS). Base is 6384300 and the head is in the result. The range is stated above. Not pushed.
- U1 met: m was fixed before any C/R/D2 number.
- U2 is for the reviewer to judge. These are the facts. (a) Full-run judge: attempts 1 and 2 aborted with nothing written. In attempt 3, s2_eval computed res["full"] in memory and it was never seen. (b) Step 3 attempt 1 printed R/D2 values (B/P invalid: no gate.json). Step3b was run with cos approval (ANSWER4), with no code or setting change, and all 204 of its R/D2g values are identical to attempt 1. No code changed after any metric was seen.
- Standing: grep found no keys in the files, no LLM reply text was committed (logs hold token counts only), no push.

## Correction (review 3 N2)
- In question 4 I said step-3 attempt 1 computed no B/P metric. That was wrong. Attempt 1 computed and wrote per-run metrics for B_s0, B_s1, P_s0 and P_s1, because the frozen code scores gate-invalid runs and only leaves them out of arm means. Only the B/P arm means, the comparisons and the conditions were not computed. Those per-run values are identical in step3b; the only differences between the two files are gate_ok, valid and invalid_reasons on those four runs.
