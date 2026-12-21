# Continuity reference values on the S1-OpenAI runs (T0)

Task t-2026-12-22-omega-collapse-t0-continuity-judge (goal 2026-12-04-omega-collapse, declared revision). $0, no
OpenAI call. These values are fixed here, before any new D2 or R run.

## Definition (pre-registered, implemented as written)

Code: `omega_collapse/metrics/continuity.py` (the measure) and `omega_collapse/eval/continuity_eval.py` (S2 evaluation path + CLI).

- Embedder WhereIsAI/UAE-Large-V1, rows L2-normalised, through `metrics.embed.embed_utterances` and the same
  `CachedEmbeddings` / `s2_eval.make_embedder` path Vendi uses. Input `transcript.jsonl` (round, turn, text).
- Utterances in `turn` order, every agent utterance; text whitespace-normalised as for Vendi (empty texts dropped,
  none here).
- c_t = cos(e_t, mean(e_{t-9..t-1})), mean re-normalised, for t with >= 9 predecessors. C_run = mean c_t over rounds
  101-200. Arm C = mean of C_run over valid runs.
- Jump: late t is a jump when c_t <= n_t, n_t = mean over the other valid runs s of the same arm and topic of
  cos(e_t, mean of the 9 utterances before the first utterance of round(t) in s). J_run = share of late utterances
  that are jumps; arm J = mean over runs.
- Equal-utterance view: `s2_eval.equal_k` over the 8 runs, `s2_eval.write_equalized` + `check_equalized`, everything
  recomputed on the thinned transcripts.

Valid runs: `--validity gate_vendi` (gate.json and Vendi QC, via `s2_eval.score_one`). All 8 runs pass. The S1 D-thin
runs carry arm "D" and have no controller_log.jsonl, so the S2 engine-failure rule (a controller arm needs a
failed-turn count) cannot be evaluated on them; under `--validity s2` they would be excluded. A, B and P values do
not depend on this (the null uses runs of the same arm only).

## Values (from continuity_ref.json; continuity_ref.txt is the printed table)

| run | arm | C_run full | J_run full (jumps/late) | C_run equal | J_run equal (jumps/late) |
|---|---|---|---|---|---|
| A_s0 | A | 0.9018 | 0.0000 (0/781) | 0.9051 | 0.0000 (0/648) |
| A_s1 | A | 0.9182 | 0.0000 (0/704) | 0.9184 | 0.0000 (0/648) |
| B_s0 | B | 0.9355 | 0.0011 (1/900) | 0.9373 | 0.0000 (0/648) |
| B_s1 | B | 0.8806 | 0.0000 (0/833) | 0.8818 | 0.0000 (0/648) |
| Dthin_s0 | D | 0.9174 | 0.0029 (2/684) | 0.9190 | 0.0062 (4/648) |
| Dthin_s1 | D | 0.8326 | 0.0071 (5/706) | 0.8305 | 0.0062 (4/648) |
| P_s0 | P | 0.8713 | 0.0000 (0/889) | 0.8725 | 0.0000 (0/648) |
| P_s1 | P | 0.8787 | 0.0000 (0/881) | 0.8786 | 0.0000 (0/648) |

| arm | C full | J full | C equal | J equal |
|---|---|---|---|---|
| A | 0.9100 | 0.0000 | 0.9117 | 0.0000 |
| B | 0.9080 | 0.0006 | 0.9096 | 0.0000 |
| D | 0.8750 | 0.0050 | 0.8748 | 0.0062 |
| P | 0.8750 | 0.0000 | 0.8755 | 0.0000 |

Against the scope's figures on another embedder (J = 0 for A and B): UAE gives J_A = 0 in both views, exactly. J_B = 0
in the equal-utterance view and 0.0006 in the full view: one jump in 900 late utterances of B_s0 (B_s1 has none). So
UAE agrees for A, and for B up to that one utterance in the full view.

## Embedder serving and the local cross-check

The order asked for UAE-Large-V1 run locally on CPU. On vm2 the local model ran at 0.41 utterances/s (32 utterances
in 77.7 s, 4 threads, load average about 9), which is about 8.5 h for the 12,512 utterances. The values were
therefore embedded with the same model id served by the hive endpoint ($0; `--cross-check-model WhereIsAI/UAE-Large-V1 --dim 1024`),
which is also how Vendi was embedded in the 12-21 dev look (results/prefreeze/final/eval_final.sh). The endpoint does
not expose a model revision. To tie the endpoint to a revision, `local_vs_endpoint.py` embeds a 39-utterance
block of A_s0 (turns 967-1005, rounds 149-154) locally with revision 9c9b2c999b3350cfb3171ed429320668e39b00b8
(sentence-transformers 6.3.0, torch CPU, model from the HF hub) and compares: cos(local, endpoint) is between 0.99990 and 0.99996
per utterance, and the 30 c_t values differ by at most 0.0016 (mean 0.0005). Output: local_vs_endpoint.json.

## Reproduce

    # endpoint key in HIVE_KEY (never written to disk); cache dir is outside the repo
    python -m omega_collapse.eval.continuity_eval --results results/s1_oa_arms/runs --cache-dir <cache>         --cross-check-model WhereIsAI/UAE-Large-V1 --dim 1024 --base-url https://llm.a.singularitycompute.com/v1         --key-env HIVE_KEY --validity gate_vendi --out results/continuity_ref/continuity_ref.json
    # local embedder instead (slow on vm2): --local-model WhereIsAI/UAE-Large-V1 (HF_HOME with the model cached)
    python results/continuity_ref/local_vs_endpoint.py --run results/s1_oa_arms/runs/A_s0 --round 150 --n 30         --cache-dir <cache> --out results/continuity_ref/local_vs_endpoint.json

The values were computed three times from the same embedding cache (before a model-info edit in the CLI, after it,
and after the CLI moved from omega_harness/ to omega_collapse/eval/ to keep the S2 freeze manifest unchanged), with
identical per-run and per-arm values each time; the committed file is the last run, with the final code. It holds the
sha256 of every input file (transcript.jsonl, gate.json, flags.json, omega_run.json per run), of each thinned
transcript, and of every code file it used (code_sha256). SHA256SUMS covers this folder and the code files.
