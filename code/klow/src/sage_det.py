"""K-LOW second eliminator: Sage (FLINT/LinBox) det over GF(p) of every saved witness minor work/minors/M_<d>_<lam>.npy,
compared with K-LOW's own numpy det recorded in logs/lvl_<d>.jsonl.  usage: sage_det.py LOG deg [deg ...]"""
import sys, os, json, glob
import numpy as np
from sage.all import matrix, GF

p = 65521
F = GF(p)
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = open(sys.argv[1], 'a')
for d in [int(x) for x in sys.argv[2:]]:
    own = {}
    for l in (x for f in sorted(glob.glob(os.path.join(here, 'logs', f'lvl_{d}.jsonl')) + glob.glob(os.path.join(here, 'logs', f'lvl_{d}_*.jsonl'))) for x in open(f)):
        r = json.loads(l)
        if 'lam' in r:
            own[r['lam']] = r
    n = agree = 0
    bad = []
    for lam, r in sorted(own.items()):
        f = os.path.join(here, 'work', 'minors', f'M_{d}_{lam}.npy')
        if r['c'] - r['dim'] == 0:
            continue
        M = np.load(f).astype(np.int64)
        assert M.shape == (r['c'] - r['dim'],) * 2, (lam, M.shape)
        det = int(matrix(F, M.tolist()).det())
        n += 1
        if det == r['det'] and det != 0:
            agree += 1
        else:
            bad.append((lam, det, r['det']))
    out.write(json.dumps(dict(deg=d, minors=n, sage_det_equal_own_nonzero=agree, bad=bad)) + '\n'); out.flush()
