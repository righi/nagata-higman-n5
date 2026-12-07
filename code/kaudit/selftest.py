"""K-AUDIT self-tests of indep_eval.py against LITERAL constructions (own code, no K-LCHK code):
 S1: pair_all(u) == <u, e_T> with e_T built literally as sum_{tau in C_T} sgn(tau) tau.w_T, all words, d<=7.
 S2: explicit forward lift v_a(h) (u_b from D(b) u_b = -sum_c E_cb u_c), h = random combination of e_T:
     (i) e_i v = 0 for all i (highest weight), (ii) <w, v> == evaluator value for every word w,
     (iii) span of all lifts over all corners has dim f_lam (branching), all lam |- d <= 7.
 S3: negative control: D(b) shifted by one -> HW fails.
 S4: s_5 expansion count / multiplicity check on a word with repeated blocks.
"""
import itertools
import random
import sys
import os

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import indep_eval as IE

p = 65521
rng = random.Random(7)


def words(lam):
    letters = [i for i, m in enumerate(lam) for _ in range(m)]
    return sorted(set(itertools.permutations(letters)))


def literal_eT(code, lam):
    d = sum(lam)
    rw = []
    c = code
    for _ in range(d):
        rw.append(c % 16)
        c //= 16
    rw = rw[::-1]                        # row of entry q
    rowsets = [[q for q in range(d) if rw[q] == r] for r in range(len(lam))]
    wT = list(rw)                        # tabloid word: letter = row
    cols = [[rowsets[i][j] for i in range(len(lam)) if j < lam[i]] for j in range(lam[0])]
    vec = {}
    for perms in itertools.product(*[list(itertools.permutations(range(len(c)))) for c in cols]):
        u = list(wT)
        s = 1
        for cl, pi in zip(cols, perms):
            for i in range(len(cl)):
                u[cl[pi[i]]] = wT[cl[i]]
            s *= -1 if IE.inv_parity(pi) else 1
        vec[tuple(u)] = vec.get(tuple(u), 0) + s
    return vec


def E(vec, i, j):
    """E_ij: change one letter j into i (summed over positions)."""
    out = {}
    for w, c in vec.items():
        for q, x in enumerate(w):
            if x == j:
                v = w[:q] + (i,) + w[q + 1:]
                out[v] = (out.get(v, 0) + c) % p
    return {k: v for k, v in out.items() if v}


def main():
    nS1 = 0
    for d in range(1, 8):
        for lam in IE.partitions(d):
            lamc = IE.conj(lam)
            codes = IE.all_syt_codes(lam)
            lit = {c: literal_eT(c, lam) for c in codes}
            for u in words(lam):
                got = dict(IE.pair_all(u, lam, lamc))
                exp = {c: lit[c].get(u, 0) for c in codes}
                exp = {c: v for c, v in exp.items() if v}
                assert got == exp, (lam, u, got, exp)
                nS1 += 1
    print('S1 ok: words checked', nS1, flush=True)

    nS2 = 0
    for d in range(2, 8):
        for lam in IE.partitions(d):
            allv = []
            for a in range(len(lam)):
                if not lam[a] > (lam[a + 1] if a + 1 < len(lam) else 0):
                    continue
                nu = list(lam); nu[a] -= 1
                while nu and nu[-1] == 0:
                    nu.pop()
                nu = tuple(nu)
                ncodes = IE.all_syt_codes(nu) if nu else [0]
                for k in range(len(ncodes)):
                    for shift in (0, 1):
                        # h = basis vector e_{T_k} plus a random combination (forces general h)
                        coef = [rng.randrange(p) for _ in ncodes]
                        coef[k] = (coef[k] + 1) % p
                        h = {}
                        if nu:
                            for c, cf in zip(ncodes, coef):
                                for w, sv in literal_eT(c, nu).items():
                                    h[w] = (h.get(w, 0) + cf * sv) % p
                        else:
                            h = {(): coef[0]}
                        nupad = list(nu) + [0] * 20
                        u = {a: h}
                        for b in range(a - 1, -1, -1):
                            Db = (nupad[b] - b) - (nupad[a] - a) - 1 + shift
                            acc = {}
                            for c in range(b + 1, a + 1):
                                for w, cv in E(u[c], c, b).items():
                                    acc[w] = (acc.get(w, 0) + cv) % p
                            inv = pow(Db, p - 2, p) if Db % p else 0
                            u[b] = {w: (-cv * inv) % p for w, cv in acc.items() if cv}
                        v = {}
                        for b in range(a + 1):
                            for w, cv in u[b].items():
                                v[w + (b,)] = (v.get(w + (b,), 0) + cv) % p
                        v = {w: c for w, c in v.items() if c}
                        hw = all(not E(v, i, i + 1) for i in range(len(lam) - 1))
                        if shift:
                            if a > 0:
                                assert not hw, ('negative control passed HW', lam, a)
                            continue
                        assert hw, ('not HW', lam, a)
                        # evaluator: child base with K = coef column, lift shape with G=None
                        ev = IE.Evaluator(p)
                        if nu:
                            ev.add_base(nu, np.array(coef, dtype=np.int64).reshape(-1, 1))
                        # register other children as zero-dim so only corner a contributes
                        for a2 in range(len(lam)):
                            if a2 != a and lam[a2] > (lam[a2 + 1] if a2 + 1 < len(lam) else 0):
                                nu2 = list(lam); nu2[a2] -= 1
                                while nu2 and nu2[-1] == 0:
                                    nu2.pop()
                                ev.add_base(tuple(nu2), np.zeros((len(IE.all_syt_codes(tuple(nu2))), 0), dtype=np.int64))
                        if not nu:
                            continue
                        ev.add_lift(lam, None)
                        for w in words(lam):
                            val = ev.phi(lam, w)
                            assert len(val) == 1 and int(val[0]) == v.get(w, 0), (lam, a, w, val, v.get(w, 0))
                            nS2 += 1
                        allv.append(v)
            # branching: span of v_a(e_T) over all corners/T has dim f_lam (use the k-loop vectors)
            if allv:
                W = words(lam)
                M = np.array([[vv.get(w, 0) for w in W] for vv in allv], dtype=np.int64)
                r = rank_mod(M, p)
                assert r == len(IE.all_syt_codes(lam)), (lam, r)
    print('S2 ok: lifted values checked', nS2, '(HW, adjoint value, branching rank); S3 negative control ok', flush=True)

    # S4: multiplicity in s_5 with repeated blocks: blocks (0),(0),(1),(0),(1): count words
    blocks = [(0,), (0,), (1,), (0,), (1,)]
    cnt = {}
    for perm in itertools.permutations(range(5)):
        w = sum((blocks[k] for k in perm), ())
        cnt[w] = cnt.get(w, 0) + 1
    assert sum(cnt.values()) == 120 and all(v == 12 for v in cnt.values()) and len(cnt) == 10
    print('S4 ok: s_5 multiplicities (3!*2! = 12 per distinct word)')


def rank_mod(M, p):
    A = [[int(x) % p for x in r] for r in M]
    r = 0
    ncol = len(A[0]) if A else 0
    for c in range(ncol):
        piv = next((i for i in range(r, len(A)) if A[i][c]), None)
        if piv is None:
            continue
        A[r], A[piv] = A[piv], A[r]
        inv = pow(A[r][c], p - 2, p)
        for i in range(len(A)):
            if i != r and A[i][c]:
                f = A[i][c] * inv % p
                A[i] = [(x - f * y) % p for x, y in zip(A[i], A[r])]
        r += 1
    return r


if __name__ == '__main__':
    main()
