# Trusted computing base (TCB) for N(5) = 15

This file says exactly what must be correct for the archived data to prove N(5) = 15.
Paper references are to the v3 manuscript in `paper/` (`paper.pdf`).

## The claim being certified

For every partition λ ⊢ 15, the multiplicity m_λ of the Specht module S^λ in the multilinear part of degree 15 of the
relatively free algebra Q⟨X⟩/(x^5) is zero (paper Cor. 2.3). With Kuzmin's lower bound this gives N(5) = 15.

## Minimal TCB (the "K-LOW chain" at p = 65521)

1. **Mathematics** (paper §§2–8):
   - the reduction to multiplicities (Lemma 2.1, Lemma 2.2, Cor. 2.3);
   - the highest-weight reformulation and polytabloids (Lemmas 3.1–3.3, Cor. 3.4);
   - the mod-p → Q argument (Lemma 3.5);
   - the modular inputs (Lemma 4.1, Lemma 4.2 "G2", which needs p > d);
   - the lift and its highest-weight property (Def. 5.2, Prop. 5.3);
   - the Pieri decomposition (Prop. 6.1) and Theorem L (Thm 6.2);
   - the tower lemma (Lemma 7.1);
   - the sufficiency lemma for the stored data (Lemma 8.2; also `reports/K-LOW/SUFFICIENCY.md`);
   - the literature inputs flagged in the paper: semisimplicity of S(ℓ,d) for p > d, James's standard basis theorem,
     Schur–Weyl duality, and Pieri's rule;
   - Kuzmin's lower bound N(5) ≥ 15. It is cited via secondary sources; Kuzmin's paper was not seen.
2. **One correct row evaluator:** `code/klow/src/klow_v1.c`, compiled to `build/klow.so`, together with its driver
   `klowpy.py`. It must compute
   - the pairings ⟨r, η⟩ of an s_5 relation r with polytabloids, and
   - the lifted vectors (adjoint recursion),

   exactly as defined in the paper (Lemma 3.3(b), Def. 5.2, "Adjoint form").
3. **The check scripts:**
   - `check_level.py` implements checks C0–C5 of Lemma 8.2 per shape;
   - `recon15.py` implements the degree-15 certificate checks of Theorem L: all corners, D_λ = Σ child dims, valid row
     specs, and det B ≠ 0 mod p.
4. **Elimination.** Witness determinants are computed by numpy modular elimination (`klowpy.det_mod_np`). They are
   cross-checked by:
   - big-integer Bareiss (for minors of size ≤ 120);
   - Sage `matrix(GF(p)).det()` (FLINT/LinBox) for all 446 non-empty witness minors of degrees 8–14.

   Every degree-15 determinant is computed by numpy and by Bareiss (all D_λ ≤ 120).
5. **Arithmetic.** Residues are < p = 65521 < 2^16. The klow.c source header argues that every uint64 accumulator stays
   below 2^45. This bound was **not** separately audited; the audit in `reports/K-AUDIT/AUDIT-ARITH.md` covers lift.c and
   the verifiers.
6. **Platform:** Python, numpy, gcc, Sage, and the hardware (versions in `DEPENDENCIES.md`).
7. **Data identity:** the checks read exactly the files in `data/p65521/` (sha256 in `MANIFEST.sha256` and
   `data/SHA256-p65521.txt`; `check_level.py` logs the sha256 of each `deg*.npz` it loads).

## Not trusted by the minimal TCB

- the producer (`code/lchk-verifier/lchk/tower.py`) and its eliminator (FFPACK);
- the random number generator, since every row is stored explicitly;
- the original C engine `code/lchk-verifier/lchk/lift.c`;
- `eng.py`, `kcore.py`, `pyeval.py`;
- the verifiers `verify_certs.py` and `verify_certs_v2.py`;
- the audit evaluator `code/kaudit/indep_eval.py`;
- the production pipeline (not archived).

These components give *redundant* evidence:

- **Chain (b):** the original engine plus the verifier passed the whole chain at both primes (levels ii and iv), and the
  hardened verifier passed at 65521. This is an alternative complete chain, with lift.c in place of klow.c in item 2.
- **Audit evaluator:** `indep_eval.py` rebuilt all 176 degree-15 matrices. Its 169 non-empty B matrices are identical,
  entry by entry, to klow's (`data/indep_eval_B/`, compared by `recon15.py`).
- **C engine:** lift.c's B matrices are identical to indep_eval's on all 169 non-empty certificates (309,211 entries, 0
  mismatches; `results/original/K-REC41/compare_entries.*`). So klow.c = indep_eval = lift.c entry by entry at degree 15.

## Residual risks (see also paper §14 and §9.5)

- **Shared misreading of the specification.** klow.c and lift.c were written by different agents from the same
  mathematical specification. A common misreading is mitigated by tests against literal constructions:
  - polytabloids expanded as word vectors;
  - forward lifts in exact rationals;
  - the highest-weight property;
  - the D+1 negative control;
  - a literal degree-8 check of all 2444 stored rows with no engine.

  The lift formula also agrees with Macaulay2 PieriMaps on 46 cases (`reports/K-NOV2/PIERIMAPS.md`).
- **klow.c arithmetic.** Audited separately (`reports/K-KLAUD/AUDIT-KLOW.md`): every unreduced accumulator is ≤ 8192·(p−1)² < 2^45; the executed library is reproduced byte for byte from the audited source; an instrumented run (degrees 8–13 complete, 127/135 at degree 14, 91/176 at degree 15; 0 wraps) and sanitizer runs found no wrap-around or error. Eight robustness defects were found (D1–D8); none can produce a wrong value without the run failing.
- **No human review.** No human expert has reviewed the mathematics or the code.
- **No formal verification.** Nothing has been formally verified.
