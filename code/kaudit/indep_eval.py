"""K-AUDIT independent evaluator of Theorem-L rows (pure Python + numpy int64 with explicit bounds).

Written from the mathematical specification only (DERIVATION-L.md §0, §2; CERTS.md data format).
Shares NO code with K-LCHK (lift.c, eng.py, kcore.py, pyeval.py are not imported).

Conventions (from the specification):
  * letters 0..l-1; a word of weight lam has lam[i] copies of letter i.
  * SYT T of shape lam <-> its row word (row of entry 1, ..., row of entry d); code = Horner base 16,
    first entry most significant.  Base-kind columns = SYT sorted by increasing code.
  * <u, e_T> = sgn(pi) if for every column of T with entries q_1<...<q_h the letters
    (u[q_1],...,u[q_h]) form a permutation pi of (0..h-1); else 0.
  * Lift (right append): <w' x_b, v_a(h)> = phi_b(w') for b <= a, 0 for b > a;
      phi_a(u) = <u, h>;  phi_c(u) = -D(c)^{-1} sum_{c2=c+1..a} sum_{q: u_q=c2} phi_{c2}(u[q:=c]),
      D(c) = (nu_c - c) - (nu_a - a) - 1, nu = lam - e_a (child).
    Lifted coordinates: corners increasing, within corner a the child's basis order.
  * relation spec (w, c1<c2<c3<c4): s_5(u_1..u_5) = sum over all 120 orders of the 5 blocks
    (with multiplicity), u_1 = w[0:c1], ..., u_5 = w[c4:d].

Arithmetic: every stored vector entry is reduced to [0,p), p < 2^16.  Every numpy operation is either
(vector + vector) (< 2p), (scalar<p * vector<p) (< p^2 < 2^32), or psi @ G with <= 2100 terms of size
< p^2 (< 2^43.1).  All far below 2^63.  Determinants: Python big ints.
Design difference to lift.c: the intermediate functionals phi_c are memoised (key: child, corner,
level, word); base pairing enumerates COLUMN placements and computes signs by explicit inversion count.
"""
from __future__ import annotations

import itertools
import json
import os

import numpy as np

DT = np.int64   # set to object for arbitrary-precision (Python int) arithmetic


def rows_of(lam):
    return len(lam)


def conj(lam):
    return [sum(1 for x in lam if x > j) for j in range(lam[0])] if lam else []


def all_syt_codes(lam):
    """SYT of shape lam: place entries 1..d one at a time into an addable cell (own enumeration)."""
    d = sum(lam)
    L = len(lam)
    out = []

    def rec(filled, k, code):
        if k == d:
            out.append(code)
            return
        for i in range(L):
            if filled[i] < lam[i] and (i == 0 or filled[i - 1] > filled[i]):
                filled[i] += 1
                rec(filled, k + 1, code * 16 + i)
                filled[i] -= 1

    rec([0] * L, 0, 0)
    return sorted(out)


def inv_parity(seq):
    n = 0
    for i in range(len(seq)):
        for j in range(i + 1, len(seq)):
            if seq[i] > seq[j]:
                n += 1
    return n & 1


def pair_all(u, lam, lamc):
    """List of (code, sign) of SYT T with <u, e_T> != 0.  Column-insertion enumeration."""
    d = len(u)
    ncol = len(lamc)
    height = [0] * ncol
    colletters = [[] for _ in range(ncol)]
    rowof = [0] * d
    res = []

    def rec(q):
        if q == d:
            sgn = 0
            for j in range(ncol):
                sgn ^= inv_parity(colletters[j])
            code = 0
            for x in rowof:
                code = code * 16 + x
            res.append((code, -1 if sgn else 1))
            return
        x = u[q]
        for j in range(ncol):
            r = height[j]
            if r >= lamc[j]:
                continue
            if j > 0 and height[j - 1] <= r:        # cell (r, j-1) must already be filled
                continue
            if x >= lamc[j] or x in colletters[j]:
                continue
            height[j] += 1
            colletters[j].append(x)
            rowof[q] = r
            rec(q + 1)
            colletters[j].pop()
            height[j] -= 1

    rec(0)
    return res


class Shape:
    pass


class Evaluator:
    def __init__(self, p):
        assert p < 2 ** 16 and p > 15
        self.p = p
        self.sh = {}
        self.memo_phi = {}     # (lam, word) -> vector (dim of lam)
        self.memo_F = {}       # (nu, a, c, word) -> vector (dim of nu)
        self.stats = dict(phi_calls=0, F_calls=0, base_pairs=0)

    # -------------------------------------------------- registration
    def add_base(self, lam, K):
        s = Shape()
        s.kind = 'base'
        s.lam = lam
        s.lamc = conj(lam)
        codes = all_syt_codes(lam)
        s.col = {c: k for k, c in enumerate(codes)}
        K = np.asarray(K, dtype=DT)
        assert K.shape[0] == len(codes), (lam, K.shape, len(codes))
        assert K.size == 0 or (K.min() >= 0 and K.max() < self.p)
        s.K = K
        s.dim = K.shape[1]
        self.sh[lam] = s

    def add_lift(self, lam, G):
        """Corners are recomputed here (all removable corners, increasing)."""
        s = Shape()
        s.kind = 'lift'
        s.lam = lam
        s.blocks = []
        off = 0
        L = len(lam)
        for a in range(L):
            if lam[a] > (lam[a + 1] if a + 1 < L else 0):
                nu = list(lam)
                nu[a] -= 1
                while nu and nu[-1] == 0:
                    nu.pop()
                nu = tuple(nu)
                nupad = list(nu) + [0] * 20
                negDinv = {}
                for c in range(a):
                    Dc = (nupad[c] - c) - (nupad[a] - a) - 1
                    assert 1 <= Dc <= 14, (lam, a, c, Dc)
                    negDinv[c] = (-pow(Dc, self.p - 2, self.p)) % self.p
                    assert (negDinv[c] * Dc) % self.p == self.p - 1
                dn = self.sh[nu].dim
                s.blocks.append((a, nu, off, dn, negDinv))
                off += dn
        s.D = off
        if G is None:
            s.G = None
            s.dim = off
        else:
            G = np.asarray(G, dtype=DT)
            assert G.shape[0] == off, (lam, G.shape, off)
            assert G.size == 0 or (G.min() >= 0 and G.max() < self.p)
            s.G = G
            s.dim = G.shape[1]
        self.sh[lam] = s

    # -------------------------------------------------- evaluation
    def _store(self, v):
        # memo values are residues in [0,p), p < 2^16: stored as int32 to halve memory.  Every consumer
        # combines them with an int64 accumulator (acc + v, row + v, psi[...] = v), so numpy promotes
        # to int64 before any product; no int32 product ever occurs.
        if DT is object:
            return v
        assert v.dtype == np.int64 and (v.size == 0 or (v.min() >= 0 and v.max() < self.p))
        return v.astype(np.int32)

    def phi(self, lam, w):
        key = (lam, w)
        v = self.memo_phi.get(key)
        if v is not None:
            return v
        self.stats['phi_calls'] += 1
        s = self.sh[lam]
        p = self.p
        if s.kind == 'base':
            v = np.zeros(s.dim, dtype=DT)
            if s.dim and max(w) < len(lam):
                self.stats['base_pairs'] += 1
                for code, sg in pair_all(w, lam, s.lamc):
                    row = s.K[s.col[code]]
                    v = (v + row) % p if sg > 0 else (v - row) % p
        else:
            psi = self.psi(lam, w)
            v = psi if s.G is None else (psi @ s.G) % p    # <= 2100 terms < p^2 each
        self.memo_phi[key] = self._store(v)
        return v

    def psi(self, lam, w):
        s = self.sh[lam]
        psi = np.zeros(s.D, dtype=DT)
        b = w[-1]
        u = w[:-1]
        for a, nu, off, dn, negDinv in s.blocks:
            if a < b or dn == 0:
                continue
            psi[off:off + dn] = self.F(nu, a, b, u, negDinv)
        return psi

    def F(self, nu, a, c, u, negDinv):
        if c == a:
            return self.phi(nu, u)
        key = (nu, a, c, u)
        v = self.memo_F.get(key)
        if v is not None:
            return v
        self.stats['F_calls'] += 1
        p = self.p
        acc = np.zeros(self.sh[nu].dim, dtype=DT)
        for c2 in range(c + 1, a + 1):
            for q in range(len(u)):
                if u[q] == c2:
                    acc = (acc + self.F(nu, a, c2, u[:q] + (c,) + u[q + 1:], negDinv)) % p
        v = (acc * negDinv[c]) % p
        self.memo_F[key] = self._store(v)
        return v

    def relation_row(self, lam, spec):
        d = sum(lam)
        w = tuple(int(x) for x in spec[:d])
        cuts = [int(x) for x in spec[d:d + 4]]
        assert len(spec) == d + 4 and 0 < cuts[0] < cuts[1] < cuts[2] < cuts[3] < d
        assert all(0 <= x < len(lam) for x in w)
        bnd = [0] + cuts + [d]
        blocks = [w[bnd[i]:bnd[i + 1]] for i in range(5)]
        row = np.zeros(self.sh[lam].dim, dtype=DT)
        n = 0
        for perm in itertools.permutations(range(5)):
            word = sum((blocks[k] for k in perm), ())
            row = (row + self.phi(lam, word)) % self.p
            n += 1
        assert n == 120
        return row

    def size(self):
        return len(self.memo_phi) + len(self.memo_F)

    def shrink(self, cap):
        if self.size() > cap:
            self.memo_F.clear()
        if self.size() > cap:
            self.memo_phi.clear()

    def clear(self, keep_below=None):
        if keep_below is None:
            self.memo_phi.clear()
            self.memo_F.clear()
        else:
            self.memo_phi = {k: v for k, v in self.memo_phi.items() if len(k[1]) < keep_below}
            self.memo_F = {k: v for k, v in self.memo_F.items() if len(k[3]) < keep_below}


def det_mod(M, p):
    """Determinant mod p, Python big ints (Gaussian elimination, explicit sign tracking)."""
    A = [[int(x) % p for x in r] for r in M]
    n = len(A)
    det = 1
    for c in range(n):
        piv = next((r for r in range(c, n) if A[r][c]), None)
        if piv is None:
            return 0
        if piv != c:
            A[c], A[piv] = A[piv], A[c]
            det = -det
        det = det * A[c][c] % p
        inv = pow(A[c][c], p - 2, p)
        for r in range(c + 1, n):
            if A[r][c]:
                f = A[r][c] * inv % p
                A[r] = [(x - f * y) % p for x, y in zip(A[r], A[c])]
    return det % p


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


def load_tower(ev, ddir, base=8, top=15):
    """Register every stored shape.  Kind 'base' (e_T coords) at degree `base` and for degree-14
    shapes labelled 'base'; otherwise lifted coordinates over ALL removable corners."""
    for d in range(base, top):
        Z = np.load(os.path.join(ddir, f'deg{d}.npz'))
        for lam in partitions(d):
            k = lstr(lam)
            K = Z[k + '|K'].astype(np.int64)
            kind = str(Z[k + '|kind']) if (k + '|kind') in Z.files else ('base' if d == base else 'lift')
            if kind == 'base':
                ev.add_base(lam, K)
            else:
                if K.shape[0] == 0:
                    K = np.zeros((0, 0), dtype=np.int64)
                ev.add_lift(lam, K)


def raw_row(ev, lam, spec):
    """Row of a stored kernel spec in the shape's RAW coordinates (Psi coords for lift kind,
    e_T coords for base kind), i.e. before multiplying by the stored K.  Not memoised at the top."""
    s = ev.sh[lam]
    p = ev.p
    d = sum(lam)
    w = tuple(int(x) for x in spec[:d])
    cuts = [int(x) for x in spec[d:d + 4]]
    assert 0 < cuts[0] < cuts[1] < cuts[2] < cuts[3] < d
    bnd = [0] + cuts + [d]
    blocks = [w[bnd[i]:bnd[i + 1]] for i in range(5)]
    n = len(s.col) if s.kind == 'base' else s.D
    row = np.zeros(n, dtype=DT)
    for perm in itertools.permutations(range(5)):
        word = sum((blocks[k] for k in perm), ())
        if s.kind == 'base':
            for code, sg in pair_all(word, lam, s.lamc):
                row[s.col[code]] += sg
            row %= p
        else:
            row = (row + ev.psi(lam, word)) % p
    return row
