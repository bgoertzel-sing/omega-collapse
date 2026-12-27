# Direct test runbook

Rules: docs/DIRECT_TEST_PLAN.md. Run everything from the repository root at the reviewed commit, inside the memory-limited container or service. `$PY` is the Python of the run environment.

**1. Set up (both machines)**

```
unset PYTHONPATH
export WMTM_PATH=<wmtm at 8bfbef9> GC_V2_PYTHON=<GoalChainer runtime>/src/.venv/bin/python HF_HOME=<model cache> HF_HUB_OFFLINE=1
export EMBEDDING_BASE_URL=<hive endpoint>      # EMBEDDING_API_KEY comes from the machine's secret store; never print it
$PY -m tools.direct_test.versions              # must print "match"; the launcher refuses otherwise
```

**2. Batch 1**

```
vm3: setsid nohup $PY -m tools.direct_test.launch --machine vm3 --batch 1 --out-root runs/direct >> launch.log 2>&1 &
vm2: setsid nohup $PY -m tools.direct_test.launch --machine vm2 --batch 1 --out-root runs/direct >> launch.log 2>&1 &
```

Before starting, remove finished test files from /dev/shm: they count as used memory. vm3 needs room for two runs at once; with one at a time the whole test takes about 3.7 days instead of about 2, so tell cos if the second run does not start.

The launcher holds the run list, the settings, the 3 GB rule and the first-R-run rule. If seed 13 does not fit on vm2, do not start it there: give vm3 `--seeds 11,12,13` (batch 2: `--seeds 14,15,16`). Never split a seed.

**3. While runs are going, read only:** launch.log, `NAME.check` (faults and the memory mark), `NAME.peak`, the round number in `NAME.log`, 429 counts, free memory (memory.max - memory.current + inactive_file of the container). No transcript, no score.

- Lasting 429s on vm3: `echo 1 > runs/direct/slots`.
- Launcher gone, runs still going: start it again with the same command; it picks them up.
- Exit 4, a check that stops new starts: an invalid R or B run (the test has ended, plan section 10), a failed memory check, or a run that died early (see the restart line below). If it is not a restart case, run `touch runs/direct/stop` on the other machine too, so nothing new starts there. Tell cos. Keep the folder and do not repeat the run.
- Run killed, machine down, endpoint outage or error exit before round 200: check that this is the cause, then start the launcher with `--restart NAME` added. It restarts from round 0, keeps the old folder and refuses a third restart. Never restart a finished run.

**4. Bring the vm2 folders to vm3**, after each batch, finished runs only:

```
vm2: cd runs/direct && for r in R_s13 B_s13 P_s13 D2_s13; do tar -cJf $r.tar.xz $r; done && sha256sum *_s13.tar.xz > SHA256SUMS_s13
     commit the four archives and SHA256SUMS_s13 (git add -f: runs/ is ignored) on branch data/direct-test-vm2, push it (batch 2: s16)
vm3: git fetch origin data/direct-test-vm2, take the files into an empty folder, sha256sum -c SHA256SUMS_s13
     mkdir runs/direct_all; unpack there; link the finished vm3 folders (not stopped*) beside them
```

**5. Guard step, once, on vm3**, when all 12 runs of batch 1 are in `runs/direct_all`:

```
$PY -m tools.direct_test.guard --results runs/direct_all --cache-dir runs/cache --base-url "$EMBEDDING_BASE_URL" --out runs/guard.json
```

Exit 0: run batch 2 (step 2 with `--batch 2 --guard runs/guard.json`; send that file to vm2). Exit 3: stop, go to step 6. Exit 2: nothing was computed; the message says why. An invalid R or B run means the test has ended; tell cos. Invalid D2 or P runs are left out and listed under `left_out`.

**6. Final step, once**, after all 24 runs, after a stop, or after an invalid run in batch 2 has stopped the launches:

```
$PY -m tools.direct_test.decide --results runs/direct_all --guard runs/guard.json --cache-dir runs/cache --base-url "$EMBEDDING_BASE_URL" --out runs/decision.json
```

Then the judge step, plan section 10.
