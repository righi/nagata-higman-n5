"""K-KLAUD: mechanically derive an overflow-instrumented copy of klow_v1.c (production source of klow.so) and of
klow.c (Fval variant, klow2.so).  Every unreduced add / multiply on a residue path is replaced by a checked
operation (__builtin_*_overflow) that also records the maximum result per site.  Each replacement is asserted to
match exactly the expected number of times, so the instrumented file differs from the original only at these sites
(plus appended export functions).  usage: make_instr.py SRC.c OUT.c
"""
import sys

src, out = sys.argv[1], sys.argv[2]
T = open(src).read()

HEADER = r'''
/* ===== K-KLAUD instrumentation (inserted) ===== */
#define NSITE 24
static unsigned long long IMAX[NSITE], IWRAP[NSITE], ICNT[NSITE], IBADOP[NSITE];
static inline uint64_t CA(uint64_t a, uint64_t b, int s) {
    uint64_t r; if (__builtin_add_overflow(a, b, &r)) IWRAP[s]++;
    ICNT[s]++; if (r > IMAX[s]) IMAX[s] = r; return r; }
static inline uint64_t CM(uint64_t a, uint64_t b, int s) {
    uint64_t r; if (__builtin_mul_overflow(a, b, &r)) IWRAP[s]++;
    ICNT[s]++; if (r > IMAX[s]) IMAX[s] = r; return r; }
/* checked multiply whose operands must both be reduced residues (< P); violations counted in IBADOP */
#define CMR(a, b, s) (((uint64_t)(a) >= P || (uint64_t)(b) >= P) ? (IBADOP[s]++, CM((a), (b), (s))) : CM((a), (b), (s)))
/* ===== end ===== */
'''

reps = [
    # (old, new, expected count)
    ('static u64 P = 0;\n', 'static u64 P = 0;\n' + HEADER, 1),
    ('while (e) { if (e & 1) r = r * a % P; a = a * a % P; e >>= 1; }',
     'while (e) { if (e & 1) r = CM(r, a, 10) % P; a = CM(a, a, 10) % P; e >>= 1; }', 1),
    ('for (int i = 0; i < d; i++) k = (k << 4) | (u64)w[i];',
     'for (int i = 0; i < d; i++) { if (k >> 60) IWRAP[13]++; if ((u64)w[i] >= 16) IBADOP[13]++; '
     'k = (k << 4) | (u64)w[i]; ICNT[13]++; if (k > IMAX[13]) IMAX[13] = k; }', 1),
    ('syt_rec(part, L, filled, k + 1, d, code * 16 + (u64)i);',
     'syt_rec(part, L, filled, k + 1, d, CA(CM(code, 16, 12), (u64)i, 12));', 1),
    ('if (inv * (u64)Dv % P != 1) return -10;', 'if (CM(inv, (u64)Dv, 10) % P != 1) return -10;', 1),
    ('for (int i = 0; i < b->d; i++) code = code * 16 + (u64)b->rowof[i];',
     'for (int i = 0; i < b->d; i++) code = CA(CM(code, 16, 12), (u64)b->rowof[i], 12);', 1),
    ('b->acc[col] += par ? P - 1 : 1;', 'b->acc[col] = CA(b->acc[col], par ? P - 1 : 1, 0);', 1),
    ('b->acc[k] += P - row[k];', 'b->acc[k] = CA(b->acc[k], (row[k] >= P ? (IBADOP[1]++, P - row[k]) : P - row[k]), 1);', 1),
    ('b->acc[k] += row[k];', 'b->acc[k] = CA(b->acc[k], (row[k] >= P ? (IBADOP[2]++, row[k]) : row[k]), 2);', 1),
    ('if (++leafcount > (1u << 20)) { err_flag = -31; return; }',
     'if (++leafcount > (1u << 20)) { err_flag = -31; return; }\n        if (leafcount > IMAX[11]) IMAX[11] = leafcount; ICNT[11]++;', 1),
    ('out[t] += coef * v[t];', 'out[t] = CA(out[t], CMR(coef, v[t], 3), 4);', 1),
    ('u64 nc = coef * s->negDinv[k][c] % P;', 'u64 nc = CMR(coef, s->negDinv[k][c], 5) % P;', 1),
    ('out[t] += raw[j] * row[t];', 'out[t] = CA(out[t], CMR(raw[j], row[t], 6), 7);', 1),
    ('tot[j] = (tot[j] + (u64)mult[t] * acc[j]) % P;',
     'tot[j] = CA(tot[j], CM((u64)mult[t], (acc[j] >= P ? (IBADOP[8]++, acc[j]) : acc[j]), 8), 9) % P;', 1),
]
# klow.c (Fval) only
if 'Fval' in T:
    reps += [
        ('for (int t = 0; t < ch->dim; t++) acc[t] += v[t];',
         'for (int t = 0; t < ch->dim; t++) acc[t] = CA(acc[t], (v[t] >= P ? (IBADOP[16]++, v[t]) : v[t]), 16);', 1),
        ('val[t] = (u32)((acc[t] % P) * nd % P);', 'val[t] = (u32)(CMR(acc[t] % P, nd, 17) % P);', 1),
        ('for (int t = 0; t < SH[s->child[k]].dim; t++) acc[s->off[k] + t] += v[t];',
         'for (int t = 0; t < SH[s->child[k]].dim; t++) acc[s->off[k] + t] = CA(acc[s->off[k] + t], v[t], 18);', 1),
    ]

for old, new, n in reps:
    k = T.count(old)
    assert k == n, (old, k)
    T = T.replace(old, new)

T += r'''
/* ===== K-KLAUD exports (appended) ===== */
void klow_instr_stats(unsigned long long *out) {   /* 4*NSITE: max, wraps, count, badop */
    for (int s = 0; s < NSITE; s++) { out[s] = IMAX[s]; out[NSITE + s] = IWRAP[s]; out[2 * NSITE + s] = ICNT[s]; out[3 * NSITE + s] = IBADOP[s]; }
}
void klow_instr_reset(void) { memset(IMAX, 0, sizeof IMAX); memset(IWRAP, 0, sizeof IWRAP); memset(ICNT, 0, sizeof ICNT); memset(IBADOP, 0, sizeof IBADOP); }
int klow_err(void) { return err_flag; }
long long klow_prime(void) { return (long long)P; }
int klow_shape_info(int sid, int *out) {   /* d, L, kind, c, dim, nsyt, ncorn */
    if (sid < 0 || sid >= NS) return -1;
    shape_t *s = &SH[sid];
    out[0] = s->d; out[1] = s->L; out[2] = s->kind; out[3] = s->c; out[4] = s->dim; out[5] = s->nsyt; out[6] = s->ncorn;
    return 0;
}
int klow_syt_codes(int sid, unsigned long long *out, int cap) {
    if (sid < 0 || sid >= NS || SH[sid].kind != 0) return -1;
    int n = SH[sid].nsyt < cap ? SH[sid].nsyt : cap;
    memcpy(out, SH[sid].codes, (size_t)n * sizeof(u64));
    return SH[sid].nsyt;
}
'''
open(out, 'w').write(T)
print('instrumented', src, '->', out, 'sites replaced:', len(reps))
