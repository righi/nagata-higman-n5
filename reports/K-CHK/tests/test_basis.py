"""Self-tests of the polytabloid machinery against brute force (exact)."""
import sys, os, random, itertools
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from kchk.core import *
from kchk.rank import rank_numpy

P = 1000003
def check_shape(lam):
    d = sum(lam); lamc = conjugate(lam)
    codes = syt_codes(lam); idx = {c:k for k,c in enumerate(codes)}
    assert len(codes) == num_syt(lam)
    words = list(words_of_weight(lam)); widx = {w:k for k,w in enumerate(words)}
    vecs = [polytabloid_vector(c, lam) for c in codes]
    # 1. E_i kills e_T
    for v in vecs:
        for i in range(len(lam)-1):
            assert not E_op(v, i), (lam, 'E kills')
    # 2. independence: rank f
    rows = [{widx[w]:c for w,c in v.items()} for v in vecs]
    assert rank_numpy(rows, len(words), P) == len(codes)
    # 3. dim of the joint kernel of E_i on W_lam equals f  (rank of E-matrix)
    # build the matrix of (E_1..E_{l-1}) : W_lam -> sum W_{lam+alpha_i}; kernel dim = |W| - rank
    cols = {}
    erows = []  # rows indexed by target words, as columns over W_lam: use transpose trick
    tgt = {}
    ent = {}
    for k, w in enumerate(words):
        for i in range(len(lam)-1):
            for t, c in E_op({w:1}, i).items():
                key = (i, t)
                if key not in tgt: tgt[key] = len(tgt)
                ent.setdefault(tgt[key], {})
                ent[tgt[key]][k] = ent[tgt[key]].get(k, 0) + c
    rk = rank_numpy(list(ent.values()), len(words), P) if ent else 0
    assert len(words) - rk == len(codes), (lam, len(words), rk, len(codes))
    # 4. pair_word agrees with literal inner product <u, e_T>
    for u in words:
        fast = dict(pair_word(u, lam, lamc))
        for c, v in zip(codes, vecs):
            assert fast.get(c, 0) == v.get(u, 0), (lam, u, c)
    return len(codes), len(words)

if __name__ == '__main__':
    for d in range(1, 8):
        for lam in partitions(d):
            print('ok', lam, check_shape(lam))
    for lam in [(3,3,2),(4,2,2),(3,2,2,1),(2,2,2,2),(5,3),(4,4)]:
        print('ok', lam, check_shape(lam))
