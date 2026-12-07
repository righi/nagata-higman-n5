"""K-LOW worker: checks C0-C5 of SUFFICIENCY.md for a list of shapes, with the K-LOW evaluator (klow.c).
usage: check_level.py --dir DATA --deg d --shapes all|a,b,c|@file --log LOG [--minors DIR] [--memcap GB]"""
import argparse, json, os, sys, time, resource, hashlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import klowpy as KP

ap = argparse.ArgumentParser()
ap.add_argument('--dir', required=True)
ap.add_argument('--deg', type=int, required=True)
ap.add_argument('--shapes', default='all')
ap.add_argument('--log', required=True)
ap.add_argument('--minors', default='')
ap.add_argument('--memcap', type=float, default=12.0)
ap.add_argument('--chunk', type=int, default=16)
ap.add_argument('--claim', default='', help='claim dir: skip shapes already claimed by another worker')
a = ap.parse_args()
p = KP.P
lf = open(a.log, 'a')


def log(r):
    r['maxrss_mb'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    r['utc'] = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime())
    lf.write(json.dumps(r) + '\n'); lf.flush()


eng = KP.Engine(p)
data = KP.load_tower(eng, a.dir, top=a.deg)
sha = {f'deg{d}.npz': hashlib.sha256(open(os.path.join(a.dir, f'deg{d}.npz'), 'rb').read()).hexdigest()
       for d in range(8, a.deg + 1)}
log(dict(stage='loaded', deg=a.deg, sha256=sha, nshapes=len(data)))

d = a.deg
if a.shapes == 'all':
    todo = [lam for lam in KP.partitions(d)]
elif a.shapes.startswith('@'):
    todo = [tuple(int(x) for x in s.split('-')) for s in open(a.shapes[1:]).read().split()]
else:
    todo = [tuple(int(x) for x in s.split('-')) for s in a.shapes.split(',')]

for lam in todo:
    ls = KP.lstr(lam)
    if a.claim:
        try:
            os.makedirs(a.claim, exist_ok=True); os.mkdir(os.path.join(a.claim, ls))
        except FileExistsError:
            continue
    t0 = time.time()
    D = data[lam]
    K = D['K'] % p
    c, dim = K.shape
    rec = dict(lam=ls, deg=d, kind=D['kind'], c=c, dim=dim)
    bad = []
    # C1 corners / dimensions
    if D['kind'] == 'lift':
        own = KP.corners(lam)
        ccorn = eng.c_corners(lam)
        rec['corners'] = own
        if D['corners'] is None or list(D['corners']) != own:
            bad.append('C1_stored_corners')
        if ccorn != own:
            bad.append('C1_engine_corners')
        if c != sum(data[KP.child(lam, x)]['K'].shape[1] for x in own):
            bad.append('C1_dim')
    else:
        if c != KP.nsyt(lam):
            bad.append('C1_nsyt')
    # witness indices
    wr = [int(x) for x in D['wit_rows']]
    wc = [int(x) for x in D['wit_cols']]
    S = D['specs']
    rec['nrows_stored'] = int(S.shape[0])
    rec['nwit'] = len(wr)
    if len(wr) != c - dim or len(wc) != c - dim or len(set(wr)) != len(wr) or len(set(wc)) != len(wc):
        bad.append('wit_size')
    if wr and (min(wr) < 0 or max(wr) >= S.shape[0]):
        bad.append('wit_rows_range')
    if wc and (min(wc) < 0 or max(wc) >= c):
        bad.append('wit_cols_range')
    # C0 rows are valid s_5 specs of weight lam
    SW = S[wr] if wr else np.zeros((0, d + 4), dtype=np.int32)
    for sp in SW:
        w = [int(x) for x in sp[:d]]; cu = [int(x) for x in sp[d:d + 4]]
        if len(sp) != d + 4 or not (0 < cu[0] < cu[1] < cu[2] < cu[3] < d) or \
                any(x < 0 or x >= len(lam) for x in w) or tuple(w.count(i) for i in range(len(lam))) != lam:
            bad.append('C0'); break
    # C2 entries
    A = np.zeros((0, c), dtype=np.int64)
    nclear = 0
    if len(SW):
        parts = []
        for i in range(0, len(SW), a.chunk):
            parts.append(eng.rows(lam, SW[i:i + a.chunk]))
            if eng.memo_bytes() > a.memcap * 2 ** 30:      # cache only; clearing cannot change values
                eng.clear(); nclear += 1
        A = np.vstack(parts)
    t_rows = time.time() - t0
    # C3
    viol = int(np.count_nonzero((A @ K) % p)) if (A.size and K.size) else 0     # <= 2079 terms < p^2
    if viol:
        bad.append('C3')
    # C4
    if not KP.identity_block(K):
        bad.append('C4')
    # C5
    t1 = time.time()
    Mn = A[:, wc] if len(wc) else np.zeros((0, 0), dtype=np.int64)
    det = KP.det_mod_np(Mn) if len(wc) else 1
    if det == 0:
        bad.append('C5')
    det2 = None
    if 0 < len(wc) <= 120:
        det2 = KP.det_mod_bigint(Mn)
        if det2 != det:
            bad.append('C5_det_mismatch')
    if a.minors and len(wc):
        os.makedirs(a.minors, exist_ok=True)
        np.save(os.path.join(a.minors, f'M_{d}_{ls}.npy'), Mn.astype(np.uint16))
    rec.update(viol=viol, det=int(det), det_bareiss=det2, nclear=nclear,
               Asha=hashlib.sha256(np.ascontiguousarray(A, dtype=np.int64).tobytes()).hexdigest()[:16],
               t_rows=round(t_rows, 2), t_det=round(time.time() - t1, 2),
               rows_per_s=round(len(SW) / t_rows, 3) if t_rows > 0 and len(SW) else None,
               memo_gb=round(eng.memo_bytes() / 2 ** 30, 2), bad=bad, ok=not bad)
    log(rec)
log(dict(stage='done', deg=d))
