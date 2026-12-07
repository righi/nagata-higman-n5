"""K-LOW: degree-8 base level from scratch with LITERAL vectors (no DFS pairing, no C):
for every nu |- 8: build e_T literally for all SYT (sorted by code, SYT found as ballot row words), build every
stored relation s_5 literally, A[r,T] = <s_5, e_T>; check A_all K = 0, identity block, witness minor det != 0
(Bareiss big-int), and compare every row with the C evaluator."""
import sys, os, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import klowpy as KP
import lit
from selftest_util import syt_codes_bruteforce

ddir, logf = sys.argv[1], sys.argv[2]
p = KP.P
lf = open(logf, 'w')
eng = KP.Engine()
data = KP.load_tower(eng, ddir, top=8)
tot_rows = tot_mism = 0
allok = True
for nu in KP.partitions(8):
    t0 = time.time()
    D = data[nu]
    K = D['K'] % p
    codes = syt_codes_bruteforce(nu)
    polys = [lit.polytabloid(lit.syt_from_code(c, 8), nu) for c in codes]
    S = D['specs']
    A = np.array([[lit.dot(lit.s5(sp, 8), e) % p for e in polys] for sp in S], dtype=np.int64).reshape(len(S), len(codes))
    Ac = eng.rows(nu, S)
    mism = int(np.count_nonzero(A != Ac))
    viol = int(np.count_nonzero((A @ K) % p)) if K.size else 0
    wr = [int(x) for x in D['wit_rows']]; wc = [int(x) for x in D['wit_cols']]
    det = KP.det_mod_bigint(A[np.ix_(wr, wc)]) if wr else 1
    ok = (mism == 0 and viol == 0 and KP.identity_block(K) and det != 0 and len(wr) == len(codes) - K.shape[1]
          and K.shape[0] == len(codes))
    allok &= ok
    tot_rows += len(S); tot_mism += mism
    lf.write(json.dumps(dict(lam=KP.lstr(nu), f=len(codes), dim=K.shape[1], rows_all=len(S), engine_mismatch=mism,
                             viol_all_rows=viol, det_witness=det, ok=ok, t=round(time.time() - t0, 2))) + '\n')
lf.write(json.dumps(dict(stage='done', shapes=22, rows=tot_rows, engine_mismatch=tot_mism, all_ok=allok)) + '\n')
