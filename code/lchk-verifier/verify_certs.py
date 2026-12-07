#!/usr/bin/env python3
"""K-LCHK certificate verifier.

For one tower directory (one prime) it re-checks:
  T. every stored kernel (base degree and every lifted degree):
     rows are recomputed from the EXPLICIT stored specs (word + cut points);
     rows . K == 0 (numpy int64, exact); K has an identity block (rank K = d);
     the stored witness minor (rows x cols, size dim X - d) has det != 0 mod p,
     computed by plain numpy Gaussian elimination (independent of FFPACK);
     => span K = ker(rows)  (full-kernel witness, K-LREV item 4b).
     The number of lifted columns equals sum of the child dims over ALL removable
     corners (recomputed here).
  C. every top-degree certificate cert_<lam>.json:
     corners = all removable corners of lam (recomputed); D = sum child dims;
     the D x D matrix B of the listed rows is recomputed and det != 0 mod p
     (numpy elimination AND FFPACK), equal to the stored det.
  S. spot checks of the C evaluator against the independent pure-Python
     chain-form evaluator (lchk/pyeval.py): --spot rows per shape per level and
     --spot_top rows per certificate.

Usage: python verify_certs.py --dir data/p65521 --p 65521 --n 5 --base 8 --top 15 [--spot 1 --spot_top 1]
"""
import argparse
import glob
import hashlib
import json
import os
import random
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lchk import eng, kcore, pyeval  # noqa: E402


def parts(d, mx=None):
    if mx is None:
        mx = d
    if d == 0:
        yield ()
        return
    for k in range(min(d, mx), 0, -1):
        for r in parts(d - k, k):
            yield (k,) + r


def rem_corners(lam):
    return [a for a in range(len(lam)) if lam[a] > (lam[a + 1] if a + 1 < len(lam) else 0)]


def minus(lam, a):
    m = list(lam); m[a] -= 1
    while m and m[-1] == 0:
        m.pop()
    return tuple(m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True)
    ap.add_argument('--p', type=int, required=True)
    ap.add_argument('--n', type=int, default=5)
    ap.add_argument('--base', type=int, required=True)
    ap.add_argument('--top', type=int, required=True)
    ap.add_argument('--spot', type=int, default=1)
    ap.add_argument('--spot_top', type=int, default=1)
    ap.add_argument('--spot_maxdeg', type=int, default=99)
    ap.add_argument('--log', default=None)
    ap.add_argument('--spot_every', type=int, default=1)
    ap.add_argument('--only_certs', default='', help='comma-separated lambda strings')
    ap.add_argument('--cert_order', default='', help='file with lambda strings, certs verified in this order')
    ap.add_argument('--part', default='', help='i/m: re-check only shapes (at degrees >= check_from) and certs with index = i mod m')
    ap.add_argument('--check_from', type=int, default=0, help='degrees below this are loaded but not re-checked (checked in an earlier logged run)')
    ap.add_argument('--spot_top_every', type=int, default=1)
    ap.add_argument('--arena_limit_mw', type=float, default=1500)
    ap.add_argument('--py_memo_max', type=int, default=3000000)
    a = ap.parse_args()
    p, n = a.p, a.n
    PI, PM = (map(int, a.part.split('/')) if a.part else (0, 1))
    logp = a.log or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs', f'verify_{os.path.basename(a.dir.rstrip("/"))}.jsonl')
    lf = open(logp, 'a')

    def log(r):
        r['utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        lf.write(json.dumps(r) + '\n'); lf.flush()

    assert p > 15 and all(p % q for q in range(2, int(p ** 0.5) + 1)), 'p must be a prime > 15'
    E = eng.Engine(p, n)
    PY = pyeval.PyTower(p)
    rng = random.Random(12345)
    sid = {}
    dims = {}
    bad = 0
    nshape = 0
    nspot = 0
    spot_bad = 0
    t0 = time.time()
    shas = {}
    for d in range(a.base, a.top):
        path = os.path.join(a.dir, f'deg{d}.npz')
        shas[path] = hashlib.sha256(open(path, 'rb').read()).hexdigest()
        Z = np.load(path)
        for li, lam in enumerate(parts(d)):
            key = kcore.lamstr(lam)
            K = Z[key + '|K'].astype(np.int64)
            specs = Z[key + '|specs'].astype(np.int32)
            wr = list(Z[key + '|wit_rows']); wc = list(Z[key + '|wit_cols'])
            skip = d < a.check_from or (li % PM != PI)
            kind = str(Z[key + '|kind']) if (key + '|kind') in Z.files else ('base' if d == a.base else 'lift')
            cs = rem_corners(lam)
            if kind == 'base':
                f = kcore.num_syt(lam)
                ncols = f
                tmp = E.add_base(lam)
                if skip:
                    rows = None; ok = True
                elif d < n:
                    # no relations below degree n: kernel must be everything
                    ok = K.shape == (f, f) and (K == np.eye(f, dtype=np.int64)).all()
                    rows = None
                else:
                    rows = E.rows_from_specs(tmp, specs).astype(np.int64)
            else:
                cs = rem_corners(lam)
                stored_cs = list(Z[key + '|corners'])
                Dexp = sum(dims[minus(lam, c)] for c in cs)
                if stored_cs != cs:
                    bad += 1
                    log(dict(check='T', deg=d, lam=key, error='corner list mismatch', stored=stored_cs, expect=cs))
                ncols = Dexp
                if skip:
                    rows = None; ok = True
                elif Dexp == 0:
                    rows = None
                    ok = K.shape[1] == 0
                else:
                    tmp = E.add_lift(lam, cs, [sid[minus(lam, c)] for c in cs])
                    assert E.D(tmp) == Dexp
                    rows = E.rows_from_specs(tmp, specs).astype(np.int64)
            if rows is not None:
                dd = K.shape[1]
                assert K.shape[0] == ncols
                viol = int(np.count_nonzero(eng.matmul_mod(rows, K, p))) if dd else 0
                # identity block
                idrows = []
                for j in range(dd):
                    cand = [i for i in range(ncols) if K[i, j] == 1 and np.count_nonzero(K[i]) == 1]
                    idrows.append(cand[0] if cand else -1)
                idok = all(i >= 0 for i in idrows) and (dd == 0 or (K[idrows, :] == np.eye(dd, dtype=np.int64)).all())
                r = ncols - dd
                wok = (len(wr) == r == len(set(wr)) and len(wc) == r == len(set(wc)))
                detn = eng.det_numpy(rows[np.ix_(wr, wc)], p) if r else 1
                ok = viol == 0 and idok and wok and detn != 0
                log(dict(check='T', deg=d, lam=key, cols=ncols, dim=dd, rows=int(rows.shape[0]), viol=viol,
                         idblock=bool(idok), witness_size=r, det_numpy=int(detn), ok=bool(ok)))
            elif not skip:
                log(dict(check='T', deg=d, lam=key, cols=ncols, dim=int(K.shape[1]), trivial=True, ok=bool(ok)))
            if not ok:
                bad += 1
            nshape += 0 if skip else 1
            # register final shapes
            if kind == 'base':
                sid[lam] = E.add_base(lam, K)
                PY.add_base(lam, K)
            else:
                sid[lam] = E.add_lift(lam, cs, [sid[minus(lam, c)] for c in cs], K if ncols else np.zeros((0, 0), dtype=np.int64))
                PY.add_lift(lam, cs, K if ncols else np.zeros((0, 0), dtype=np.int64))
            dims[lam] = K.shape[1]
            if E.arena_words() > a.arena_limit_mw * 1e6:
                E.clear_memo()
            if len(PY.memo) > a.py_memo_max:
                PY.memo.clear()
            # spot check C vs Python on stored rows (Psi-level rows of this shape)
            if rows is not None and kind == 'lift' and d <= a.spot_maxdeg and nshape % a.spot_every == 0 and not skip:
                for _ in range(a.spot):
                    i = rng.randrange(rows.shape[0])
                    rp = PY.relation_row(lam, [int(x) for x in specs[i]], n, raw=True)
                    nspot += 1
                    if not (rp % p == rows[i] % p).all():
                        spot_bad += 1
                        log(dict(check='S', deg=d, lam=key, row=i, error='C vs Python mismatch'))
        log(dict(check='level', deg=d, shapes_so_far=nshape, bad=bad, spot=nspot, spot_bad=spot_bad,
                 t=round(time.time() - t0, 1)))
        print(f'deg {d}: shapes {nshape} bad {bad} spot {nspot}/{spot_bad} t={time.time()-t0:.0f}s', flush=True)
    # top certificates
    certs = sorted(glob.glob(os.path.join(a.dir, 'certs', 'cert_*.json')))
    if a.only_certs:
        keep = set(a.only_certs.split(','))
        certs = [c for c in certs if os.path.basename(c)[5:-5] in keep]
    if a.cert_order:
        rank = {l.strip(): k for k, l in enumerate(open(a.cert_order)) if l.strip()}
        certs.sort(key=lambda c: rank.get(os.path.basename(c)[5:-5], 10 ** 6))
    ncert_ok = 0
    seen = set()
    for ci, cp in enumerate(certs):
        if ci % PM != PI:
            continue
        c = json.load(open(cp))
        lam = kcore.parse_lam(c['lam'])
        cs = rem_corners(lam)
        D = sum(dims[minus(lam, x)] for x in cs)
        ok = (c['p'] == p and c['n'] == n and c['corners'] == cs and c['D'] == D and len(c['rows']) == D
              and sum(lam) == a.top)
        detn = detf = None
        if ok and D > 0:
            tmp = E.add_lift(lam, cs, [sid[minus(lam, x)] for x in cs])
            B = E.rows_from_specs(tmp, np.array(c['rows'], dtype=np.int32)).astype(np.int64)
            detn = eng.det_numpy(B, p)
            detf = eng.det_ff(B, p)
            ok = detn != 0 and detn == detf == c['det_mod_p']
            PY.add_lift(lam, cs, None)
            for _ in range(a.spot_top if len(seen) % a.spot_top_every == 0 else 0):
                i = rng.randrange(D)
                rp = PY.relation_row(lam, c['rows'][i], n, raw=True)
                nspot += 1
                if not (rp == B[i]).all():
                    spot_bad += 1
                    ok = False
                    log(dict(check='S', deg=a.top, lam=c['lam'], row=i, error='C vs Python mismatch (top)'))
        ncert_ok += ok
        seen.add(lam)
        log(dict(check='C', lam=c['lam'], D=D, det_numpy=detn, det_ffpack=detf, ok=bool(ok)))
    allparts = set(l for k, l in enumerate(sorted(parts(a.top), key=kcore.lamstr)) if True)
    if PM > 1:
        allparts = set(kcore.parse_lam(os.path.basename(cp)[5:-5]) for ci, cp in enumerate(certs) if ci % PM == PI)
    summ = dict(check='summary', dir=a.dir, p=p, shapes=nshape, shape_bad=bad, certs=len(certs), certs_ok=ncert_ok,
                missing=sorted(kcore.lamstr(l) for l in allparts - seen), spot=nspot, spot_bad=spot_bad,
                npz_sha256=shas, t=round(time.time() - t0, 1))
    log(summ)
    print(json.dumps({k: v for k, v in summ.items() if k != 'npz_sha256'}))


if __name__ == '__main__':
    main()
