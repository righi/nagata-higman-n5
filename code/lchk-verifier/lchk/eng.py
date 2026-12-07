"""K-LCHK Python side: ctypes wrapper of liblift.so + exact mod-p linear algebra.

Kernel extraction uses FFPACK ReducedRowEchelonForm; it is never trusted:
every kernel is checked by (i) A.K == 0 exactly (numpy int64), (ii) K has an
identity block on the free columns (rank K = d), and (iii) an INDEPENDENT rank
witness: a set of D-d rows and D-d columns whose square minor has det != 0
(FFPACK Det on a freshly built submatrix, plus a pure-numpy elimination for
small sizes).  (i)-(iii) together prove span K = ker A.
"""
from __future__ import annotations

import ctypes
import os

import numpy as np

from . import ffpack as ff
from . import kcore

HERE = os.path.dirname(os.path.abspath(__file__))
_L = ctypes.CDLL(os.path.join(HERE, 'liblift.so'))
u32p = ctypes.POINTER(ctypes.c_uint32)
i32p = ctypes.POINTER(ctypes.c_int)
u64p = ctypes.POINTER(ctypes.c_uint64)
_L.lchk_set_prime.argtypes = [ctypes.c_uint32]
_L.lchk_set_nb.argtypes = [ctypes.c_int]
_L.lchk_set_noproj.argtypes = [ctypes.c_int]
_L.lchk_add_base.argtypes = [i32p, ctypes.c_int, ctypes.c_int, u64p, ctypes.c_int, ctypes.c_void_p]
_L.lchk_add_lift.argtypes = [i32p, ctypes.c_int, ctypes.c_int, i32p, i32p, ctypes.c_int, ctypes.c_void_p]
_L.lchk_gen_rows.argtypes = [ctypes.c_int, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_int, ctypes.c_int, u32p, ctypes.c_void_p]
_L.lchk_rows_from_specs.argtypes = [ctypes.c_int, ctypes.c_int, i32p, ctypes.c_int, u32p]
_L.lchk_phi.argtypes = [ctypes.c_int, i32p, u32p]
_L.lchk_arena_words.restype = ctypes.c_uint64


def iarr(x):
    a = np.ascontiguousarray(np.array(x, dtype=np.int32))
    return a, a.ctypes.data_as(i32p)


class Engine:
    def __init__(self, p, nb):
        self.p = p
        self.nb = nb
        _L.lchk_reset()
        _L.lchk_set_prime(p)
        _L.lchk_set_nb(nb)
        _L.lchk_set_noproj(0)
        self.dims = {}

    def set_noproj(self, v):
        _L.lchk_set_noproj(int(v))

    def add_base(self, lam, C=None):
        codes = np.array(sorted(kcore.syt_codes(lam)), dtype=np.uint64)
        pa, pp = iarr(list(lam))
        if C is None:
            sid = _L.lchk_add_base(pp, len(lam), len(codes), codes.ctypes.data_as(u64p), 0, None)
        else:
            C = np.ascontiguousarray(C % self.p, dtype=np.uint32)
            assert C.shape[0] == len(codes)
            sid = _L.lchk_add_base(pp, len(lam), len(codes), codes.ctypes.data_as(u64p), C.shape[1],
                                   C.ctypes.data)
        assert sid >= 0, sid
        return sid

    def add_lift(self, lam, corners, children, G=None):
        pa, pp = iarr(list(lam))
        ca, cp = iarr(corners)
        ha, hp = iarr(children)
        if G is None:
            sid = _L.lchk_add_lift(pp, len(lam), len(corners), cp, hp, 0, None)
        else:
            G = np.ascontiguousarray(G % self.p, dtype=np.uint32)
            sid = _L.lchk_add_lift(pp, len(lam), len(corners), cp, hp, G.shape[1], G.ctypes.data)
        assert sid >= 0, ('add_lift failed', sid, lam, corners)
        return sid

    def dim(self, sid):
        return _L.lchk_dim(sid)

    def D(self, sid):
        return _L.lchk_D(sid)

    def rows(self, sid, seed, start, count, mode=0, want_specs=False, d=None):
        dim = _L.lchk_dim(sid)
        out = np.zeros((count, dim), dtype=np.uint32)
        specs = None
        if want_specs:
            specs = np.zeros((count, d + self.nb - 1), dtype=np.int32)
        rc = _L.lchk_gen_rows(sid, seed, start, count, mode, out.ctypes.data_as(u32p),
                              None if specs is None else specs.ctypes.data)
        assert rc == 0, ('gen_rows', rc)
        return (out, specs) if want_specs else out

    def rows_from_specs(self, sid, specs, mode=0):
        specs = np.ascontiguousarray(specs, dtype=np.int32)
        dim = _L.lchk_dim(sid)
        out = np.zeros((specs.shape[0], dim), dtype=np.uint32)
        rc = _L.lchk_rows_from_specs(sid, specs.shape[0], specs.ctypes.data_as(i32p), mode, out.ctypes.data_as(u32p))
        assert rc == 0, ('rows_from_specs', rc)
        return out

    def phi(self, sid, word):
        dim = _L.lchk_dim(sid)
        out = np.zeros(dim, dtype=np.uint32)
        wa, wp = iarr(word)
        rc = _L.lchk_phi(sid, wp, out.ctypes.data_as(u32p))
        assert rc == 0, rc
        return out

    def clear_memo(self):
        _L.lchk_memo_clear()

    def arena_words(self):
        return int(_L.lchk_arena_words())


# ------------------------------------------------------------------ linear algebra mod p

_rref = ff._lib.ReducedRowEchelonForm_modular_double
_rref.restype = ctypes.c_size_t
_rref.argtypes = [ctypes.c_double, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t,
                  ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool, ctypes.c_int, ctypes.c_bool]


def kernel_candidate(A, p):
    """Right kernel candidate of A by plain Gauss-Jordan elimination mod p in numpy
    (own code; FFPACK is used only for the independent rank witness).
    Returns (rank, K n x d int64) with K = identity on the free columns."""
    M = np.array(A, dtype=np.int64) % p
    m, n = M.shape
    pivcols = []
    r = 0
    for c in range(n):
        if r == m:
            break
        nz = np.nonzero(M[r:, c])[0]
        if len(nz) == 0:
            continue
        i = r + int(nz[0])
        if i != r:
            M[[r, i]] = M[[i, r]]
        inv = pow(int(M[r, c]), p - 2, p)
        M[r] = (M[r] * inv) % p
        col = M[:, c].copy()
        col[r] = 0
        rows = np.nonzero(col)[0]
        if len(rows):
            M[rows] = (M[rows] - np.outer(col[rows], M[r])) % p
        pivcols.append(c)
        r += 1
    free = [c for c in range(n) if c not in set(pivcols)]
    K = np.zeros((n, len(free)), dtype=np.int64)
    for j, fc in enumerate(free):
        K[fc, j] = 1
        for t, pc in enumerate(pivcols):
            K[pc, j] = (-M[t, fc]) % p
    return r, K


def matmul_mod(A, B, p):
    """Exact (A @ B) mod p for nonnegative entries < p < 2^16, chunked to stay in int64."""
    A = np.asarray(A, dtype=np.int64)
    B = np.asarray(B, dtype=np.int64)
    n = A.shape[1]
    step = max(1, (1 << 62) // (p * p) - 1)
    out = np.zeros((A.shape[0], B.shape[1]), dtype=np.int64)
    for s in range(0, n, step):
        out = (out + A[:, s:s + step] @ B[s:s + step, :]) % p
    return out


def det_numpy(M, p):
    """Determinant mod p by plain Gaussian elimination (independent of FFPACK)."""
    M = np.array(M, dtype=np.int64) % p
    n = M.shape[0]
    det = 1
    for c in range(n):
        piv = None
        for r in range(c, n):
            if M[r, c]:
                piv = r
                break
        if piv is None:
            return 0
        if piv != c:
            M[[c, piv]] = M[[piv, c]]
            det = -det
        det = det * int(M[c, c]) % p
        inv = pow(int(M[c, c]), p - 2, p)
        f = (M[c + 1:, c] * inv) % p
        M[c + 1:, :] = (M[c + 1:, :] - np.outer(f, M[c, :])) % p
    return det % p


def det_ff(M, p):
    X = np.ascontiguousarray(np.array(M, dtype=np.float64) % p)
    return ff.det(X, p) % p


def rank_witness(A, p, r):
    """Find r rows and r columns of A with a nonsingular minor.  Returns (rows, cols)."""
    if r == 0:
        return [], []
    X = np.ascontiguousarray(A, dtype=np.float64)
    rk, rows = ff.row_rank_profile(X.copy(), p)
    assert rk >= r, (rk, r)
    rows = rows[:r]
    Y = np.ascontiguousarray(np.ascontiguousarray(A[rows, :], dtype=np.float64).T)  # n x r
    rk2, cols = ff.row_rank_profile(Y, p)
    assert rk2 >= r
    return rows, sorted(cols[:r])


def certified_kernel(A, p, numpy_det_max=400):
    """Kernel K of A with full verification.  Returns dict."""
    A = np.asarray(A, dtype=np.int64) % p
    m, n = A.shape
    rk, K = kernel_candidate(A, p)
    d = K.shape[1]
    # (i) A K = 0
    viol = int(np.count_nonzero(matmul_mod(A, K, p))) if d else 0
    # (ii) identity on free columns
    free = [i for i in range(n) if np.count_nonzero(K[i]) == 1 and K[i].max() == 1]
    sub_ok = True
    if d:
        rowsets = {}
        for j in range(d):
            nz = [i for i in range(n) if K[i, j] == 1 and np.count_nonzero(K[i]) == 1]
            rowsets[j] = nz
        piv = []
        for j in range(d):
            cand = [i for i in rowsets[j]]
            if not cand:
                sub_ok = False
                break
            piv.append(cand[0])
        if sub_ok:
            sub = K[piv, :]
            sub_ok = bool((sub == np.eye(d, dtype=np.int64)).all())
    # (iii) independent rank witness rank(A) >= n - d
    r = n - d
    wr, wc = rank_witness(A, p, r)
    detv = det_ff(A[np.ix_(wr, wc)], p) if r else 1
    detn = det_numpy(A[np.ix_(wr, wc)], p) if 0 < r <= numpy_det_max else None
    ok = (viol == 0) and sub_ok and detv != 0 and (detn is None or detn == detv) and rk == r
    return dict(K=K % p, d=d, rank=rk, viol=viol, idblock=sub_ok, wit_rows=wr, wit_cols=wc,
                det=int(detv), det_numpy=detn, ok=bool(ok))


def rank_mod(A, p):
    X = np.ascontiguousarray(np.asarray(A, dtype=np.float64) % p)
    if X.size == 0:
        return 0
    return ff.rank(X, p)


# ------------------------------------------------------------------ partitions helpers

def partitions(d):
    return list(kcore.partitions(d))


def corners(lam):
    """0-indexed removable corners a: lam[a] > lam[a+1] (lam[len] = 0)."""
    L = len(lam)
    return [a for a in range(L) if lam[a] > (lam[a + 1] if a + 1 < L else 0)]


def remove(lam, a):
    mu = list(lam)
    mu[a] -= 1
    while mu and mu[-1] == 0:
        mu.pop()
    return tuple(mu)
