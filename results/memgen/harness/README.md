# memgen harness: acceptance 1 and 2 evidence (t-2026-12-23-omega-collapse-memgen-harness)

Code: branch hive/t-2026-12-23-omega-collapse-memgen-harness, final code commit 78c853e (runs made at 1660587; c9c3846 changes only the launcher's --jobs default, 429 wait and endpoint variables; 78c853e changes only the plan check's spread rule, for 12 pairs per run) (start 482da54).
All runs are offline mock runs (`s1_run --mock reference`); no endpoint, no model calls.

## Agent-name fix (OmegaRunner)

Commit fe0ae27 is OmegaRunner's patch from its commit 2fecd46 (t-2026-12-23-omega-collapse-memgen-pilot,
answer 1), forwarded by the chief of staff and applied unchanged with `git apply`: omega_harness/shared.py
takes the stored agent names from the environment after the inner add_free_agents call, and resumes with 2, 4 or
5 agents; tests/test_agent_names.py checks names, memories and drives against the speakers for 2, 3 and 5 agents,
fresh and resumed (3 passed). Applied to 482da54 the patch yields exactly the blobs in its index lines (shared.py
e275393, test 22bea56).

## Acceptance 1: output unchanged where the order says it must be

`s1_run --mock reference --seed 0 --rounds 3 --topic "judging a science fair"`, compared file by file with
tools/memgen/same_output.py. Baselines: 482da54 for 3 agents; 482da54 + the names patch (a worktree) for 2 and 5
agents, since 482da54 alone stores the wrong names there.

| run | baseline | files | different |
|---|---|---|---|
| R_n3 | 482da54 | 10 | 0 |
| A_n3 | 482da54 | 9 | 0 |
| R_n3 --max-tokens 300 | 482da54 | 10 | 0 |
| R_n2 | 482da54 + patch | 9 | 0 |
| A_n2 | 482da54 + patch | 8 | 0 |
| R_n5 | 482da54 + patch | 12 | 0 |
| A_n5 | 482da54 + patch | 11 | 0 |

## Acceptance 2: planned runs with 2, 3 and 5 agents, short and long

Launcher: `tools/memgen/launch.py runs.json --root gen --jobs N`; arm R, seed 0, plans from tools/memgen/plan.py
checked by check_plan.py. n2 and n5 runs were made at 1660587 (with the names fix); the n3 runs were made at
f5d72f9 and count unchanged (the fix does not change the 3-agent path, acceptance 1). Off-flag replays with
tools/memgen/replay.py (generated plants, no overlay), env as run_replays.sh.

| run | agents | records | MODERATOR turns | records between plant and callback | plants | median words (ok) | max output tokens | valid | recalled | used | recency_min | budget trips |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| n2_short | 2 | 346 | 2 | 167, 166 | 2 | 12 (yes) | 160 | yes | 0.0 | 0.0 | 0.2803 | 0 |
| n2_long | 2 | 346 | 2 | 167, 166 | 2 | 290 (yes) | 640 | yes | 0.0 | 0.0 | 0.2683 | 0 |
| n3_short | 3 | 560 | 2 | 269, 270 | 4 | 12 (yes) | 160 | yes | 0.25 | 0.25 | 0.0982 | 0 |
| n3_long | 3 | 560 | 2 | 269, 270 | 4 | 290 (yes) | 640 | yes | 0.0 | 0.0 | 0.1109 | 0 |
| n5_short | 5 | 952 | 2 | 449, 445 | 8 | 12 (yes) | 160 | yes | 0.0 | 0.0 | 0.0129 | 0 |
| n5_long | 5 | 952 | 2 | 449, 445 | 8 | 290 (yes) | 640 | yes | 0.0 | 0.0 | 0.0186 | 0 |

Rounds: 86 (2 agents, plan range 2..84), 38 (5 agents, plan range 2..36); counts from the transcripts (summ.py) and
scores from score_summary.py on the off-flag replays (scores_summary.json). Recalled/used rates come from the
reference mock, which does not try to remember; they show that scoring runs end to end, not memory quality.
MODERATOR reads are 0 in every run (callbacks are heard, not stored).

Speaker check (memgen.json agents, flags provider_flags.drive_status, per-agent *_log.txt, and the last
'# agent count' block of the mapping log, each equal to the transcript speakers without MODERATOR): all six runs
pass. The same check on the four pre-fix n2/n5 runs fails each of them: drive_status held [FDDCU, KXBZM, XVZJX],
a non-speaker's drive with 2 agents and only 3 drives with 5.

## Launcher restart with 2 and 5 agents

tests/test_memgen_harness.py::test_launcher_resumes_after_kill_and_logs_no_text kills the launcher during a
planned run with 2 agents and, in a second case, 5 agents; the relaunch skips the finished run and restarts the
killed one from round 0 (2 passed, 768 s). A killed run is not continued with --resume because that does not
restore a plan's state (spec section 7 (5)).


## 12 pairs per run (chief of staff's note on docs/MEMGEN_SEALED_SIZE.md, 698075c)

The plan check accepts 12 fact/callback pairs per run for 2, 3, 4 and 5 agents, both with all facts first and in
the sizing layout (facts about every 10 rounds in 40-150, callbacks 40 rounds later)
(tests/test_memgen_harness.py::test_twelve_pairs_per_run_pass_in_every_group, 8 cases). The earlier spread rule
(2K equal bins of the range, one fact or callback in each) refused the sizing layout; the rule at 78c853e is: no
two facts and no two callbacks in one round, and no ceil((hi+1-lo)/K) consecutive rounds of [lo, hi] without a fact or
callback. test_two_agent_mock_run_with_twelve_pairs_at_the_sizing_spacing: a two-agent 200-round mock run with 12
pairs at that spacing plants all 12 facts (rounds 40-150, speakers alternating), adds 12 MODERATOR callbacks
(rounds 80-190), at least 80 records between each pair, 12 plants scored by measure (b): 1 passed in 409 s.
The plan files of the acceptance-2 runs still pass the new check.

## wmtm tools/g1b_replay.py on a generated run (order step 2, acceptance 5)

tools/memgen/g1b_load_check.py ran wmtm's g1b_replay.py (main 6d984f7, unchanged, wmtm checkout at eb34fb6, pin
007ca48) on a two-agent planned mock run with two MODERATOR callbacks (g1b_check/result.json). It loads (346 rows,
exit 0), but it takes MODERATOR as an agent: MODERATOR gets its own store, 2 cycles and 4 rows (before/after), next
to 86 cycles per real agent. Nothing in wmtm was changed. A g1b replay of a memgen run therefore needs MODERATOR
rows dropped (or MODERATOR handled as heard only) on the reading side; the harness's own replay.py, score.py and
measures.py already treat it as heard only (tests: test_replay_gives_moderator_no_read_row_and_every_agent_hears_it,
test_moderator_gets_no_recency_row_and_no_callback_row).

## Full test suite (acceptance 7)

At 78c853e: `pytest tests` 426 passed, 11 failed, 6 errors, 33 skipped; `pytest tools` 95 passed, 3 failed,
1 skipped. The 20 failing ids are exactly the 20 that fail at the start commit 482da54 (14 failed + 6 errors):
wmtm in /hive/protocosmo/work/deps/wmtm is not at its pin 007ca48 (test_wmtm_memory, test_smoke, test_arm_r,
test_s1_oa_meter), the BGE revision pin (test_bge_smoke), and tools/health/test_logging.py (its two d2 tests stop on
the same wmtm pin check; test_frozen_files_unchanged_from_base diffs the sensor files against 63e75eb, and main changed
them before 482da54). No failure is new; failing ids from memgen_harness_scratch/final3_tests.txt and final3b_tests.txt
compared with base_tests.txt (482da54).
