"""K-CHK core: independent re-derivation of the Kuzmin pairing matrices.

Written from the mathematics only (see DERIVATION.md).  Pure Python,
exact integers.  No code shared with the P-C production pipeline.

Conventions
-----------
* A partition lam is a tuple of positive ints, weakly decreasing.
* Letters are 0..l-1 internally (letter r <-> row r of the shape).
* A word of weight lam is a tuple of letters with lam[r] copies of r.
* A standard Young tableau T of shape lam is encoded by its "row word"
  rw(T) = (row of entry 1, row of entry 2, ..., row of entry d).
  Its integer code is sum_p rw[p] * 16**(d-1-p)  (Horner, positions in order).
* Polytabloid vector e_T in W_lam:  e_T = sum_{tau in C_T} sgn(tau) tau.w_T,
  w_T = the word with letter r at the positions (entries) of row r of T,
  C_T = column stabiliser acting on positions.
* <u, e_T> = sgn(pi) if, for every column j of T with entries
  q_1<...<q_h (top to bottom), (u[q_1],...,u[q_h]) is a permutation pi of
  (0..h-1); else 0.
"""
from __future__ import annotations

import itertools
import math
import random
from functools import lru_cache

# ---------------------------------------------------------------- partitions

def partitions(n, maxpart=None):
    if maxpart is None:
        maxpart = n
    if n == 0:
        yield ()
        return
    for k in range(min(n, maxpart), 0, -1):
        for rest in partitions(n - k, k):
            yield (k,) + rest


def conjugate(lam):
    if not lam:
        return ()
    return tuple(sum(1 for x in lam if x > j) for j in range(lam[0]))


def num_syt(lam):
    """Hook length formula (exact integer)."""
    n = sum(lam)
    lc = conjugate(lam)
    prod = 1
    for i, li in enumerate(lam):
        for j in range(li):
            prod *= (li - j - 1) + (lc[j] - i - 1) + 1
    return math.factorial(n) // prod


def hook_class(lam):
    """Least k=e+o with lam inside the (e,o)-hook, i.e. lam_{e+1} <= o
    (lam_{e+1} := 0 if e >= len(lam))."""
    best = None
    for e in range(0, len(lam) + 1):
        o = lam[e] if e < len(lam) else 0
        k = e + o
        if best is None or k < best:
            best = k
    return best


def in_hook(lam, e, o):
    return (lam[e] if e < len(lam) else 0) <= o


def lamstr(lam):
    return "-".join(map(str, lam))


def parse_lam(s):
    s = s.strip().strip("()").replace(",", "-")
    return tuple(int(x) for x in s.split("-") if x)

# ---------------------------------------------------------------- SYT index

def syt_codes(lam):
    """All SYT of shape lam as integer row-word codes (generation order)."""
    d = sum(lam)
    L = len(lam)
    out = []
    rowlen = [0] * L

    def rec(p, code):
        if p == d:
            out.append(code)
            return
        for i in range(L):
            if rowlen[i] < lam[i] and (i == 0 or rowlen[i - 1] > rowlen[i]):
                rowlen[i] += 1
                rec(p + 1, code * 16 + i)
                rowlen[i] -= 1

    rec(0, 0)
    return out


def code_to_rowword(code, d):
    rw = []
    for _ in range(d):
        rw.append(code % 16)
        code //= 16
    return tuple(reversed(rw))


def syt_index(lam):
    codes = syt_codes(lam)
    return {c: k for k, c in enumerate(codes)}

# ---------------------------------------------------------------- pairing

def pair_word(u, lam, lamc):
    """Yield (code, sign) for every SYT T of shape lam with <u,e_T> != 0.

    Positions 0..d-1 of u are inserted in increasing order; position p goes
    to the bottom of some column j (end of row i, i = current height of
    column j).  The letter u[p] must be < len(column j) and not yet used in
    column j.  Sign = parity of inversions of the column letter sequences.
    """
    d = len(u)
    L = len(lam)
    rowlen = [0] * L
    colmask = [0] * lam[0]
    res = []

    def rec(p, code, par):
        if p == d:
            res.append((code, -1 if par else 1))
            return
        a = u[p]
        bit = 1 << a
        for i in range(L):
            j = rowlen[i]
            if j < lam[i] and (i == 0 or rowlen[i - 1] > j):
                if a < lamc[j] and not (colmask[j] & bit):
                    inv = bin(colmask[j] >> (a + 1)).count("1")
                    colmask[j] |= bit
                    rowlen[i] += 1
                    rec(p + 1, code * 16 + i, par ^ (inv & 1))
                    rowlen[i] -= 1
                    colmask[j] &= ~bit

    rec(0, 0, 0)
    return res


def s_n_words(blocks):
    """Full linearisation s_n(b_1..b_n) = sum_{sigma in S_n} b_s1...b_sn as a
    dict word->coefficient (multiplicities kept when blocks coincide)."""
    out = {}
    for perm in itertools.permutations(range(len(blocks))):
        w = tuple(itertools.chain.from_iterable(blocks[k] for k in perm))
        out[w] = out.get(w, 0) + 1
    return out


def pair_relation(blocks, lam, lamc, index, outer=((), ())):
    """Sparse row {column index: integer} of <a s_n(blocks) b, e_T>."""
    a, b = outer
    row = {}
    for w, c in s_n_words(blocks).items():
        u = tuple(a) + w + tuple(b)
        for code, sg in pair_word(u, lam, lamc):
            k = index[code]
            row[k] = row.get(k, 0) + c * sg
    return {k: v for k, v in row.items() if v}

# ---------------------------------------------------------------- relations

def random_relation(rng, lam, n, outer_max=0):
    """Random relation of weight lam: a . s_n(u_1..u_n) . b.

    Sampling (deliberately not the production recipe): a uniformly random
    word of weight lam (shuffle of the multiset); optional outer factors of
    random lengths 0..outer_max taken from its two ends; the middle part is
    cut at n-1 distinct uniformly random cut points.
    """
    d = sum(lam)
    word = [r for r, m in enumerate(lam) for _ in range(m)]
    rng.shuffle(word)
    la = lb = 0
    if outer_max:
        la = rng.randint(0, outer_max)
        lb = rng.randint(0, outer_max)
        while d - la - lb < n:
            la = rng.randint(0, outer_max)
            lb = rng.randint(0, outer_max)
    mid = word[la:d - lb]
    cuts = sorted(rng.sample(range(1, len(mid)), n - 1))
    bounds = [0] + cuts + [len(mid)]
    blocks = tuple(tuple(mid[bounds[k]:bounds[k + 1]]) for k in range(n))
    return blocks, (tuple(word[:la]), tuple(word[d - lb:]))


def row_rng(seed, lam, r):
    """Deterministic per-row RNG: row r of case (seed, lam)."""
    return random.Random(f"KCHK|{seed}|{lamstr(lam)}|{r}")

# ---------------------------------------------------------------- word space (R3, no polytabloids)

def words_of_weight(lam):
    letters = [r for r, m in enumerate(lam) for _ in range(m)]
    return sorted(set(itertools.permutations(letters))) if sum(lam) <= 9 else \
        list(_multiset_perms(lam))


def _multiset_perms(lam):
    d = sum(lam)
    cnt = list(lam)
    cur = []

    def rec():
        if len(cur) == d:
            yield tuple(cur)
            return
        for r in range(len(cnt)):
            if cnt[r]:
                cnt[r] -= 1
                cur.append(r)
                yield from rec()
                cur.pop()
                cnt[r] += 1

    yield from rec()


def compositions(d, n):
    for cuts in itertools.combinations(range(1, d), n - 1):
        b = (0,) + cuts + (d,)
        yield tuple(b[k + 1] - b[k] for k in range(n))


def all_relation_blocksets(lam, n):
    """Every multiset {u_1..u_n} of nonempty words with total weight lam
    (as sorted tuples of blocks).  Spans I_lam (no outer factors needed,
    see DERIVATION.md Lemma 1)."""
    seen = set()
    for w in _multiset_perms(lam):
        for comp in compositions(len(w), n):
            pos = 0
            blocks = []
            for c in comp:
                blocks.append(w[pos:pos + c])
                pos += c
            key = tuple(sorted(blocks))
            if key not in seen:
                seen.add(key)
    return sorted(seen)


def polytabloid_vector(code, lam):
    """e_T as dict word->sign, built literally from the definition."""
    d = sum(lam)
    rw = code_to_rowword(code, d)
    rows = [[p for p in range(d) if rw[p] == r] for r in range(len(lam))]
    wT = [0] * d
    for r, ps in enumerate(rows):
        for p in ps:
            wT[p] = r
    lamc = conjugate(lam)
    cols = [[rows[i][j] for i in range(lamc[j])] for j in range(lam[0])]
    vec = {}
    for perms in itertools.product(*[list(itertools.permutations(range(len(c)))) for c in cols]):
        u = [0] * d
        sgn = 1
        for c, pi in zip(cols, perms):
            # tau maps position c[i] -> c[pi[i]]; (tau.w)[c[pi[i]]] = w[c[i]]
            for i in range(len(c)):
                u[c[pi[i]]] = wT[c[i]]
            sgn *= perm_sign(pi)
        vec[tuple(u)] = vec.get(tuple(u), 0) + sgn
    return vec


def perm_sign(pi):
    s = 1
    pi = list(pi)
    for i in range(len(pi)):
        for j in range(i + 1, len(pi)):
            if pi[i] > pi[j]:
                s = -s
    return s


def E_op(word_vec, i):
    """Raising derivation E_i: one letter i+1 -> i, summed over positions."""
    out = {}
    for w, c in word_vec.items():
        for p, a in enumerate(w):
            if a == i + 1:
                v = w[:p] + (i,) + w[p + 1:]
                out[v] = out.get(v, 0) + c
    return {k: v for k, v in out.items() if v}


def F_op(word_vec, i):
    """Lowering derivation F_i: one letter i -> i+1, summed over positions."""
    out = {}
    for w, c in word_vec.items():
        for p, a in enumerate(w):
            if a == i:
                v = w[:p] + (i + 1,) + w[p + 1:]
                out[v] = out.get(v, 0) + c
    return {k: v for k, v in out.items() if v}
