## Summary
Asked: run omega-collapse S1 on OpenAI gpt-4o-mini with arms D-thin, B and P (seeds 0 and 1, 200 rounds each), plus arm A because cos raised the cap to $50. Then score the runs and apply decide() under the revised A0 gate, with the frozen gate shown next to it.
All 8 runs finished and have embedding scores, with no re-runs. The LLM judge has finished: D-thin is non-inferior to B on judge quality (3.36 vs 2.55), but decide() stops at the seed-agreement step first. Spend so far is $40.327698 on the OpenAI ledger (runs plus embedding scoring), under the $50 cap. The revised A0 gate passes: pooled late slope 0.0176, and the per-seed bounds are 0.313, 0.131 and 0.227. decide() gives **RUN_THIRD_SEED**, not GO. D-thin minus max(B,P) is -0.095 on s0 and +0.113 on s1, so the two seeds disagree in sign and the s0–s1 difference (0.208) is far above the 0.03 band. P minus B is -0.136. The frozen 344c7ae gate gives STOP_HARNESS because its A0 slopes are 0.026, 0.039 and 0.067. Open for the decision: a third seed would be paid work outside this order.

## Per-run numbers (late window, embedding)
```
run n_utt within_first within_re div slope vendi
A_s0 1393 0.3168 0.2679 0.0299 0.0293 0.1050
A_s1 1476 0.2200 0.1230 0.0205 0.0147 0.0883
B_s0 1795 0.2570 0.2341 0.0114 0.0563 0.0860
B_s1 1623 0.2288 0.1856 0.0360 0.0413 0.1366
Dthin_s0 1334 0.2051 0.1392 0.0430 -0.0135 0.0855
Dthin_s1 1377 0.3021 0.2990 0.0805 0.0169 0.1573
P_s0 1783 0.0815 0.0665 0.0387 0.0389 0.1488
P_s1 1756 0.0955 0.0810 0.0322 -0.0106 0.1345
{"go_margin": 0.03, "judge_noninferiority": 0.3, "p_vs_b_band": 0.03, "d_equals_p_band": 0.03, "a0_max_abs_late_slope": 0.02, "a0_within_range": [0.09, 0.2], "transfer_b_minus_a": 0.06, "seed_disagreement": 0.03}
{"name": "revised_a0_gate_2026_12_14", "pooled_late_slope_per100": 0.01756991584199408, "a2_pooled_late_slope_ok": true, "all_interval_by_seed": {"0": 0.31287253051996233, "1": 0.13062836229801178, "2": 0.22683133482933043}, "b3_all_interval_in_range": true, "passed": true}
```
Cross-run: A .271, B .318, D-thin .318, P .376. Score spend $0.959706; ledger total $40.327698.

Check of the decide() inputs against the table (within_late_reanchored): D-thin - max(B,P) is 0.1392-0.2341 = -0.0949 on s0 and 0.2990-0.1856 = +0.1134 on s1. P - B is -0.1676 on s0 and -0.1046 on s1, mean -0.136.

## Disclosures
- The revised gate (d) text is as merged in main 666d024. Seed 2 alone fails a2; the pooled s0-s2 slope (0.0176) passes.
- The DeepSeek D-thin result is confounded by the frozen WMTM. The OpenAI D-thin runs use bounded_stimulus, as recorded in flags.json.
- The DeepSeek pilot had no C arm. No C arm, ablations or S2 were run here, and PREREG was not edited.
- The B_s0 runner was the one from a202405 (mine); only its results are used.
- The judge uses the deepseek endpoint (not on the OpenAI ledger). 2d88d37 adds an opt-in --skip-unusable flag: pairs truncated twice go to judge_skipped.json, and the default behaviour is unchanged.

## Self-check (rows written from the order text; the row definitions were not found on disk)
- A1 Before any spend, the revised A0 gate passed on 3 seeds and D-thin bounded_stimulus was on (flags.json). Yes.
- A2 Runs were serial in the ordered sequence D-thin, B, P x s0, s1; 200 rounds each; gpt-4o-mini; nohup; the key was never printed. Yes, except A_s0 and A_s1, which ran in parallel after cos's cap note (disclosed).
- A3 The cap is in code; every run was projected before it started; the ledger runs from 17.949751 to 40.327698, under the $50 raised cap. Yes.
- A4 The canary cost $0. No re-runs. The only paid steps were the arm runs and the embedding scoring. Yes.
- A5 decide() was run under the revised gate, with the frozen STOP_HARNESS gate shown next to it. Yes.
- U1 Numbers for every arm and seed (within re-anchored, cross-run, Vendi, judge, GO inputs, spend) are in the table above. Judge numbers are in.
- U2 All disclosures are listed above. Yes.
- Standing checks: worktree is off main 666d024; no push to main; runs/ force-added with SHA256SUMS. Pending the final commit.

## LLM judge (finished 04:12Z; deepseek-v4-flash endpoint, $0 on the OpenAI ledger)
quality per run: A 2.40/2.25, B 1.95/3.15, D-thin 3.55/3.17, P 3.31/3.10 (s0/s1). Arm means: D-thin 3.36 vs B 2.55, so D-thin passes the judge non-inferiority check (>= B - 0.3). decide() does not use this: it returns RUN_THIRD_SEED at the seed-agreement step, before the judge check.
n_judgments: A 5/5, B 14/13, D-thin 5/3, P 4/5. Windows: 11, 13, 15, 17, 20.
Log: 63 calls, 8 truncated (finish=length). 3 pairs were truncated twice and skipped (--skip-unusable): P_s0 vs B_s0 window 11, and D-thin_s1 vs B_s1 windows 11 and 13. D-thin_s1 therefore has only 3 judgments.
Caveat: the 'ideas' field is not on a fixed scale (0.9 to 40.0), so it is reported but not interpreted.
