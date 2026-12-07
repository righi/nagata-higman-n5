/* K-LOW row evaluator, written from the mathematical specification only
 * (paper_src.tex Lemma "poly" (b), Definition "the lift", adjoint form; SUFFICIENCY.md section 1).
 * The author has NOT read K-LCHK lchk/lift.c.
 *
 * Objects.  A shape mu |- d (d <= 15) is either
 *   BASE: raw coordinates = standard polytabloids e_T, T in SYT(mu) sorted by code
 *         (code = row word of T, entry 1 most significant, base 16);
 *   LIFT: raw coordinates = v_a(xi^{nu}_j), a over ALL removable corners increasing (recomputed here),
 *         nu = mu - e_a, j over the basis of nu (columns of K_nu).
 * Basis of the shape: xi = eta * K  (K: c x dim, residues mod p).
 * Phi_mu(w)[k] = <w, xi_k>,  Raw_mu(w)[j] = <w, eta_j>.
 *
 * Pairing  <u, e_T> = prod over columns of T of sgn(pi_c) where (u at the column's entries, top to bottom) = pi_c,
 *          a permutation of 0..h_c-1; else 0.
 * Lift (adjoint, right append):  <w' x_b, v_a(h)> = phi_b(w') if b <= a, else 0, where
 *          phi_a(u) = <u,h>,  phi_c(u) = -D(c)^{-1} sum_{c2=c+1..a} sum_{q: u_q=c2} phi_{c2}(u[q:=c]),
 *          D(c) = (nu_c - c) - (nu_a - a) - 1,  nu = mu - e_a (0-indexed rows).
 * Relation spec (w, c1<c2<c3<c4): s_5(u_1..u_5) = sum over the 120 orders of the blocks (with multiplicity).
 *
 * Arithmetic: residues < p < 2^16 stored as uint32; products formed in uint64 (< 2^32); accumulators are
 * uint64: a chain accumulator receives at most 2^(d-2) <= 2^13 leaf terms < 2^32 (< 2^45); the K-multiplication
 * at most c <= 4096 terms < 2^32 (< 2^44); base accumulators at most f_mu terms < 2^16. Reduced at the end of each
 * raw/phi evaluation.
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

typedef uint64_t u64;
typedef uint32_t u32;

#define MAXSH 2048
#define MAXL 16
#define MAXD 16

static u64 P = 0;

typedef struct {
    u64 *keys;      /* packed word + 1 (0 = empty) */
    u32 **vals;
    u64 cap, n;
} memo_t;

typedef struct {
    int d, L, part[MAXL + 1];
    int kind;            /* 0 base, 1 lift */
    int c, dim;
    u32 *K;              /* c x dim row-major */
    /* base */
    int nsyt; u64 *codes; int conj[MAXD + 1]; int ncol;
    /* lift */
    int ncorn, corner[MAXL], child[MAXL], off[MAXL];
    u64 negDinv[MAXL][MAXL];
    int domemo;
    u32 *scratch;        /* value buffer for non-memoised shapes */
    memo_t memo;
    memo_t fmemo;        /* cache of chain values phi_c (c < a) for corner blocks of this shape */
} shape_t;

static shape_t SH[MAXSH];
static int NS = 0;
static u64 memo_bytes = 0;
static int err_flag = 0;
static u64 leafcount = 0;   /* leaves of the current raw evaluation (overflow guard) */
static int use_fmemo = 1;

/* ---------------- arena for memo values ---------------- */
typedef struct chunk { struct chunk *next; size_t used, size; unsigned char data[]; } chunk_t;
static chunk_t *arena = NULL;
static u32 *arena_alloc(size_t nwords) {
    size_t bytes = nwords * sizeof(u32);
    if (bytes == 0) bytes = 4;
    if (!arena || arena->used + bytes > arena->size) {
        size_t sz = (size_t)64 << 20;
        if (bytes > sz) sz = bytes;
        chunk_t *c = (chunk_t *)malloc(sizeof(chunk_t) + sz);
        if (!c) { err_flag = -100; return NULL; }
        c->next = arena; c->used = 0; c->size = sz; arena = c;
        memo_bytes += sz;
    }
    u32 *r = (u32 *)(arena->data + arena->used);
    arena->used += (bytes + 7) & ~(size_t)7;
    return r;
}

static u64 powmod(u64 a, u64 e) {
    u64 r = 1; a %= P;
    while (e) { if (e & 1) r = r * a % P; a = a * a % P; e >>= 1; }
    return r;
}

static u64 hmix(u64 x) {
    x += 0x9E3779B97F4A7C15ULL;
    x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ULL;
    x = (x ^ (x >> 27)) * 0x94D049BB133111EBULL;
    return x ^ (x >> 31);
}

static void memo_init(memo_t *m) {
    m->cap = 1024; m->n = 0;
    m->keys = (u64 *)calloc(m->cap, sizeof(u64));
    m->vals = (u32 **)calloc(m->cap, sizeof(u32 *));
    memo_bytes += m->cap * 16;
}
static void memo_free(memo_t *m) {
    if (m->keys) { memo_bytes -= m->cap * 16; free(m->keys); free(m->vals); }
    m->keys = NULL; m->vals = NULL; m->cap = m->n = 0;
}
static u32 *memo_get(memo_t *m, u64 key) {
    if (!m->keys) return NULL;
    u64 k = key + 1, i = hmix(key) & (m->cap - 1);
    while (m->keys[i]) { if (m->keys[i] == k) return m->vals[i]; i = (i + 1) & (m->cap - 1); }
    return NULL;
}
static void memo_put(memo_t *m, u64 key, u32 *v) {
    if (!m->keys) memo_init(m);
    if (2 * (m->n + 1) > m->cap) {
        u64 nc = m->cap * 2;
        u64 *nk = (u64 *)calloc(nc, sizeof(u64)); u32 **nv = (u32 **)calloc(nc, sizeof(u32 *));
        for (u64 i = 0; i < m->cap; i++) if (m->keys[i]) {
            u64 j = hmix(m->keys[i] - 1) & (nc - 1);
            while (nk[j]) j = (j + 1) & (nc - 1);
            nk[j] = m->keys[i]; nv[j] = m->vals[i];
        }
        memo_bytes += (nc - m->cap) * 16;
        free(m->keys); free(m->vals); m->keys = nk; m->vals = nv; m->cap = nc;
    }
    u64 k = key + 1, i = hmix(key) & (m->cap - 1);
    while (m->keys[i]) i = (i + 1) & (m->cap - 1);
    m->keys[i] = k; m->vals[i] = v; m->n++;
}

static u64 pack(const int *w, int d) {
    u64 k = 0;
    for (int i = 0; i < d; i++) k = (k << 4) | (u64)w[i];
    return k;
}

/* ---------------- SYT enumeration (own): fill entries 1..d into addable cells ---------------- */
static int syt_n; static u64 *syt_buf; static int syt_cap;
static void syt_rec(const int *part, int L, int *filled, int k, int d, u64 code) {
    if (k == d) {
        if (syt_n == syt_cap) { syt_cap = syt_cap ? 2 * syt_cap : 64; syt_buf = (u64 *)realloc(syt_buf, syt_cap * sizeof(u64)); }
        syt_buf[syt_n++] = code; return;
    }
    for (int i = 0; i < L; i++) {
        if (filled[i] < part[i] && (i == 0 || filled[i - 1] > filled[i])) {
            filled[i]++; syt_rec(part, L, filled, k + 1, d, code * 16 + (u64)i); filled[i]--;
        }
    }
}
static int cmp_u64(const void *a, const void *b) {
    u64 x = *(const u64 *)a, y = *(const u64 *)b; return x < y ? -1 : x > y;
}

static int find_shape(int L, const int *part) {
    for (int s = 0; s < NS; s++) {
        if (SH[s].L != L) continue;
        int ok = 1;
        for (int i = 0; i < L; i++) if (SH[s].part[i] != part[i]) { ok = 0; break; }
        if (ok) return s;
    }
    return -1;
}

int klow_init(long long p) {
    for (int s = 0; s < NS; s++) { memo_free(&SH[s].memo); memo_free(&SH[s].fmemo); free(SH[s].K); free(SH[s].codes); free(SH[s].scratch); }
    while (arena) { chunk_t *n = arena->next; free(arena); arena = n; }
    NS = 0; memo_bytes = 0; err_flag = 0; P = (u64)p;
    return 0;
}

/* returns shape id >= 0, or negative error code.
 * kind 0: c must equal |SYT(part)|; kind 1: c must equal sum of child dims over all removable corners. */
int klow_add_shape(int L, const int *part, int kind, int c, int dim, const u32 *K, int domemo) {
    if (NS >= MAXSH || L < 1 || L > MAXL) return -1;
    shape_t *s = &SH[NS];
    memset(s, 0, sizeof(*s));
    s->L = L; s->d = 0;
    for (int i = 0; i < L; i++) { s->part[i] = part[i]; s->d += part[i]; if (part[i] < 1) return -2; if (i && part[i] > part[i-1]) return -3; }
    if (s->d > 15) return -4;
    s->part[L] = 0;
    s->kind = kind; s->c = c; s->dim = dim; s->domemo = domemo;
    if (c < 0 || dim < 0 || c > 4096 || dim > c) return -13;
    if (find_shape(L, part) >= 0) return -5;
    if (kind == 0) {
        int filled[MAXL] = {0};
        syt_n = 0; syt_rec(s->part, L, filled, 0, s->d, 0);
        qsort(syt_buf, syt_n, sizeof(u64), cmp_u64);
        s->nsyt = syt_n; s->codes = (u64 *)malloc((syt_n ? syt_n : 1) * sizeof(u64));
        memcpy(s->codes, syt_buf, syt_n * sizeof(u64));
        if (c != syt_n) return -6;
        s->ncol = part[0];
        for (int j = 0; j < s->ncol; j++) { int h = 0; for (int i = 0; i < L; i++) if (part[i] > j) h++; s->conj[j] = h; }
    } else {
        int tot = 0; s->ncorn = 0;
        for (int a = 0; a < L; a++) {
            int nxt = (a + 1 < L) ? part[a + 1] : 0;
            if (part[a] > nxt) {
                int nu[MAXL + 1]; int nl = L;
                for (int i = 0; i < L; i++) nu[i] = part[i];
                nu[a]--; if (nu[nl - 1] == 0) nl--;
                for (int i = nl; i <= MAXL; i++) nu[i] = 0;
                int ch = find_shape(nl, nu);
                if (ch < 0) return -7;
                if (SH[ch].d != s->d - 1) return -8;
                int k = s->ncorn++;
                s->corner[k] = a; s->child[k] = ch; s->off[k] = tot; tot += SH[ch].dim;
                for (int cc = 0; cc < a; cc++) {
                    long Dv = (long)(nu[cc] - cc) - (long)(nu[a] - a) - 1;
                    if (Dv < 1 || Dv > 14) return -9;
                    u64 inv = powmod((u64)Dv, P - 2);
                    if (inv * (u64)Dv % P != 1) return -10;
                    s->negDinv[k][cc] = (P - inv) % P;
                }
            }
        }
        if (tot != c) return -11;
    }
    size_t n = (size_t)c * dim;
    s->K = (u32 *)malloc((n ? n : 1) * sizeof(u32));
    for (size_t i = 0; i < n; i++) { if (K[i] >= P) return -12; s->K[i] = K[i]; }
    return NS++;
}

/* ---------------- base pairing: DFS over positions, choose the column of each position ---------------- */
typedef struct { const shape_t *s; const int *u; int d; int height[MAXD]; u32 colmask[MAXD]; int rowof[MAXD];
                 u64 *acc; int mode; /* 0: raw (acc len c), 1: phi (acc len dim) */ } bctx_t;

static long find_code(const shape_t *s, u64 code) {
    long lo = 0, hi = s->nsyt - 1;
    while (lo <= hi) { long m = (lo + hi) / 2; if (s->codes[m] == code) return m; if (s->codes[m] < code) lo = m + 1; else hi = m - 1; }
    return -1;
}

static void base_rec(bctx_t *b, int q, int par) {
    const shape_t *s = b->s;
    if (q == b->d) {
        u64 code = 0;
        for (int i = 0; i < b->d; i++) code = code * 16 + (u64)b->rowof[i];
        long col = find_code(s, code);
        if (col < 0) { err_flag = -20; return; }
        if (b->mode == 0) {
            b->acc[col] += par ? P - 1 : 1;                 /* <= f_mu terms < 2^16 each */
        } else {
            const u32 *row = s->K + (size_t)col * s->dim;
            if (par) for (int k = 0; k < s->dim; k++) b->acc[k] += P - row[k];
            else     for (int k = 0; k < s->dim; k++) b->acc[k] += row[k];
        }
        return;
    }
    int x = b->u[q];
    for (int j = 0; j < s->ncol; j++) {
        int r = b->height[j];
        if (r >= s->conj[j]) continue;                 /* column full */
        if (j > 0 && b->height[j - 1] <= r) continue;   /* left neighbour (r, j-1) not yet filled */
        if (x >= s->conj[j]) continue;                  /* letter must be < column height */
        if (b->colmask[j] >> x & 1u) continue;          /* letter already in this column */
        /* new letter goes below the existing ones: inversions = number of existing letters > x */
        int inv = __builtin_popcount(b->colmask[j] >> (x + 1));
        b->height[j]++; b->colmask[j] |= 1u << x; b->rowof[q] = r;
        base_rec(b, q + 1, par ^ (inv & 1));
        b->height[j]--; b->colmask[j] &= ~(1u << x);
    }
}

static void base_eval(const shape_t *s, const int *u, u64 *acc, int mode) {
    bctx_t b; memset(&b, 0, sizeof(b));
    b.s = s; b.u = u; b.d = s->d; b.acc = acc; b.mode = mode;
    for (int i = 0; i < s->d; i++) if (u[i] < 0 || u[i] >= s->L) return;   /* pairing 0 */
    base_rec(&b, 0, 0);
}

static const u32 *phi(int sid, int *w);

/* out (len dim of child) += coef * phi_c(u) for the chain of corner block k of shape s */
static void Fchain(const shape_t *s, int k, int c, int *u, int n, u64 coef, u64 *out) {
    int a = s->corner[k];
    if (c == a) {
        const shape_t *ch = &SH[s->child[k]];
        const u32 *v = phi(s->child[k], u);
        if (!v) return;
        if (++leafcount > (1u << 20)) { err_flag = -31; return; }   /* keeps accumulators < 2^52 */
        for (int t = 0; t < ch->dim; t++) out[t] += coef * v[t];   /* term < 2^32; <= 2^13 leaves per entry */
        return;
    }
    u64 nc = coef * s->negDinv[k][c] % P;
    for (int c2 = c + 1; c2 <= a; c2++)
        for (int q = 0; q < n; q++)
            if (u[q] == c2) { u[q] = c; Fchain(s, k, c2, u, n, nc, out); u[q] = c2; }
}

/* memoised chain value: returns phi_c(u) (len dim of child k) for corner block k of shape s; c <= a.
 * Cache only: the value is a function of (s, k, c, u). */
static const u32 *Fval(shape_t *s, int k, int c, int *u, int n) {
    int a = s->corner[k];
    const shape_t *ch = &SH[s->child[k]];
    if (c == a) return phi(s->child[k], u);
    u64 key = (pack(u, n) << 8) | ((u64)c << 4) | (u64)k;
    const u32 *hit = memo_get(&s->fmemo, key);
    if (hit) return hit;
    u64 acc[4096];
    memset(acc, 0, ch->dim * sizeof(u64));
    u64 nterm = 0;
    for (int c2 = c + 1; c2 <= a; c2++)
        for (int q = 0; q < n; q++)
            if (u[q] == c2) {
                u[q] = c;
                const u32 *v = Fval(s, k, c2, u, n);
                u[q] = c2;
                if (!v) return NULL;
                for (int t = 0; t < ch->dim; t++) acc[t] += v[t];   /* <= n terms < 2^16 */
                nterm++;
            }
    if (nterm > 4096) { err_flag = -32; return NULL; }
    u32 *val = arena_alloc(ch->dim);
    if (!val) return NULL;
    u64 nd = s->negDinv[k][c];
    for (int t = 0; t < ch->dim; t++) val[t] = (u32)((acc[t] % P) * nd % P);
    memo_put(&s->fmemo, key, val);
    return val;
}

/* raw coordinates (len c) of word w for shape sid; acc must be zeroed, values reduced */
static void raw_eval(int sid, int *w, u64 *acc) {
    shape_t *s = &SH[sid];
    if (s->kind == 0) { base_eval(s, w, acc, 0); for (int j = 0; j < s->c; j++) acc[j] %= P; return; }
    int d = s->d, b = w[d - 1];
    if (b < 0 || b >= s->L) return;
    u64 saved = leafcount; leafcount = 0;
    for (int k = 0; k < s->ncorn; k++) {
        if (s->corner[k] < b) continue;
        if (SH[s->child[k]].dim == 0) continue;
        int u[MAXD]; memcpy(u, w, (d - 1) * sizeof(int));
        if (use_fmemo) {
            const u32 *v = Fval(s, k, b, u, d - 1);
            if (!v) return;
            for (int t = 0; t < SH[s->child[k]].dim; t++) acc[s->off[k] + t] += v[t];
        } else
            Fchain(s, k, b, u, d - 1, 1, acc + s->off[k]);
    }
    for (int j = 0; j < s->c; j++) acc[j] %= P;
    leafcount = saved;
}

static const u32 *phi(int sid, int *w) {
    shape_t *s = &SH[sid];
    u64 key = pack(w, s->d);
    const u32 *hit = memo_get(&s->memo, key);
    if (hit) return hit;
    u64 out[4096];
    if (s->dim > 4096) { err_flag = -30; return NULL; }
    memset(out, 0, s->dim * sizeof(u64));
    if (s->kind == 0) {
        base_eval(s, w, out, 1);
        for (int t = 0; t < s->dim; t++) out[t] %= P;
    } else {
        u64 *raw = (u64 *)calloc(s->c ? s->c : 1, sizeof(u64));
        raw_eval(sid, w, raw);
        for (int j = 0; j < s->c; j++) {
            if (!raw[j]) continue;
            const u32 *row = s->K + (size_t)j * s->dim;
            for (int t = 0; t < s->dim; t++) out[t] += raw[j] * row[t];   /* <= c <= 4096 terms < 2^32 */
        }
        free(raw);
        for (int t = 0; t < s->dim; t++) out[t] %= P;
    }
    u32 *v;
    if (s->domemo) v = arena_alloc(s->dim);
    else { if (!s->scratch) s->scratch = (u32 *)malloc((s->dim ? s->dim : 1) * sizeof(u32)); v = s->scratch; }
    if (!v) return NULL;
    for (int t = 0; t < s->dim; t++) v[t] = (u32)out[t];
    if (s->domemo) memo_put(&s->memo, key, v);
    return v;
}

/* ---------------- relation rows ---------------- */
static int PERM[120][5]; static int nperm = 0;
static void gen_perms(void) {
    if (nperm) return;
    for (int a = 0; a < 5; a++) for (int b = 0; b < 5; b++) for (int c = 0; c < 5; c++)
    for (int d = 0; d < 5; d++) for (int e = 0; e < 5; e++) {
        int m = (1 << a) | (1 << b) | (1 << c) | (1 << d) | (1 << e);
        if (m != 31) continue;
        PERM[nperm][0] = a; PERM[nperm][1] = b; PERM[nperm][2] = c; PERM[nperm][3] = d; PERM[nperm][4] = e; nperm++;
    }
}

/* specs: nspec x (d+4) int32; out: nspec x c uint32 (raw coordinates). Returns 0 or error.
 * The 120 block orders are expanded; equal words are evaluated once and weighted by their multiplicity. */
int klow_rows(int sid, int nspec, const int *specs, u32 *out) {
    gen_perms();
    if (nperm != 120) return -40;
    shape_t *s = &SH[sid];
    int d = s->d, c = s->c;
    u64 *acc = (u64 *)malloc((c ? c : 1) * sizeof(u64));
    u64 *tot = (u64 *)malloc((c ? c : 1) * sizeof(u64));
    for (int i = 0; i < nspec; i++) {
        const int *sp = specs + (size_t)i * (d + 4);
        int bnd[6] = {0, sp[d], sp[d + 1], sp[d + 2], sp[d + 3], d};
        for (int t = 0; t < 5; t++) if (bnd[t + 1] <= bnd[t]) { free(acc); free(tot); return -41; }
        int cnt[MAXL] = {0};
        for (int q = 0; q < d; q++) { if (sp[q] < 0 || sp[q] >= s->L) { free(acc); free(tot); return -42; } cnt[sp[q]]++; }
        for (int t = 0; t < s->L; t++) if (cnt[t] != s->part[t]) { free(acc); free(tot); return -43; }
        u64 keys[120]; int mult[120]; int nw = 0; int words[120][MAXD];
        for (int pi = 0; pi < 120; pi++) {
            int w[MAXD], n = 0;
            for (int t = 0; t < 5; t++) { int blk = PERM[pi][t]; for (int q = bnd[blk]; q < bnd[blk + 1]; q++) w[n++] = sp[q]; }
            u64 key = pack(w, d);
            int f = -1;
            for (int t = 0; t < nw; t++) if (keys[t] == key) { f = t; break; }
            if (f >= 0) mult[f]++;
            else { keys[nw] = key; mult[nw] = 1; memcpy(words[nw], w, d * sizeof(int)); nw++; }
        }
        int sm = 0; for (int t = 0; t < nw; t++) sm += mult[t];
        if (sm != 120) { free(acc); free(tot); return -44; }
        memset(tot, 0, c * sizeof(u64));
        for (int t = 0; t < nw; t++) {
            memset(acc, 0, c * sizeof(u64));
            raw_eval(sid, words[t], acc);
            for (int j = 0; j < c; j++) tot[j] = (tot[j] + (u64)mult[t] * acc[j]) % P;
        }
        for (int j = 0; j < c; j++) out[(size_t)i * c + j] = (u32)tot[j];
        if (err_flag) { free(acc); free(tot); return err_flag; }
    }
    free(acc); free(tot);
    return 0;
}

int klow_raw_word(int sid, const int *w, u32 *out) {
    shape_t *s = &SH[sid];
    u64 *acc = (u64 *)calloc(s->c ? s->c : 1, sizeof(u64));
    int ww[MAXD]; memcpy(ww, w, s->d * sizeof(int));
    raw_eval(sid, ww, acc);
    for (int j = 0; j < s->c; j++) out[j] = (u32)acc[j];
    free(acc);
    return err_flag;
}

int klow_phi_word(int sid, const int *w, u32 *out) {
    shape_t *s = &SH[sid];
    int ww[MAXD]; memcpy(ww, w, s->d * sizeof(int));
    const u32 *v = phi(sid, ww);
    if (!v) return err_flag ? err_flag : -50;
    memcpy(out, v, s->dim * sizeof(u32));
    return err_flag;
}

int klow_corners(int sid, int *out) {   /* returns ncorn; out = corner rows, then child ids */
    shape_t *s = &SH[sid];
    for (int k = 0; k < s->ncorn; k++) { out[k] = s->corner[k]; out[MAXL + k] = s->child[k]; }
    return s->ncorn;
}

long long klow_memo_bytes(void) { return (long long)memo_bytes; }

void klow_set_fmemo(int on) { use_fmemo = on; }

void klow_clear(void) {
    for (int s = 0; s < NS; s++) { memo_free(&SH[s].memo); memo_free(&SH[s].fmemo); }
    while (arena) { chunk_t *n = arena->next; free(arena); arena = n; }
    memo_bytes = 0;
}
