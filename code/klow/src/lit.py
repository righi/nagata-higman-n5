"""K-LOW literal constructions (pure Python dicts word -> integer coefficient), straight from the definitions:
  * James polytabloid e_T = sum_{tau in C_T} sgn(tau) tau.w_T, (tau w)_q = w_{tau^{-1} q}, (w_T)_q = row of q in T;
  * s_5(u_1..u_5) = sum over all 120 orders of the blocks;
  * forward lift v_a(h) = sum_b u_b (x) x_b, u_a = h, D(b) u_b = - sum_{c=b+1..a} E_{cb} u_c,
    E_{cb} = derivation replacing ONE letter b by c (summed over positions); e_i = E_{i,i+1}.
No enumeration shortcuts: everything is built as explicit vectors in the word basis."""
import itertools
from fractions import Fraction


def perm_sign(seq):
    s = 1
    seq = list(seq)
    for i in range(len(seq)):
        for j in range(i + 1, len(seq)):
            if seq[i] > seq[j]:
                s = -s
    return s


def syt_from_code(code, d):
    """row word (entry k -> row) from a base-16 code"""
    rw = []
    for _ in range(d):
        rw.append(code % 16)
        code //= 16
    return rw[::-1]


def polytabloid(rowword, lam):
    """rowword[q] = row of position q (0-indexed) in T.  Returns dict word(tuple) -> coefficient."""
    d = len(rowword)
    # columns: the k-th position placed in row r occupies column (number of earlier positions in row r)
    cnt = [0] * len(lam)
    colof = [0] * d
    for q in range(d):
        colof[q] = cnt[rowword[q]]
        cnt[rowword[q]] += 1
    assert cnt == list(lam)
    cols = {}
    for q in range(d):
        cols.setdefault(colof[q], []).append(q)
    wT = tuple(rowword)
    colperms = []
    for j in sorted(cols):
        pos = cols[j]
        colperms.append([(pos, perm, perm_sign(perm)) for perm in itertools.permutations(range(len(pos)))])
    out = {}
    for choice in itertools.product(*colperms):
        # tau maps pos[i] -> pos[perm[i]];  (tau w)_{tau(q)} = w_q
        w = list(wT)
        sg = 1
        for pos, perm, s in choice:
            sg *= s
            for i, q in enumerate(pos):
                w[pos[perm[i]]] = wT[q]
        w = tuple(w)
        out[w] = out.get(w, 0) + sg
    return {k: v for k, v in out.items() if v}


def s5(spec, d):
    w = tuple(int(x) for x in spec[:d])
    cuts = [int(x) for x in spec[d:d + 4]]
    bnd = [0] + cuts + [d]
    blocks = [w[bnd[i]:bnd[i + 1]] for i in range(5)]
    assert all(len(b) > 0 for b in blocks)
    out = {}
    n = 0
    for perm in itertools.permutations(range(5)):
        word = sum((blocks[k] for k in perm), ())
        out[word] = out.get(word, 0) + 1
        n += 1
    assert n == 120
    return out


def dot(x, y):
    if len(x) > len(y):
        x, y = y, x
    return sum(v * y.get(k, 0) for k, v in x.items())


def E(c, b, vec):
    """E_{cb}: replace one letter b by c, summed over positions"""
    out = {}
    for w, v in vec.items():
        for q, x in enumerate(w):
            if x == b:
                w2 = w[:q] + (c,) + w[q + 1:]
                out[w2] = out.get(w2, 0) + v
    return {k: v for k, v in out.items() if v}


def add(x, y, s=1):
    out = dict(x)
    for k, v in y.items():
        out[k] = out.get(k, 0) + s * v
    return {k: v for k, v in out.items() if v}


def scale(x, s):
    return {k: v * s for k, v in x.items() if v * s}


def lift(h, nu, a):
    """forward lift of h (weight nu, padded) at corner a; exact rationals.  lam = nu + e_a."""
    nupad = list(nu) + [0] * 20
    u = {a: dict(h)}
    for b in range(a - 1, -1, -1):
        Db = (nupad[b] - b) - (nupad[a] - a) - 1
        assert Db >= 1
        acc = {}
        for c in range(b + 1, a + 1):
            acc = add(acc, E(c, b, u[c]))
        u[b] = scale(acc, Fraction(-1, Db))
    v = {}
    for b in range(a + 1):
        for w, x in u[b].items():
            v[w + (b,)] = v.get(w + (b,), 0) + x
    return {k: x for k, x in v.items() if x}


def is_hw(v, L):
    for i in range(L - 1):
        if E(i, i + 1, v):
            return False
    return True


def words_of_weight(lam):
    letters = []
    for i, m in enumerate(lam):
        letters += [i] * m
    return sorted(set(itertools.permutations(letters)))
