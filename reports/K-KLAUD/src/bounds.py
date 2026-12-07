"""K-KLAUD: worst-case operand counts for the unreduced accumulators of klow_v1.c (production klow.so),
derived from the loop structure of the code (not from the paper's recurrence).

Fchain(s,k,c,u): if c == a: leaf (out[t] += coef*v[t]); else for c2 = c+1..a, for q with u[q]==c2: recurse on
u[q:=c].  So the number of leaves only depends on the letter counts of u:
    F(c, cnt) = sum_{c2=c+1}^{a} cnt[c2] * F(c2, cnt - e_{c2} + e_c),   F(a, cnt) = 1.
raw_eval calls Fchain(.., b, u = w[0:d-1]) once per corner a >= b, writing ONLY into block k (columns off[k]..).
Hence one raw-accumulator entry receives exactly F(b, cnt(w[0:d-1])) leaf terms, each coef*v with coef<p, v<p.
Also checks the closed form lam_a * prod_{c=b+1}^{a-1} (1+lam_c) (K-AUDIT's formula for lift.c) and D(c) in [1,14].
Also scans the real stored data for the parameters that enter the other bounds (c, f_mu, dim, D).
"""
import sys, os, json, functools
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import klowpy as KP

R2 = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(R2, 'K-LCHK', 'data', 'p65521')


def leaves(cnt, b, a):
    @functools.lru_cache(None)
    def F(c, cn):
        if c == a:
            return 1
        tot = 0
        for c2 in range(c + 1, a + 1):
            if cn[c2]:
                l = list(cn); l[c2] -= 1; l[c] += 1
                tot += cn[c2] * F(c2, tuple(l))
        return tot
    return F(b, tuple(cnt))


out = {}
Lmax = {}
arg = {}
closed_ok = True
Dmin, Dmax = 99, -99
for d in range(2, 16):
    best = 0
    for lam in KP.partitions(d):
        Lr = len(lam)
        corners = KP.corners(lam)
        for b in range(Lr):
            cnt = list(lam); cnt[b] -= 1           # u = w minus its last letter b
            if cnt[b] < 0:
                continue
            tot_raw = 0
            for a in corners:
                if a < b:
                    continue
                L = leaves(cnt, b, a)
                nu = KP.child(lam, a)
                nu = list(nu) + [0] * (Lr - len(nu))
                # closed form in terms of nu = lam - e_a with u of weight lam - e_b
                cf = 1 if b == a else lam[a] * np.prod([1 + lam[c] for c in range(b + 1, a)], dtype=object)
                # NOTE: counts of u: letter a has lam[a] copies (a != b)
                if L != cf:
                    closed_ok = False
                tot_raw += L
                if L > best:
                    best, arg[d] = L, (KP.lstr(lam), b, a)
                for c in range(a):
                    Dv = (nu[c] - c) - (nu[a] - a) - 1
                    Dmin, Dmax = min(Dmin, Dv), max(Dmax, Dv)
    Lmax[d] = best

p = 65521
P1 = (p - 1) ** 2
res = dict(Lmax_per_degree=Lmax, argmax=arg, closed_form_matches=closed_ok, D_range_all_partitions_le15=[Dmin, Dmax])
# real data parameters
cmax = fbase = dmax = 0
for d in range(8, 15):
    Z = np.load(os.path.join(DATA, f'deg{d}.npz'), allow_pickle=False)
    for lam in KP.partitions(d):
        k = KP.lstr(lam)
        K = Z[k + '|K']
        kind = str(Z[k + '|kind']) if (k + '|kind') in Z.files else 'base'
        c, dm = (K.shape if K.ndim == 2 else (0, 0))
        cmax, dmax = max(cmax, c), max(dmax, dm)
        if kind == 'base':
            fbase = max(fbase, c)
Dl = max(json.load(open(os.path.join(DATA, 'certs', f'cert_{KP.lstr(l)}.json')))['D'] for l in KP.partitions(15))
res.update(real_max_c_deg8_14=cmax, real_max_f_base=fbase, real_max_dim=dmax, real_max_D15=Dl)
L15 = Lmax[15]
B = {
    'chain acc (Fchain out+=coef*v), per entry: Lmax(15)*(p-1)^2': L15 * P1,
    'chain acc, guard-only bound 2^20*(p-1)^2': 2 ** 20 * P1,
    'Kmul acc (phi out+=raw*row): c*(p-1)^2, c<=2079 real': cmax * P1,
    'Kmul acc guard-only: 4096*(p-1)^2': 4096 * P1,
    'base raw acc (mode 0): <=1 leaf per column (code determines filling) -> < p; worst f*(p-1)': fbase * (p - 1),
    'base phi acc (mode 1): f_mu*(p-1), f<=2079 real': fbase * (p - 1),
    'base phi acc guard-only: 4096*(p-1)': 4096 * (p - 1),
    'rows tot: (p-1) + 120*(p-1)': 121 * (p - 1),
    'single products coef*v, raw*row, coef*negDinv, powmod: (p-1)^2': P1,
    'Fval acc (klow.c only): <= sum cnt <= 14 terms*(p-1)': 14 * (p - 1),
    'SYT code / pack key: < 16^15': 16 ** 15,
}
res['bounds'] = {k: [v, round(np.log2(float(v)), 3)] for k, v in B.items()}
res['all_below_2^63'] = all(v < 2 ** 63 for v in B.values())
res['chain_bound_below_2^45'] = L15 * P1 < 2 ** 45
print(json.dumps(res, indent=1, default=str))
