# K-AUDIT Task 1: arithmetic and overflow audit of the K-LCHK checker

Scope: the paths that affect soundness. These are `lchk/lift.c`, `lchk/eng.py`, `lchk/tower.py`, `lchk/kcore.py`, `lchk/ffpack.py` and `verify_certs.py`. The inputs are byte-identical copies in `inputs/`, with sha256 in `MANIFEST.inputs.sha256`.

Notation: p ∈ {65521, 65519}, so p < 2^16 and (p−1)^2 = 4 292 870 400 < 2^32. Each claim is marked as one of:
- **[PROOF]**: an analytic bound, proved here;
- **[EMP]**: an empirical measurement;
- **[LIB]**: delegated to a library.

## 0. Verdict
**No overflow, wrap-around, sign or dtype defect was found on any soundness-critical path.**
- Every unreduced accumulator has a proved worst-case bound. The largest is 4.22·10^15 < 2^52, against a capacity of 2^64 for u64 and 2^63 for int64.
- Instrumented runs (every unreduced add and multiply checked with `__builtin_*_overflow`) gave **0 wrap-arounds**. The maximum accumulator observed was 2.43·10^14.
- ASan + UBSan (`-fsanitize=address,undefined,signed-integer-overflow,shift,bounds -fno-sanitize-recover=all`, abort on the first error) ran **clean** on:
  - real certificates;
  - real degree-14 kernel rows;
  - adversarial maximal-residue towers.
- The C results equal arbitrary-precision Python results (`dtype=object`) on every adversarial test.
- **No certificate is affected.** Nothing had to be re-checked for overflow reasons.

Two non-arithmetic robustness points were found (F-ARITH-1/2 in §4). The existing certificates are not affected by either.

## 1. Bound table, lift.c
L(λ,b,a) is the number of leaves of `phi_rec` (the `c == a` hits) for one evaluation of a word of weight λ, with last letter b and corner a.
- **[PROOF]** L = λ_a·∏_{c=b+1}^{a−1}(1+λ_c) for b < a, and L = 1 for b = a.
- Reason: substituting c2 → c leaves the counts of all letters > c2 unchanged. So L(c) = Σ_{c2>c} λ_{c2} L(c2) with L(a) = 1, which solves to the product above.
- The maximum over all λ ⊢ d is attained at (1^d), b = 0, a = d−1: **L_max = 2^{d−2}**, i.e. 4096 at d = 14 and 8192 at d = 15 (src/bounds.py, logs/bounds.log).

| Operation (line) | Types | Bound | Status |
|---|---|---|---|
| `powmod`/`invmod` (83–84): r·b, b·b | u64, operands < P | < P^2 < 2^32 | [PROOF] safe |
| `dinv = (P − inv(Dv)) % P` (123), stored as `int` | int | ∈ [0,P) < 2^31 | [PROOF] safe. `Dv` ∈ [1,14] is checked (> 0 and < P) |
| `nc = coef·dinv % P` (189) | u64 | coef < P (it is 1 or a reduced value), dinv < P, so < 2^32 | [PROOF] safe |
| `acc[j] += cf·v[j]` (185): unreduced psi accumulator inside one memoised `Phi` | u64 | cf < P; v = a child Φ output, always reduced (< P); terms ≤ L_max(d ≤ 14) = 4096; total ≤ 4096·(P−1)^2 = 1.76·10^13 | [PROOF] < 2^45 |
| same accumulator through `psi_add` at a non-memo top or temporary shape, summed over all **120** orderings before the single reduction in `relation_row` (277/280) | u64 | ≤ 120·8192·(P−1)^2 = 4.22·10^15 | [PROOF] < 2^52. Safe up to L < 3.58·10^7 |
| `o64[j] += pk·g[j]` (213): Ψ·G | u64 | pk < P (psi reduced at 208), g < P (G = K % p as uint32 in eng.add_lift); terms ≤ D ≤ 1215 (max lifted D, degrees 9–14) | [PROOF] < 2^43 |
| `r64[j] += v[j]` (278): memo-shape relation rows | u64 | 120 terms < P | [PROOF] < 2^23 |
| `row[j] + r64[j]` (280) | u64 | row < P | [PROOF] |
| base DFS dense `acc[k] + c` (149); non-dense `acc[j] + c·row[j]` (152) | u64, reduced at every leaf | < P + P^2 | [PROOF] |
| sign `(P − coef) % P` (148) | u32 | coef < P | [PROOF] |
| codes `code*16 + i` (163) | u64 | d ≤ 15, so < 16^15 = 2^60 | [PROOF] |
| memo key `packw` | u64 | 4 bits × d ≤ 14 letters = 56 bits; injective for letters < 16 (see F-ARITH-1) | [PROOF] |
| `1u << a`, `colmask >> (a+1)` | u32 | 0 ≤ a < 16 (letters validated, §3) | [PROOF] given valid input |
| sizes `4*(u64)f*dim`, `(u64)i*(d+NB-1)` | u64 | explicit u64 casts | [PROOF] |
| C integer promotions | — | Every product of two residues is formed after an explicit u64 widening (`(u64)coef * …`, `u64 cf`, `u64 pk`). No `int`×`int` product of residues exists. Signed `int` holds only letters, indices and D ∈ [1,14] | [PROOF] + UBSan signed-overflow clean |
| unsigned wrap | — | not caught by UBSan, because it is defined behaviour. Covered by the instrumented build (`src/instr/lift_instr.c`, produced mechanically by `make_instr.py` from lift.c; diff in §5) | [EMP] 0 wraps |

## 2. Bound table, Python / numpy / FFPACK

| Operation | Where | Bound | Status |
|---|---|---|---|
| `matmul_mod(A,B,p)`: int64 matmul without intermediate reduction | eng.py:162 (rows·K in verifier and tower; fresh-row monitor) | Inputs are reduced to [0,p): C rows are u32 < P; K is reduced via `% p` in kernel_candidate and stored as uint32 < p (all 463 stored K matrices checked to lie in [0,p)). The chunk size is step = ⌊2^62/p^2⌋ − 1 ≈ 1.07·10^9, so each partial sum is ≤ p + step·(p−1)^2 < 2^62. The actual inner dimension is ≤ 2079 (max columns), so the real bound is < 2^43 | [PROOF] |
| `det_numpy` | eng.py:174 | M % p ∈ [0,p). `f = M·inv % p` with inv < p (Python int, NEP-50 weak scalar, stays int64): < p^2. `outer(f, row)` < p^2, and `M − outer` ∈ (−p^2, p) before `% p` (numpy `%` with a positive modulus is non-negative). det is accumulated as a Python big int, with the sign flipped on swaps | [PROOF] |
| `kernel_candidate` (Gauss–Jordan) | eng.py:127 | same pattern, < p^2 | [PROOF]. Not trusted anyway: re-checked by A·K = 0 plus the witness |
| identity-block check, witness index checks | verify_certs.py | integer comparisons | — |
| `det_ff`, `rank_witness`, `rank_mod`: float64 FFPACK | eng.py | Entries < p < 2^16 are exact in float64. `Modular<double>` in FFLAS-FFPACK is exact for p < 2^26 (delayed reductions sized to the 53-bit mantissa) | [LIB]. **Not in the TCB for the certificates**: the verifier requires the numpy det to be ≠ 0 and equal to FFPACK's. In the production tower, FFPACK chose the witness rows/cols (choice only, untrusted), and its det was the only det check for witness minors > 400 at degree 14 (see §4, F-ARITH-3) |
| `rank_float32` (Modular<float>), `rank_slab`, `_rref` | ffpack.py, eng.py | — | **unused** on every production and verifier path (grep) |
| dtype conversions | — | specs int32 (letters < 16, cuts < 16); C rows u32 → int64; K uint32 ↔ int64; codes uint64 < 2^60; det → JSON Python int. No float32, int16 or uint16 path. float64 is used only as FFPACK input | [PROOF] |
| pyeval.py (K-LCHK's own spot checker) | — | `psi @ K`: ≤ 2079 terms < p^2 | [PROOF] |
| K-AUDIT indep_eval.py | — | Every op is (int64 acc + residue), (residue × int64 acc < p), or psi@G (≤ 2100 terms < p^2). Memo values are stored as int32 residues, but every consumer adds them to an int64 accumulator first. det: Python big ints | [PROOF]. Cross-checked against the `dtype=object` big-int mode (adversarial runs) |

## 3. Input validation (soundness of the "explicit rows" claim)
src/check_inputs.py (logs/check_inputs.log) checked:
- all 134 208 kernel row specs (degrees 8–14) and all 5 351 certificate rows: letters ∈ [0, ℓ(λ)), word weight exactly λ, and cuts 0 < c1 < c2 < c3 < c4 < d;
- all 463 stored K matrices: uint32 with entries in [0,p);
- every witness index within range;
- every stored det_mod_p ∈ [0,p).

**0 violations.**

## 4. Findings
- **F-ARITH-1 (robustness, not soundness for the existing data).** lift.c never range-checks letters. A spec letter ≥ 16 would alias 4-bit memo keys and give wrong values silently. A negative letter is UB (`1u << a`). Neither verify_certs.py nor eng.py validates letters. All stored specs are valid (§3).
  - Recommendation: add `0 ≤ letter < ℓ` and weight checks in verify_certs.py.
- **F-ARITH-2 (robustness).** `S[MAXS = 4096]` has no bound check on the number of registered shapes. The verifier needs ≤ 1 102, so this is harmless here.
- **F-ARITH-3 (TCB, not arithmetic).** For the degree-14 kernels, the production run's witness determinant for minors > 400 was computed by FFPACK only. K-AUDIT therefore re-ran the K-LCHK verifier (numpy determinant, C engine) on all 135 degree-14 shapes; see AUDIT-EVAL §4.
- No overflow risk affects any certificate. Nothing needed re-checking for arithmetic reasons. Nevertheless, an independent reconstruction of the certificate minors was carried out (AUDIT-EVAL).

## 5. Empirical runs

| Run | Build | Result |
|---|---|---|
| 4 real certs: 11-4, 9-3-3, 7-4-2-2, 6-3-3-2-1 (1.7·10^11 checked adds) | instrumented | 0 wraps; max accumulator 5.72·10^12; det = stored |
| adversarial synthetic towers, all residues = p−1 (maximal products) and random residues, p = 65521 and 65519. Targets: (1^15) (L = 8192), (2,1^13), (3,2,1^10), (2^5,1^5), (4,2,1^9), (7,1^8), (9,3,3); degree-14 kinds as in production | instrumented, vs indep_eval with Python big ints | 0 wraps; max accumulator 2.43·10^14; **all rows equal** to the big-int values (4 runs × 7 targets × 3 rows) |
| the same adversarial run (max fill, 2 rows per target, evaluator in int64 mode) | ASan+UBSan, abort on error | clean; all 7 targets match |
| 6 real certs: 11-4, 9-3-3, (2,1^13), (1^15), 8-4-2-1, 7-4-2-2; plus 10 stored degree-14 kernel rows each of (1^14) [direct], (2^6,1^2) [direct], (5,4,3,2) [lifted] | ASan+UBSan | clean; det = stored; rows·K = 0 |
| shipped `liblift.so` vs `-O2` rebuild from lift.c vs ASan build vs instrumented build | — | identical exported symbols. The shipped .so was built 0.6 s after lift.c's last modification. **B matrices identical** (11-4, 9-3-3, 8-4-2-1, 7-4-2-2, 6-3-3-2-1) and degree-14 kernel rows identical |

Logs:
- logs/check_inputs.log, logs/bounds.log;
- logs/adv_instr_max_65521.log, logs/san_battery.log;
- work/Bc_* (the B matrices).

Instrumentation diff (each unreduced accumulation in lift.c → checked op): lines 152, 185, 189, 213, 278 and 280. See src/instr/make_instr.py; every replacement is asserted to match exactly once.
