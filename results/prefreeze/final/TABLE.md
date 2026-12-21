# DEV LOOK: per-run S2 metrics (step3b, s2_eval at frozen code; source step3b/s2_eval)

Pilot topic only. Embedder UAE-Large-V1 (hive). Judge deepseek-v4-flash (hive). m=0.0385. Each cell is full / equal-utterance.

| run | within_late_reanch (primary) | vendi_late | judge | ideas_late | on_topic_late | lex_plateau |
|---|---|---|---|---|---|---|
| B_s0 | 0.0805 / 0.1231 | 0.0816 / 0.0806 | 2.5000 / 2.5455 | 0.0000 / 0.0455 | 0.5804 / 0.5549 | False / False |
| B_s1 | 0.0923 / 0.1279 | 0.0761 / 0.0745 | 2.4038 / 2.6731 | 0.2308 / 0.1538 | 0.5465 / 0.5296 | False / False |
| D2g_s0 | 0.1076 / 0.1388 | 0.1123 / 0.1126 | 4.6250 [judge condition not evaluable: 2 judged pairs < 3] / 4.5833 | 27.2500 / 25.6667 | 0.5821 / 0.5757 | False / False |
| D2g_s1 | 0.0878 / 0.0814 | 0.1054 / 0.1054 | 4.7000 / 4.6500 | 23.9000 / 21.2000 | 0.5906 / 0.5809 | False / False |
| P_s0 | 0.0895 / 0.1257 | 0.0805 / 0.0812 | 2.0000 / 2.1875 | 0.0000 / 0.0000 | 0.4834 / 0.4819 | False / False |
| P_s1 | 0.1220 / 0.1498 | 0.0921 / 0.0919 | 2.0000 / 2.2500 | 0.8750 / 0.6000 | 0.5327 / 0.5367 | False / False |
| R_s0 | 0.1590 / 0.1578 | 0.1242 / 0.1242 | 4.3333 / 4.5000 | 25.6667 / 28.6250 | 0.6059 / 0.6043 | False / False |
| R_s1 | 0.1300 / 0.1329 | 0.1265 / 0.1253 | 4.5000 / 4.3333 | 25.5000 / 25.0000 | 0.5983 / 0.5959 | False / False |

Cross-run diversity is defined per arm, so it appears in the arm-mean table and conditions in step3b/s2_eval.txt.

## Arm means and DEV LOOK conditions: see step3b/s2_eval.txt (copied verbatim, numbers only).

## Judge floor (cos answer 3)
- D2g_s0, full view: 2 judged pairs, below the floor of 3, so the judge condition for this run is **not evaluable**. Every other run meets the floor in both views. Full-view judged pairs: B_s0 9, B_s1 13, P_s0 4, P_s1 4, R_s0 3, R_s1 4, D2g_s0 2, D2g_s1 5. Equal-utterance: all runs have 3 or more.
- Full-view condition judge_within_0.3_of_B: the frozen code prints PASS (D2 4.6625 vs B 2.4519 - 0.3). That D2 mean includes D2g_s0's 4.6250, which is not evaluable, so the full-view judge condition is **not evaluable for D2g_s0** and rests on D2g_s1 alone (4.7000, arithmetic from the arm mean, not a frozen-code output). The equal-utterance judge condition (D2 4.6167 vs B 2.6093 - 0.3, PASS) has every run at the floor or above.
