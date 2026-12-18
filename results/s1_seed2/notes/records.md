# DeepSeek test B record (3 x 20 rounds, 2 at once, 1 kill+resume)
jobs.json: dsB_1/2/3 arm B seeds 0/1/2, 20 rounds, topic "How do migratory birds find their way?", budget_usd 0, driver s1_run.
launcher.log (first launch, commit 2f4f52a+dirty):
 13:23:02 START dsB_1 resume=False max_par=2; 13:23:07 START dsB_2 resume=False
 13:32:07 END dsB_2 rc=1 (killed on purpose; status=failed rounds_done=4)
 13:57:13 END dsB_1 rc=0; CHECK FAILED bad=[rounds_done=20] -> false fail: check_run expected 200 rounds. Fixed in 2a8ebac (launcher passes job rounds argv3) + test 2d01cd9.
launcher_resume.log:
 14:07:18 START dsB_2 resume=True; 14:07:23 START dsB_3 resume=False
 14:39:13 END dsB_2 rc=0 CHECK ok; 14:44:28 END dsB_3 rc=0 CHECK ok; ledger 43.266587 unchanged ($0 endpoint)
16:30 manual recheck: check_run.py dsB_test/runs/dsB_1 B 20 -> ok:true, rounds_done 20, rc 0.
Disclose: start_commit recorded 2f4f52a(+dirty) for the run launched before the fix commits.
- 16:38 parked runs/Dthin_s2_refused_init_0722 -> s1_seed2/parked/ (refused init 07:22, 0 records, empty transcript.jsonl; would raise judge_runs L45 ValueError). Not deleted.
