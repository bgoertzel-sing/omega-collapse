# On-topic margin m (committed before any C/R/D2 metric)

- Rule: m = max(max(0, mean_A - mean_B), 2 * sd_B), from the per-run late on-topic similarity.
- Inputs: the S1-OpenAI runs results/s1_oa_arms/runs/A_s0, A_s1, B_s0, B_s1 (gpt-4o-mini, 200 rounds, pilot topic). Their sha256 hashes are in m_inputs.sha256.
- Code: tools/s2_eval/on_topic_margin.py with omega_harness/s2_eval.py, unchanged at 6384300 (m_code.sha256).
- Embedder: WhereIsAI/UAE-Large-V1, 1024-d, through the hive embedding endpoint. text-embedding-3-large would be an OpenAI call, which this order forbids.
- Result: mean_A 0.4469, mean_B 0.3941, gap 0.0528, 2sd_B 0.0385, so **m = 0.0528** (the gap term sets it).
- Full output: m_s1_oa.json. Log with numbers only: m_s1_oa.log.
