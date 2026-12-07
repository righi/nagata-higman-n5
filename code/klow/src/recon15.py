"""K-LOW: degree-15 certificate matrices B with the K-LOW evaluator (third, independent reconstruction).
For each lam |- 15: corners recomputed (Python and C), D = sum of child dims from the stored deg14.npz, certificate rows
checked as s_5 specs of weight lam, B (D x D) rebuilt, det mod p by own numpy elimination (+ Bareiss if D <= 120),
compared with the stored det and, where present, entry by entry with K-AUDIT/K-REC41 saved B (indep_eval output).
usage: recon15.py DATA LOG CERTS(all|@file|a,b) [BPYDIR,...] [--claim DIR]"""
import sys, os, json, time, resource, hashlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import klowpy as KP

args = [x for x in sys.argv[1:] if not x.startswith('--claim=')]
claim = next((x.split('=', 1)[1] for x in sys.argv[1:] if x.startswith('--claim=')), '')
ddir, logf, certs = args[0], args[1], args[2]
bdirs = [x for x in (args[3].split(',') if len(args) > 3 else []) if x]
p = KP.P
lf = open(logf, 'a')


def log(r):
    r['maxrss_mb'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    r['utc'] = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime())
    lf.write(json.dumps(r) + '\n'); lf.flush()


eng = KP.Engine()
data = KP.load_tower(eng, ddir, top=14)
if certs == 'all':
    todo = [KP.lstr(l) for l in KP.partitions(15)]
elif certs.startswith('@'):
    todo = open(certs[1:]).read().split()
else:
    todo = certs.split(',')
for ls in todo:
    if claim:
        try:
            os.makedirs(claim, exist_ok=True); os.mkdir(os.path.join(claim, ls))
        except FileExistsError:
            continue
    t0 = time.time()
    lam = tuple(int(x) for x in ls.split('-'))
    fn = os.path.join(ddir, 'certs', f'cert_{ls}.json')
    c = json.load(open(fn))
    own = KP.corners(lam)
    dims = [data[KP.child(lam, x)]['K'].shape[1] for x in own]
    D = sum(dims)
    bad = []
    if c['corners'] != own: bad.append('corners')
    if c['child_dims'] != dims: bad.append('child_dims')
    if c['D'] != D: bad.append('D')
    if c['p'] != p or c['n'] != 5: bad.append('p_n')
    if [KP.lstr(KP.child(lam, x)) for x in own] != [str(x) if isinstance(x, str) else KP.lstr(tuple(x)) for x in c['children']]:
        bad.append('children')
    rows = np.array(c['rows'], dtype=np.int32).reshape(len(c['rows']), 19) if c['rows'] else np.zeros((0, 19), np.int32)
    if len(rows) != D: bad.append('nrows')
    for sp in rows:
        w = [int(x) for x in sp[:15]]; cu = [int(x) for x in sp[15:]]
        if not (0 < cu[0] < cu[1] < cu[2] < cu[3] < 15) or tuple(w.count(i) for i in range(len(lam))) != lam \
                or any(x < 0 or x >= len(lam) for x in w):
            bad.append('C0'); break
    rec = dict(lam=ls, D=D, corners=own, child_dims=dims)
    if D == 0:
        rec.update(det=None, ok=not bad, bad=bad, t=0)
        log(rec); continue
    eng.add(lam, 'lift', np.eye(D, dtype=np.int64), memo=False)
    if eng.c_corners(lam) != own: bad.append('engine_corners')
    B = []
    for i in range(0, D, 8):
        B.append(eng.rows(lam, rows[i:i + 8]))
        if eng.memo_bytes() > 11 * 2 ** 30:
            eng.clear()
    B = np.vstack(B)
    det = KP.det_mod_np(B)
    det2 = KP.det_mod_bigint(B) if D <= 120 else None
    if det == 0: bad.append('singular')
    if det != c['det_mod_p']: bad.append('det_ne_stored')
    if det2 is not None and det2 != det: bad.append('det_bareiss_mismatch')
    cmp = None
    for bd in bdirs:
        f = os.path.join(bd, f'B_{ls}.npy')
        if os.path.exists(f):
            Bp = np.load(f) % p
            cmp = int(np.count_nonzero(Bp != B)) if Bp.shape == B.shape else -1
            if cmp: bad.append('B_ne_indep_eval')
            break
    rec.update(det=int(det), det_stored=c['det_mod_p'], det_bareiss=det2, indep_eval_B_mismatch=cmp,
               Bsha=hashlib.sha256(np.ascontiguousarray(B, dtype=np.int64).tobytes()).hexdigest()[:16],
               ok=not bad, bad=bad, t=round(time.time() - t0, 1), memo_gb=round(eng.memo_bytes() / 2 ** 30, 2))
    log(rec)
log(dict(stage='done'))
