"""K-LOW: ctypes wrapper of klow.c, tower loading, own partition/corner/SYT utilities, own mod-p elimination.
Written from the specification (SUFFICIENCY.md, paper_src.tex); does not import any K-LCHK or K-AUDIT code."""
import ctypes, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P = 65521


def partitions(d, mx=None):
    mx = d if mx is None else mx
    if d == 0:
        yield ()
        return
    for k in range(min(d, mx), 0, -1):
        for r in partitions(d - k, k):
            yield (k,) + r


def lstr(lam):
    return '-'.join(map(str, lam))


def corners(lam):
    """all removable corners (0-indexed rows), increasing"""
    L = len(lam)
    return [a for a in range(L) if lam[a] > (lam[a + 1] if a + 1 < L else 0)]


def child(lam, a):
    nu = list(lam)
    nu[a] -= 1
    while nu and nu[-1] == 0:
        nu.pop()
    return tuple(nu)


def nsyt(lam):
    """f_lambda by the hook length formula (independent of any enumeration)"""
    from math import factorial
    d = sum(lam)
    conj = [sum(1 for x in lam if x > j) for j in range(lam[0])] if lam else []
    h = 1
    for i, r in enumerate(lam):
        for j in range(r):
            h *= (r - j - 1) + (conj[j] - i - 1) + 1
    return factorial(d) // h


class Engine:
    def __init__(self, p=P, so=os.environ.get('KLOW_SO', os.path.join(HERE, 'klow.so'))):
        self.lib = ctypes.CDLL(so)
        L = self.lib
        L.klow_init.argtypes = [ctypes.c_longlong]
        L.klow_add_shape.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                     ctypes.c_void_p, ctypes.c_int]
        L.klow_rows.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]
        L.klow_raw_word.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]
        L.klow_phi_word.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]
        L.klow_corners.argtypes = [ctypes.c_int, ctypes.c_void_p]
        L.klow_memo_bytes.restype = ctypes.c_longlong
        if hasattr(L, 'klow_set_fmemo'):
            L.klow_set_fmemo(int(os.environ.get('KLOW_FMEMO', '1')))
        self.p = p
        L.klow_init(p)
        self.sid = {}
        self.info = {}

    def add(self, lam, kind, K, memo=True):
        K = np.ascontiguousarray(np.asarray(K, dtype=np.int64) % self.p, dtype=np.uint32)
        if K.ndim != 2:
            K = K.reshape(0, 0)
        part = np.array(lam, dtype=np.int32)
        r = self.lib.klow_add_shape(len(lam), part.ctypes.data, 0 if kind == 'base' else 1, K.shape[0], K.shape[1],
                                    K.ctypes.data, 1 if memo else 0)
        if r < 0:
            raise RuntimeError(f'add_shape {lam} {kind} {K.shape}: error {r}')
        self.sid[lam] = r
        self.info[lam] = (kind, K.shape[0], K.shape[1])
        return r

    def c_corners(self, lam):
        out = np.zeros(32, dtype=np.int32)
        n = self.lib.klow_corners(self.sid[lam], out.ctypes.data)
        return [int(x) for x in out[:n]]

    def rows(self, lam, specs):
        specs = np.ascontiguousarray(specs, dtype=np.int32)
        c = self.info[lam][1]
        out = np.zeros((specs.shape[0], c), dtype=np.uint32)
        if specs.shape[0] == 0:
            return out.astype(np.int64)
        r = self.lib.klow_rows(self.sid[lam], specs.shape[0], specs.ctypes.data, out.ctypes.data)
        if r != 0:
            raise RuntimeError(f'klow_rows {lam}: error {r}')
        return out.astype(np.int64)

    def raw_word(self, lam, w):
        w = np.ascontiguousarray(w, dtype=np.int32)
        out = np.zeros(self.info[lam][1], dtype=np.uint32)
        r = self.lib.klow_raw_word(self.sid[lam], w.ctypes.data, out.ctypes.data)
        assert r == 0, r
        return out.astype(np.int64)

    def phi_word(self, lam, w):
        w = np.ascontiguousarray(w, dtype=np.int32)
        out = np.zeros(self.info[lam][2], dtype=np.uint32)
        r = self.lib.klow_phi_word(self.sid[lam], w.ctypes.data, out.ctypes.data)
        assert r == 0, r
        return out.astype(np.int64)

    def memo_bytes(self):
        return self.lib.klow_memo_bytes()

    def clear(self):
        self.lib.klow_clear()


def load_tower(eng, ddir, top=14, base=8):
    """Register all stored shapes of degrees base..top with the interpretation of SUFFICIENCY.md section 1.
    Returns dict lam -> (kind, K, specs, wit_rows, wit_cols, stored_corners)."""
    data = {}
    for d in range(base, top + 1):
        Z = np.load(os.path.join(ddir, f'deg{d}.npz'))
        keys = set(k.split('|')[0] for k in Z.files)
        lams = list(partitions(d))
        assert keys == set(lstr(l) for l in lams), (d, len(keys), len(lams))
        for lam in lams:
            k = lstr(lam)
            K = Z[k + '|K'].astype(np.int64)
            kind = str(Z[k + '|kind']) if (k + '|kind') in Z.files else ('base' if d == base else 'lift')
            assert kind in ('base', 'lift')
            if K.ndim != 2 or K.shape[0] == 0:
                K = K.reshape(K.shape[0] if K.ndim == 2 else 0, K.shape[1] if K.ndim == 2 else 0)
            cs = [int(x) for x in Z[k + '|corners']] if (k + '|corners') in Z.files else None
            data[lam] = dict(kind=kind, K=K, specs=Z[k + '|specs'], wit_rows=Z[k + '|wit_rows'],
                             wit_cols=Z[k + '|wit_cols'], corners=cs, d=d)
            eng.add(lam, kind, K)
    return data


# ---------------- own elimination mod p ----------------
def det_mod_np(M, p=P):
    """determinant mod p by Gaussian elimination in numpy int64 (entries kept in [0,p); products < p^2 < 2^32)."""
    A = np.array(M, dtype=np.int64) % p
    n = A.shape[0]
    assert A.shape == (n, n)
    det = 1
    for c in range(n):
        nz = np.nonzero(A[c:, c])[0]
        if len(nz) == 0:
            return 0
        r = c + int(nz[0])
        if r != c:
            A[[c, r]] = A[[r, c]]
            det = -det
        piv = int(A[c, c])
        det = det * piv % p
        inv = pow(piv, p - 2, p)
        rows = c + 1 + np.nonzero(A[c + 1:, c])[0]
        if len(rows):
            f = (A[rows, c] * inv) % p                      # < p^2
            A[rows, c:] = (A[rows, c:] - (f[:, None] * A[c, c:][None, :]) % p) % p
    return det % p


def det_mod_bigint(M, p=P):
    """determinant mod p with Python integers (fraction-free Bareiss over Z, then reduce): a different algorithm."""
    A = [[int(x) for x in r] for r in M]
    n = len(A)
    if n == 0:
        return 1
    sign = 1
    prev = 1
    for k in range(n - 1):
        if A[k][k] == 0:
            sw = next((i for i in range(k + 1, n) if A[i][k] != 0), None)
            if sw is None:
                return 0
            A[k], A[sw] = A[sw], A[k]
            sign = -sign
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                A[i][j] = (A[i][j] * A[k][k] - A[i][k] * A[k][j]) // prev
        prev = A[k][k]
    return (sign * A[n - 1][n - 1]) % p


def rank_mod_np(M, p=P):
    A = np.array(M, dtype=np.int64) % p
    m, n = A.shape
    r = 0
    for c in range(n):
        if r == m:
            break
        nz = np.nonzero(A[r:, c])[0]
        if len(nz) == 0:
            continue
        i = r + int(nz[0])
        if i != r:
            A[[r, i]] = A[[i, r]]
        inv = pow(int(A[r, c]), p - 2, p)
        A[r] = (A[r] * inv) % p
        rows = np.nonzero(A[:, c])[0]
        rows = rows[rows != r]
        if len(rows):
            f = A[rows, c].copy()
            A[rows] = (A[rows] - (f[:, None] * A[r][None, :]) % p) % p
        r += 1
    return r


def identity_block(K):
    """True iff some d rows of K form I_d (d = #columns)."""
    m, d = K.shape
    if d == 0:
        return True
    found = 0
    for k in range(d):
        e = np.zeros(d, dtype=np.int64)
        e[k] = 1
        hit = np.nonzero((K == e[None, :]).all(axis=1))[0]
        if len(hit) == 0:
            return False
        found += 1
    return found == d
