# K-AUDIT Task 2: independent row evaluation

## 1. Line-by-line review of `lchk/lift.c` against the specification

Specification used: DERIVATION-L.md §0, §2 and §4; CERTS.md; paper_src.tex §§4–6 (Def. of s_n, line 75; D(b), lines 230–278). Line numbers refer to `inputs/lchk/lift.c`, sha256 in the MANIFEST.

| # | Item | Code | Spec | Verdict |
|---|---|---|---|---|
| 1 | s_5 expansion | `perm_rec`/`init_perms` (l.248–256) generates all NB! = 120 permutations of the 5 block indices. `relation_row` (l.260–282) concatenates the blocks in each order and sums Φ with coefficient **+1** (mode 0); repeated blocks are kept with multiplicity, because the loop is over permutations, not distinct words | s_n(y_1..y_n) = Σ_σ y_σ(1)…y_σ(n), no signs (paper l.75: full linearisation of x^n). R_d spans I_d (paper Lemma lin) | **correct.** Mode 1 (one ordering dropped) is reachable only through `lchk_set_*`/mode argument; production and verifier pass mode 0 (eng.rows_from_specs default) |
| 2 | Block boundaries / cut validation | bnd = [0, c1..c4, d]; any block length ≤ 0 → return −1 (Python asserts rc == 0) | u_1 = w[0:c1], …, u_5 = w[c4:d], all nonempty | **correct**: rejects non-increasing cuts, c1 ≤ 0 and c4 ≥ d |
| 3 | Word letters | Not range-checked in C. Letters are packed 4 bits each into the memo key (`packw`) and used in `1u << a` | letters 0..ℓ−1 < 16 | **robustness gap (F-EVAL-1)**: a letter ≥ 16 would alias memo keys, and a negative letter is UB. **All 134 208 stored kernel specs and 5 351 certificate rows were checked** (src/check_inputs.py): letters in [0, ℓ), weight exactly μ/λ, cuts strictly inside (0, d). So no stored certificate is affected |
| 4 | Word weight | Not checked in C. A word of the wrong weight evaluates to its true pairing, which is 0 (the column condition forces weight = shape; the lift recursion preserves the weight offset) | any relation is sound | harmless; all stored specs have the exact weight anyway |
| 5 | SYT ordering / column index | Codes = row word in base 16, first entry most significant (`code*16+i`, l.163). Columns = binary-search rank in the sorted code list passed from Python (`kcore.syt_codes`, sorted in eng.add_base). Unknown code → sticky `dfs_err` → rc −9 → assertion | CERTS.md: "column order = SYT codes in increasing order, code = row word in base 16" | **correct**; independently reproduced (my own SYT enumeration and sort) |
| 6 | Pairing ⟨u,e_T⟩ | DFS over positions. Position q goes to the end of row i at column j = rowlen[i], if (i = 0 or rowlen[i−1] > j) [standardness], letter a < conj[j] and a not yet in column j. Parity increment = #letters already in column j that are greater than a | ⟨u,e_T⟩ = sgn π if each column's letters (top to bottom) form a permutation π of 0..h−1 | **correct.** The incremental inversion count equals inv(π) because entries enter each column top to bottom. Sign = product over columns (XOR of parities) |
| 7 | Column-stabiliser signs | Product over columns via the running XOR `par` | e_T = Σ_{τ∈C_T} sgn τ · τ{T} | **correct**; checked by my S1 test against literal e_T for all words, d ≤ 7 |
| 8 | Raising/lowering convention | Adjoint: `phi_rec` replaces a letter c2 ∈ (c, a] by c (l.191) | E_{c b} changes b into c; adjoint E_{b c} changes c into b; φ_b(u) = −D(b)^{−1} Σ_{c=b+1}^{a} Σ_{q:u_q=c} φ_c(u[q:=b]) | **correct** |
| 9 | D(b) | `Dv = (ν_cc − cc) − (ν_a − a) − 1` with ν = **child** partition (S[c].part), rejected if Dv ≤ 0 or Dv ≥ P; `dinv = (P − Dv^{−1}) % P` = −D^{−1} | D(b) = (μ_b − b) − (μ_a − a) − 1, μ = λ − ε_a | **correct.** 1 ≤ D ≤ 14 for |λ| ≤ 15. My S2/S3 tests independently confirm that this D gives HW vectors and that D+1 does not |
| 10 | Right-append, last-letter split | Φ (l.201): b = w[d−1], prefix w[0..d−2]. Only corners a ≥ b contribute (`cor[t] < b → skip`) | ⟨w′x_b, v_a(h)⟩ = φ_b(w′) for b ≤ a, 0 for b > a | **correct**. The same convention holds at every level (Φ recursion through `phi_rec → Phi(child)`) |
| 11 | Corner indexing / lifted coordinates | off[t] = Σ dims of earlier corners in the order passed. Python passes increasing removable corners; the child partition is checked to equal λ − ε_a (rc −2), and part[a] > part[a+1] is checked (rc −3) | corners increasing; within a corner, the child basis order | **correct.** Completeness of the corner list is NOT checked in C; it is checked in verify_certs.py (and in my evaluator, which recomputes corners itself) |
| 12 | Coordinate transform across levels | Φ_s = Ψ_s · G (G = stored K, D × dim) for memo shapes; base shapes: Σ_T ±K[T,:] | span K = kernel at that level | **correct** |
| 13 | Modular inverse | Fermat, `powmod(a, P−2)` with u64 products < P^2 | p prime (verifier asserts primality) | **correct** |
| 14 | Accumulation / reduction | See AUDIT-ARITH §1: all unreduced u64 accumulators are proven < 2^53 | — | **correct** |
| 15 | Memo correctness | Key = 4-bit packed word of fixed length d ≤ 14 (top shapes are not memoised). Injective for letters < 16. Per-shape-id table; values are arena pointers that are never moved or freed except in `lchk_memo_clear`, which also empties every table | — | **correct** (given F-EVAL-1 input validity) |
| 16 | Zero-dimensional children | dim 0 → loops are empty, so the block contributes nothing | v_a(0) = 0 | **correct** |
| 17 | Fixed-size tables | `S[MAXS=4096]` with no bound check on NS. MAXL = 16 | — | **robustness gap (F-EVAL-2)**: the verifier registers ≤ 2·463 + 176 = 1 102 shapes, so no overflow occurs in any run. A future larger run would corrupt memory silently |
| 18 | Error flag | `dfs_err` is global and never reset | — | conservative (sticky failure). Not a soundness issue |

**No mathematical or indexing error was found in lift.c.**

## 2. The independent evaluator (`src/indep_eval.py`)
- **Separation.** It imports nothing from K-LCHK: neither lift.c/liblift.so, eng.py, kcore.py nor pyeval.py. It shares only:
  - the stored data files (K matrices, kind labels, specs);
  - the mathematical definitions (DERIVATION-L §0/§2, CERTS.md).

  Python + numpy (int64 with the explicit bounds in AUDIT-ARITH §2); determinants use Python big ints (`det_mod`).
- **Deliberate differences from lift.c:**
  1. SYT enumeration by its own recursion, sorted by code.
  2. Pairing by **column insertion**: position q goes into column j if (height_j < λ′_j, height_{j−1} > height_j, letter < λ′_j, letter not yet in column j). The sign is computed at the leaf by an explicit inversion count per column, with no incremental bitmask parity.
  3. Corners are **recomputed** (all removable corners, increasing). D(c) is recomputed from the child partition and asserted ∈ [1,14]. −D^{−1} is checked by multiplication.
  4. The intermediate functionals φ_c (key: child, corner, level c, word) are memoised. lift.c memoises only Φ per shape and re-expands the chain sum.
  5. s_5 is expanded with `itertools.permutations`, asserting exactly 120 orderings.
  6. Separate dtype mode `object` (Python big ints), used in the adversarial tests.
- **Self-tests against literal constructions (src/selftest.py, logs/selftest.log; all own code):**
  - **S1:** pairing = coefficient in a literally built e_T = Σ_{τ∈C_T} sgn τ·τ w_T. All words of all λ ⊢ d ≤ 7: 13 390 words, 0 mismatches.
  - **S2:** for every λ ⊢ d ≤ 7, every corner a and every T ∈ SYT(λ−ε_a): h = e_T + a random combination, and v_a(h) is built **explicitly** by the forward recursion D(b)u_b = −Σ_c E_{cb}u_c. Then:
    - (i) e_i v = 0 for all i;
    - (ii) the evaluator's adjoint value ⟨w, v⟩ equals the explicit coefficient for every word: 98 720 values, 0 mismatches;
    - (iii) rank of all lifts = f_λ (branching).
  - **S3:** negative control. D(b) + 1 breaks the highest-weight property for every a > 0.
  - **S4:** s_5 multiplicities with repeated blocks: 3!·2! = 12 per distinct word.

## 3. Which computations share lift.c, and which are now independently reproduced

| Computation | K-LCHK production | K-LCHK verifier | K-AUDIT |
|---|---|---|---|
| degree-8 base kernel rows (R_8 → e_T) | lift.c | lift.c | lift.c (C verifier re-run not repeated). Indirectly: every reconstructed degree-15 B uses the stored degree-8 K matrices through my own pairing |
| degree 9–13 lifted kernel rows | lift.c | lift.c (+97 pyeval chain-form spot rows) | not directly. They enter the reconstructed B only through the stored K's (as data); the kernel property itself rests on the C-evaluated rows |
| degree-14 kernel rows, 135 shapes | lift.c (in-run witness; FFPACK det for minors > 400) | **not done** in K-LCHK | (a) **C verifier re-run on all 135 shapes**: rows·K = 0, identity block, numpy witness det ≠ 0 → **135/135 OK** (logs/c_verify_deg14_p65521.jsonl). (b) **independent Python rows**: 50 rows on 10 shapes (5 lifted, 5 direct, including (4,3,2,1^5), (4,3,2,2,1^3), (5,4,3,2)) plus 608 rows on all 34 direct shapes. **A·K = 0 in all cases; entries equal to the C rows where C rows were saved** (4 shapes, 20 rows) |
| degree-15 B rows and det | lift.c + FFPACK/numpy | lift.c + numpy + FFPACK | **independent Python rows + Python big-int det** (coverage in §4) |
| corner completeness, D = Σ child dims | tower.py | verify_certs.py | recomputed independently (`add_lift` recomputes the corners; D compared with the cert's D, corners and child_dims) |
| p prime > 15 | — | verify_certs.py | fixed p = 65521 (prime) |

## 4. Reconstruction coverage (p = 65521; logs/recon_w0.jsonl, recon_w1.jsonl, coverage_summary.txt)
For each certificate, the evaluator:
- recomputed all D_λ rows from the certificate's explicit specs, through the whole stored tower (degree-8 e_T kernels → lifted degree 9–14 kernels, plus the 34 direct degree-14 kernels);
- computed det(B) mod p with Python big ints;
- required det ≠ 0, det = stored det_mod_p, corners = all removable corners, and D and child_dims equal to the certificate's values.

| Measure | Result |
|---|---|
| certificates fully reconstructed | **135 / 176** (all 7 D=0 and 128 of the 169 D>0) |
| Σ D_λ reconstructed | 3 695 / 5 351 rows (69 %) |
| failures (det = 0, det ≠ stored, corner/D mismatch) | **0** |
| entry-by-entry equality with C-engine B (C B saved for 7 certs, incl. 6-3-3-2-1, 7-4-2-2, 8-4-2-1, (1^15), (2,1^13)) | **0 mismatching entries** |
| (5,4,3,2,1), D = 120 | reconstructed, det 2852 = stored |
| D ≥ 100 | 5 / 7 (missing: 5-4-2-2-1-1, 5-3-3-2-1-1) |
| ≥ 4 removable corners | 18 / 31 |
| length ≥ 8 (deep lifts) | 26 / 45 |
| parts ≤ 2 (heavy letter repetition) | 8 / 8 |
| some child zero-dimensional (D > 0) | 10 / 11 |
| some degree-14 child is a DIRECT kernel | 48 / 55 |
| some degree-14 child is a LIFTED kernel | 100 / 141 |
| D_λ = 0: corners complete and every child dimension 0, from the stored degree-14 K (whose kernel property was re-verified for all 135 shapes, §3) | 7 / 7: 15, 14-1, 13-2, 13-1-1, 12-3, 12-2-1, 12-1-1-1 |

**Not reconstructed (41 certificates).** These are the most expensive shapes; the C production times are 64–392 s each, and Python runs about 10× slower:
- 5-2-1^8, 3-2^5-1^2, 5-4-3-1^3, 4-3-1^8, 4-3-3-3-2, 3-2^4-1^4, 5-2^4-1^2, 4-4-3-2-2, 4-4-2-2-2-1, 3-3-2^4-1, 3-3-3-2-2-1-1, 3-3-3-2-1^4, 5-4-2-2-1-1, 5-4-2-1^4, 5-3-3-2-1-1, 4-2^5-1, 5-2-2-1^6, 5-2^3-1^4, 4-4-3-1^4, 3-3-2^3-1^3, 4-4-2-1^5, 3-2^3-1^6, 4-2^4-1^3, 4-2-2-1^7, 4-3-3-3-1-1, 4-3-3-1^5, 4-4-3-2-1-1, 3-3-2-2-1^5, 4-4-2-2-1^3, 3-3-2-1^7, 4-3-2^4, 5-3-3-1^4, 4-3-3-2-2-1, 4-2^3-1^5, 5-3-2^3-1, 5-3-2-1^5, 4-3-3-2-1^3, 5-3-2-2-1^3, 4-3-2^3-1-1, 4-3-2-1^6, 4-3-2-2-1^4.
- For these 41, the degree-15 rows rest on lift.c alone. The same code paths (all corners, all child kinds, deep chains, repeated letters) were reproduced exactly on the 135 others.
- Completing them needs about 19 h single-core with this Python design. A faster independent evaluator (e.g. a second C implementation, or LRU memo management) would close it.

Resources:
- wall time 11:31 → 14:45 EST, about 3 h 15 min;
- cores 0–7 only, ≤ 2 concurrent own processes, nice 15, systemd scopes with MemoryMax 16G;
- peak RSS 9.9 GB (degree-14 spot-check run) and about 5.3 GB per reconstruction worker. One early worker was OOM-killed at 16 G (memo unbounded within a certificate); it was fixed with mid-certificate memo shrinking and int32 memo storage, and the certificate was redone;
- MemAvailable observed ≥ 71 GiB.

## 5. Findings and remaining trusted computing base
**Findings:**
- **No bug in lift.c, and no disagreement** between the independent evaluator and the C engine or the stored determinants, on any computed row or determinant.
- **F-EVAL-1 / F-ARITH-1:** letters are not validated in C/Python. All stored specs are valid.
- **F-EVAL-2:** MAXS has no bound check. Harmless at the current sizes.
- **F-EVAL-3 (documentation).** paper_src.tex l.385 (verifier item: "at least one row per certificate, re-evaluated by an independent pure-Python chain-form evaluator") is **not borne out by the logs**. Every K-LCHK certificate-verification run reports `spot: 0`. This agrees with paper l.392 and CHECK-REPORT §7 ("Python spot checks of degree-14 and degree-15 rows were not done"). The paper should drop or qualify l.385. The present reconstruction now supplies independent degree-15 coverage.
- **F-EVAL-4 (TCB closure).** The degree-14 kernels, listed as a gap in paper (T4) and in CHECK-REPORT, were re-verified by the K-LCHK verifier: 135/135 OK, with a numpy witness det. This run uses lift.c. It is supplemented by 658 independent Python rows (A·K = 0).

**Remaining trusted computing base after this audit:**
1. The mathematics (Theorem L, Pieri decomposition, tower lemma, semisimplicity for p > 15, James standard basis, Kuzmin lower bound). Not audited here.
2. **Kernel property of the stored K at degrees 8–14**: rows·K = 0 and the rank witness. These rows are evaluated by lift.c only, except for:
   - the 97 pyeval spot rows (degrees 9–13);
   - the K-AUDIT independent rows at degree 14 (50 rows on 10 shapes, plus 608 rows on the 34 direct shapes).

   lift.c is therefore still a single point of failure for completeness of N_μ (property (★)). A wrong lower-degree row could make a stored kernel too SMALL, which is the unsound direction. Note that the K-AUDIT reconstruction checks the degree-15 minors given the stored kernels; it does not re-derive the kernels.
3. lift.c for the degree-15 rows of the 41 unreconstructed certificates.
4. numpy int64 and Python big-int arithmetic (bounds proved in AUDIT-ARITH). FFPACK is not needed, since every determinant is also computed by numpy or by big ints.
5. The input data identity (sha256 in MANIFEST) and the claim that the stored specs are elements of R_d. The latter is re-derived: every spec is checked to be a valid s_5 block specification of the right weight.

No claim that N(5)=15 is proved is made here.
