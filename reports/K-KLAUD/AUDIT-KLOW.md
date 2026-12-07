# K-KLAUD: audit of the klow evaluator pathway (K-LOW), the minimal trusted pathway for N(5) = 15

Scope: the soundness-critical code of K-LOW, i.e. `src/klow_v1.c` (the exact source of `klow.so`), `src/klowpy.py`,
`src/check_level.py`, `src/recon15.py`, plus the cross-check eliminator `src/sage_det.py`; the paper
`writeup/N5-v3/paper_src.tex` Lemma 8.2 (`lem:suff`) and §9.4–9.5. Model: K-AUDIT/AUDIT-ARITH.md. `lift.c` was not read.
All claims below are backed by files in this directory (paths relative to `probes/R2/K-KLAUD/`).
Nothing outside `K-KLAUD/` was written; K-LOW and K-LCHK were only read (`python -B`, no `.pyc`).

Notation: p ∈ {65521, 65519}; (p−1)^2 = 4 292 870 400 < 2^32. Marks: **[PROOF]** analytic bound from the code,
**[EMP]** measured, **[LIB]** library.

## 0. Verdict

**No defect that could affect soundness was found.**
- Every unreduced accumulator of `klow_v1.c` has a proved bound; the largest is the chain accumulator,
  8192·(p−1)^2 = 3.5167·10^13 < 2^45 (= 3.5184·10^13), so the source-header claim "< 2^45" is **correct**
  (tight: log2 = 44.999). The hard-coded leaf guard independently caps it at 2^20·(p−1)^2 < 2^52.
- The shipped `klow.so` is **reproduced byte-for-byte** from `klow_v1.c` (gcc 15.2.0, `-O3 -march=native -shared -fPIC`),
  so the audited source is the executed code (`logs/repro_klow_so.log`).
- An overflow-instrumented rebuild (checked add/mul on every unreduced operation) reproduced, on the real p65521 data,
  (**PARTIAL coverage, snapshot 2026-12-06 21:28 EST**) degrees 8–12: all shapes (22/22, 30/30, 42/42, 56/56, 77/77); degree 13: 76/101; degree 14: 115/135; degree 15: 77/176 certificates (70 non-empty B bit-identical to K-LOW's `Bsha` with det = stored, 7 with D = 0), including (5,4,3,2,1), (1^15), (2,1^13) and the slowest degree-15 shapes. Every evaluated shape of degrees 8–14 reproduced K-LOW's witness matrix A bit-identically (418/418 sha256 equal to `Asha`, 80,601 witness rows); all records ok. The runs continue in the background; final totals are appended to `logs/instr/FINAL.txt` by `src/final_totals.py`, with **0 wrap-arounds** and **0 unreduced operands** in 1.59·10^13 checked operations.
- ASan+UBSan (abort on first error) ran **clean** on 173 real shapes/certificates (all of degrees 8–11, samples at 12–14, 8 degree-15 certificates incl. (5,4,3,2,1), (1^15), (2,1^13)) and 18 adversarial targets at both primes.
- Adversarial synthetic towers (all K entries p−1, or random; p = 65521 and 65519): **0 wraps**; all 28
  reference-checked rows equal an independent pure-Python evaluator (`src/adv_test.py`).
- The new independent validator `validate_klow_inputs.py` passes on the real data and rejects all 37 corruptions
  (38/38 cases as expected, including the unmodified control).
- Non-soundness defects (robustness / traceability): D1–D8 in §6.

## 1. What was executed in production, and what was audited
| Item | Evidence |
|---|---|
| `run_chain.sh`, `run14.sh`, `run15.sh` call `check_level.py` / `recon15.py` without `KLOW_SO`, so `klowpy.Engine` loads `src/klow.so` | scripts; `klowpy.py:51` |
| `klow.so` = `klow_v1.c` compiled with system gcc 15.2.0 `-O3 -march=native -shared -fPIC` (identical sha256 df490f0e…) | `logs/repro_klow_so.log` |
| `klow.c` (= klow_v1.c + optional `Fval` chain memo, `klow2.so`) was only benchmarked (`bench.sh`, logs `bench_*`, not counted). It was audited and instrumented as well (`build/klow_fmemo_instr.c`); degrees 10–11 reproduce K-LOW's A matrices (98/98 Asha equal, 0 wraps) | `logs/instr/fmemo_*.jsonl` |
| K-LOW sources match `src/SRC.sha256` | `logs/klow_src_sha_check.log` |
| Byte copies used by K-KLAUD drivers | `logs/copied_sources.sha256` |
| Data files predate all K-LOW runs (last data mtime 10:41, K-LOW runs 15:13–18:17 on 2026-12-06), and the current sha256 equal those recorded in every K-LOW `lvl_*` log and in `K-LOW/logs/inputs_klchk.sha256` | `logs/validate_p65521.out` (V12) |

## 2. Task A: arithmetic audit of klow_v1.c (line numbers of klow_v1.c)

### 2.1 Bound table
L(μ,b,a) = number of `Fchain` leaves for one word (last letter b, corner a). From the loop structure
(`for c2 in c+1..a, for q with u[q]==c2: recurse on u[q:=c]`) it depends only on letter counts; `src/bounds.py`
evaluates the recursion exactly for every μ ⊢ d ≤ 15 and every (b,a): **max L = 2^{d−2}**, attained at (1^d), b=0,
a=d−1; L = 8192 at d = 15. It agrees with the closed form λ_a·∏_{c=b+1}^{a−1}(1+λ_c) in all cases (`logs/bounds.log`).
Each raw-accumulator entry belongs to exactly one corner block (`acc + s->off[k]`, line 303), so it receives exactly L
leaf terms.

| Operation (line) | Types | Bound | Status |
|---|---|---|---|
| `powmod` (87) `r*a`, `a*a` | u64, operands < P | < P^2 < 2^32 | [PROOF] |
| `inv*(u64)Dv % P != 1` (212) | u64 | < 14·P < 2^20 | [PROOF]; D ∈ [1,14] enforced (line 210, err −9); all μ ⊢ ≤15 give D ∈ [1,14] (`bounds.log`) |
| `negDinv = (P−inv)%P` (213) | u64 | ∈ [0,P) | [PROOF] |
| `nc = coef*negDinv % P` (286) | u64 | coef ∈ {1} ∪ [0,P) | < 2^32 [PROOF] |
| **chain accumulator** `out[t] += coef*v[t]` (283) | u64; coef < P (reduced), v = child Φ (reduced, u32) | ≤ L·(p−1)^2 ≤ 8192·(p−1)^2 = 3.5167·10^13 | [PROOF] < 2^45; guard `leafcount > 2^20 → err −31` (282) caps any input at < 2^52 |
| raw reduction `acc[j] %= P` (305) | u64 | once per raw evaluation | — |
| **K-multiplication** `out[t] += raw[j]*row[t]` (326) | u64; raw reduced (305), K entries < P (u32, checked at 221) | ≤ c·(p−1)^2; c ≤ 4096 enforced (183) → < 2^44; real max lifted c = 1215, any c ≤ 2079 → 8.9·10^12 < 2^43.03 | [PROOF] |
| base raw `acc[col] += par ? P−1 : 1` (243) | u64 | the code (row word) determines the filling, so ≤ 1 leaf per column: < P | [PROOF] |
| base Φ `acc[k] += P−row[k]` / `+= row[k]` (246–247) | u64 | ≤ f_μ terms ≤ P each: f = c ≤ 4096 (183) → < 2^28 | [PROOF] |
| `tot[j] = (tot[j] + mult*acc[j]) % P` (384) | u64; mult ≤ 120, acc reduced | < P + 120·P < 2^23 | [PROOF] |
| klow.c only: `Fval` `acc[t] += v[t]`; `(acc%P)*nd` | u64 | ≤ Σ_c2 cnt[c2] ≤ 14 terms < P; product < 2^32 | [PROOF] |
| SYT code `code*16 + i` (147, 239) | u64 | d ≤ 15 (180) → < 16^15 = 2^60 | [PROOF] |
| memo key `pack` (134) | u64 | 4 bits × d ≤ 15 → < 2^60, injective for letters < 16; +1 never wraps | [PROOF] |
| klow.c only: Fval key `(pack<<8)|c<<4|k` | u64 | n = d−1 ≤ 14 → 56+8 = 64 bits exactly; c,k < 16 | [PROOF] (fits exactly; not production) |
| `1u << x`, `colmask >> (x+1)` (257–262) | u32 | x < conj[j] ≤ ℓ ≤ 15 | [PROOF] |
| `(1<<a)|…` in `gen_perms` (346) | int | a ≤ 4 | [PROOF] |
| sizes `(size_t)c*dim`, `(size_t)i*(d+4)`, `(size_t)col*dim` | size_t | c ≤ 4096 | [PROOF] |

Promotions/signedness: every residue product is u64×u32 or u64×u64 (`coef` u64, `raw[j]` u64, `(u64)mult`), so the
u32 operand is converted to u64 before multiplying; no int×int product of residues exists. Signed `int` holds only
letters, indices, partition parts, D ∈ [1,14] (`long Dv`). `P − row[k]` is u64 − u32 with row < P (no wrap).
`-Wall -Wextra -Wconversion -Wsign-compare` gives only 24 sign-conversion warnings (int sizes → size_t; every such int
is validated ≥ 0) and one alloc-size warning on the scratch `malloc` (dim < 0 is excluded at line 183)
(`logs/warnings_klow_v1_Wall_Wextra_Wconversion.log`).

### 2.2 Other items of Task A
| Item | Code location | Verdict | Evidence |
|---|---|---|---|
| Recursion branching / depth | `Fchain` (276–290): branching ≤ #letters c2>c; depth ≤ a−b ≤ 14; shape recursion phi→raw_eval→Fchain→phi(child): ≤ 7 levels (15→8) | OK. L ≤ 2^{d−2} | `bounds.log`; observed max 8192 leaves (1^15) |
| Coefficient growth | coef reduced at every chain step (286); leaf terms < 2^32 | OK | instrumented max coef·v = (p−1)^2 |
| Modular inverses | `klow_add_shape` 208–213: D range check, Fermat inverse, verification inv·D ≡ 1 | OK; P primality not checked in C (D2) but every used inverse is verified | — |
| Reduction frequency | Φ outputs (319, 329), raw (295, 305), rows per word (384) | OK | — |
| Matrix dims / strides | K row-major c×dim (219–221, 245, 325); block offsets `off[k]` = running Σ child dims, `tot == c` (217, err −11); out buffer (nspec×c) allocated by Python with c from the same registration | OK | — |
| Word/tableau indexing | letters validated in klow_rows (366–367, errs −42/−43); chain only lowers letters (c < c2 ≤ a < ℓ); base DFS indices < ncol ≤ 15 | OK | UBSan bounds clean |
| Array bounds | `corner/child/off/negDinv[MAXL=16]` ≤ ncorn ≤ ℓ ≤ 16; `part[MAXL+1]`; `conj[MAXD+1]`; `height/colmask/rowof[16]`; `words[120][16]`; stack `out[4096]` guarded by dim ≤ 4096 (315) and c ≤ 4096 (183); Python `klow_corners` buffer 32 = 2·MAXL | OK | ASan clean |
| Allocation sizes | all sizes ≤ 4096·4096·4 bytes; arena chunks 64 MiB | OK; **malloc/calloc/realloc results unchecked** except arena (D1, fail-stop) | — |
| Error propagation | `err_flag` global and sticky (reset only by `klow_init`); `klow_rows` returns it after each spec (387); Python raises → no `ok` record. NULL from `phi` occurs only after `err_flag` is set (−30, −100). Silent zero returns (`base_eval` 269, `raw_eval` 297) only for letters ∉ [0,ℓ), which are rejected earlier (−42) and are mathematically 0 anyway | OK (fail-closed) | — |
| Empty matrices | dim = 0 children skipped (`raw_eval` 301); c = 0 shapes: `malloc(1)` guards; Python: A empty → C3 vacuous, `identity_block` d=0 → True, C5 det := 1 when c = dim; recon15 D = 0 → vacuous (7 partitions) | OK | `driver_tests.log` (`identity_block_empty`, `bareiss_empty`) |
| Same prime throughout a run | `P` is written only in `klow_init` (168); each driver builds exactly one `Engine` (one `klow_init`); Python `P = 65521` constant; `recon15` checks the certificate's p | OK | instrumented runs log `klow_prime() = 65521` |

### 2.3 Instrumented and sanitizer builds
- `src/make_instr.py` derives `build/klow_v1_instr.c` mechanically from `klow_v1.c`: 14 replacements, each asserted to
  match exactly once (diff: `logs/instr_v1.diff`). Each unreduced add/mul → `__builtin_*_overflow` with per-site max;
  operands that must be reduced (< P) are asserted (`IBADOP`). Exports added (appended): stats, `klow_err`,
  `klow_prime`, `klow_syt_codes`. Build log `logs/build.log` (conda gcc 16.2.0).
- `build/klow_v1_asan.so`: `klow_v1.c` with `-fsanitize=address,undefined,signed-integer-overflow,shift,bounds,pointer-overflow
  -fno-sanitize-recover=all`, run under `LD_PRELOAD=libasan.so`, `abort_on_error=1`, `halt_on_error=1`.
  Positive controls (an out-of-bounds read and an oversized shift in a test library) abort as expected
  (`logs/san/san_posctl_*.out`).

Run table (logs: `logs/instr/`, `logs/adv/`, `logs/san/`; summary `logs/summary.json`). A run that hit a sanitizer error would abort with a non-zero rc in `logs/san/progress.out`.

| Run | Build | Scope | Result |
|---|---|---|---|
| real p65521, degree 8 | instrumented klow_v1 | 22 shapes, all 200 witness rows | 22/22 ok; A sha equal to K-LOW log: 22; A·K≠0 entries: 0; wraps 0, bad operands 0 |
| real p65521, degree 9 | instrumented klow_v1 | 30 shapes, all 474 witness rows | 30/30 ok; A sha equal to K-LOW log: 30; A·K≠0 entries: 0; wraps 0, bad operands 0 |
| real p65521, degree 10 | instrumented klow_v1 | 42 shapes, all 1989 witness rows | 42/42 ok; A sha equal to K-LOW log: 42; A·K≠0 entries: 0; wraps 0, bad operands 0 |
| real p65521, degree 11 | instrumented klow_v1 | 56 shapes, all 6904 witness rows | 56/56 ok; A sha equal to K-LOW log: 56; A·K≠0 entries: 0; wraps 0, bad operands 0 |
| real p65521, degree 12 | instrumented klow_v1 | 77 shapes, all 15999 witness rows | 77/77 ok; A sha equal to K-LOW log: 77; A·K≠0 entries: 0; wraps 0, bad operands 0 |
| real p65521, degree 13 (PARTIAL, snapshot) | instrumented klow_v1 | 76/101 shapes, all 18888 witness rows | 76/76 ok; A sha equal to K-LOW log: 76; A·K≠0 entries: 0; wraps 0, bad operands 0 |
| real p65521, degree 14 (PARTIAL, snapshot) | instrumented klow_v1 | 115/135 shapes, all 36147 witness rows | 115/115 ok; A sha equal to K-LOW log: 115; A·K≠0 entries: 0; wraps 0, bad operands 0 |
| real p65521, degree 15 (PARTIAL, snapshot) | instrumented klow_v1 | 77/176 certificates | 77/77 ok; B sha equal to K-LOW recon15 log: 70; det = stored ≠ 0: 70 (others D = 0); wraps 0, bad operands 0 |
| real p65521, degrees 10–11 | instrumented klow.c (Fval) | 98 shapes, 8893 rows | 98/98 ok, A sha equal 98, wraps 0 |
| adversarial conly_65519_max | instrumented klow_v1 | 9 targets | C only (no reference); wraps 0, bad operands 0, engine errors 0 |
| adversarial conly_65519_rand | instrumented klow_v1 | 9 targets | C only (no reference); wraps 0, bad operands 0, engine errors 0 |
| adversarial conly_65521_max | instrumented klow_v1 | 9 targets | C only (no reference); wraps 0, bad operands 0, engine errors 0 |
| adversarial conly_65521_rand | instrumented klow_v1 | 9 targets | C only (no reference); wraps 0, bad operands 0, engine errors 0 |
| adversarial ref_65519_max | instrumented klow_v1 | 7 targets | ref-equal 7/7; wraps 0, bad operands 0, engine errors 0 |
| adversarial ref_65519_rand | instrumented klow_v1 | 7 targets | ref-equal 7/7; wraps 0, bad operands 0, engine errors 0 |
| adversarial ref_65521_max | instrumented klow_v1 | 7 targets | ref-equal 7/7; wraps 0, bad operands 0, engine errors 0 |
| adversarial ref_65521_rand | instrumented klow_v1 | 7 targets | ref-equal 7/7; wraps 0, bad operands 0, engine errors 0 |
| real p65521, degree 8 | ASan+UBSan klow_v1 | 22 shapes, 200 rows | 22/22 ok, sha equal 22 (rows-subsets are checked by A·K = 0 instead: viol 0) |
| real p65521, degree 9 | ASan+UBSan klow_v1 | 30 shapes, 474 rows | 30/30 ok, sha equal 30 (rows-subsets are checked by A·K = 0 instead: viol 0) |
| real p65521, degree 10 | ASan+UBSan klow_v1 | 42 shapes, 1989 rows | 42/42 ok, sha equal 42 (rows-subsets are checked by A·K = 0 instead: viol 0) |
| real p65521, degree 11 | ASan+UBSan klow_v1 | 56 shapes, 6904 rows | 56/56 ok, sha equal 56 (rows-subsets are checked by A·K = 0 instead: viol 0) |
| real p65521, degree 12 | ASan+UBSan klow_v1 | 6 shapes, 32 rows | 6/6 ok, sha equal 2 (rows-subsets are checked by A·K = 0 instead: viol 0) |
| real p65521, degree 13 | ASan+UBSan klow_v1 | 4 shapes, 18 rows | 4/4 ok, sha equal 1 (rows-subsets are checked by A·K = 0 instead: viol 0) |
| real p65521, degree 14 | ASan+UBSan klow_v1 | 5 shapes, 16 rows | 5/5 ok, sha equal 1 (rows-subsets are checked by A·K = 0 instead: viol 0) |
| real p65521, degree 15 | ASan+UBSan klow_v1 | 8 certificates | 8/8 ok, sha equal 8 (rows-subsets are checked by A·K = 0 instead: viol 0) |
| adversarial conly_65519 | ASan+UBSan klow_v1 | 5 targets | C only; clean exit |
| adversarial conly_65521 | ASan+UBSan klow_v1 | 5 targets | C only; clean exit |
| adversarial ref_65519 | ASan+UBSan klow_v1 | 4 targets | ref-equal 4/4; clean exit |
| adversarial ref_65521 | ASan+UBSan klow_v1 | 4 targets | ref-equal 4/4; clean exit |

### 2.4 Observed maxima vs proved bounds (all instrumented runs, real + adversarial)
| Site | Observed max | Proved bound | Ratio | Capacity |
|---|---|---|---|---|
| base raw acc | 65,520 | p = 65,521 | 1.000 | 2^64 |
| rows mult*acc | 1,572,480 | 120·(p−1) = 7,862,400 | 0.200 | 2^64 |
| rows tot | 1,637,997 | 121·(p−1) = 7,927,920 | 0.207 | 2^64 |
| SYT code | 320,255,973,501,901 | 16^15 = 1,152,921,504,606,846,976 | 0.000 | 2^64 |
| pack key | 1,068,522,358,830,760,785 | 16^15 = 1,152,921,504,606,846,976 | 0.927 | 2^64 |
| base phi acc (p-row) | 68,797,050 | f·p, f ≤ 4096 = 268,374,016 | 0.256 | 2^64 |
| base phi acc (row) | 14,414,400 | f·p, f ≤ 4096 = 268,374,016 | 0.054 | 2^64 |
| chain product coef*v | 4,292,870,400 | (p−1)^2 = 4,292,870,400 | 1.000 | 2^64 |
| chain accumulator | 10,171,603,754,414 | 8192·(p−1)^2 = 35,167,194,316,800 | 0.289 | 2^64 |
| coef*negDinv | 4,292,870,400 | (p−1)^2 = 4,292,870,400 | 1.000 | 2^64 |
| leaves per raw evaluation | 8,192 | Σ_a L ≤ 5·8192; guard 2^20 = 1,048,576 | 0.008 | 2^64 |
| Kmul product raw*row | 4,292,870,400 | (p−1)^2 = 4,292,870,400 | 1.000 | 2^64 |
| Kmul accumulator | 1,104,691,995,328 | c·(p−1)^2, c ≤ 2079 (real), ≤ 4096 (guard) = 17,583,597,158,400 | 0.063 | 2^64 |
| powmod / inverse check | 4,292,739,361 | (p−1)^2 = 4,292,870,400 | 1.000 | 2^64 |
| Fval acc | 581,491 | 14·(p−1) = 917,280 | 0.634 | 2^64 |
| Fval acc*nd | 4,292,870,400 | (p−1)^2 = 4,292,870,400 | 1.000 | 2^64 |
| raw acc += Fval | 65,520 | p (one term per block) = 65,521 | 1.000 | 2^64 |

Total wrap-arounds: **0**; operands not reduced where the proof needs it: **0**.

## 3. Task B: Python drivers
| Item | Location | Verdict | Evidence |
|---|---|---|---|
| int64 overflow, C3 `(A @ K) % p` | check_level.py:100 | int64 matmul (no BLAS for ints) ≤ c·(p−1)^2 ≤ 2079·(p−1)^2 < 2^44 (guard 4096 → < 2^44) | [PROOF]; `driver_tests.log`: worst case 4096×(p−1)^2 equals big-int result |
| `det_mod_np` | klowpy.py:143 | entries in [0,p); `f = A·inv % p` (inv Python int < p; NEP 50 keeps int64) < p^2; `A − (f·row)%p` ∈ (−p, p) then `% p` ≥ 0; det accumulated as Python int, sign flipped on swaps | [PROOF]; 72 adversarial cases (n ≤ 400, all-(p−1), permutation·(p−1), dependent rows) = exact reference, both primes |
| Bareiss `det_mod_bigint` | klowpy.py:167 | Python ints, exact division, row swap on zero pivot, n = 0 → 1 | [PROOF] + same 72 cases (n ≤ 120) |
| Sage `matrix(GF(p), M).det()` | sage_det.py | minors stored as uint16: lossless because p < 2^16 (would wrap for p ≥ 2^16, D6) | [LIB]; cross-check only |
| dtype handling | klowpy.py:70, 88, 96, 130 | K uint32→int64 exact; C output uint32 → int64; specs int32 (letters < 16) | OK |
| **Silent coercion** | klowpy.py:70 `np.asarray(K, int64) % p` → uint32 | out-of-range, negative, float (truncated) and uint64 ≥ 2^63 (wrapped) K entries are silently reduced, so the C range check (−12) can never fire (D3). Soundness-neutral: C3–C5 and degree 15 all use the same coerced K, and Lemma 8.2 holds for whatever K passes; real data are uint32 in [0,p) (V10) | `driver_tests.log` (`Engine_add_coercion_of_K`) |
| Negative witness indices | check_level.py:75–80 | numpy would wrap them, but they are flagged (`wit_rows_range`, `wit_cols_range`) | OK |
| `identity_block` | klowpy.py:213 | exact integer comparison per unit vector; d = 0 → True | `driver_tests.log` |
| C5 with empty minor | check_level.py:109 | det := 1 only when len(wc) = 0 = c − dim (enforced by `wit_size`) | OK |
| recon15 | recon15.py | rows reshaped to (len,19): a wrong width cannot pass silently (size mismatch raises); det by numpy and Bareiss (all 169 have D ≤ 120); does **not** log archive sha256 or .so hash (D4) | — |

## 4. Task C: input-validation coverage of the klow pathway
"K-LOW" = where the original pathway (klow_v1.c + klowpy.py + check_level.py + recon15.py) checks the item;
"V-code" = the check in the new `validate_klow_inputs.py` (independent code: own partitions, corners, hook formula,
SYT enumeration by removing the largest entry, Miller–Rabin; imports nothing from K-LOW/K-LCHK/K-AUDIT/K-HARD).

| # | Item | Where the K-LOW pathway checks it | Verdict | New check |
|---|---|---|---|---|
| 1 | exactly the expected partitions, each once | degrees 8–14: `load_tower` asserts the set of shape names = partitions(d) (klowpy:127); a missing field → KeyError (fail-closed); extra fields ignored; duplicate zip members not detected. Degree 15: the list comes from `order15.txt`; no code checks that all 176 were certified (manual count in REPORT.md; `coverage.py` covers lvl logs only) | PARTIAL | V1: exact key sets, no duplicate members, certs/ = exactly the 176 files, cert `lam` = file name, lvl logs cover exactly the 463 shapes with all records ok and consistent A, recon15 log covers exactly the 176 with one ok record each |
| 2 | base-degree shapes use direct coordinates | implicit: `load_tower` defaults kind = base at d = 8; a stored kind = lift at d = 8 makes `klow_add_shape` fail (−7, no degree-7 children) | IMPLICIT (fail-closed) | V2: every μ ⊢ 8 is base; lift only for d ≥ 9 |
| 3 | direct/lifted kinds interpreted correctly | `load_tower` asserts kind ∈ {base, lift} (klowpy:132); missing kind at d > 8 silently = lift (archive convention for 9–13, D5); C: kind 0 = base (SYT/e_T), else lift | CHECKED | V3: scalar string in {base, lift}; default rule explicit |
| 4 | all removable corners present, correct order | C recomputes the corners from the partition and never reads the stored list (klow_v1:196–217); check_level compares stored and engine corners with its own (C1_stored_corners, C1_engine_corners); recon15 compares the certificate's corners | CHECKED | V4 (stored corners of every d ≥ 9 shape, incl. base kind; cert corners) |
| 5 | child dims match the stored child arrays | C: `tot` = Σ `SH[child].dim` (= columns of the registered child K) must equal c (−11); check_level C1_dim; recon15 compares `child_dims` and D with the stored deg14 dims | CHECKED | V5 |
| 6 | SYT complete, no duplicates | C enumerates SYT (`syt_rec`) and requires c = #SYT (−6); check_level requires c = hook-length f_μ (C1_nsyt); distinctness follows from the enumeration (one code per filling) | CHECKED | V6: own enumeration (different algorithm) = hook formula for all μ ⊢ 8..15 with f ≤ 5000; engine SYT code list = own list for all 56 base shapes |
| 7 | matrix shapes = coordinate counts | C: 0 ≤ dim ≤ c ≤ 4096 (−13), c = f or Σ child dims; check_level: spec width d+4 (C0), #wit rows = #wit cols = c − dim; recon15: rows reshaped to (D,19), #rows = D | CHECKED | V7 (also K 2-D, consistency of K-LOW log (c,dim,kind) with data) |
| 8 | correct multidegree | check_level C0 and recon15 C0 (letters in [0,ℓ), weight = λ) for every row actually used; C repeats it (−42, −43) | CHECKED (rows used) | V8: every stored row, used or not |
| 9 | cut points define 5 nonempty blocks | check_level/recon15 C0 (0 < c1 < … < c4 < d); C (−41) | CHECKED | V9 |
| 10 | entries valid field elements in [0,p) | K: **not checked** – klowpy:70 reduces mod p silently, so C's check (−12) cannot fire (D3; soundness-neutral). det_mod_p only compared for equality | MISSING (closed) | V10: integer dtypes, K ∈ [0,p), strict-integer JSON, det ∈ [0,p) |
| 11 | witness indices in range and distinct | check_level: `wit_size`, `wit_rows_range`, `wit_cols_range` (75–80); degree 15 uses all D rows (no indices) | CHECKED | V11 |
| 12 | same prime, same lower-degree archive | prime: constant P = 65521 in klowpy, one `klow_init` per process, cert p checked by recon15. Archive: lvl logs record sha256 of deg8..14; recon15 records **no** sha (D4); no primality/range check of p in C (D2) | PARTIAL | V12: p prime, 15 < p < 2^16, dir name p<p>, cert p/n/deg/base/format, cert `tower_dir` names a p<p> archive, every file's sha256 = manifest = sha256 recorded by every K-LOW lvl run; plus the instrumented rebuild reproduces recon15's B bit-identically from the current files |
| 13 | stored data cannot redirect to another child or basis | C finds children by partition arithmetic (λ − e_a) among shapes registered under their own npz names; stored corners/children/child_dims/`tower_dir` are only compared or ignored; the degree-15 basis is K = I built by recon15, not read | CHECKED by construction | V13: exact key sets (no extra npz fields, no extra cert keys), children = λ − e_a |

Real data: `logs/validate_p65521.out` (VALIDATION OK; 463 shapes, 176 certificates, 433,417 atomic checks,
with `--klow-logs ../K-LOW/logs --manifest ../K-LOW/logs/inputs_klchk.sha256 --engine-so build/klow_v1_instr.so`).
Bonus: the p65519 archive also validates statically (`logs/validate_p65519_nologs.out`); klow has not been run at 65519.

Corruption suite (`tests/run_corrupt.py`, results `tests/results.jsonl`, per-case logs `tests/logs/`, copies in
`tests/tmp/`): **38/38 as expected**.

| Case | Item | Corruption | Expected | rc | Codes reported | OK |
|---|---|---|---|---|---|---|
| control | - | unmodified symlink copy | pass | 0 |  | yes |
| v1_drop_shape | 1 | deg12: all arrays of shape 5-4-2-1 removed | reject with V1 | 2 | V1,V12,V5 | yes |
| v1_extra_shape | 1 | deg11: arrays for a non-partition key 3-4-4 added | reject with V1 | 2 | V1,V12 | yes |
| v1_dup_member | 1 | deg9: a second zip member with the same name 4-3-1-1|K.npy appended | reject with V1 | 2 | V1,V12,V5,V7 | yes |
| v1_missing_cert | 1 | certs: cert_5-4-3-2-1.json removed | reject with V1 | 2 | V1 | yes |
| v1_cert_lam_field | 1 | cert_9-3-3.json: lam field says 9-3-2-1 | reject with V1 | 2 | V1,V12 | yes |
| v2_deg8_lift | 2 | deg8: shape 5-3 given kind=lift (+corners) | reject with V2 | 2 | V12,V13,V2,V7 | yes |
| v3_bad_kind | 3 | deg14: kind of 10-2-1-1 = 'direct' | reject with V3 | 2 | V12,V3 | yes |
| v3_kind_array | 3 | deg14: kind of 5-4-3-2 stored as 1-element array ['lift'] | reject with V3 | 2 | V12,V3 | yes |
| v4_corners_reversed | 4 | deg11: corners of 4-3-2-1-1 reversed | reject with V4 | 2 | V12,V4 | yes |
| v4_cert_corner_missing | 4 | cert_5-4-3-2-1.json: last corner dropped | reject with V4 | 2 | V12,V4 | yes |
| v5_child_dim | 5 | deg12: one column dropped from K of 4-3-2-1-1-1 (its parents at deg13 no longer match) | reject with V5 | 2 | V12,V5,V7 | yes |
| v5_cert_child_dims | 5 | cert_6-3-3-2-1.json: child_dims[0] += 1 | reject with V5 | 2 | V12,V5 | yes |
| v5_cert_D | 5 | cert_7-4-2-2.json: D += 1 | reject with V5 | 2 | V12,V5,V7 | yes |
| v6_base_rows | 6 | deg14: base shape 10-2-1-1 K with one row removed (c = f-1) | reject with V6 | 2 | V12,V6,V7 | yes |
| v6_deg8_rows | 6 | deg8: base shape 4-2-1-1 K with a duplicated row (c = f+1) | reject with V6 | 2 | V12,V6,V7 | yes |
| v7_spec_width | 7 | deg10: specs of 4-3-2-1 get an extra column | reject with V7 | 2 | V12,V7 | yes |
| v7_K_1d | 7 | deg13: K of 4-3-2-2-1-1 flattened to 1-D | reject with V7 | 2 | V12,V5,V7 | yes |
| v7_witcols_len | 7 | deg12: wit_cols of 3-3-2-2-1-1 truncated by one | reject with V7 | 2 | V12,V7 | yes |
| v7_cert_rowlen | 7 | cert_8-4-2-1.json: one row shortened to 18 entries | reject with V7 | 2 | V12,V7 | yes |
| v8_weight | 8 | deg13: one letter of a witness spec of 5-3-2-1-1-1 changed (weight broken) | reject with V8 | 2 | V12,V8 | yes |
| v8_cert_letter | 8 | cert_11-4.json: a letter set to 2 (>= l(lambda)=2) | reject with V8 | 2 | V12,V8 | yes |
| v9_equal_cuts | 9 | deg11: witness spec of 3-3-2-2-1 with c1 = c2 | reject with V9 | 2 | V12,V9 | yes |
| v9_cert_cut_end | 9 | cert_9-3-3.json: c4 = 15 (empty last block) | reject with V9 | 2 | V12,V9 | yes |
| v10_K_eq_p | 10 | deg12: one K entry of 4-3-2-1-1-1 set to p | reject with V10 | 2 | V10,V12 | yes |
| v10_K_float | 10 | deg9: K of 4-3-1-1 stored as float64 | reject with V10 | 2 | V10,V12,V5 | yes |
| v10_K_negative | 10 | deg10: K of 3-3-2-1-1 as int64 with one entry -1 | reject with V10 | 2 | V10,V12 | yes |
| v10_cert_det | 10 | cert_6-3-3-2-1.json: det_mod_p = p | reject with V10 | 2 | V10,V12 | yes |
| v10_cert_float | 10 | cert_7-4-2-2.json: a row entry written as 1.0 | reject with V10 | 2 | V10,V12 | yes |
| v11_witrow_range | 11 | deg12: a witness row index of 4-4-2-1-1 set to #specs | reject with V11 | 2 | V11,V12 | yes |
| v11_witcol_dup | 11 | deg13: wit_cols of 4-3-3-2-1 with a repeated index | reject with V11 | 2 | V11,V12 | yes |
| v12_cert_prime | 12 | cert_5-4-3-2-1.json: p = 65519 | reject with V12 | 2 | V12 | yes |
| v12_archive_changed | 12 | deg9.npz: a valid extra (non-witness) spec row appended to 4-3-1-1; data still well-formed, but the archive is not the one K-LOW checked | reject with V12 | 2 | V12 | yes |
| v12_dirname | 12 | unmodified data in a directory named p65519 | reject with V12 | 2 | V12 | yes |
| v12_tower_dir | 12 | cert_9-3-3.json: tower_dir names .../p65519 | reject with V12 | 2 | V12 | yes |
| v13_cert_children | 13 | cert_6-3-3-2-1.json: children[0] replaced by another partition of 14 with the same dim slot | reject with V13 | 2 | V12,V13 | yes |
| v13_cert_extra_key | 13 | cert_8-4-2-1.json: extra key 'K' (an embedded basis) | reject with V13 | 2 | V12,V13 | yes |
| v13_npz_extra_field | 13 | deg14: extra array '5-4-3-2|basis' | reject with V13 | 2 | V12,V13 | yes |

(V12 is co-reported whenever an archive file changes, because its sha256 no longer matches the K-LOW logs and manifest.)

## 5. Paper cross-check (Lemma 8.2, §9.4–9.5)
- Lemma 8.2 (C0)–(C5) match `check_level.py` exactly (C0 :81–87, C1 :55–68, C3 :100, C4 :104, C5 :106–116); C2
  (correct evaluation) is the audited evaluator. The paper's "direct kind: T_j in the stored order" is realised as
  SYT sorted by base-16 code inside klow (a labelling, recomputed, not stored), consistent with Remark after Lemma 8.2.
- (C1) "every μ ⊢ 8 has direct kind" and "lift kind ⇒ d ≥ 9" are enforced only implicitly in K-LOW (a lift shape at
  degree 8 fails registration with −7); now explicit (V2).
- §9.4 counts (446 minors, numpy + Bareiss ≤ 120 + Sage; 176 certificates numpy + Bareiss; 169 B identical) are
  consistent with K-LOW's logs; K-KLAUD re-derived 70 B matrices bit-identically.
- **§9.5 (T4) is now out of date**: it says the klow.c bounds "have not been audited separately". Suggested text:
  "For klow.c the bounds were audited separately (K-KLAUD/AUDIT-KLOW.md): every unreduced accumulator is below
  8192·(p−1)^2 < 2^45; an instrumented rebuild reproduced all stored-kernel witness matrices (and the degree-15
  matrices) bit-identically with no wrap-around, and sanitizer runs were clean."

## 6. Defects found (none affects soundness)
| ID | Location | Description | Impact |
|---|---|---|---|
| D1 | klow_v1.c 100–101, 118, 142, 189, 220, 321, 333, 359–360, 395 | malloc/calloc/realloc results not checked (only the arena is) | out-of-memory → NULL dereference → crash (fail-stop, never a silent value) |
| D2 | klow_v1.c 165–169 | `klow_init` accepts any p (no primality, no p < 2^16 check); bounds proved for p < 2^16 | none: Python fixes p = 65521; inverses verified; V12 checks p |
| D3 | klowpy.py:70 | silent reduction/truncation of K (see §3) bypasses C's range check | soundness-neutral (consistent interpretation); now V10 |
| D4 | recon15.py | no sha256 of the archive or the engine in the log; coverage of all 176 and of all 463 not checked by code (manual count; `coverage.py` covers only lvl logs) | traceability only; closed by V1/V12 and by the bit-identical reproduction of B |
| D5 | klowpy.py:131 | a missing `kind` array at d > 8 silently means `lift` (it is the archive's convention for degrees 9–13) | none; V3 makes the rule explicit |
| D6 | sage_det.py / check_level.py:119 | minors stored as uint16 (lossless only for p < 2^16) | none at 65521/65519 |
| D7 | klow_v1.c (err paths) | after an error, partially computed Φ values may be memoised; harmless because `err_flag` is sticky and aborts the run | none |
| D8 | klow_v1.c 393–410 | `klow_raw_word` / `klow_phi_word` do not validate letters | not on the soundness path (self-tests only) |
Also noted: `sage_det.py` was edited after the failed degree-14 pipeline step (`sage14 rc=1`); `SRC.sha256` records
the final version; it is a cross-check only.

### 6.1 Per-defect justification and disposition (addendum, post-publication audit, 2026-12-07)

**No defect was corrected in code.** `klow_v1.c` and the drivers are left exactly as executed, so the audited source still reproduces the executed library byte for byte (§1). Each defect falls into one of three classes:
- **(F) fail-stop:** it can only abort a run;
- **(N) not reachable or lossless:** it does not occur on the soundness path, or loses no information for the primes used;
- **(V) closed by an external check:** the independent validator `code/klow/validate_klow_inputs.py` (items V1–V13), run as `scripts/05_validate_klow.sh`, rules it out for the validated inputs.

In every case the question is the same: could the defect make the chain report PASS when hypothesis (H) is false?

| Defect | Class | Why it cannot give a false PASS |
|---|---|---|
| D1: unchecked malloc/calloc/realloc | F, for the runs performed | A failed allocation returns NULL. The next write through it faults, and the process dies without writing an `ok` record, so the run fails. Caveat: for a very large array, an offset beyond the unmapped low pages could in principle reach mapped memory. A universal fail-stop guarantee therefore rests on platform behaviour. For the runs actually performed, the following rule out a silent allocation failure: (i) Linux overcommit, under which the process is killed rather than handed NULL; (ii) the instrumented rebuild reproduced the K-LOW results sha256-identically on every shape it evaluated; the ASan/UBSan runs, which trap NULL dereferences, were clean; and two independent clean-room runs passed; (iii) all 169 non-empty degree-15 B matrices agree entry by entry with two evaluators that share no code with klow (indep_eval and lift.c). |
| D2: `klow_init` accepts any p | N + V | The driver passes the constant p = 65521. recon15 checks the certificate's p. V12 checks that p is prime with 15 < p < 2^16. Every modular inverse used is verified in C (inv·D ≡ 1). The arithmetic bounds are proved for p < 2^16. |
| D3: silent reduction of K mod p in `klowpy.py` | N + V | The checks C0–C5 and the degree-15 step all use the same reduced K, and Lemma 8.2 holds for whatever K passes them. So the reduction cannot make a false statement pass: it only changes which K is checked. V10 also confirms that the stored K are integer arrays already in [0,p), so on the archived data the reduction is the identity. |
| D4: recon15 logs no archive/engine sha256; coverage counted by hand | V | This affects traceability only, not computed values. Closed by: V1/V12 (every file's sha256 = the manifest = the sha256 recorded by the K-LOW level runs); `scripts/00_check_manifest.sh`; the count lines printed by `scripts/10_klow_chain.sh` (463/463 shapes, 176/176 certificates); and the bit-identical reproduction of B by the instrumented rebuild from the current files. |
| D5: a missing `kind` at d > 8 defaults to `lift` | N + V | The checks verify C0–C5 in the interpretation actually used, and Theorem L / Lemma 8.2 apply to either interpretation. A wrong kind can therefore only make a check fail. V3 also checks that every stored kind is `base` or `lift` and applies the default rule explicitly (archive convention: degree 8 base; degrees 9–13 lift; degree 14 explicit, 34 base and 101 lift). |
| D6: Sage minors stored as uint16 | N | Entries lie in [0,p) with p ≤ 65521 < 2^16, so storage is lossless. Sage is also only a cross-check; numpy and Bareiss decide the result. |
| D7: partial Φ values memoised after an error | F | `err_flag` is reset only in `klow_init` (once per process). After any error, every later call returns the nonzero flag (`klow_rows` checks it per row), and `klowpy.py` raises `RuntimeError` on any nonzero return. A run with an error therefore cannot complete and cannot write an `ok` record. |
| D8: `klow_raw_word`/`klow_phi_word` do not validate letters | N | Not called by `check_level.py` or `recon15.py`; used only by the self-tests. Every result on the soundness path comes from `klow_add_shape`/`klow_rows`. |

**Summary:**
- Corrected in code: none.
- Fail-stop: D1 (for the runs performed, with the caveat above) and D7.
- Not reachable or lossless: D6 and D8; D2, D3 and D5 also belong here.
- Closed for the validated inputs by the independent validator: D2, D3, D4 and D5.

## 7. Resulting minimal TCB (klow chain at p = 65521)
1. Mathematics (paper (T1)), including Lemma 8.2 and Kuzmin's lower bound.
2. `klow_v1.c` as compiled into `klow.so` (byte-reproducible), evaluating the entries ⟨r, η_j⟩ and B correctly
   (C2) — validated by literal constructions (K-LOW selftests) and by agreement with indep_eval; its fixed-width
   arithmetic is now proved overflow-free for p < 2^16 (§2) and checked by instrumentation on all evaluated real data.
3. Drivers: `klowpy.py` (load_tower, Engine, det_mod_np, det_mod_bigint, identity_block), `check_level.py`,
   `recon15.py`. Eliminators: numpy elimination on every minor, plus Bareiss on all degree-15 matrices and on 241
   lower minors; Sage is a cross-check, not needed (numpy and Bareiss are proved exact here).
4. Inputs: the K-LOW pathway's own checks cover items 1–9, 11 and 13 (with 1, 2 and 12 partly implicit or manual);
   `validate_klow_inputs.py` closes items 10 and 12 and makes 1–3 explicit. It is a guard, not a new trusted
   computation: its pass on the real data is recorded in `logs/validate_p65521.out`.
5. Python, numpy (int64 matmul exactness), gcc, the hardware; data identity by sha256.
Not trusted: lift.c and its verifiers, FFPACK, the RNG, indep_eval (cross-check only), Sage (cross-check only).

## 8. Files
- Scripts: `build/klow_fmemo_instr.c`, `build/klow_v1_instr.c`, `run_adv.sh`, `run_instr15_rest.sh`, `run_instr_all.sh`, `run_manage.sh`, `run_san.sh`, `src/adv_test.py`, `src/bounds.py`, `src/check_level.py`, `src/driver_tests.py`, `src/fill_report.py`, `src/klowpy.py`, `src/make_instr.py`, `src/recon15.py`, `src/run_instr.py`, `src/sage_det.py`, `src/summarize.py`, `tests/run_corrupt.py`, `validate_klow_inputs.py`
- Builds: `build/*.so` (instrumented, ASan, repro)
- Logs: `logs/` (repro, sha checks, bounds, build, warnings, instr/, adv/, san/, validate_*, corrupt_suite.out, driver_tests.log, summary.json); `tests/results.jsonl`, `tests/logs/`
