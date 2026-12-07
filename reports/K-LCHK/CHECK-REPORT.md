# K-LCHK check report: independent re-implementation of the Theorem-L lift test (Kuzmin, nil exponent 5, degree 15)

Run window: 2026-12-06 12:19:51 UTC → 15:58 UTC (cap 4 h).
Folder: `probes/R2/K-LCHK/` (nothing written outside it).

**What I did not read:** any production code (K-LIFT1 src/scripts, K-D14 scripts/tests, K-RUN src, P-C scripts, kz*.c, klift.c, kd14.py).

**What I read:**
- K-D14/RESULT-OR-GAP.md and K-LIFT1/RESULTS.md (the mathematics);
- K-LREV/REVIEW.md (after the coordinator's message);
- K-CHK code, reused: polytabloid pairing reference `kcore.py` and the FFPACK ctypes binding;
- K-LIFT1/logs/{tower14_table, D_lambda_open, d15_certified}.md and K-CHK controls.log, **only after my own degree-14 and degree-15 numbers existed**.

**Not claimed:** "N(5)=15 proved". The report says what was verified.

## 1. Verdict summary
| Gate | Verdict |
|---|---|
| Task 1, Theorem L re-derivation (DERIVATION-L.md) | **Agree.** No real flaw. Cosmetic points: D(b) ≤ 14, not 15. "Ñ^tow ⊆ Ñ^direct always" (RESULTS §1.3) is not true in general but not load-bearing. Lemma G2 added. |
| T1: column↔SYT map and pairing sign, end to end (C engine vs K-CHK's pure-Python pair_word vs literal polytabloid vectors) | **PASS.** 75 shapes, 2340 words, 0 mismatches |
| T2: v_a(h) is highest weight; lifted span has dimension Σ_a f_{λ−ε_a} = f_λ; 1-level and 2-level lifts, all λ ⊢ d ≤ 7 | **PASS.** The "noproj" variant fails, as it must |
| n=3 (N=6), base 3 → 6, p = 65521 and 65519 | **PASS.** 26/26 tower dims = direct deficits (exhaustive relations where ≤ 20k rows). All 11 λ ⊢ 6 FULL. Degree 5: 3 nonzero deficits reproduced |
| n=4 (N=10), base 4 → 10, both primes | **PASS.** 132/132 at 65521. At 65519, 131/132: the one mismatch, (1^10), is direct-side undersampling (5000 rows give 0 = tower). All 42 λ ⊢ 10 FULL. Degree 9: all 23 nonzero λ reproduced |
| n=5, degrees 8–11 vs direct (f ≤ 2500, p=65521) | **PASS.** 150 compared. 2 sampled-direct mismatches, (2,1^7) and (3,1^8); both resolved by 20000-row direct runs at both primes, which equal the tower (5 and 14) |
| n=5 degree 14 vs known deficits | **PASS (with one sound inflation).** 134/135 d_μ equal to K-LIFT1's tower, at both primes. All 47 P-C direct deficits and all 58 K-CHK direct deficits equal. (1^14): K-LCHK 1 vs 0. That shape is a direct-kernel shape with undersampled rows; it is a superset, hence sound, and it only enlarges D for (2,1^13) and (1^15). Degree-13 and degree-14 dims are identical at both primes (0 disagreements). Max d_ν(13) = 145, max d_μ(14) = 33, Σ_{μ⊢14} d_μ = 1249 |
| Negative controls (n=4 d9/d10, n=3 d5/d6), logs/controls.log | **PASS.** Each one breaks agreement as required (table §4) |
| Under-sampled rows | **PASS.** D−3 rows give a deficient rank in every tested λ |
| Corrupted relation (s_5 minus one ordering) | **DETECTED** by the regression one degree below N (n=4 d9: 23 false zeros; n=3 d5: 3). See the caveat in §4 |
| Verifier tamper tests (logs/tamper.log) | **PASS.** 5/5 tampered copies rejected: changed det, duplicated row, dropped corner, changed kernel entry, dropped kernel column |
| **Degree 15, p = 65521** (≠ production primes) | ****176** / 176 λ FULL** (rank B = D_λ, nonsingular D_λ×D_λ minor; det by FFPACK and by numpy elimination) |
| **Degree 15, p = 65519** (≠ production primes) | ****110** / 176 λ FULL**, 66 not done (time cap). None deficient |
| Agreement with production D_λ and verdicts (all λ computed at either prime) | **Verdicts: 176/176 agree** (production: candidate ZERO for all 176). **D_λ: 174/176 equal.** The two differences are (2,1^13) and (1^15): D = 1 here vs 0 in production. Both come from the inflated (1^14) child, and both are still FULL (rank 1). At p=65519, every computed λ has the same D as at 65521. |
| Certificate verification | - **p = 65521: 176/176 certificates verified OK** by verify_certs.py. Each B minor was rebuilt from explicit row specs; det ≠ 0 by numpy elimination and by FFPACK, equal to the stored det; corners and D checked. Logs: logs/verify_p65521_certs_*.jsonl.
- Kernel re-checks: degrees 8–13 at p65521 (328 shapes, 0 bad) and degrees 8–12 at p65519 (227, 0 bad).
- Not re-verified by the verifier: the degree-14 kernels (both primes) and the degree-13 kernels at p65519. These rely on in-run witnesses.
- The p = 65519 certificates were not verified.
- Tamper tests: 5/5 rejected. |

## 2. Pipeline (all own code)
- **lchk/lift.c** (C, own): the recursion-form lift functional Φ/Ψ, memoised per shape; polytabloid DFS pairing; relation rows s_5(cut(w)).
  - The relation spec is a random shuffle of the weight multiset plus 4 distinct cut points (seeded per row).
  - It also implements the adversarial modes and explicit-spec row evaluation.
- **lchk/eng.py**: kernels by its own numpy Gauss–Jordan mod p. Every kernel is certified by:
  1. A·K = 0 exactly;
  2. an identity block in K;
  3. an independent rank witness: a (cols − d)-minor with det ≠ 0, chosen by FFPACK row/col rank profiles, det by FFPACK and by numpy when ≤ 400.
  - An early FFPACK-RREF-based kernel extractor was **caught by check 1** (wrong column-permutation decoding) and replaced. That is evidence that the checks bite.
- **lchk/tower.py**:
  - base degree **d₀ = 8** with direct kernels (f ≤ 90);
  - degrees 9–13 lifted (all corners, full child bases);
  - degree 14 hybrid: lifted, except the 34 shapes with f ≤ 2100, which are direct;
  - degree 15: Theorem-L B test with D_λ + 10 rows of R_15, topped up if needed (never needed).
  - Lifted rank computations are ≤ ~1500 columns; no large dense elimination anywhere (K-LREV C2).
- **lchk/pyeval.py**: an independent pure-Python **chain-form** evaluator, used for spot checks of the C engine.
  - 336 rows at n=4 and 97 (p65521) + 66 (p65519) rows at n=5 degrees 9–13: **0 mismatches**.
- **verify_certs.py** + CERTS.md: the certificate format and what is recomputed versus trusted.
- Primes 65521 and 65519. Both differ from production (32003, 31991). Both are > 15.

## 3. Degree-15 results
Full table: results/top_table.md. Comparison: results/compare_production.md.
- p = 65521: all 176 λ ⊢ 15 have full column rank, rank B = D_λ. D_λ ∈ [0, 120]; max at (5,4,3,2,1) with D=120; Σ D_λ = 5351. D_λ + 10 sampled R_15 rows always sufficed (no top-up needed).
- p = 65519: 110 of 176 λ were done before the time cap, all FULL with the same D_λ as at 65521. The 66 not done are the costliest (many-part) shapes. **Not done** for those 66 at this prime.
- The degree-13 and degree-14 kernel dimensions are identical at the two primes (independent row seeds: 21 vs 37).
- For every FULL λ a certificate was written: certs/cert_<λ>.json under data/p65521 and data/p65519, holding the D_λ explicit row specs of a nonsingular minor and det mod p.

## 4. Controls (counts of λ; "FZ" = false-zero direction, "FNZ" = false-nonzero)
| variant | n=4 d=9 (30 λ, 23 nonzero) | n=4 d=10 (42) | n=3 d=5 (7, 3 nonzero) | n=3 d=6 (11) |
|---|---|---|---|---|
| baseline | 0 wrong | 0 | 0 | 0 |
| noproj (no lowering terms) | 23 FZ | 0 | 3 FZ | 0 |
| drop last corner | 22 FZ | 0 | 3 FZ | 0 |
| right-multiplied rows only (no R_d) | 27 FNZ | 36 FNZ | 6 FNZ | 7 FNZ |
| left-multiplied rows only (no R_d) | 19 FNZ | 16 FNZ | 4 FNZ | 2 FNZ |
| corrupted relation (whole tower) | 23 FZ | 0 | 3 FZ | 0 |
| D−3 rows | 23 FNZ (deficient) | 17 FNZ | – | – |

- These reproduce K-D14's adversarial counts exactly (A3 23/23; A5 27/30, 36/42, 7/11; A1 19/30, 16/42, 2/11).
- **Caveat.** A corrupted relation (a non-relation) and the false-zero adversaries (noproj, dropped corner) are invisible at the critical degree, where everything is zero anyway. They are detected only by the regressions where m ≠ 0 (degree N−1) and by the n=5 degree-8–14 comparisons with direct deficits.
- The R_d-dependence was also confirmed at n=5 via the right/left-only variants at n=3/n=4. **Not done:** n=5 degree-15 adversarial runs (time).

## 5. Gaps / disagreements with RESULT-OR-GAP.md and RESULTS §1.3
- **No real flaw found.** Theorem L, the Pieri decomposition argument, superset soundness and the tower lemma all re-derived (DERIVATION-L.md §1–4).
- Cosmetic, matching K-LREV:
  - the D(b) bound is 14, not 15;
  - "Ñ^tow ⊆ Ñ^direct always" is false in general (different sampled rows); not used;
  - Lemma G2 (e_i-kernel = primitive vectors for d < p) should be stated explicitly; done in DERIVATION-L §1.
- Additional remark. Rows need only be R_d samples. The decomposition I_d = I_{d−1}⊗V + V⊗I_{d−1} + R_d is not needed for soundness. K-CHK Lemma 1 (R_d already spans I_d) explains why R_d rows alone reach completeness. Mixing direct and lifted kernels at a level is sound (DERIVATION-L §4).

## 6. Resources
- Cores 0–7 only, ≤ 4 concurrent single-threaded processes, nice 15, systemd scopes MemoryMax 16–24 G.
- Peak RSS per process ≈ 20 GB (first degree-13 attempt, killed and re-run with memo limits). Afterwards ≤ ~8 GB per process. MemAvailable stayed ≥ 56 GiB as observed.
- Cores 8–23 were not used, because K-RUN was still running. PAUSE.B was not created.
- Wall time ≈ 3 h 38 min (12:19:51 → 15:58 UTC).

## 7. Not done / limitations
- **p = 65519 degree-15 test: 66/176 λ not done** (time cap). The other 110 are FULL. A second-prime confirmation of all 176 λ by K-LCHK is NOT available.
- **Certificate verification (verify_certs.py), p = 65521:**
  - **All 176/176** certificates were independently re-checked: rows rebuilt from explicit specs, B minor det ≠ 0 by numpy elimination and by FFPACK, equal to the stored det, corners = all removable corners, D = Σ child dims.
  - Three verifier processes were OOM-killed at the 16 G scope limit on heavy shapes; those shapes were re-run one per process, and all passed.
  - **p = 65519 certificates: not verified.**
- **Re-check of stored kernels by the verifier:**
  - p = 65521, degrees 8–13: all 328 shapes re-verified, 0 bad, 97 C-vs-Python spot checks with 0 mismatches.
  - p = 65519, degrees 8–12: 227 shapes, 0 bad, 66 spot checks.
  - **Degree-14 kernels (both primes) and degree-13 kernels at p = 65519 were NOT re-verified by the verifier.** They carry only the in-run checks (A·K = 0 exact, identity block, witness minor det ≠ 0 by FFPACK, plus numpy det when the minor is ≤ 400).
  - Those in-run checks are the same mathematical witnesses, computed by the producing process.
- Python chain-form spot checks of degree-14 and degree-15 rows: not done (too slow in pure Python). The C top-level Ψ uses the same code path as the spot-checked levels.
- The verifier trusts the C engine for full row evaluation (see CERTS.md). Literature inputs (semisimplicity range, James) are cited without theorem numbers.
- n=5 degree-15 adversarial runs: not done (n=3/n=4 adversarial suite done).
- (1^14) is a sound but non-sharp kernel (undersampled direct rows).

## 8. Files
All paths are relative to `probes/R2/K-LCHK/`.
- Docs: `DERIVATION-L.md`, `CERTS.md`, `CHECK-REPORT.md`.
- Code:
  - `lchk/lift.c` (+ built `lchk/liblift.so`), `lchk/eng.py`, `lchk/tower.py`, `lchk/pyeval.py`;
  - `lchk/kcore.py` and `lchk/ffpack.py`, copied from K-CHK;
  - `verify_certs.py`.
- Tests and drivers: `tests/test_engine.py` (T1/T2), `tests/regress.py`, `tests/direct_check.py`, `tests/controls.py`, `tests/tamper.py`, `tests/summarize.py`, `tests/compare_production.py`, `tests/*.sh` (launch/merge/verify helpers).
- Data:
  - `data/p65521/`, `data/p65519/`: `deg8.npz … deg14.npz`, `shapes14/`, `certs/cert_<λ>.json`, `tower.jsonl`, `top_part*.jsonl`, `cert_order.txt`;
  - `data/reg_n3_*`, `data/reg_n4_*` (regression towers and certs);
  - `data/ctl_*` (controls); `data/tamper_*`; `data/hyb_test`; `data/resume_test`.
- Results: `results/top_table.md`, `results/dims_13_14.md`, `results/compare_production.md`, `results/summary.json`.
- Logs: `logs/test_engine.log`, `logs/regress.log`, `logs/controls.log`, `logs/tamper.log`, `logs/verify_*.jsonl`, `logs/run_*.out`.
