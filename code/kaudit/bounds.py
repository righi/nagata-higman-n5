"""K-AUDIT analytic worst-case bounds for the unreduced u64 accumulators of lift.c.
L(lam,b,a) = number of phi_rec leaves (c == a hits) for one Phi/psi_add call on a word of weight lam
with last letter b and corner a:  L = lam_a * prod_{c=b+1}^{a-1} (1 + lam_c)  (exact count, derived
from phi_c = sum_{c2>c} sum_{q:u_q=c2} phi_{c2}(u[q:=c]): substituting c2 -> c leaves the counts of
letters > c2 unchanged, so L(c) = sum_{c2>c} lam_{c2} L(c2), L(a) = 1)."""
import json, sys
sys.path.insert(0, 'src')
import indep_eval as IE
p = 65521; P2 = (p - 1) ** 2
out = {}
for d in range(9, 16):
    best = (0, None)
    for lam in IE.partitions(d):
        L = len(lam)
        cs = [a for a in range(L) if lam[a] > (lam[a+1] if a+1 < L else 0)]
        for a in cs:
            for b in range(a + 1):
                n = lam[a] if b < a else 1
                for c in range(b + 1, a):
                    n *= 1 + lam[c]
                if b == a: n = 1
                if n > best[0]: best = (n, (lam, b, a))
    out[d] = best
    print(d, best)
Lmax = out[15][0]
print('psi (memo Phi) accumulator, deg<=14: <= Lmax14*(p-1)^2 =', out[14][0] * P2, '< 2^64?', out[14][0] * P2 < 2**64)
print('top psi_add over 120 perms: <= 120*Lmax15*(p-1)^2 =', 120 * Lmax * P2, 'log2 =', (120 * Lmax * P2).bit_length(), '; 2^64 =', 2**64)
print('safe up to L <', 2**64 // (120 * P2))
