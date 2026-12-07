/* K-LCHK lift engine.  Written independently from the mathematics in
 * DERIVATION-L.md (no production code consulted).
 *
 * Objects
 *   shape s : partition (padded with zeros), degree d.
 *   kind BASE : vectors h_k = sum_T C[T,k] e_T  (C == NULL  => identity, dim = f)
 *   kind LIFT : vectors x_j = sum_{(a,k)} G[(a,k),j] v_a(y_{a,k}),
 *               y_{a,k} = basis vector k of child shape s - e_a  (G == NULL => identity, dim = D)
 *   Phi_s(w) in F_p^dim : (<w, basis_j>)_j   for a word w of weight s.
 *
 * Lift functional (recursion form).  For corner a, child nu = s - e_a, h of weight nu:
 *   v_a(h) = sum_{b<=a} u_b (x) x_b,  u_a = h,  D(b) u_b = - sum_{c=b+1..a} E_{cb} u_c
 *   D(b) = (nu_b - b) - (nu_a - a) - 1 .
 *   <w' x_b, v_a(h)> = phi_b(w'),  phi_a(u) = <u,h>,
 *   phi_c(u) = -D(c)^{-1} sum_{c'=c+1..a} sum_{q: u_q=c'} phi_{c'}(u[q:=c])
 *   (E_{c'c} changes a letter c into c'; its adjoint changes c' into c).
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

typedef uint32_t u32; typedef uint64_t u64;

static u32 P = 65521;
#define MAXS 4096
#define MAXL 16

typedef struct { u64 *keys; u32 **vals; u64 cap, n; } Memo;

typedef struct {
  int deg, len, kind, dim;
  int part[MAXL];          /* padded with zeros */
  int conj[MAXL+1];
  /* base */
  int f; u64 *codes; u32 *C;
  /* lift */
  int ncor; int cor[MAXL]; int child[MAXL]; int off[MAXL]; int D; u32 *G;
  int dinv[MAXL][MAXL];    /* dinv[t][c] = -D(c)^{-1} mod p for corner index t */
  Memo memo; int use_memo;
} Shape;

static Shape S[MAXS];
static int NS = 0;

/* chunked arena */
static u32 **chunks = NULL; static int nchunks = 0, capchunks = 0; static u64 chunkpos = 0;
#define CHUNK (1u<<22)
static u64 arena_words = 0;
static u32 *arena_alloc(int n) {
  if (nchunks == 0 || chunkpos + (u64)n > CHUNK) {
    if (nchunks == capchunks) { capchunks = capchunks ? 2*capchunks : 64; chunks = realloc(chunks, capchunks*sizeof(u32*)); }
    chunks[nchunks++] = malloc(sizeof(u32) * (u64)(n > (int)CHUNK ? n : CHUNK));
    chunkpos = 0;
  }
  u32 *r = chunks[nchunks-1] + chunkpos; chunkpos += n; arena_words += n; return r;
}
void lchk_memo_clear(void) {
  for (int i = 0; i < nchunks; i++) free(chunks[i]);
  free(chunks); chunks = NULL; nchunks = capchunks = 0; chunkpos = 0; arena_words = 0;
  for (int s = 0; s < NS; s++) { free(S[s].memo.keys); free(S[s].memo.vals); memset(&S[s].memo, 0, sizeof(Memo)); }
}
u64 lchk_arena_words(void) { return arena_words; }

static inline u64 hmix(u64 x) { x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; x ^= x >> 33; return x; }
static u32 *memo_get(Memo *m, u64 key) {
  if (!m->cap) return NULL;
  u64 i = hmix(key) & (m->cap - 1);
  while (m->vals[i]) { if (m->keys[i] == key) return m->vals[i]; i = (i + 1) & (m->cap - 1); }
  return NULL;
}
static void memo_put(Memo *m, u64 key, u32 *v) {
  if (2*(m->n + 1) > m->cap) {
    u64 nc = m->cap ? 2*m->cap : 1024; u64 *nk = calloc(nc, 8); u32 **nv = calloc(nc, sizeof(u32*));
    for (u64 i = 0; i < m->cap; i++) if (m->vals[i]) { u64 j = hmix(m->keys[i]) & (nc-1); while (nv[j]) j = (j+1)&(nc-1); nk[j] = m->keys[i]; nv[j] = m->vals[i]; }
    free(m->keys); free(m->vals); m->keys = nk; m->vals = nv; m->cap = nc;
  }
  u64 i = hmix(key) & (m->cap - 1);
  while (m->vals[i]) i = (i + 1) & (m->cap - 1);
  m->keys[i] = key; m->vals[i] = v; m->n++;
}

static u32 powmod(u32 a, u32 e) { u64 r = 1, b = a % P; while (e) { if (e & 1) r = r*b % P; b = b*b % P; e >>= 1; } return (u32)r; }
static u32 invmod(u32 a) { return powmod(a, P - 2); }

void lchk_set_prime(u32 p) { P = p; }
void lchk_reset(void) { lchk_memo_clear(); NS = 0; }

static void setpart(Shape *sh, const int *part, int len) {
  memset(sh->part, 0, sizeof sh->part); sh->len = 0; sh->deg = 0;
  for (int i = 0; i < len; i++) { sh->part[i] = part[i]; if (part[i] > 0) { sh->len = i+1; sh->deg += part[i]; } }
  memset(sh->conj, 0, sizeof sh->conj);
  for (int j = 0; j < (sh->len ? sh->part[0] : 0); j++) { int c = 0; for (int i = 0; i < sh->len; i++) if (sh->part[i] > j) c++; sh->conj[j] = c; }
}

/* BASE shape. codes: sorted SYT row-word codes (base 16), C: f x dim row-major (NULL => identity). */
int lchk_add_base(const int *part, int len, int f, const u64 *codes, int dim, const u32 *C) {
  Shape *sh = &S[NS]; memset(sh, 0, sizeof *sh); setpart(sh, part, len);
  sh->kind = 0; sh->f = f; sh->codes = malloc(8*(u64)f); memcpy(sh->codes, codes, 8*(u64)f);
  for (int i = 1; i < f; i++) if (codes[i] <= codes[i-1]) return -1;
  if (C) { sh->C = malloc(4*(u64)f*dim); memcpy(sh->C, C, 4*(u64)f*dim); sh->dim = dim; sh->use_memo = 1; }
  else { sh->C = NULL; sh->dim = f; sh->use_memo = 0; }
  return NS++;
}

/* LIFT shape: corners (0-indexed rows a with part[a] > part[a+1]); child ids per corner.
   mask: corners to include (bit t of the corner list; for the adversarial "drop corner" control).
   G: D x dim row-major (NULL => identity). noproj: if 1, drop lowering terms (adversarial). */
static int NOPROJ = 0;
void lchk_set_noproj(int v) { NOPROJ = v; }
int lchk_add_lift(const int *part, int len, int ncor, const int *cor, const int *child, int dim, const u32 *G) {
  Shape *sh = &S[NS]; memset(sh, 0, sizeof *sh); setpart(sh, part, len);
  sh->kind = 1; sh->ncor = ncor; sh->D = 0;
  for (int t = 0; t < ncor; t++) {
    int a = cor[t], c = child[t];
    sh->cor[t] = a; sh->child[t] = c; sh->off[t] = sh->D; sh->D += S[c].dim;
    /* consistency: child partition = part - e_a */
    for (int i = 0; i < MAXL; i++) { int want = sh->part[i] - (i == a); if (S[c].part[i] != want) return -2; }
    if (!(sh->part[a] > sh->part[a+1])) return -3;
    for (int cc = 0; cc < a; cc++) {
      int Dv = (S[c].part[cc] - cc) - (S[c].part[a] - a) - 1;
      if (Dv <= 0 || (u32)Dv >= P) return -4;
      sh->dinv[t][cc] = (int)((P - invmod((u32)Dv)) % P);
    }
  }
  if (G) { sh->dim = dim; sh->G = malloc(4*(u64)sh->D*dim); memcpy(sh->G, G, 4*(u64)sh->D*dim); sh->use_memo = 1; }
  else { sh->dim = sh->D; sh->G = NULL; sh->use_memo = 0; } /* top/temporary shapes: no memo (rows use distinct words) */
  return NS++;
}
int lchk_dim(int s) { return S[s].dim; }
int lchk_D(int s) { return S[s].D; }

/* ---------------- base pairing DFS:  <u, e_T> for all T ---------------- */
typedef struct { const Shape *sh; const int *u; int d; int rowlen[MAXL]; u32 colmask[MAXL]; u32 *acc; int dense; long nleaf; } DFS;

static inline int popc(u32 x) { return __builtin_popcount(x); }
static int code_index(const Shape *sh, u64 code) {
  int lo = 0, hi = sh->f - 1;
  while (lo <= hi) { int m = (lo + hi) >> 1; if (sh->codes[m] == code) return m; if (sh->codes[m] < code) lo = m+1; else hi = m-1; }
  return -1;
}
static int dfs_err = 0;
static void dfs(DFS *z, int pos, u64 code, int par, u32 coef) {
  if (pos == z->d) {
    int k = code_index(z->sh, code);
    if (k < 0) { dfs_err = 1; return; }
    z->nleaf++;
    u32 c = par ? (P - coef) % P : coef;
    if (z->dense) { z->acc[k] = (u32)(((u64)z->acc[k] + c) % P); }
    else {
      const u32 *row = z->sh->C + (u64)k * z->sh->dim; int dim = z->sh->dim;
      for (int j = 0; j < dim; j++) z->acc[j] = (u32)((z->acc[j] + (u64)c * row[j]) % P);
    }
    return;
  }
  int a = z->u[pos]; u32 bit = 1u << a; const Shape *sh = z->sh;
  for (int i = 0; i < sh->len; i++) {
    int j = z->rowlen[i];
    if (j < sh->part[i] && (i == 0 || z->rowlen[i-1] > j)) {
      if (a < sh->conj[j] && !(z->colmask[j] & bit)) {
        int inv = popc(z->colmask[j] >> (a + 1)) & 1;
        z->colmask[j] |= bit; z->rowlen[i]++;
        dfs(z, pos + 1, code * 16 + i, par ^ inv, coef);
        z->rowlen[i]--; z->colmask[j] &= ~bit;
      }
    }
  }
}
static void base_pair(const Shape *sh, const int *u, u32 coef, u32 *acc, int dense) {
  DFS z; memset(&z, 0, sizeof z); z.sh = sh; z.u = u; z.d = sh->deg; z.acc = acc; z.dense = dense;
  for (int i = 0; i < sh->deg; i++) if (u[i] >= sh->len) return; /* letter outside shape: pairing 0 */
  dfs(&z, 0, 0, 0, coef);
}

/* ---------------- Phi ---------------- */
static u64 packw(const int *w, int d) { u64 k = 0; for (int i = 0; i < d; i++) k |= (u64)w[i] << (4*i); return k; }
static u32 *Phi(int s, const int *w);
static u32 *TMP_ZERO = NULL;

/* acc (child dim) += coef * phi^{a}_c(u) */
static void phi_rec(int s, int t, int c, int *u, int d, u32 coef, u64 *acc) {
  Shape *sh = &S[s]; int a = sh->cor[t]; int ch = sh->child[t];
  if (c == a) {
    u32 *v = Phi(ch, u); if (!v) return; int dim = S[ch].dim; u64 cf = coef;
    for (int j = 0; j < dim; j++) acc[j] += cf * v[j];   /* < 2^32 per term; reduced by caller */
    return;
  }
  if (NOPROJ) return;
  u32 nc = (u32)(((u64)coef * (u32)sh->dinv[t][c]) % P);
  for (int c2 = c + 1; c2 <= a; c2++)
    for (int q = 0; q < d; q++) if (u[q] == c2) { u[q] = c; phi_rec(s, t, c2, u, d, nc, acc); u[q] = c2; }
}

static u32 *Phi(int s, const int *w) {
  Shape *sh = &S[s]; int d = sh->deg; u64 key = packw(w, d);
  if (sh->use_memo) { u32 *v = memo_get(&sh->memo, key); if (v) return v; }
  u32 *out = arena_alloc(sh->dim); memset(out, 0, 4*(u64)sh->dim);
  if (sh->kind == 0) {
    base_pair(sh, w, 1, out, sh->C == NULL);
  } else {
    int b = w[d-1]; int u[MAXL+1];
    u64 *psi = calloc(sh->D + 1, 8);
    for (int t = 0; t < sh->ncor; t++) {
      if (sh->cor[t] < b) continue;
      memcpy(u, w, sizeof(int)*(d-1));
      phi_rec(s, t, b, u, d-1, 1, psi + sh->off[t]);
    }
    for (int k = 0; k < sh->D; k++) psi[k] %= P;
    if (sh->G) {
      int dim = sh->dim; u64 *o64 = calloc(dim + 1, 8);
      for (int k = 0; k < sh->D; k++) if (psi[k]) {
        const u32 *g = sh->G + (u64)k*dim; u64 pk = psi[k];
        for (int j = 0; j < dim; j++) o64[j] += pk * g[j];
      }
      for (int j = 0; j < dim; j++) out[j] = (u32)(o64[j] % P);
      free(o64);
    } else { for (int k = 0; k < sh->D; k++) out[k] = (u32)psi[k]; }
    free(psi);
  }
  if (sh->use_memo) memo_put(&sh->memo, key, out);
  return out;
}

/* add Psi_s(w) into acc (dim D) without allocation: used for non-memo (G == NULL) lift shapes */
static void psi_add(int s, const int *w, u64 *acc) {
  Shape *sh = &S[s]; int d = sh->deg; int b = w[d-1]; int u[MAXL+1];
  for (int t = 0; t < sh->ncor; t++) {
    if (sh->cor[t] < b) continue;
    memcpy(u, w, sizeof(int)*(d-1));
    phi_rec(s, t, b, u, d-1, 1, acc + sh->off[t]);
  }
}

/* evaluate Phi for an explicit word (tests) */
int lchk_phi(int s, const int *w, u32 *out) {
  if (S[s].kind == 1 && !S[s].use_memo) { int D = S[s].dim; u64 *t = calloc(D + 1, 8); psi_add(s, w, t); for (int j = 0; j < D; j++) out[j] = (u32)(t[j] % P); free(t); return dfs_err ? -9 : 0; }
  if (S[s].kind == 0 && !S[s].use_memo) { memset(out, 0, 4*(u64)S[s].dim); base_pair(&S[s], w, 1, out, 1); return dfs_err ? -9 : 0; }
  u32 *v = Phi(s, w); if (!v) return -1; memcpy(out, v, 4*(u64)S[s].dim); return dfs_err ? -9 : 0; }

/* ---------------- relations ---------------- */
static inline u64 splitmix(u64 *x) { u64 z = (*x += 0x9e3779b97f4a7c15ULL); z = (z ^ (z>>30)) * 0xbf58476d1ce4e5b9ULL; z = (z ^ (z>>27)) * 0x94d049bb133111ebULL; return z ^ (z>>31); }
static u64 rbelow(u64 *st, u64 n) { return splitmix(st) % n; }

/* Relation row = sum over the nb! orders of blocks of Phi(word) (s_nb(blocks)), optionally
   with outer prefix/suffix letters.  word: the full arrangement (length d), cuts: nb-1 cut points
   strictly inside [pre, d-suf]. */
static int NB = 5;               /* exponent n: relation s_n(u_1..u_n) */
static int PERMS[720][6]; static int nperm = 0, permnb = 0;
static int PCUR[6], PUSED = 0;
static void perm_rec(int k) {
  if (k == NB) { memcpy(PERMS[nperm++], PCUR, sizeof(int)*NB); return; }
  for (int x = 0; x < NB; x++) if (!((PUSED >> x) & 1)) { PUSED |= 1 << x; PCUR[k] = x; perm_rec(k+1); PUSED &= ~(1 << x); }
}
static void init_perms(void) { if (permnb == NB) return; nperm = 0; PUSED = 0; perm_rec(0); permnb = NB; }
void lchk_set_nb(int nb) { NB = nb; }
int lchk_nperm(void) { init_perms(); return nperm; }
/* mode: 0 = s_n relation (R_d);  1 = corrupted: s_n with the first order omitted;
         2 = right-multiplied: s_5 on positions [0,d-1) then the last letter appended;
         3 = left-multiplied: first letter then s_5 on [1,d) */
static int relation_row(int s, const int *word, const int *cuts5, int mode, u32 *row) {
  init_perms(); Shape *sh = &S[s]; int d = sh->deg;
  int lo = 0, hi = d;
  if (mode == 2) hi = d - 1; if (mode == 3) lo = 1;
  int bst[6], bln[6];
  int bnd[7]; bnd[0] = lo; for (int i = 0; i < NB-1; i++) bnd[i+1] = cuts5[i]; bnd[NB] = hi;
  for (int i = 0; i < NB; i++) { bst[i] = bnd[i]; bln[i] = bnd[i+1] - bnd[i]; if (bln[i] <= 0) return -1; }
  int w[MAXL+1];
  int use64 = !(sh->kind == 0 && sh->C == NULL);
  u64 *r64 = use64 ? calloc(sh->dim + 1, 8) : NULL;
  for (int pi = 0; pi < nperm; pi++) {
    if (mode == 1 && pi == 0) continue;
    int pos = 0;
    if (mode == 3) w[pos++] = word[0];
    for (int k = 0; k < NB; k++) { int bk = PERMS[pi][k]; for (int x = 0; x < bln[bk]; x++) w[pos++] = word[bst[bk]+x]; }
    if (mode == 2) w[pos++] = word[d-1];
    if (sh->kind == 0 && sh->C == NULL) { base_pair(sh, w, 1, row, 1); }
    else if (sh->kind == 1 && !sh->use_memo) { psi_add(s, w, r64); }
    else { u32 *v = Phi(s, w); for (int j = 0; j < sh->dim; j++) r64[j] += v[j]; }
  }
  if (use64) { for (int j = 0; j < sh->dim; j++) row[j] = (u32)((row[j] + r64[j]) % P); free(r64); }
  return dfs_err ? -9 : 0;
}

/* deterministic random relation spec for row r:  word = shuffle of multiset, cuts = 4 distinct points */
static void make_spec(int s, u64 seed, u64 r, int mode, int *word, int *cuts) {
  Shape *sh = &S[s]; int d = sh->deg; u64 st = hmix(seed * 0x100000001b3ULL ^ hmix(r + 0x51ed27ULL));
  for (int i = 0; i < sh->len; i++) st = hmix(st ^ (u64)(sh->part[i] + 32*i));
  int pos = 0; for (int i = 0; i < sh->len; i++) for (int k = 0; k < sh->part[i]; k++) word[pos++] = i;
  for (int i = d - 1; i > 0; i--) { int j = (int)rbelow(&st, (u64)i + 1); int t = word[i]; word[i] = word[j]; word[j] = t; }
  int lo = (mode == 3) ? 1 : 0, hi = (mode == 2) ? d - 1 : d; int n = hi - lo; /* cut points in lo+1..hi-1 */
  int c[6]; int k = 0;
  while (k < NB-1) { int x = lo + 1 + (int)rbelow(&st, (u64)(n - 1)); int dup = 0; for (int y = 0; y < k; y++) if (c[y] == x) dup = 1; if (!dup) c[k++] = x; }
  for (int i = 0; i < NB-1; i++) for (int j = i+1; j < NB-1; j++) if (c[j] < c[i]) { int t = c[i]; c[i] = c[j]; c[j] = t; }
  memcpy(cuts, c, sizeof(int)*(NB-1));
}

/* rows r in [start, start+count): out (count x dim) uint32; specs (count x (d+NB-1)) ints (may be NULL) */
int lchk_gen_rows(int s, u64 seed, u64 start, int count, int mode, u32 *out, int *specs) {
  Shape *sh = &S[s]; int d = sh->deg; int dim = sh->dim;
  memset(out, 0, 4*(u64)count*dim);
  for (int i = 0; i < count; i++) {
    int word[MAXL+1], cuts[6];
    make_spec(s, seed, start + i, mode, word, cuts);
    if (specs) { memcpy(specs + (u64)i*(d+NB-1), word, sizeof(int)*d); memcpy(specs + (u64)i*(d+NB-1) + d, cuts, sizeof(int)*(NB-1)); }
    int rc = relation_row(s, word, cuts, mode, out + (u64)i*dim); if (rc) return rc;
  }
  return 0;
}
/* rows from explicit specs (word + 4 cuts) */
int lchk_rows_from_specs(int s, int count, const int *specs, int mode, u32 *out) {
  Shape *sh = &S[s]; int d = sh->deg; int dim = sh->dim;
  memset(out, 0, 4*(u64)count*dim);
  for (int i = 0; i < count; i++) { int rc = relation_row(s, specs + (u64)i*(d+NB-1), specs + (u64)i*(d+NB-1) + d, mode, out + (u64)i*dim); if (rc) return rc; }
  return 0;
}
