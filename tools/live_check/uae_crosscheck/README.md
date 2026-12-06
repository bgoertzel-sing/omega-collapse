# Live embedding cross-check (S0c v1, 2026-12-04 07:11-07:20 UTC), evidence for report section 4

No OpenAI key on the build host, so the production embedder (text-embedding-3-large) was not run. Instead the
production pipeline (`python3 -m omega_collapse.eval.pipeline --cross-check-model WhereIsAI/UAE-Large-V1 --dim 1024`)
was pointed at the hive's free OpenAI-compatible embedding endpoint. Cost: $0 (endpoint is not billed per call).

| file | what |
|---|---|
| live_uae.log, live_uae_go.json | canary "go" layout (letter-string fresh words) with UAE: NO_GO_D_EQUALS_P. Expected: the random strings are lexically new but semantically empty, so a real embedder sees no semantic novelty in D. |
| semantic_canary.py | same layout with REAL English fresh words (vocabulary = first-seen words of the preprint text, argv[1]) |
| live_uae_sem.log, live_uae_sem.json | that canary with UAE: utterance Vendi separates D (vendi_d_ge_max_bp true) but window-document distances do not; margin_all_seeds false, seed spread up to 0.064 vs GO margin 0.03 (report s4 warning). |
| live_uae2.log | rerun log |

These are smoke evidence only (not acceptance criteria). The real 3-large canary stays an open item until a key exists.
