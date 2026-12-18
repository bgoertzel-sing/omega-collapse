#!/bin/sh
# A4 fail-before/pass-after: new tests/test_launcher.py (08c01f4) against 9a5b80e code vs 08c01f4 code. Separate worktree, A3 untouched.
G=/hive/protomega/work/omega-collapse/bin/git
B=/hive/protomega/work/omega-collapse/ptmp/wt_a4before
PY=/hive/protomega/work/omega-collapse/repo/.venv/bin/python
export TMPDIR=/hive/protomega/work/omega-collapse/ptmp
cd /hive/protomega/work/omega-collapse/wt-tron-runtime
$G worktree remove --force $B 2>/dev/null; $G worktree add --detach $B 9a5b80e
$G show 08c01f4:tests/test_launcher.py > $B/tests/test_launcher.py
cd $B && echo "== BEFORE (code 9a5b80e, tests 08c01f4)"
env -u PYTHONPATH $PY -m pytest -q -p no:cacheprovider --basetemp=$TMPDIR/a4b tests/test_launcher.py 2>&1 | grep -E 'passed|failed|^FAILED|^ERROR' | cut -c1-200
cd /hive/protomega/work/omega-collapse/wt-tron-runtime && echo "== AFTER (08c01f4)"
env -u PYTHONPATH $PY -m pytest -q -p no:cacheprovider --basetemp=$TMPDIR/a4a tests/test_launcher.py 2>&1 | grep -E 'passed|failed|^FAILED|^ERROR' | cut -c1-200
$G worktree remove --force $B; echo A4FB_DONE
