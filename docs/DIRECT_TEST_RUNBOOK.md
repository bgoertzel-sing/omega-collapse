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

The launcher holds the run list, the settings, the 3 GB rule and the first-R-run rule. If vm2 has waited 60 minutes for 3 GB and the first run of its seed has not started, its launcher stops with exit 6. Nothing of that seed has run. Tell cos, who moves the whole seed: on vm3 stop the launcher process (its runs go on), then start it again with `--seeds 11,12,13` (batch 2: `--seeds 14,15,16`). Never have two launchers on one machine. Never split a seed.

**3. While runs are going, read only:** launch.log, `NAME.check` (faults and the memory mark), `NAME.peak`, the round number in `NAME.log`, 429 counts, free memory (memory.max - memory.current + inactive_file of the container). No transcript, no score.

- Exit 5, a run was killed: machine down, endpoint outage or error exit before round 200. Check that this is the cause, then start the launcher with `--restart NAME` added. It restarts from round 0, keeps the old folder and refuses a third restart; then tell cos. After two restarts a dead D2 or P run no longer stops the others; a dead R or B run ends the test, so also run `touch runs/direct/stop` on the other machine. If `NAME.check` has a line starting with "memory:", don't restart: treat it as exit 4. Never restart a finished run.
- Lasting 429s on vm3: `echo 1 > runs/direct/slots`.
- Launcher gone, runs still going: start it again with the same command; it picks them up.
- Exit 4: a finished run failed its check. Either it is an invalid R or B run, and the test has ended (plan section 10), or a memory check failed. Run `touch runs/direct/stop` on the other machine too, so nothing new starts there, and tell cos. Keep the folder and do not repeat the run.
- Exit 6, vm2 only: seed 13 (or 16) does not fit, see step 2.
- "pid file is missing": the message says what to look for and what to write into the file.

**4. Bring the vm2 folders to vm3**, after each batch, when none of its runs is still going:

```
vm2: cd runs/direct
     if [ -z "$EMBEDDING_API_KEY" ]; then echo "NO KEY SET, nothing checked"; else printf '%s' "$EMBEDDING_API_KEY" | grep -rlF -f - R_s13 B_s13 P_s13 D2_s13; [ $? = 1 ] && echo "no key found"; fi
     # go on only if it prints "no key found" and nothing else; if it names a file, stop and tell cos
     OUT=<repository>/results/direct_test/runs_vm2; mkdir -p $OUT
     for r in R_s13 B_s13 P_s13 D2_s13; do tar -cJf $OUT/$r.tar.xz $r; done
     cd $OUT && sha256sum *.tar.xz > SHA256SUMS
```

ProtomegaTron commits the four archives and SHA256SUMS under results/direct_test/runs_vm2/ and posts them as its result. No worker pushes. cos hands them to vm3 as a file with a note. Batch 2 does the same with seed 16; SHA256SUMS then lists all eight. Expected size: about 2 to 6 MB per archive, about 14 MB for the four of a seed. Measured on one earlier 200-round run per arm, packed the same way: R 2.3, D2 2.8, P 3.5, B 5.4 MB; those runs were made before the memory fix, so R and D2 may differ somewhat. The archives must hold no key: the check above looks for it before packing.

```
vm3: put the files into an empty folder, sha256sum -c SHA256SUMS
     mkdir runs/direct_all; unpack there; link the finished vm3 folders (not stopped*) beside them
```

A run that is still dead after two restarts goes along with the finished ones: the guard and final steps name it as invalid.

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
