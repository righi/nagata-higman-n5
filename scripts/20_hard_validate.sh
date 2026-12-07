#!/bin/bash
# Hardened verifier (verify_certs_v2.py), validation only, on both primes. Output: run/hard/validate_p*.out
source "$(dirname "$0")/common.sh"
mkdir -p run/hard
rc_all=0
for p in 65521 65519; do
  $PY code/lchk-verifier/verify_certs_v2.py --dir data/p$p --p $p --n 5 --base 8 --top 15 --validate_only \
     --log run/hard/validate_p$p.jsonl > run/hard/validate_p$p.out 2>&1
  rc=$?; echo "exit $rc" >> run/hard/validate_p$p.out; tail -n 3 run/hard/validate_p$p.out; rc_all=$((rc_all|rc))
done
echo "HARD VALIDATE DONE $(stamp) result=$([ $rc_all = 0 ] && echo PASS || echo FAIL)"
