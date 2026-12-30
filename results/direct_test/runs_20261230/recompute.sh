#!/bin/bash
# Check only, once: committed archives at 8160741 -> fresh folder -> decide.measure -> compare with decision.json
set -e -o pipefail
S=~/work/dtv_scratch; W=~/work/oc-dtc; F=results/direct_test/runs_20261230
D=e765e94041c74ae033a7f9f9471b32b6588bc3055379882d25ea6b8d07e1438f
cd $W; . ~/work/dtc_scratch/env.sh
date -u; echo "HEAD $(git rev-parse --short HEAD) wmtm $(git -C $WMTM_PATH rev-parse --short HEAD)"
[ "$(git -C $WMTM_PATH rev-parse --short HEAD)" = 8bfbef9 ]
git diff --quiet efcb9ec -- . ":(exclude)$F"
echo "$D  runs/decision.json" | sha256sum -c
T=$(mktemp -d /tmp/dtv_recompute.XXXX); echo "folder $T"
git archive 8160741 $F | tar -x -C $T
(cd $T/$F && sha256sum -c --quiet SHA256SUMS && echo "sums ok")
mkdir $T/runs; for f in $T/$F/archives/*.tar.xz; do tar -xJf $f -C $T/runs; done
echo "unpacked $(ls $T/runs | wc -l)"
echo "scoring start $(date -u)"
PYTHONPATH=$W $P $S/recompute_check.py score $T/runs $W/runs/cache "$EMBEDDING_BASE_URL" $S/recompute_raw.json
echo "scoring end $(date -u)"
echo "$D  runs/decision.json" | sha256sum -c
$P $S/recompute_check.py compare $S/recompute_raw.json $T/$F/decision.json $S/recompute_check.json
date -u
