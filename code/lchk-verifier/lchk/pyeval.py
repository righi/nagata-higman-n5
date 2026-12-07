"""Independent pure-Python evaluator of the tower functionals (CHAIN form of the
lift, K-CHK's pure-Python polytabloid pairing at the base).  Shares no code with
lift.c.  Used by verify_certs.py to spot-check the C engine.

Phi_s(w) = (<w, basis_j of shape s>)_j.
Lift (chain form): for corner a, child nu = s - e_a, last letter b <= a, w = w' x_b:
  <w' x_b, v_a(h)> = sum over chains b=j0<j1<...<jt=a of (-1)^t prod_{i<t} D(j_i)^{-1}
                     * sum over substitution paths: in w' change one letter j1 -> j0,
                       then one letter j2 -> j1, ..., one letter a -> j_{t-1};  then <., h>.
"""
from __future__ import annotations

import itertools

import numpy as np

from . import kcore


class PyTower:
    def __init__(self, p):
        self.p = p
        self.shapes = {}     # lam -> dict
        self.memo = {}

    def add_base(self, lam, K):
        codes = sorted(kcore.syt_codes(lam))
        self.shapes[lam] = dict(kind='base', idx={c: k for k, c in enumerate(codes)},
                                lamc=kcore.conjugate(lam), K=np.asarray(K, dtype=np.int64) % self.p)

    def add_lift(self, lam, corners, K):
        offs, D = [], 0
        for a in corners:
            nu = list(lam); nu[a] -= 1
            while nu and nu[-1] == 0:
                nu.pop()
            nu = tuple(nu)
            offs.append((a, nu, D))
            D += self.dim(nu)
        self.shapes[lam] = dict(kind='lift', offs=offs, D=D,
                                K=None if K is None else np.asarray(K, dtype=np.int64) % self.p)

    def dim(self, lam):
        s = self.shapes[lam]
        if s['kind'] == 'base':
            return s['K'].shape[1]
        return s['D'] if s['K'] is None else s['K'].shape[1]

    def phi(self, lam, w, raw=False):
        key = (lam, w)
        if not raw and key in self.memo:
            return self.memo[key]
        s = self.shapes[lam]
        p = self.p
        if s['kind'] == 'base':
            out = np.zeros(s['K'].shape[1], dtype=np.int64)
            if max(w) < len(lam):
                for code, sg in kcore.pair_word(w, lam, s['lamc']):
                    out = (out + sg * s['K'][s['idx'][code]]) % p
        else:
            psi = np.zeros(s['D'], dtype=np.int64)
            b = w[-1]
            wp = w[:-1]
            for a, nu, off in s['offs']:
                a = int(a); b = int(b)
                if b > a:
                    continue
                dn = self.dim(nu)
                acc = np.zeros(dn, dtype=np.int64)
                nupad = list(nu) + [0] * 16
                Dv = {j: (nupad[j] - j) - (nupad[a] - a) - 1 for j in range(a)}
                mids = list(range(b + 1, a))
                for r in range(len(mids) + 1):
                    for sub in itertools.combinations(mids, r):
                        chain = (a,) if b == a else (b,) + sub + (a,)
                        t = len(chain) - 1
                        coef = (-1) ** t
                        for j in chain[:-1]:
                            coef = coef * pow(Dv[j], p - 2, p) % p
                        # substitution paths
                        words = {wp: 1}
                        for i in range(t):
                            lo, hi = chain[i], chain[i + 1]
                            nw = {}
                            for u, c in words.items():
                                for q, x in enumerate(u):
                                    if x == hi:
                                        v = u[:q] + (lo,) + u[q + 1:]
                                        nw[v] = nw.get(v, 0) + c
                            words = nw
                        for u, c in words.items():
                            acc = (acc + (coef * c % p) * self.phi(nu, u)) % p
                psi[off:off + dn] = acc
            if raw:
                return psi
            out = psi if s['K'] is None else (psi @ s['K']) % p
        self.memo[key] = out
        return out

    def relation_row(self, lam, spec, n, raw=False):
        d = sum(lam)
        word = tuple(spec[:d])
        cuts = list(spec[d:d + n - 1])
        bnd = [0] + cuts + [d]
        blocks = [word[bnd[i]:bnd[i + 1]] for i in range(n)]
        row = None
        for perm in itertools.permutations(range(n)):
            w = tuple(itertools.chain.from_iterable(blocks[k] for k in perm))
            v = self.phi(lam, w, raw=raw)
            row = v.copy() if row is None else (row + v) % self.p
        return row
