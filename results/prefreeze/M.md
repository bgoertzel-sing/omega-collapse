# On-topic margin m (committed before any C/R/D2 metric)

- Formula, as the order asks (the spread of B's own values across seeds): **m = 2 * sd(B_s0, B_s1)**, sample sd (ddof=1). This is the `noise_B_2sd` field of tools/s2_eval/on_topic_margin.py.
- Why this formula and not the largest |B_i - mean(B)|: with only 2 seeds, the largest deviation is half the range (0.0136). That is tighter than B's own seed-to-seed noise, so the guard would fire on noise. 2 sd (ddof=1) gives a band of about 95% under normality and stays usable with n=2.
- Inputs: S1-OpenAI runs results/s1_oa_arms/runs/A_s0, A_s1, B_s0, B_s1 (gpt-4o-mini, 200 rounds, pilot topic). The sha256 of each transcript.jsonl and flags.json is in m_inputs.sha256. No C, R or D2 data was read.
- Measure: late-window similarity to the topic seed, per run. Evaluation embedder: WhereIsAI/UAE-Large-V1 (1024-d) through the hive embedding endpoint. text-embedding-3-large would be an OpenAI call, which this order forbids.
- Code: tools/s2_eval/on_topic_margin.py and omega_harness/s2_eval.py, unchanged from 6384300 (hashes in m_code.sha256).
- Per run: A_s0 0.3589, A_s1 0.5348, B_s0 0.3805, B_s1 0.4077. mean_A 0.4469, mean_B 0.3941.
- **m = 0.0385** (2 sd_B = 0.038485).
- A against B under this m (guard: not below B by more than m): mean_A - mean_B = +0.0528 (above B), so pass. Per seed: A_s0 - B_s0 = -0.0216, within m, so pass. A_s1 - B_s1 = +0.1271, so pass.
- Correction: commit 0066588 recorded m = max(max(0, mean_A - mean_B), 2 sd_B) = 0.0528, the tool's combined rule. That did not follow the order's "spread of B's own values". It was corrected in this commit, before any C, R or D2 metric was computed. Both numbers come only from the A/B values above.
- Full tool output: m_s1_oa.json. Log with numbers only: m_s1_oa.log.
