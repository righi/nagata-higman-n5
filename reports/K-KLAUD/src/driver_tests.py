"""K-KLAUD driver audit tests: the K-LOW eliminators (det_mod_np, det_mod_bigint from the byte-copy src/klowpy.py),
Sage GF(p) det, identity_block and the int64 C3 product, on adversarial matrices, at p = 65521 and 65519.
Every result is compared with an exact Python-integer reference (Fraction-free Gaussian elimination over GF(p) with
Python ints, written here)."""
import json, sys, os, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import klowpy as KP
from sage.all import matrix, GF

out = {'numpy': np.__version__}


def det_ref(M, p):
    A = [[int(x) % p for x in r] for r in M]
    n = len(A); det = 1
    for c in range(n):
        piv = next((r for r in range(c, n) if A[r][c]), None)
        if piv is None:
            return 0
        if piv != c:
            A[c], A[piv] = A[piv], A[c]; det = -det
        det = det * A[c][c] % p
        inv = pow(A[c][c], p - 2, p)
        for r in range(c + 1, n):
            if A[r][c]:
                f = A[r][c] * inv % p
                A[r] = [(x - f * y) % p for x, y in zip(A[r], A[c])]
    return det % p


rng = np.random.default_rng(3)
res = []
for p in (65521, 65519):
    cases = []
    for n in (1, 2, 3, 5, 17, 64, 120):
        cases.append(('rand', rng.integers(0, p, (n, n))))
        cases.append(('pm1_diag_rand', np.where(np.eye(n, dtype=bool), p - 1, rng.integers(0, p, (n, n)))))
        cases.append(('all_pm1', np.full((n, n), p - 1)))                         # rank 1: det 0 for n > 1
        M = rng.integers(0, p, (n, n)); M[-1] = (M[0] * 2) % p if n > 1 else 0
        cases.append(('dependent_rows', M))
        cases.append(('perm_pm1', (np.eye(n, dtype=np.int64)[rng.permutation(n)] * (p - 1))))
    cases.append(('rand_400', rng.integers(0, p, (400, 400))))
    for name, M in cases:
        r = det_ref(M, p)
        a = KP.det_mod_np(M, p)
        b = KP.det_mod_bigint(M, p) if M.shape[0] <= 120 else None
        s = int(matrix(GF(p), M.tolist()).det())
        res.append(dict(p=p, case=name, n=int(M.shape[0]), ref=r, np=int(a), bareiss=b, sage=s,
                        agree=(a == r == s and (b is None or b == r))))
out['det_cases'] = len(res)
out['det_all_agree'] = all(r['agree'] for r in res)
out['det_disagreements'] = [r for r in res if not r['agree']]
out['det_zero_cases_detected'] = sum(1 for r in res if r['ref'] == 0)
# empty minor: K-LOW uses det = 1 for len(wc) == 0 and never calls det_mod_np on it
out['bareiss_empty'] = KP.det_mod_bigint(np.zeros((0, 0), np.int64))
# C3 product: int64 matmul without intermediate reduction, worst case inner dim 4096 (guard) with entries p-1
for p in (65521, 65519):
    A = np.full((3, 4096), p - 1, dtype=np.int64); K = np.full((4096, 5), p - 1, dtype=np.int64)
    m64 = (A @ K) % p
    mobj = (A.astype(object) @ K.astype(object)) % p
    out[f'C3_int64_vs_bigint_p{p}'] = bool((m64.astype(object) == mobj).all())
    out[f'C3_max_partial_p{p}'] = int((A.astype(object) @ K.astype(object)).max())
# identity_block
I = np.vstack([np.eye(4, dtype=np.int64), np.full((3, 4), 7)])
out['identity_block_true'] = KP.identity_block(I[[4, 0, 5, 1, 2, 6, 3]])
out['identity_block_missing_col'] = KP.identity_block(np.vstack([np.eye(4, dtype=np.int64)[:3], np.full((2, 4), 1)]))
out['identity_block_scaled'] = KP.identity_block(np.eye(3, dtype=np.int64) * 2)
out['identity_block_empty'] = KP.identity_block(np.zeros((5, 0), np.int64))
# Engine.add silent coercion (documented defect D3): out-of-range / negative / float K are reduced, not rejected
coer = {}
for label, K in (('K=p', np.array([[65521]], dtype=np.int64)), ('K=-1', np.array([[-1]], dtype=np.int64)),
                 ('K=2.7(float)', np.array([[2.7]])), ('K=2^64-1(uint64)', np.array([[2 ** 64 - 1]], dtype=np.uint64))):
    v = np.ascontiguousarray(np.asarray(K, dtype=np.int64) % 65521, dtype=np.uint32)
    coer[label] = int(v[0, 0])
out['Engine_add_coercion_of_K'] = coer
# uint16 minor files (sage_det.py): lossless for p < 2^16
out['uint16_roundtrip_p-1'] = int(np.array([65520], dtype=np.int64).astype(np.uint16).astype(np.int64)[0])
print(json.dumps(out, indent=1))
