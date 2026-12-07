"""Negative / adversarial controls.  Each variant must BREAK agreement with the direct
deficits (taken from logs/regress.log, n=3/n=4 rows, p given).

  noproj     lowering terms dropped in v_a at the top degree   -> false zeros where m != 0
  dropcorner last corner dropped at the top degree               -> false zeros
  rightonly  top rows = right-multiplied (I_{d-1} x V) only, no R_d -> rank 0 (false nonzero)
  leftonly   top rows = left-multiplied (V x I_{d-1}) only, no R_d  -> false nonzeros
  corrupt    whole tower with corrupted relation (s_n minus one order) -> mismatches vs direct
  undersample top with D-3 rows -> deficient
Usage: python tests/controls.py --n 4 --top 9 --p 65521
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from lchk import eng, kcore, tower  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--n', type=int, required=True)
ap.add_argument('--top', type=int, required=True)
ap.add_argument('--p', type=int, default=65521)
a = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, '..', 'logs', 'controls.log')

direct = {}
for line in open(os.path.join(HERE, '..', 'logs', 'regress.log')):
    r = json.loads(line)
    if r.get('test') == 'regress' and r['n'] == a.n and r['p'] == a.p and r['deg'] == a.top:
        direct[r['lam']] = r['direct_deficit']


def run(variant):
    out = os.path.join(HERE, '..', 'data', f'ctl_n{a.n}_d{a.top}_{variant}')
    if os.path.exists(os.path.join(out, 'tower.jsonl')):
        os.remove(os.path.join(out, 'tower.jsonl'))
    T = tower.Tower(a.p, a.n, a.n, a.top, out, seed=99, mode=1 if variant == 'corrupt' else 0)
    T.do_base()
    for d in range(a.n + 1, a.top):
        T.do_level(d)
    extra = 10
    if variant == 'noproj':
        T.E.set_noproj(1)
    if variant == 'dropcorner':
        T.drop_corner = True
    if variant == 'rightonly':
        T.mode = 2
    if variant == 'leftonly':
        T.mode = 3
    if variant == 'undersample':
        extra = -3
    res = T.do_top(extra=extra) if variant != 'undersample' else None
    if variant == 'undersample':
        # rows = D-3, no top-up
        res = []
        for lam in eng.partitions(a.top):
            cs, kids = T.children(lam)
            tmp = T.E.add_lift(lam, cs, kids)
            D = T.E.D(tmp)
            if D < 4:
                continue
            A = T.E.rows(tmp, 5, 0, D - 3, 0)
            res.append(dict(lam=kcore.lamstr(lam), D=D, rank=eng.rank_mod(A, a.p)))
    wrong = fz = fnz = 0
    for r in res:
        got = r['D'] - r['rank']
        want = direct.get(r['lam'])
        if want is None:
            continue
        if got != want:
            wrong += 1
            if got < want:
                fz += 1
            else:
                fnz += 1
    rec = dict(test='control', variant=variant, n=a.n, top=a.top, p=a.p, n_lam=len(res), wrong=wrong,
               false_zero_dir=fz, false_nonzero_dir=fnz, nonzero_direct=sum(1 for v in direct.values() if v),
               detected=wrong > 0, utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    print(json.dumps(rec), flush=True)
    with open(LOG, 'a') as fh:
        fh.write(json.dumps(rec) + '\n')


for v in ['baseline', 'noproj', 'dropcorner', 'rightonly', 'leftonly', 'corrupt', 'undersample']:
    run(v)
