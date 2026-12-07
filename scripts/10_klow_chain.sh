#!/bin/bash
# K-LOW independent chain at p = 65521 (lift.c is not used):
#   self-tests vs literal constructions, literal degree-8 check, checks C0-C5 for all 463 stored
#   kernels of degrees 8..14, second eliminator (Sage) on every witness minor, and the 176 degree-15
#   certificate matrices rebuilt with klow (det != 0, = stored det, entry-by-entry = indep_eval B).
# Outputs in run/klow/.  Last line of run/klow/chain.out is "KLOW CHAIN DONE ... result=PASS|FAIL".
# Env: CPUS="16 17 ..." (one worker per CPU), MEMA (per-process limit, phase A, default 7G),
#      MEMCAPA (memo cap GB, phase A, default 5), NB (phase-B workers, default 4), MEMB (default 14G).
source "$(dirname "$0")/common.sh"
if [ -n "$CPUS" ]; then CPUS=($CPUS); else CPUS=(); for ((i=0; i<${NW:-4}; i++)); do CPUS+=(""); done; fi
MEMA=${MEMA-7G}; MEMCAPA=${MEMCAPA:-5}; NB=${NB:-4}; MEMB=${MEMB-14G}
DATA=$ROOT/data/p65521
K=$ROOT/run/klow
mkdir -p $K/logs $K/work
rm -rf $K/src; cp -r code/klow/src $K/src            # sage_det.py reads ../logs, ../work relative to src/
export KLOW_SO=$ROOT/build/klow.so
[ -f "$KLOW_SO" ] || { echo "run scripts/01_build.sh first"; exit 1; }
exec >> $K/chain.out 2>&1
echo "KLOW CHAIN START $(stamp) cpus=${CPUS[*]} klow.so=$(sha256sum $KLOW_SO | cut -c1-16)"
T0=$(date +%s)
cd $K
launch "${CPUS[0]}" "$MEMB" $PY src/selftest.py logs/selftest.log; echo "selftest rc=$? $(stamp)"
launch "${CPUS[0]}" "$MEMB" $PY src/lit8.py $DATA logs/lit8.jsonl; echo "lit8 rc=$? $(stamp)"
for d in 14 13 12 11 10 9 8; do $PY $ROOT/scripts/klow_order.py $DATA/deg$d.npz > work/order$d.txt; done
workerA() {  # degrees 14..8, shapes claimed through work/claims_<d>
  local i=$1 cpu=$2
  for d in 14 13 12 11 10 9 8; do
    launch "$cpu" "$MEMA" $PY src/check_level.py --dir $DATA --deg $d --shapes @work/order$d.txt \
      --log logs/lvl_${d}_w$i.jsonl --minors work/minors --memcap $MEMCAPA --claim work/claims_$d >> logs/wA_$i.err 2>&1
    echo "workerA $i deg $d rc=$? $(stamp)"
  done
}
echo "phase A start $(stamp)"
for i in "${!CPUS[@]}"; do workerA $i "${CPUS[$i]}" & done; wait
echo "phase A end $(stamp)"
# retry pass: shapes claimed but without a log record (e.g. a worker killed by the memory limit)
$PY - <<'PY' > work/missingA.txt
import json, glob, os
for d in range(8, 15):
    done = {json.loads(l).get('lam') for f in glob.glob(f'logs/lvl_{d}_*.jsonl') for l in open(f)}
    for c in sorted(os.listdir(f'work/claims_{d}')):
        if c not in done: print(d, c)
PY
if [ -s work/missingA.txt ]; then
  echo "retrying $(wc -l < work/missingA.txt) shapes with memcap 11, limit $MEMB"
  while read d l; do rmdir work/claims_$d/$l
    launch "${CPUS[0]}" "$MEMB" $PY src/check_level.py --dir $DATA --deg $d --shapes $l --log logs/lvl_${d}_retry.jsonl \
      --minors work/minors --memcap 11 --claim work/claims_$d >> logs/retry.err 2>&1; done < work/missingA.txt
fi
launch "${CPUS[0]}" "$MEMB" $PY src/sage_det.py logs/sage_det.jsonl 8 9 10 11 12 13 14; echo "sage_det rc=$? $(stamp)"
echo "phase B start $(stamp)"
cp $ROOT/code/klow/order15.txt work/order15.txt
workerB() { launch "$2" "$MEMB" $PY src/recon15.py $DATA logs/recon15_w$1.jsonl @work/order15.txt $ROOT/data/indep_eval_B \
  --claim=work/claims_15 >> logs/wB_$1.err 2>&1; echo "workerB $1 rc=$? $(stamp)"; }
for ((i=0; i<NB; i++)); do workerB $i "${CPUS[$i]}" & done; wait
$PY - <<'PY' > work/missingB.txt
import json, glob, os
done = {json.loads(l).get('lam') for f in glob.glob('logs/recon15_*.jsonl') for l in open(f)}
print('\n'.join(c for c in sorted(os.listdir('work/claims_15')) if c not in done))
PY
if [ -n "$(tr -d '\n' < work/missingB.txt)" ]; then
  for l in $(cat work/missingB.txt); do rmdir work/claims_15/$l; done
  launch "${CPUS[0]}" "$MEMB" $PY src/recon15.py $DATA logs/recon15_retry.jsonl @work/missingB.txt $ROOT/data/indep_eval_B --claim=work/claims_15 >> logs/retry.err 2>&1
fi
echo "phase B end $(stamp)"
$PY $ROOT/scripts/klow_summary.py . > summary.txt; rc=$?
cat summary.txt
echo "KLOW CHAIN DONE $(stamp) wall_s=$(( $(date +%s) - T0 )) result=$([ $rc = 0 ] && echo PASS || echo FAIL)"
