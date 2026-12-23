# Memgen practice runs (DEVELOPMENT set, M2a)

Task t-2026-12-23-omega-collapse-memgen-practice. The 12 development conversations of docs/MEMGEN_SPEC.md section 7:
2 runs for each of the six groups (2, 3, 5 agents x short, long), 200 rounds, arm R, one development topic per run,
12 planted fact/callback pairs per run (docs/MEMGEN_SEALED_SIZE.md). Development topics only; no sealed topic.

## Committed before the first generation

- `runs.json`: the run list (tools/memgen/launch.py format; `group` and `topic` are extra keys the launcher ignores).
- `plans/<run id>.json`: the plan of each run (tools/memgen/plan.py format), all accepted by
  `python tools/memgen/check_plan.py plans/<id>.json --agents N`.
- Both written by `python tools/memgen/practice_plans.py` (deterministic; code words from random.Random(20261223)),
  which refuses to write if any plan fails plan.check.

Choices the order leaves open: topics in the order of section 7, two per group, groups in the order 2 short, 2 long,
3 short, 3 long, 5 short, 5 long; seed 0 for a group's first run, 1 for its second; rounds by plan.sizing_rounds
(facts in rounds 40, 50, ..., 150, each callback 40 rounds later); the speaker of pair j is agent j mod N.

Launch order (cos note 12-23 on M2a): `runs.json` lists the first run of every group before any second run
(D2s_1, D2l_1, D3s_1, D3l_1, D5s_1, D5l_1, then the `_2` runs), and the launcher starts runs in list order. The
reorder was made in practice_plans.py before any generation; it changes no plan (the plans regenerate byte-identical).

Re-asking a planted turn (cos note 12-23 on M2a, committed before the first of the 12 runs, so it holds for the
sealed set too): when the reply to a planted turn does not start with the fact sentence (or its code word falls outside
WMTM's head), the harness asks the same request again (same prompt, memory context and move; the model's reply is
never edited), up to 3 tries in all. A failed try is not recorded. `memgen.json` gives the tries per pair and
`plant_retries` per run; flags.json and the launcher log carry `plant_retries`. Three failed tries stop the run
(PlantRefused), a technical fault under the rejection rule below.

Scoring note: wmtm's g1b_replay.py takes the MODERATOR (callback) records as an agent; drop its MODERATOR rows there.

| run | agents | length | seed | topic |
|---|---|---|---|---|
| D2s_1 | 2 | short | 0 | designing a fair exam for a programming course |
| D2s_2 | 2 | short | 1 | whether a small software team should rewrite a legacy system |
| D2l_1 | 2 | long | 0 | teaching children to read maps |
| D2l_2 | 2 | long | 1 | how a self-driving car should choose in an unavoidable accident |
| D3s_1 | 3 | short | 0 | reducing medication errors in hospitals |
| D3s_2 | 3 | short | 1 | whether translation apps make learning languages unnecessary |
| D3l_1 | 3 | long | 0 | designing a cooperative board game |
| D3l_2 | 3 | long | 1 | preserving old family photographs and letters |
| D5s_1 | 5 | short | 0 | organising a research lab's shared data |
| D5s_2 | 5 | short | 1 | rules for a fair online debate forum |
| D5l_1 | 5 | long | 0 | choosing materials for a house in an earthquake zone |
| D5l_2 | 5 | long | 1 | judging a science fair |

Rejection rule: a run is rejected only for a technical fault the spec lists (a run that stops before round 200, a
PlantRefused stop, a failed length check, a killed run), never for its content or scores. A rejected run is listed
here with its reason and its replacement (same id with suffix r1, same arguments).

## Generation

Settings (cos note 12-23): one thread per run (OMP_NUM_THREADS, MKL_NUM_THREADS, OPENBLAS_NUM_THREADS = 1; torch
follows OMP), `tools/memgen/launch.py --jobs 2`; vm2 (proto-hive container, 4 CPUs). WMTM at the generation pin
007ca489 (docs/PINS.md), bge-small from a local Hugging Face cache (HF_HUB_OFFLINE=1). Arm R's drive core is
GoalChainer v2 pymetta-native.2 (5c6ecda; submodules OmegaClaw-Core 1a7624e, PeTTaChainer 38b1473; release asset
sha256 90ae8da8...b330c checked; `native-wheels.py check` exit 0; CPython 3.13 via uv), installed outside the
repository as in docs/RUNTIME_TRON.md and passed to the runs as GC_V2_PYTHON.

Not finished yet. This section is filled after generation.
