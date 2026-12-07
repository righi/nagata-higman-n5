#!/usr/bin/env python3
"""K-LCHK certificate verifier -- HARDENED v2 (K-HARD).

v2 = the original verify_certs.py plus INPUT VALIDATION only (no change to the
soundness logic).  Before any value enters the C engine or a cache, the whole
tower directory is validated (validate_dir) and every engine call goes through
GuardedEngine, which re-validates its arguments.  Any violation raises
ValidationError -> message "VALIDATION FAILED [E-CODE] ..." and exit status 2.
A completed run whose checks do not all pass exits with status 1
("RESULT: FAIL"); a clean run prints "RESULT: PASS" and exits 0.
New options: --validate_only, --skip_certs.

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

Usage: python verify_certs_v2.py --dir data/p65521 --p 65521 --n 5 --base 8 --top 15 [--spot 1 --spot_top 1]
"""
import argparse
import glob
import hashlib
import json
import os
import random
import re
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


# ====================================================================== K-HARD validation layer
MAXS_C = 4096   # lift.c: static Shape S[MAXS]  (F-ARITH-2: no bound check in C)
MAXL_C = 16     # lift.c: part[MAXL], cor[MAXL]; packw uses 4 bits per letter (F-ARITH-1)
MAXNB_C = 6     # lift.c: PERMS[720][6], bnd[7]
CERT_KEYS = {'format', 'lam', 'p', 'n', 'deg', 'corners', 'children', 'child_dims', 'D', 'rows',
             'det_mod_p', 'tower_dir', 'base'}


class ValidationError(Exception):
    pass


def vfail(code, msg):
    raise ValidationError(f'[{code}] {msg}')


def is_prime_det(m):
    """Deterministic Miller-Rabin (bases 2..37: exact for m < 3.3e24)."""
    if type(m) is not int or m < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for q in small:
        if m % q == 0:
            return m == q
    dd, s = m - 1, 0
    while dd % 2 == 0:
        dd //= 2; s += 1
    for a_ in small:
        x = pow(a_, dd, m)
        if x in (1, m - 1):
            continue
        for _ in range(s - 1):
            x = x * x % m
            if x == m - 1:
                break
        else:
            return False
    return True


def is_int(x):
    return type(x) is int          # rejects bool, float, str, None


def check_partition(lam, deg, where):
    if not isinstance(lam, tuple) or not all(is_int(x) for x in lam):
        vfail('E-PART', f'{where}: shape {lam!r} is not a tuple of integers')
    if any(x <= 0 for x in lam) or any(lam[i] < lam[i + 1] for i in range(len(lam) - 1)):
        vfail('E-PART', f'{where}: shape {lam!r} is not a partition (parts must be positive, weakly decreasing)')
    if sum(lam) != deg:
        vfail('E-PART', f'{where}: shape {lam!r} has size {sum(lam)} != stated degree {deg}')
    if not 1 <= len(lam) < MAXL_C:
        vfail('E-PART', f'{where}: shape {lam!r} has {len(lam)} rows (C engine needs 1..{MAXL_C - 1})')


def parse_lam_strict(s, deg, where):
    if not isinstance(s, str) or not re.fullmatch(r'[0-9]+(-[0-9]+)*', s):
        vfail('E-PART', f'{where}: shape string {s!r} malformed')
    lam = tuple(int(x) for x in s.split('-'))
    check_partition(lam, deg, where)
    if kcore.lamstr(lam) != s:
        vfail('E-PART', f'{where}: shape string {s!r} not canonical')
    return lam


def check_int_array(A, ndim, where, code='E-DTYPE'):
    if not isinstance(A, np.ndarray):
        vfail(code, f'{where}: not an array ({type(A).__name__})')
    if A.dtype.kind not in 'iu':
        vfail(code, f'{where}: dtype {A.dtype} is not an integer dtype')
    if A.ndim != ndim:
        vfail('E-SHAPE', f'{where}: ndim {A.ndim} != {ndim}')
    return A


def check_specs(S, lam, d, n, where):
    """Row specs: (R, d+n-1) integers; word of exact weight lam (letters in [0, len(lam)));
    cut points 0 < c_1 < ... < c_{n-1} < d (all n blocks nonempty)."""
    check_int_array(S, 2, where + ' specs')
    if S.shape[1] != d + n - 1:
        vfail('E-SHAPE', f'{where}: spec width {S.shape[1]} != d+n-1 = {d + n - 1}')
    if S.size and S.dtype.kind == 'u' and int(S.max()) >= 2 ** 31:
        vfail('E-LETTER', f'{where}: spec entry {int(S.max())} out of int32 range')
    S = S.astype(np.int64)
    if S.shape[0] == 0:
        return
    W, C = S[:, :d], S[:, d:]
    badw = np.nonzero(((W < 0) | (W >= len(lam))).any(axis=1))[0]
    if len(badw):
        i = int(badw[0])
        vfail('E-LETTER', f'{where}: row {i}: letter out of range [0,{len(lam)}): word {W[i].tolist()}')
    for r, lr in enumerate(lam):
        cnt = (W == r).sum(axis=1)
        badc = np.nonzero(cnt != lr)[0]
        if len(badc):
            i = int(badc[0])
            vfail('E-WEIGHT', f'{where}: row {i}: word {W[i].tolist()} has {int(cnt[i])} copies of letter {r}, weight lam needs {lr}')
    if n > 1:
        bnd = np.concatenate([np.zeros((S.shape[0], 1), np.int64), C, np.full((S.shape[0], 1), d, np.int64)], axis=1)
        badk = np.nonzero((np.diff(bnd, axis=1) <= 0).any(axis=1))[0]
        if len(badk):
            i = int(badk[0])
            vfail('E-CUT', f'{where}: row {i}: cut points {C[i].tolist()} not 0 < c1 < ... < c{n - 1} < {d}')


def strict_json(text, where):
    def no_const(s):
        vfail('E-JSON', f'{where}: non-finite constant {s} in JSON')

    def no_float(s):
        vfail('E-JSON', f'{where}: float {s} in JSON where integers expected')
    try:
        return json.loads(text, parse_constant=no_const, parse_float=no_float)
    except ValidationError:
        raise
    except Exception as e:  # noqa: BLE001
        vfail('E-READ', f'{where}: cannot parse JSON ({type(e).__name__}: {e})')


def load_npz_arrays(path):
    try:
        Z = np.load(path, allow_pickle=False)
        return {k: Z[k] for k in Z.files}
    except Exception as e:  # noqa: BLE001
        vfail('E-READ', f'{path}: cannot read npz ({type(e).__name__}: {e})')


def sha_file(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def validate_dir(dirp, p, n, base, top, only_certs=''):
    """Validate every input file of one tower directory.  Returns (dims, sha, stats)."""
    # parameters, prime
    for nm, v in (('p', p), ('n', n), ('base', base), ('top', top)):
        if not is_int(v):
            vfail('E-PARAM', f'{nm} must be an integer')
    if not 2 <= n <= MAXNB_C:
        vfail('E-PARAM', f'n = {n} outside [2,{MAXNB_C}] (C engine permutation table)')
    if not 1 <= base < top <= 15:
        vfail('E-PARAM', f'need 1 <= base < top <= 15, got base={base} top={top}')
    if not is_prime_det(p):
        vfail('E-PRIME', f'p = {p} is not prime')
    if p <= 15 or p <= top:
        vfail('E-PRIME', f'p = {p} must be > 15 and > top degree {top}')
    if p >= 2 ** 16:
        vfail('E-PRIME', f'p = {p} >= 2^16 (outside the proved arithmetic bounds of K-AUDIT)')
    bn = os.path.basename(os.path.normpath(dirp))
    if bn != f'p{p}':
        vfail('E-PMISMATCH', f'directory name {bn!r} does not match p = {p} (expected p{p})')
    sha, dims = {}, {}
    st = dict(shapes=0, spec_rows=0, K_entries=0, certs=0, cert_rows=0)
    # production log: every stated p/n/base/top must match
    tl = os.path.join(dirp, 'tower.jsonl')
    if os.path.exists(tl):
        for ln, line in enumerate(open(tl)):
            if not line.strip():
                continue
            try:   # production log: floats (timings) allowed here, only p/n/base/top are compared
                r = json.loads(line, parse_constant=lambda s: vfail('E-JSON', f'tower.jsonl line {ln + 1}: {s}'))
            except ValidationError:
                raise
            except Exception as e:  # noqa: BLE001
                vfail('E-READ', f'tower.jsonl line {ln + 1}: cannot parse ({e})')
            if not isinstance(r, dict):
                vfail('E-READ', f'tower.jsonl line {ln + 1}: not an object')
            for kk, vv in (('p', p), ('n', n), ('base', base), ('top', top)):
                if kk in r and r[kk] != vv:
                    vfail('E-PMISMATCH', f'tower.jsonl line {ln + 1}: {kk} = {r[kk]!r} != {vv}')
    # kernels
    for d in range(base, top):
        path = os.path.join(dirp, f'deg{d}.npz')
        if not os.path.isfile(path):
            vfail('E-MISSING', f'{path} missing')
        sha[path] = sha_file(path)
        Z = load_npz_arrays(path)
        expect = set()
        for lam in parts(d):
            key = kcore.lamstr(lam)
            where = f'deg{d}.npz {key}'
            check_partition(lam, d, where)
            req = ['K', 'specs', 'wit_rows', 'wit_cols'] + (['corners'] if d > base else [])
            opt = ['kind'] if d > base else []
            for s in req:
                if key + '|' + s not in Z:
                    vfail('E-KEYS', f'{where}: missing array {s}')
            expect.update(key + '|' + s for s in req + opt)
            kind = 'base' if d == base else 'lift'
            if key + '|kind' in Z:
                kv = Z[key + '|kind']
                if kv.dtype.kind != 'U' or kv.ndim != 0 or str(kv) not in ('base', 'lift'):
                    vfail('E-KIND', f'{where}: bad kind {kv!r}')
                kind = str(kv)
            cs = rem_corners(lam)
            if d > base:
                sc = check_int_array(Z[key + '|corners'], 1, where + ' corners')
                if [int(x) for x in sc] != cs:
                    vfail('E-CORNER', f'{where}: stored corners {sc.tolist()} != removable corners {cs} (increasing)')
            K = check_int_array(Z[key + '|K'], 2, where + ' K')
            if K.size and (int(K.min()) < 0 or int(K.max()) >= p):
                vfail('E-KRANGE', f'{where}: K entry outside [0,p): min {int(K.min())} max {int(K.max())}')
            if kind == 'base':
                ncols = kcore.num_syt(lam)
            else:
                for c in cs:
                    if minus(lam, c) not in dims:
                        vfail('E-CHILD', f'{where}: child {minus(lam, c)} not registered')
                ncols = sum(dims[minus(lam, c)] for c in cs)
            if K.shape[0] != ncols or not 0 <= K.shape[1] <= ncols:
                vfail('E-DIM', f'{where}: K shape {K.shape} inconsistent with #cols {ncols} ({kind})')
            S = Z[key + '|specs']
            check_specs(S, lam, d, n, where)
            wr = check_int_array(Z[key + '|wit_rows'], 1, where + ' wit_rows')
            wc = check_int_array(Z[key + '|wit_cols'], 1, where + ' wit_cols')
            r = ncols - K.shape[1]
            if len(wr) != r or len(wc) != r:
                vfail('E-WITNESS', f'{where}: witness size {len(wr)}x{len(wc)} != #cols - dim = {r}')
            if len(set(wr.tolist())) != r or len(set(wc.tolist())) != r:
                vfail('E-WITNESS', f'{where}: witness indices not distinct')
            if r and (int(wr.min()) < 0 or int(wr.max()) >= S.shape[0] or int(wc.min()) < 0 or int(wc.max()) >= ncols):
                vfail('E-WITNESS', f'{where}: witness index out of range (rows < {S.shape[0]}, cols < {ncols})')
            dims[lam] = int(K.shape[1])
            st['shapes'] += 1; st['spec_rows'] += int(S.shape[0]); st['K_entries'] += int(K.size)
        extra = sorted(set(Z) - expect)
        if extra:
            vfail('E-KEYS', f'deg{d}.npz: unexpected arrays {extra[:5]}')
    # certificates
    cdir = os.path.join(dirp, 'certs')
    if not os.path.isdir(cdir):
        vfail('E-MISSING', f'{cdir} missing')
    found = {}
    for fn in sorted(os.listdir(cdir)):
        fp = os.path.join(cdir, fn)
        m = re.fullmatch(r'cert_(.+)\.json', fn)
        if not m or not os.path.isfile(fp):
            vfail('E-EXTRA', f'unexpected entry certs/{fn}')
        try:
            lam = parse_lam_strict(m.group(1), top, f'certs/{fn}')
        except ValidationError as e:
            vfail('E-EXTRA', f'certs/{fn} is not a certificate for a partition of {top}: {e}')
        found[lam] = fp
    missing = sorted(kcore.lamstr(l) for l in set(parts(top)) - set(found))
    if missing:
        vfail('E-MISSING', f'{len(missing)} certificate(s) missing: {missing[:10]}')
    if only_certs:
        for s in only_certs.split(','):
            parse_lam_strict(s, top, '--only_certs')
    for lam, fp in sorted(found.items()):
        where = os.path.basename(fp)
        raw = open(fp, 'rb').read()
        sha[fp] = hashlib.sha256(raw).hexdigest()
        c = strict_json(raw, where)
        if not isinstance(c, dict):
            vfail('E-JSON', f'{where}: top level is not an object')
        if set(c) != CERT_KEYS:
            vfail('E-JSON', f'{where}: keys {sorted(set(c) ^ CERT_KEYS)} missing/unexpected')
        for k in ('p', 'n', 'deg', 'D', 'det_mod_p', 'base'):
            if not is_int(c[k]):
                vfail('E-JSON', f'{where}: field {k} = {c[k]!r} is not an integer')
        for k in ('format', 'lam', 'tower_dir'):
            if not isinstance(c[k], str):
                vfail('E-JSON', f'{where}: field {k} is not a string')
        for k in ('corners', 'children', 'child_dims', 'rows'):
            if not isinstance(c[k], list):
                vfail('E-JSON', f'{where}: field {k} is not a list')
        if c['format'] != 'KLCHK-cert-1':
            vfail('E-JSON', f'{where}: format {c["format"]!r}')
        if c['p'] != p:
            vfail('E-PMISMATCH', f'{where}: stated p = {c["p"]} != {p}')
        if c['n'] != n or c['deg'] != top or c['base'] != base:
            vfail('E-PARAM', f'{where}: n/deg/base = {c["n"]}/{c["deg"]}/{c["base"]} != {n}/{top}/{base}')
        if parse_lam_strict(c['lam'], top, where) != lam:
            vfail('E-PART', f'{where}: lam field {c["lam"]!r} does not match file name')
        cs = rem_corners(lam)
        if not all(is_int(x) for x in c['corners']) or c['corners'] != cs:
            vfail('E-CORNER', f'{where}: corners {c["corners"]} != removable corners {cs} (increasing)')
        kids = [minus(lam, x) for x in cs]
        if c['children'] != [kcore.lamstr(k) for k in kids]:
            vfail('E-CHILD', f'{where}: children {c["children"]} != lam minus corners {[kcore.lamstr(k) for k in kids]}')
        for k in kids:
            check_partition(k, top - 1, where + ' child')
        cd = [dims[k] for k in kids]
        if not all(is_int(x) for x in c['child_dims']) or c['child_dims'] != cd:
            vfail('E-DIM', f'{where}: child_dims {c["child_dims"]} != stored kernel dims {cd}')
        if c['D'] != sum(cd):
            vfail('E-DIM', f'{where}: D = {c["D"]} != sum of child dims {sum(cd)}')
        if len(c['rows']) != c['D']:
            vfail('E-DIM', f'{where}: {len(c["rows"])} rows != D = {c["D"]}')
        for i, row in enumerate(c['rows']):
            if not isinstance(row, list) or len(row) != top + n - 1 or not all(is_int(x) for x in row):
                vfail('E-SHAPE', f'{where}: row {i} is not a list of {top + n - 1} integers')
        if c['rows']:
            check_specs(np.array(c['rows'], dtype=np.int64), lam, top, n, where)
        if len(set(map(tuple, c['rows']))) != len(c['rows']):
            vfail('E-DUPROW', f'{where}: duplicated row spec')
        if not 0 <= c['det_mod_p'] < p:
            vfail('E-RANGE', f'{where}: det_mod_p = {c["det_mod_p"]} outside [0,p)')
        st['certs'] += 1; st['cert_rows'] += len(c['rows'])
    # F-ARITH-2: upper bound on C shape-table registrations of this run
    nreg = sum(2 * len(list(parts(d))) for d in range(base, top)) + len(found)
    if nreg >= MAXS_C:
        vfail('E-TABLE', f'run may register {nreg} shapes >= C table size {MAXS_C}')
    st['max_registrations'] = nreg
    return dims, sha, st


class GuardedEngine(eng.Engine):
    """eng.Engine with argument validation at the C boundary and a shape-table counter (F-ARITH-1/2)."""

    def __init__(self, p, nb):
        super().__init__(p, nb)
        self.nreg = 0
        self.slam = {}
        self.sdim = {}

    def _mat(self, M, rows, where):
        check_int_array(np.asarray(M), 2, where)
        M = np.asarray(M)
        if M.shape[0] != rows:
            vfail('E-DIM', f'{where}: {M.shape[0]} rows != {rows}')
        if M.size and (int(M.min()) < 0 or int(M.max()) >= self.p):
            vfail('E-KRANGE', f'{where}: entry outside [0,p)')

    def _reg(self, sid, lam, dim):
        if sid != self.nreg:
            vfail('E-TABLE', f'engine returned shape id {sid}, expected {self.nreg}')
        self.slam[sid] = lam; self.sdim[sid] = dim; self.nreg += 1
        return sid

    def add_base(self, lam, C=None):
        check_partition(tuple(lam), sum(lam), 'add_base')
        if self.nreg >= MAXS_C - 1:
            vfail('E-TABLE', f'shape table full ({self.nreg} >= {MAXS_C - 1})')
        f = kcore.num_syt(lam)
        if C is not None:
            self._mat(C, f, f'add_base {kcore.lamstr(lam)}')
        sid = super().add_base(lam, C)
        return self._reg(sid, tuple(lam), f if C is None else int(np.asarray(C).shape[1]))

    def add_lift(self, lam, corners, children, G=None):
        lam = tuple(lam)
        check_partition(lam, sum(lam), 'add_lift')
        if self.nreg >= MAXS_C - 1:
            vfail('E-TABLE', f'shape table full ({self.nreg} >= {MAXS_C - 1})')
        if list(corners) != rem_corners(lam) or len(children) != len(corners):
            vfail('E-CORNER', f'add_lift {kcore.lamstr(lam)}: corners {list(corners)} != {rem_corners(lam)}')
        for a_, c in zip(corners, children):
            if not (is_int(c) or isinstance(c, np.integer)) or not 0 <= int(c) < self.nreg or self.slam[int(c)] != minus(lam, a_):
                vfail('E-CHILD', f'add_lift {kcore.lamstr(lam)}: child id {c} invalid for corner {a_}')
        D = sum(self.sdim[int(c)] for c in children)
        if G is not None:
            self._mat(G, D, f'add_lift {kcore.lamstr(lam)}')
        sid = super().add_lift(lam, corners, children, G)
        return self._reg(sid, lam, D if G is None else int(np.asarray(G).shape[1]))

    def rows_from_specs(self, sid, specs, mode=0):
        if not (is_int(sid) or isinstance(sid, np.integer)) or not 0 <= int(sid) < self.nreg:
            vfail('E-TABLE', f'rows_from_specs: bad shape id {sid}')
        lam = self.slam[int(sid)]
        check_specs(np.asarray(specs), lam, sum(lam), self.nb, f'rows_from_specs {kcore.lamstr(lam)}')
        return super().rows_from_specs(sid, specs, mode)
# ====================================================================== end K-HARD validation layer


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
    ap.add_argument('--validate_only', action='store_true', help='K-HARD: validate all inputs and exit')
    ap.add_argument('--skip_certs', action='store_true', help='K-HARD: re-check kernels only, no certificates')
    a = ap.parse_args()
    if not __debug__:
        sys.exit('VALIDATION FAILED [E-PARAM] do not run with python -O (asserts are checks)')
    p, n = a.p, a.n
    PI, PM = (map(int, a.part.split('/')) if a.part else (0, 1))
    logp = a.log or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs', f'verify_{os.path.basename(a.dir.rstrip("/"))}.jsonl')
    lf = open(logp, 'a')

    def log(r):
        r['utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        lf.write(json.dumps(r) + '\n'); lf.flush()

    t_v = time.time()
    try:
        vdims, vsha, vst = validate_dir(a.dir, p, n, a.base, a.top, a.only_certs)
    except ValidationError as e:
        log(dict(check='validate', ok=False, error=str(e)))
        print(f'VALIDATION FAILED {e}', flush=True)
        sys.exit(2)
    log(dict(check='validate', ok=True, t=round(time.time() - t_v, 1), **vst))
    print(f'VALIDATION OK: {json.dumps(vst)} t={time.time() - t_v:.1f}s', flush=True)
    if a.validate_only:
        print('RESULT: PASS (validation only)')
        return
    assert p > 15 and all(p % q for q in range(2, int(p ** 0.5) + 1)), 'p must be a prime > 15'
    try:
        return _verify(a, p, n, PI, PM, log, vdims, vsha)
    except ValidationError as e:
        log(dict(check='validate', ok=False, error=str(e), stage='engine boundary'))
        print(f'VALIDATION FAILED {e}', flush=True)
        sys.exit(2)


def _verify(a, p, n, PI, PM, log, vdims, vsha):
    E = GuardedEngine(p, n)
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
        if shas[path] != vsha[path]:
            vfail('E-CHANGED', f'{path} changed after validation')
        Z = np.load(path, allow_pickle=False)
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
    if a.skip_certs:
        certs = []
    ncert_ok = 0
    ncert_checked = 0
    seen = set()
    for ci, cp in enumerate(certs):
        if ci % PM != PI:
            continue
        raw = open(cp, 'rb').read()
        if hashlib.sha256(raw).hexdigest() != vsha.get(cp):
            vfail('E-CHANGED', f'{cp} changed after validation')
        c = strict_json(raw, cp)
        ncert_checked += 1
        lam = kcore.parse_lam(c['lam'])
        cs = rem_corners(lam)
        D = sum(dims[minus(lam, x)] for x in cs)
        ok = (c['p'] == p and c['n'] == n and c['corners'] == cs and c['D'] == D and len(c['rows']) == D
              and sum(lam) == a.top and D == sum(vdims[minus(lam, x)] for x in cs))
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
    full_mode = not a.only_certs and PM == 1 and not a.skip_certs
    missing = sorted(kcore.lamstr(l) for l in allparts - seen)
    passed = (bad == 0 and spot_bad == 0 and ncert_ok == ncert_checked and (missing == [] or not full_mode))
    summ = dict(check='summary', dir=a.dir, p=p, shapes=nshape, shape_bad=bad, certs=len(certs), certs_ok=ncert_ok,
                certs_checked=ncert_checked, full_mode=full_mode, result='PASS' if passed else 'FAIL',
                missing=sorted(kcore.lamstr(l) for l in allparts - seen), spot=nspot, spot_bad=spot_bad,
                npz_sha256=shas, t=round(time.time() - t0, 1))
    log(summ)
    print(json.dumps({k: v for k, v in summ.items() if k != 'npz_sha256'}))
    print('RESULT: ' + ('PASS' if passed else 'FAIL'), flush=True)
    if not passed:
        sys.exit(1)


if __name__ == '__main__':
    main()
