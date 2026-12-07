"""K-AUDIT: full independent reconstruction of degree-15 certificate minors B (D x D) with indep_eval,
det mod p by Python big-int elimination, comparison with the stored det and (if present) with the
C engine's B saved by c_eval.py.  Also degree-14 kernel-row containment spot checks (A.K = 0)."""
import argparse, json, os, sys, time, resource
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import indep_eval as IE

ap = argparse.ArgumentParser()
ap.add_argument('--dir', required=True); ap.add_argument('--p', type=int, default=65521)
ap.add_argument('--certs', default='', help='comma list or @file')
ap.add_argument('--cdirs', default='', help='comma list of dirs with C engine B_<lam>.npy')
ap.add_argument('--log', required=True)
ap.add_argument('--memo_max', type=int, default=6_000_000)
ap.add_argument('--k14', default='', help='deg-14 shapes: check stored kernel rows')
ap.add_argument('--nk', type=int, default=5)
ap.add_argument('--claim_dir', default='')
ap.add_argument('--k14_every', type=int, default=0, help='if >0: rows i*every (spread) instead of first nk')
a = ap.parse_args()
lf = open(a.log, 'a')
def log(r):
    r['maxrss_mb'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    r['utc'] = time.strftime('%H:%M:%S', time.gmtime()); lf.write(json.dumps(r) + '\n'); lf.flush(); print(json.dumps(r), flush=True)
ev = IE.Evaluator(a.p)
IE.load_tower(ev, a.dir)
log(dict(stage='loaded'))
cd = [x for x in a.cdirs.split(',') if x]
lst = (open(a.certs[1:]).read().split() if a.certs.startswith('@') else [x for x in a.certs.split(',') if x])
for ls in lst:
    if a.claim_dir:
        try:
            os.makedirs(a.claim_dir, exist_ok=True); os.mkdir(os.path.join(a.claim_dir, ls))
        except FileExistsError:
            continue
    t0 = time.time()
    c = json.load(open(os.path.join(a.dir, 'certs', f'cert_{ls}.json')))
    lam = tuple(int(x) for x in c['lam'].split('-'))
    assert sum(lam) == 15 and c['p'] == a.p and c['n'] == 5
    ev.add_lift(lam, None)
    s = ev.sh[lam]
    corners_ok = [b[0] for b in s.blocks] == c['corners']
    D = s.D
    rec = dict(lam=ls, D=D, D_stored=c['D'], corners_ok=corners_ok, child_dims=[b[3] for b in s.blocks],
               child_dims_stored=c['child_dims'])
    if D == 0:
        rec.update(ok=corners_ok and c['D'] == 0 and len(c['rows']) == 0, t=0)
        log(rec); continue
    assert len(c['rows']) == D
    Bl = []; nclr = 0
    for r in c['rows']:
        Bl.append(ev.relation_row(lam, r))
        if ev.size() > a.memo_max:   # cache only: clearing cannot change values
            ev.shrink(a.memo_max); nclr += 1
    B = np.array(Bl, dtype=np.int64)
    det = IE.det_mod(B.tolist(), a.p)
    cmp = None
    for dd in cd:
        f = os.path.join(dd, f'B_{ls}.npy')
        if os.path.exists(f):
            Bc = np.load(f); cmp = int(np.count_nonzero((Bc % a.p) != B)); break
    np.save(os.path.join(os.path.dirname(a.log), '..', 'work', 'Bpy', f'B_{ls}.npy'), B)
    rec.update(det=det, det_stored=c['det_mod_p'], det_match=det == c['det_mod_p'], nonsingular=det != 0,
               c_entry_mismatch=cmp, ok=bool(corners_ok and D == c['D'] and det != 0 and det == c['det_mod_p'] and (cmp in (None, 0))),
               t=round(time.time() - t0, 1), memo_phi=len(ev.memo_phi), memo_F=len(ev.memo_F), midcert_clears=nclr)
    log(rec)
    ev.clear(keep_below=14)        # drop top-level entries
    if len(ev.memo_phi) + len(ev.memo_F) > a.memo_max:
        ev.clear()
Z = np.load(os.path.join(a.dir, 'deg14.npz')) if a.k14 else None
for ls in [x for x in a.k14.split(',') if x]:
    t0 = time.time()
    lam = tuple(int(x) for x in ls.split('-'))
    K = Z[ls + '|K'].astype(np.int64); S = Z[ls + '|specs']
    idx = list(range(0, len(S), a.k14_every))[:a.nk] if a.k14_every else list(range(min(a.nk, len(S))))
    R = np.array([IE.raw_row(ev, lam, S[i]) for i in idx], dtype=np.int64)
    viol = int(np.count_nonzero((R @ K) % a.p)) if K.size else 0   # <= 2100 terms < p^2: < 2^43
    cmp = None
    for dd in cd:
        f = os.path.join(dd, f'K14rows_{ls}.npy')
        if os.path.exists(f):
            Rc = np.load(f); n = min(len(Rc), len(R)) if not a.k14_every else 0
            cmp = int(np.count_nonzero(Rc[:n] % a.p != R[:n])) if n else None; break
    log(dict(k14=ls, kind=ev.sh[lam].kind, rows=idx, ncols=R.shape[1], dim=K.shape[1], viol=viol, c_mismatch=cmp,
             nonzero_rows=int(np.count_nonzero(R.any(axis=1))), t=round(time.time() - t0, 1)))
