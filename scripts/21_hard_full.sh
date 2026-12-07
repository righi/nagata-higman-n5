#!/bin/bash
# Hardened verifier, full run at prime P (default 65521): stage B = all 176 degree-15 certificates
# (one process per certificate, workers = CPUS); optional stage A (STAGEA=1) = all 463 kernels of
# degrees 8..14 in 2 parts.  Uses the C engine lift.c (build with 01_build.sh).
# Re-running the script processes only certificates without a queue entry in run/hard/full<P>/queue and then
# summarises all of them.  Last line of run/hard/full_<P>.out: "HARD FULL DONE p=<P> result=PASS|FAIL ...".
source "$(dirname "$0")/common.sh"; cpu_list
p=${P:-65521}; MEM=${MEM-14G}; STAGEA=${STAGEA:-0}; ARENA=${ARENA:-1200}   # memo arena (M words) per process
[ -f code/lchk-verifier/lchk/liblift.so ] || { echo "run scripts/01_build.sh first"; exit 1; }
L=$ROOT/run/hard/full$p; mkdir -p $L/queue
exec >> $ROOT/run/hard/full_$p.out 2>&1
echo "HARD FULL START $(stamp) p=$p cpus=${CPU[*]} stageA=$STAGEA arena_mw=$ARENA mem=$MEM"
T0=$(date +%s)
RUN() { local cpu=$1 stem=$2; shift 2
  launch "$cpu" "$MEM" $PY code/lchk-verifier/verify_certs_v2.py --dir data/p$p --p $p --n 5 --base 8 --top 15 \
    --log $L/$stem.jsonl "$@" > $L/$stem.out 2>&1; }
if [ "$STAGEA" = 1 ]; then
  for i in 0 1; do ( RUN "${CPU[$i]}" kern_part$i --check_from 0 --part $i/2 --skip_certs --spot 1 --spot_every 6 --spot_maxdeg 13 --arena_limit_mw $ARENA
                     echo $? > $L/kern_part$i.rc; echo "stage A part $i rc=$(cat $L/kern_part$i.rc) $(stamp)" ) & done; wait
fi
ls data/p$p/certs | sed 's/^cert_//; s/\.json$//' > $L/order.txt
[ -f data/p$p/cert_order.txt ] && { cp data/p$p/cert_order.txt $L/order.txt; ls data/p$p/certs | sed 's/^cert_//; s/\.json$//' | grep -vxFf data/p$p/cert_order.txt >> $L/order.txt || true; }
worker() { local cpu=$1
  while read l; do mkdir $L/queue/$l 2>/dev/null || continue
    RUN "$cpu" cert_$l --check_from 15 --only_certs "$l" --spot 0 --spot_top 0 --arena_limit_mw $ARENA
    rc=$?
    if [ $rc -ne 0 ] && [ $rc -ne 1 ] && [ $rc -ne 2 ]; then   # killed (e.g. memory limit): retry once, smaller arena
      echo -e "$l\t$rc\tkilled; retry with arena ${ARENA_RETRY:-300}" >> $L/cert_status.tsv
      mv $L/cert_$l.out $L/cert_$l.try1.out; mv $L/cert_$l.jsonl $L/cert_$l.try1.jsonl
      RUN "$cpu" cert_$l --check_from 15 --only_certs "$l" --spot 0 --spot_top 0 --arena_limit_mw ${ARENA_RETRY:-300}
      rc=$?
    fi
    echo -e "$l\t$rc" >> $L/cert_status.tsv
  done < $L/order.txt; }
echo "stage B start $(stamp)"
for c in "${CPU[@]}"; do worker "$c" & done; wait
echo "stage B end $(stamp)"
$PY - $L $STAGEA <<'PY'
import json, os, sys
L, stageA = sys.argv[1], sys.argv[2] == '1'
def summ(path):
    s = None
    if os.path.exists(path):
        for line in open(path):
            r = json.loads(line)
            if r.get('check') == 'summary': s = r
    return s
order = [l.strip() for l in open(f'{L}/order.txt') if l.strip()]
cp = sum(1 for l in order if (s := summ(f'{L}/cert_{l}.jsonl')) and s['result'] == 'PASS' and s['certs_ok'] == s['certs_checked'] == 1)
fails = [l for l in order if not ((s := summ(f'{L}/cert_{l}.jsonl')) and s['result'] == 'PASS' and s['certs_ok'] == s['certs_checked'] == 1)]
ok = cp == 176 and len(order) == 176
extra = ''
if stageA:
    sh = bad = 0; kp = 0
    for i in (0, 1):
        s = summ(f'{L}/kern_part{i}.jsonl'); rc = open(f'{L}/kern_part{i}.rc').read().strip()
        if s: sh += s['shapes']; bad += s['shape_bad']; kp += (rc == '0' and s['result'] == 'PASS')
    ok = ok and kp == 2 and sh == 463 and bad == 0
    extra = f' kernel_parts_pass={kp}/2 shapes_checked={sh}/463 shape_bad={bad}'
print(f"certs_pass={cp}/176 failed={fails[:20]}{extra}")
open(f'{L}/RESULT', 'w').write('PASS' if ok else 'FAIL')
PY
echo "HARD FULL DONE p=$p result=$(cat $L/RESULT) wall_s=$(( $(date +%s) - T0 )) $(stamp)"
