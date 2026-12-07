"""K-LOW self-tests of the C evaluator against literal constructions (lit.py).
T1: base pairing = coefficient in the literal polytabloid, all words, all lam |- d <= 7 and all lam |- 8.
T2: random towers (base degree 4 or 5, random K's, lift levels up to degree 8/9): engine phi_word = literal
    <w, xi_k> for all words of weight mu; literal xi are highest weight (exact rationals).
T3: negative control: engine with a wrong D (not available in C) -> instead: literal lift with D+1 is not HW.
"""
import sys, os, random, json, time, itertools
from fractions import Fraction
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import klowpy as KP
import lit

p = KP.P
log = open(sys.argv[1], 'w') if len(sys.argv) > 1 else sys.stdout


def out(**r):
    log.write(json.dumps(r) + '\n'); log.flush()


def syt_codes_bruteforce(lam):
    """row words with content lam that are ballot (lattice) sequences = SYT; sorted codes"""
    codes = set()
    for w in lit.words_of_weight(lam):
        cnt = [0] * len(lam)
        ok = True
        for x in w:
            cnt[x] += 1
            if x > 0 and cnt[x] > cnt[x - 1]:
                ok = False; break
        if ok:
            c = 0
            for x in w:
                c = c * 16 + x
            codes.add(c)
    return sorted(codes)


def modp(x):
    if isinstance(x, Fraction):
        return x.numerator % p * pow(x.denominator % p, p - 2, p) % p
    return x % p


# ---------------- T1 ----------------
t0 = time.time()
tot = mism = 0
for d in range(1, 9):
    for lam in KP.partitions(d):
        codes = syt_codes_bruteforce(lam)
        assert len(codes) == KP.nsyt(lam), lam
        eng = KP.Engine()
        eng.add(lam, 'base', np.eye(len(codes), dtype=np.int64))
        polys = [lit.polytabloid(lit.syt_from_code(c, d), lam) for c in codes]
        words = lit.words_of_weight(lam)
        if d == 8 and len(words) > 6000:
            words = random.Random(1).sample(words, 6000)
        for w in words:
            got = eng.raw_word(lam, w)
            exp = np.array([e.get(tuple(w), 0) % p for e in polys])
            tot += 1
            if not np.array_equal(got, exp):
                mism += 1
            g2 = eng.phi_word(lam, w)   # K = I: phi = raw
            if not np.array_equal(g2, exp):
                mism += 1
out(test='T1_base_pairing_vs_literal_polytabloid', words=tot, mismatches=mism, t=round(time.time() - t0, 1))

# ---------------- T2 ----------------
def literal_tower(shapes_by_deg, Ks, kinds):
    xi = {}
    for d in sorted(shapes_by_deg):
        for lam in shapes_by_deg[d]:
            K = Ks[lam]
            if kinds[lam] == 'base':
                codes = syt_codes_bruteforce(lam)
                eta = [lit.polytabloid(lit.syt_from_code(c, d), lam) for c in codes]
            else:
                eta = []
                for a in KP.corners(lam):
                    nu = KP.child(lam, a)
                    for h in xi[nu]:
                        eta.append(lit.lift(h, nu, a))
            assert len(eta) == K.shape[0], (lam, len(eta), K.shape)
            vecs = []
            for k in range(K.shape[1]):
                v = {}
                for j in range(K.shape[0]):
                    if K[j, k]:
                        v = lit.add(v, eta[j], int(K[j, k]))
                vecs.append(v)
            xi[lam] = vecs
    return xi


t0 = time.time()
rng = random.Random(7)
tot = mism = hwfail = 0
for (d0, dtop) in [(4, 7), (5, 8), (3, 7)]:
    for trial in range(2):
        eng = KP.Engine()
        shapes_by_deg, Ks, kinds = {}, {}, {}
        for d in range(d0, dtop + 1):
            shapes_by_deg[d] = list(KP.partitions(d))
            for lam in shapes_by_deg[d]:
                if d == d0:
                    c = KP.nsyt(lam); kinds[lam] = 'base'
                else:
                    c = sum(Ks[KP.child(lam, a)].shape[1] for a in KP.corners(lam)); kinds[lam] = 'lift'
                dim = rng.randint(0, min(c, 3))
                K = np.array([[rng.choice([0, 1, -1, 2, rng.randrange(p)]) for _ in range(dim)] for _ in range(c)],
                             dtype=np.int64).reshape(c, dim)
                Ks[lam] = K
                eng.add(lam, kinds[lam], K % p)
        # the literal tower uses small integer K (signed) where possible; compare mod p
        xi = literal_tower(shapes_by_deg, Ks, kinds)
        for d in range(d0 + 1, dtop + 1):
            for lam in shapes_by_deg[d]:
                for v in xi[lam]:
                    if v and not lit.is_hw(v, len(lam)):
                        hwfail += 1
                words = lit.words_of_weight(lam)
                if len(words) > 1500:
                    words = rng.sample(words, 1500)
                for w in words:
                    got = eng.phi_word(lam, w)
                    exp = np.array([modp(v.get(tuple(w), 0)) for v in xi[lam]], dtype=np.int64)
                    tot += 1
                    if not np.array_equal(got, exp):
                        mism += 1
out(test='T2_lift_tower_vs_literal_forward_lift', words=tot, mismatches=mism, hw_failures=hwfail,
    t=round(time.time() - t0, 1))

# ---------------- T3 negative control ----------------
def lift_wrongD(h, nu, a, delta=1):
    nupad = list(nu) + [0] * 20
    u = {a: dict(h)}
    for b in range(a - 1, -1, -1):
        Db = (nupad[b] - b) - (nupad[a] - a) - 1 + delta
        acc = {}
        for c in range(b + 1, a + 1):
            acc = lit.add(acc, lit.E(c, b, u[c]))
        u[b] = lit.scale(acc, Fraction(-1, Db))
    v = {}
    for b in range(a + 1):
        for w, x in u[b].items():
            v[w + (b,)] = v.get(w + (b,), 0) + x
    return {k: x for k, x in v.items() if x}


cases = broken = 0
for lam in [(2, 1), (3, 2, 1), (2, 2, 1), (3, 1, 1), (2, 1, 1, 1)]:
    for a in KP.corners(lam):
        if a == 0:
            continue
        nu = KP.child(lam, a)
        for c in syt_codes_bruteforce(nu):
            h = lit.polytabloid(lit.syt_from_code(c, sum(nu)), nu)
            cases += 1
            if not lit.is_hw(lift_wrongD(h, nu, a), len(lam)):
                broken += 1
            assert lit.is_hw(lit.lift(h, nu, a), len(lam))
out(test='T3_negative_control_D_plus_1', cases=cases, not_hw=broken)

# ---------------- T2b: full bases (K = I) : engine vs literal, and rank of lifted vectors = f_lam ----------------
t0 = time.time()
tot = mism = rankbad = hwfail = 0
for (d0, dtop) in [(3, 6), (4, 7)]:
    eng = KP.Engine()
    sbd, Ks, kinds = {}, {}, {}
    for d in range(d0, dtop + 1):
        sbd[d] = list(KP.partitions(d))
        for lam in sbd[d]:
            c = KP.nsyt(lam) if d == d0 else sum(Ks[KP.child(lam, a)].shape[1] for a in KP.corners(lam))
            kinds[lam] = 'base' if d == d0 else 'lift'
            Ks[lam] = np.eye(c, dtype=np.int64)
            eng.add(lam, kinds[lam], Ks[lam])
    xi = literal_tower(sbd, Ks, kinds)
    for d in range(d0 + 1, dtop + 1):
        for lam in sbd[d]:
            words = lit.words_of_weight(lam)
            M = np.array([[modp(v.get(tuple(w), 0)) for v in xi[lam]] for w in words], dtype=np.int64)
            if KP.rank_mod_np(M) != KP.nsyt(lam):
                rankbad += 1
            for v in xi[lam]:
                if not lit.is_hw(v, len(lam)):
                    hwfail += 1
            sel = range(len(words)) if len(words) <= 800 else rng.sample(range(len(words)), 800)
            for i in sel:
                tot += 1
                if not np.array_equal(eng.phi_word(lam, words[i]), M[i]):
                    mism += 1
out(test='T2b_full_bases_vs_literal_and_branching_rank', words=tot, mismatches=mism, rank_ne_f=rankbad,
    hw_failures=hwfail, t=round(time.time() - t0, 1))
