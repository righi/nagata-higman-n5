"""Summarise a K-LOW run directory (run/klow): exit 0 iff everything passed."""
import json, glob, os, sys
os.chdir(sys.argv[1] if len(sys.argv) > 1 else '.')
def parts(d, mx=None):
    mx = d if mx is None else mx
    if d == 0: yield (); return
    for k in range(min(d, mx), 0, -1):
        for r in parts(d - k, k): yield (k,) + r
ok_all = True
st = [json.loads(l) for l in open('logs/selftest.log')]
for r in st: print('selftest', json.dumps(r))
ok_all &= all(r.get('mismatches', 0) == 0 and r.get('hw_failures', 0) == 0 and r.get('rank_ne_f', 0) == 0 for r in st) and len(st) == 4
ok_all &= any(r.get('test', '').startswith('T3') and r['not_hw'] == r['cases'] for r in st)
l8 = [json.loads(l) for l in open('logs/lit8.jsonl')]
print('lit8 records', len(l8), 'last', json.dumps(l8[-1])[:300])
tot_rows = 0
for d in range(8, 15):
    recs = {}
    for f in glob.glob(f'logs/lvl_{d}_*.jsonl'):
        for l in open(f):
            r = json.loads(l)
            if 'lam' in r: recs[r['lam']] = r
    want = {'-'.join(map(str, p)) for p in parts(d)}
    nok = sum(1 for k in want if recs.get(k, {}).get('ok') is True)
    rows = sum(r.get('nwit', 0) for r in recs.values()); tot_rows += rows
    bad = sorted(k for k in want if recs.get(k, {}).get('ok') is not True)
    print(f'deg {d}: shapes ok {nok}/{len(want)}  witness rows {rows}  bad {bad[:10]}')
    ok_all &= nok == len(want)
sd = [json.loads(l) for l in open('logs/sage_det.jsonl')]
nmin = sum(r['minors'] for r in sd); nagree = sum(r['sage_det_equal_own_nonzero'] for r in sd)
print(f'sage det: minors {nmin}, equal to own det and nonzero {nagree}, bad {[r["bad"] for r in sd if r["bad"]]}')
ok_all &= nmin == nagree and len(sd) == 7
recs = {}
for f in glob.glob('logs/recon15_*.jsonl'):
    for l in open(f):
        r = json.loads(l)
        if 'lam' in r: recs[r['lam']] = r
want = {'-'.join(map(str, p)) for p in parts(15)}
nok = sum(1 for k in want if recs.get(k, {}).get('ok') is True)
nD0 = sum(1 for r in recs.values() if r['D'] == 0)
ncmp = sum(1 for r in recs.values() if r.get('indep_eval_B_mismatch') == 0)
nbar = sum(1 for r in recs.values() if r.get('det_bareiss') is not None)
print(f'deg 15: certificates ok {nok}/176 (D=0: {nD0}); det = stored det, nonzero: {sum(1 for r in recs.values() if r.get("det") and r["det"] == r["det_stored"])}; '
      f'Bareiss cross-check {nbar}; B identical to indep_eval B: {ncmp}; bad {[k for k in want if recs.get(k, {}).get("ok") is not True][:10]}')
ok_all &= nok == 176
print('RESULT', 'PASS' if ok_all else 'FAIL')
sys.exit(0 if ok_all else 1)
