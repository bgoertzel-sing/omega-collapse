# S2 RUNBOOK (omega-collapse, paid S2 runs)

Status: readiness only. Nothing here has been run with paid calls. Every paid batch needs its own hive order
that names the topics, the seeds, the cap and the machines. Never raise or bypass the cap.

## 0. Freeze
- Frozen manifest: `results/s2_ready/manifest.json`, sha `91e70716...`, 46 files plus pinned WMTM, GoalChainer and
  embedder versions. It was taken at commit `77ec39c` (`built_at_commit`, the branch head when built), not at the
  task base `5862850`. Later commits on this branch change only results/docs, so the frozen commit for S2 is the
  reviewed branch head named in the result report; any commit that passes the check below runs the same frozen code.
- Check before every batch: `python -m tools.manifest.manifest --check results/s2_ready/manifest.json`.
  The launcher runs the same check itself and refuses on a mismatch (`REFUSE: manifest mismatch`).
- Any change to a manifest file (harness, controller, sensors, drive, scores, gc_runner, configs, thresholds)
  means a new freeze: rebuild the manifest, rerun the full suite and the dry run (step 2), and get a new order.

## 1. Environment (vm3; for Tron see docs/RUNTIME_TRON.md)
- `env -u PYTHONPATH`, `WMTM_PATH=<wmtm 007ca489>`, `GC_V2_PYTHON=<goalchainer runtime venv python>` (R and D2 need it).
- The run interpreter is `--python`: it must have `openai` installed (the GC runtime venv does not; on vm3 use the harness venv).
- The key file is passed with `--key-file` and is read only by s1_oa. Never print, log or commit it.

## 2. Gate before paying (canary, per-run check, pilot; this repo has no EXPERIMENT_SANITY_GATE.md)
1. Run the full test suite at the frozen commit with WMTM_PATH and GC_V2_PYTHON set; it must have 0 failures.
2. Mock dry run through the exact production path, at $0:
   `python -m tools.launcher.launcher --python <wrapper: exec /usr/bin/time -v <venv python> "$@"> --out-root /dev/shm/s2_dry/runs
    --topic-file results/s2_ready/pilot_topic.txt --manifest results/s2_ready/manifest.json --seeds 0,1
    --arms B,P,C,R,D2 --rounds 20 --mock v2_native --cap-total 1 --cap-run 0.01 --n 3 --machine all
    --key-file <dummy file> --ledger /dev/shm/s2_dry/ledger.json`
   (The wrapper puts wall time and peak RSS into each run log; summarise with
   `python -m tools.estimate.dry_summary /dev/shm/s2_dry/runs --json OUT`. Reference run:
   results/s2_ready/dry_run4/, at manifest sha 91e70716.)
   It must exit 0, give `CHECK <run> ok` for every run, show the ledger at 0, and every log must carry
   `start_commit` and `manifest_sha`. Reference result (dry_run4): 10/10 ok, ledger 0, 2:21 batch wall, peak RSS 239 MB per run.
3. Paid pilot: before the long batch, run one short paid run per arm (with the cap the order sets) and check it.

## 3. Paid batch
Topic file (andy supplies it at launch; it is never committed before S2): plain UTF-8, one topic per line.
Blank lines and lines starting with `#` are ignored; it needs at least one topic, with no topic repeated. Line i
is topic index i (0-based), and runs are named `ARM_tI_sS` (a one-topic file gives `ARM_sS`). Use the same file,
in the same line order, on both machines.
`python -m tools.launcher.launcher --out-root <R> --topic-file s2_topics.txt --seeds 0,1,2
 --arms B,P,C,R,D2 --rounds 200 --cap-run <order> --cap-total <order> --ledger <shared ledger>
 --key-file <F> --manifest results/s2_ready/manifest.json --machine vm3|tron --n <lanes>
 --python <venv python>`
  (`--machine vm3` selects B,P,C,R and `--machine tron` selects D2 from --arms; `all` = no split)
- Use only this --topic-file path for S2. The legacy `--jobs FILE` path (S1 seed launcher) skips the
  manifest and topic checks, so never use it for S2.
- Split: vm3 runs B, P, C and R with `--n 2` or `--n 3`; Tron runs D2 with `--n 1`.
- The launcher refuses before it starts anything when: the topic file is missing or doesn't hold exactly one line,
  the manifest is missing or mismatched, `--cap-run` is missing or 0 on a paid driver, or an arm is unknown.
- During the batch it stops instead of overspending: exit 3 if ledger + budgets in flight + the next run's
  budget + the score reserve would go over `--cap-total`; exit 4 if a run fails its check. Memory: a new run
  starts only if cgroup anon is at or below 7.5 GB and there have been no new OOM kills; after an OOM it drops to 1 run at a time.
- Resume a failed or interrupted run by rerunning the same command with `--resume <name> [<name> ...]`. That
  run continues from its own transcript up to `--rounds`. Without `--resume`, a run whose out dir is not
  empty is skipped (`SKIP ...: out exists`) and never overwritten. Never delete or edit a ledger entry.
- Ledger check: each machine has its own `--ledger` JSON (`total_usd` plus a `runs` list with run, usd,
  calls, tokens and utc per model). Split `--cap-total` between the machines so that the two caps sum to the
  order's total. Before each start, the launcher reads `total_usd`. After the batch, check that `total_usd`
  equals the sum of `runs[].usd`, that every planned run name appears (a resumed run
  has one entry per attempt; its cost is the sum of those entries), and that `total_usd` is under the cap:
  `python -c "import json;L=json.load(open('<ledger>'));s=sum(r['usd'] for r in L['runs']);print(L['total_usd'],s)"`

## 4. Estimates (45 runs = 5 arms x 9)
- Cost (`tools/estimate/s2_estimate.py`, `estimate_cost.json`): about $130 mean, $159 at the per-arm maximum, at
  gpt-4o-mini + text-embedding-3-large list prices. B, P and C come from metered S1 ledgers (C uses Dthin as a proxy).
  R and D2 come from dev rounds 4-6 DeepSeek tokens, scaled by the B OpenAI/DeepSeek token ratio (prompt 2.61, completion 1.78).
  R and D2 have never run paid, so treat their figures as the least certain.
- Wall clock (`tools/estimate/s2_wall.py`, `estimate_wall.json`): vm3 is the bottleneck. With 3 lanes the batch
  takes 2.7-3.6 days; with 2 lanes, 4.1-5.5 days. Tron's D2 runs alone take 1.5-2.4 days.
  Soonest split (`balanced` rows): Tron also takes 2 of the 9 C runs. That gives 2.5-3.4 days with vm3 at 3 lanes,
  or 3.3-4.6 days if Tron takes 4-5 C runs and vm3 runs 2 lanes. To do this, start a second
  launcher on Tron with `--machine all --arms C --seeds <S>`, give it the same topic file, and on vm3 run C as its
  own `--arms C` launch over the remaining seeds, so no C run is planned twice. Without that, `--machine tron` selects only D2 (the default split is by arm). This choice is the operator's. Peak RSS per 200-round
  R/D2 run was 1.3-1.9 GB (dev rounds), so 3 lanes fit in 15 GB.

## 5. After each run
- Keep the per-run check output, flags.json (start_commit, manifest_sha, topic), and the ledger snapshot. Redact raw logs.
- Commit every artifact you cite. Report tokens and USD from the ledger, not from estimates.
