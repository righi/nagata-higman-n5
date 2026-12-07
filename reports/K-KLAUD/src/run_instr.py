"""K-KLAUD: run an instrumented / sanitizer build of klow on REAL stored data.
Degrees 8-14: for each selected shape, evaluate the witness rows exactly as K-LOW check_level.py does
(same chunking, same order), compare the sha256 prefix of A with the K-LOW log record (Asha), check A.K == 0 mod p,
and record the per-shape instrumentation maxima / wrap counts.
Degree 15: rebuild B for selected certificates as recon15.py does, compare Bsha with the K-LOW recon15 log and det
with the stored det.
usage: run_instr.py --so SO --deg d --shapes all|@file|a,b --log LOG [--maxrows N] [--claim DIR] [--memcap GB]
Run with python -B (no .pyc written).  Imports only the byte-copy src/klowpy.py (sha256 in logs/copied_sources.sha256).
"""
import argparse, ctypes, glob, hashlib, json, os, sys, time, resource
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import klowpy as KP

R2 = os.path.dirname(os.path.dirname(HERE))
KLOW_LOGS = os.path.join(R2, 'K-LOW', 'logs')
DATA = os.path.join(R2, 'K-LCHK', 'data', 'p65521')
NSITE = 24
SITES = {0: 'base raw acc (+1/p-1)', 1: 'base phi acc (+p-row)', 2: 'base phi acc (+row)', 3: 'chain mul coef*v',
         4: 'chain acc out+=', 5: 'chain coef*negDinv', 6: 'Kmul raw*row', 7: 'Kmul acc out+=', 8: 'rows mult*acc',
         9: 'rows tot+', 10: 'powmod / inv check', 11: 'leafcount max per raw eval', 12: 'SYT code', 13: 'pack key',
         16: 'Fval acc', 17: 'Fval acc*nd', 18: 'raw acc += Fval'}

ap = argparse.ArgumentParser()
ap.add_argument('--so', required=True)
ap.add_argument('--deg', type=int, required=True)
ap.add_argument('--shapes', default='all')
ap.add_argument('--log', required=True)
ap.add_argument('--maxrows', type=int, default=0)
ap.add_argument('--claim', default='')
ap.add_argument('--memcap', type=float, default=6.0)
ap.add_argument('--chunk', type=int, default=16)
ap.add_argument('--dir', default=DATA)
a = ap.parse_args()
p = KP.P
lf = open(a.log, 'a')


def log(r):
    r['maxrss_mb'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    r['utc'] = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime())
    lf.write(json.dumps(r) + '\n'); lf.flush()


eng = KP.Engine(p, so=a.so)
L = eng.lib
instr = hasattr(L, 'klow_instr_stats')
if instr:
    L.klow_instr_stats.argtypes = [ctypes.c_void_p]
    L.klow_prime.restype = ctypes.c_longlong


def stats():
    if not instr:
        return None
    o = np.zeros(4 * NSITE, dtype=np.uint64)
    L.klow_instr_stats(o.ctypes.data)
    return dict(max={SITES.get(s, s): int(o[s]) for s in range(NSITE) if o[2 * NSITE + s] or o[s]},
                wraps=int(o[NSITE:2 * NSITE].sum()), badop=int(o[3 * NSITE:].sum()),
                ops=int(o[2 * NSITE:3 * NSITE].sum()))


def klow_records(pattern):
    out = {}
    for f in sorted(glob.glob(os.path.join(KLOW_LOGS, pattern))):
        for l in open(f):
            r = json.loads(l)
            if 'lam' in r:
                out[r['lam']] = r
    return out


top = min(a.deg, 14)
data = KP.load_tower(eng, a.dir, top=top)
log(dict(stage='loaded', so=a.so, so_sha=hashlib.sha256(open(a.so, 'rb').read()).hexdigest(), deg=a.deg,
         prime_in_engine=int(L.klow_prime()) if instr else None, stats_after_load=stats()))
d = a.deg
if a.shapes == 'all':
    todo = [KP.lstr(l) for l in KP.partitions(d)]
elif a.shapes.startswith('@'):
    todo = open(a.shapes[1:]).read().split()
else:
    todo = a.shapes.split(',')
ref = klow_records(f'lvl_{d}*.jsonl') if d <= 14 else klow_records('recon15_c23a.jsonl')

for ls in todo:
    if a.claim:
        try:
            os.makedirs(a.claim, exist_ok=True); os.mkdir(os.path.join(a.claim, ls))
        except FileExistsError:
            continue
    lam = tuple(int(x) for x in ls.split('-'))
    if instr:
        L.klow_instr_reset()
    t0 = time.time()
    rec = dict(lam=ls, deg=d)
    if d <= 14:
        D = data[lam]
        K = D['K'] % p
        wr = [int(x) for x in D['wit_rows']]
        full = not a.maxrows or len(wr) <= a.maxrows
        sel = wr if full else wr[:a.maxrows]
        S = D['specs'][sel] if sel else np.zeros((0, d + 4), np.int32)
        parts = []
        for i in range(0, len(S), a.chunk):
            parts.append(eng.rows(lam, S[i:i + a.chunk]))
            if eng.memo_bytes() > a.memcap * 2 ** 30:
                eng.clear()
        A = np.vstack(parts) if parts else np.zeros((0, K.shape[0]), np.int64)
        viol = int(np.count_nonzero((A @ K) % p)) if (A.size and K.size) else 0
        asha = hashlib.sha256(np.ascontiguousarray(A, dtype=np.int64).tobytes()).hexdigest()[:16]
        rf = ref.get(ls)
        rec.update(kind=D['kind'], c=int(K.shape[0]), dim=int(K.shape[1]), rows=len(sel), full=full, AK_viol=viol,
                   Asha=asha, Asha_klow=rf['Asha'] if rf else None,
                   Asha_equal=(asha == rf['Asha']) if (rf and full) else None)
        ok = viol == 0 and (rec['Asha_equal'] in (True, None))
    else:
        c = json.load(open(os.path.join(a.dir, 'certs', f'cert_{ls}.json')))
        Dl = c['D']
        if Dl == 0:
            rec.update(D=0, ok=True, note='D=0, nothing to evaluate'); log(rec); continue
        rows = np.array(c['rows'], dtype=np.int32).reshape(len(c['rows']), 19)
        sid = eng.add(lam, 'lift', np.eye(Dl, dtype=np.int64), memo=False)
        B = []
        for i in range(0, Dl, 8):
            B.append(eng.rows(lam, rows[i:i + 8]))
            if eng.memo_bytes() > a.memcap * 2 ** 30:
                eng.clear()
        B = np.vstack(B)
        det = KP.det_mod_np(B)
        bsha = hashlib.sha256(np.ascontiguousarray(B, dtype=np.int64).tobytes()).hexdigest()[:16]
        rf = ref.get(ls)
        rec.update(D=Dl, det=int(det), det_stored=c['det_mod_p'], Bsha=bsha, Bsha_klow=rf['Bsha'] if rf else None,
                   Bsha_equal=(rf is not None and bsha == rf['Bsha']))
        ok = det != 0 and det == c['det_mod_p'] and rec['Bsha_equal']
    st = stats()
    rec['instr'] = st
    if st and (st['wraps'] or st['badop']):
        ok = False
    rec['err_flag'] = int(L.klow_err()) if instr else None
    rec.update(ok=bool(ok), t=round(time.time() - t0, 2), memo_gb=round(eng.memo_bytes() / 2 ** 30, 2))
    log(rec)
log(dict(stage='done', deg=d))
