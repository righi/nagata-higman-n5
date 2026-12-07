"""K-KLAUD adversarial synthetic towers for the klow evaluator.
Builds a synthetic tower on ALL partitions of degrees 8..14 (kinds: 'base8' = base at 8, lift above; or 'prod' = the
kinds of the real p65521 data, i.e. 34 base shapes at degree 14), with every K entry = p-1 ('max') or uniformly random
in [0,p) ('rand'), dims capped at CAP.  Evaluates random valid s_5 rows for target shapes (degree 15 via K = I as in
recon15.py, or degree <= 14) with the given .so (instrumented and/or sanitizer build) and, unless --noref, compares
with an independent pure-Python reference written here from the paper's formulas (Python ints, every value reduced
mod p only at the end of each formula; no fixed-width arithmetic anywhere).
usage: adv_test.py --so SO --p P --mode max|rand --kinds base8|prod --cap CAP --targets a,b,... --nrows N [--noref] --log LOG
"""
import argparse, ctypes, itertools, json, os, random, sys, time, resource, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import klowpy as KP

R2 = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(R2, 'K-LCHK', 'data', 'p65521')
NSITE = 24
ap = argparse.ArgumentParser()
ap.add_argument('--so', required=True); ap.add_argument('--p', type=int, required=True)
ap.add_argument('--mode', required=True); ap.add_argument('--kinds', default='base8')
ap.add_argument('--cap', type=int, default=8); ap.add_argument('--targets', required=True)
ap.add_argument('--nrows', type=int, default=2); ap.add_argument('--noref', action='store_true')
ap.add_argument('--seed', type=int, default=1); ap.add_argument('--log', required=True)
a = ap.parse_args()
p = a.p
rng = np.random.default_rng(a.seed)
prng = random.Random(a.seed)
lf = open(a.log, 'a')


def log(r):
    r['maxrss_mb'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    lf.write(json.dumps(r) + '\n'); lf.flush()


# ---------------- synthetic tower ----------------
prodkind = {}
if a.kinds == 'prod':
    Z = np.load(os.path.join(DATA, 'deg14.npz'), allow_pickle=False)
    for lam in KP.partitions(14):
        prodkind[lam] = str(Z[KP.lstr(lam) + '|kind'])
TOW = {}
eng = KP.Engine(p, so=a.so)
L = eng.lib
instr = hasattr(L, 'klow_instr_stats')
if instr:
    L.klow_instr_stats.argtypes = [ctypes.c_void_p]
for d in range(8, 15):
    for lam in KP.partitions(d):
        kind = 'base' if d == 8 else prodkind.get(lam, 'lift')
        if kind == 'base':
            c = KP.nsyt(lam)
        else:
            c = sum(TOW[KP.child(lam, x)][1].shape[1] for x in KP.corners(lam))
        dim = min(c, a.cap)
        K = np.full((c, dim), p - 1, dtype=np.int64) if a.mode == 'max' else rng.integers(0, p, size=(c, dim))
        TOW[lam] = (kind, K)
        eng.add(lam, kind, K)


def stats():
    if not instr:
        return None
    o = np.zeros(4 * NSITE, dtype=np.uint64); L.klow_instr_stats(o.ctypes.data)
    return dict(max=[int(x) for x in o[:NSITE]], wraps=int(o[NSITE:2 * NSITE].sum()), badop=int(o[3 * NSITE:].sum()))


# ---------------- independent Python reference ----------------
def syt_rowwords(lam):
    """all SYT of shape lam as row-of-entry tuples, sorted (lexicographic = base-16 code order)"""
    out = []
    def rec(filled, word):
        if len(word) == sum(lam):
            out.append(tuple(word)); return
        for i in range(len(lam)):
            if filled[i] < lam[i] and (i == 0 or filled[i - 1] > filled[i]):
                filled[i] += 1; word.append(i); rec(filled, word); word.pop(); filled[i] -= 1
    rec([0] * len(lam), [])
    return sorted(out)


SYTC = {}
def base_raw_ref(lam, u):
    if lam not in SYTC:
        cols = []
        for rw in syt_rowwords(lam):
            seen = [0] * len(lam); colpos = {}
            for pos, r in enumerate(rw):
                colpos.setdefault(seen[r], []).append((r, pos)); seen[r] += 1
            cols.append([[pos for r, pos in sorted(v)] for v in colpos.values()])
        SYTC[lam] = cols
    res = []
    for cl in SYTC[lam]:
        s = 1
        for col in cl:
            seq = [u[q] for q in col]
            if sorted(seq) != list(range(len(col))):
                s = 0; break
            inv = sum(1 for i in range(len(seq)) for j in range(i + 1, len(seq)) if seq[i] > seq[j])
            s = -s if inv % 2 else s
        res.append(s)
    return res


PHI = {}
def phi_ref(lam, u):
    key = (lam, tuple(u))
    if key in PHI:
        return PHI[key]
    kind, K = TOW[lam]
    raw = raw_ref(lam, list(u))
    v = [sum(raw[j] * int(K[j, t]) for j in range(len(raw))) % p for t in range(K.shape[1])]
    PHI[key] = v
    return v


def raw_ref(lam, w, Kchild=None):
    if TOW.get(lam, ('lift',))[0] == 'base' and len(w) == sum(lam) and sum(lam) <= 14:
        return [x % p for x in base_raw_ref(lam, w)]
    b, u = w[-1], w[:-1]
    out = []
    for a_ in KP.corners(lam):
        nu = KP.child(lam, a_)
        dimc = TOW[nu][1].shape[1]
        if a_ < b or dimc == 0:
            out += [0] * dimc; continue
        nup = list(nu) + [0] * (len(lam) - len(nu))
        memo = {}
        def chain(c, uu):
            k = (c, tuple(uu))
            if k in memo:
                return memo[k]
            if c == a_:
                r = phi_ref(nu, uu)
            else:
                Dv = (nup[c] - c) - (nup[a_] - a_) - 1
                acc = [0] * dimc
                for c2 in range(c + 1, a_ + 1):
                    for q in range(len(uu)):
                        if uu[q] == c2:
                            u2 = list(uu); u2[q] = c
                            for t, x in enumerate(chain(c2, u2)):
                                acc[t] += x
                inv = pow(Dv, p - 2, p)
                r = [(-x * inv) % p for x in acc]
            memo[k] = r
            return r
        out += chain(b, list(u))
    return out


def row_ref(lam, sp):
    d = sum(lam)
    w, cu = list(sp[:d]), [0] + list(sp[d:]) + [d]
    blocks = [w[cu[i]:cu[i + 1]] for i in range(5)]
    tot = None
    for perm in itertools.permutations(range(5)):
        word = [x for i in perm for x in blocks[i]]
        r = raw_ref(lam, word)
        tot = r if tot is None else [x + y for x, y in zip(tot, r)]
    return [x % p for x in tot]


def rand_spec(lam):
    d = sum(lam)
    w = [i for i, m in enumerate(lam) for _ in range(m)]
    prng.shuffle(w)
    cu = sorted(prng.sample(range(1, d), 4))
    return w + cu


log(dict(stage='built', so=a.so, p=p, mode=a.mode, kinds=a.kinds, cap=a.cap, seed=a.seed, stats_after_build=stats()))
for ls in a.targets.split(','):
    lam = tuple(int(x) for x in ls.split('-'))
    d = sum(lam)
    if instr:
        L.klow_instr_reset()
    t0 = time.time()
    if d == 15:
        Dl = sum(TOW[KP.child(lam, x)][1].shape[1] for x in KP.corners(lam))
        if lam not in TOW:
            eng.add(lam, 'lift', np.eye(Dl, dtype=np.int64), memo=False)
            TOW[lam] = ('lift', np.eye(Dl, dtype=np.int64))
    specs = np.array([rand_spec(lam) for _ in range(a.nrows)], dtype=np.int32)
    mine = eng.rows(lam, specs)
    rec = dict(target=ls, p=p, mode=a.mode, kinds=a.kinds, cap=a.cap, c=int(mine.shape[1]), rows=a.nrows,
               nonzero=int(np.count_nonzero(mine)), t_c=round(time.time() - t0, 2), instr=stats())
    if not a.noref:
        t1 = time.time()
        ref = np.array([row_ref(lam, [int(x) for x in sp]) for sp in specs], dtype=object)
        rec['ref_equal'] = bool((ref.astype(np.int64) == mine).all())
        rec['t_ref'] = round(time.time() - t1, 1)
    rec['err'] = int(L.klow_err()) if hasattr(L, 'klow_err') else None
    log(rec)
log(dict(stage='done'))
