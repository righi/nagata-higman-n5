# K-LOW report (saved by the orchestrator; written by the K-LOW agent)

The K-LOW agent was not allowed to write this file, so the orchestrator saved its final report here, condensed. Before saving, the orchestrator checked the key counts against the logs (see the verification note at the end).

## Result
- **Degrees 8–14:** all 463 stored kernels at p=65521 pass checks C0–C5 of SUFFICIENCY.md, with 0 failures.
- **Degree 15:** all 176 certificates were rebuilt from those kernels with the new evaluator `src/klow.c`, with 0 failures.
- **No use of lift.c:** lift.c was not read and not called, not even as an oracle.
- **What follows.** Given the mathematics, the implication "m_λ=0 for all 176 λ⊢15" no longer depends on lift.c, eng.py, kcore.py, verify_certs.py, FFPACK or the K-LCHK random number generator.

## The checks (SUFFICIENCY.md)
Each check applies per shape:
- **C0:** each witness spec is a valid s_5 specification of the correct weight.
- **C1:** the corners are complete, and the number of columns equals the sum of child dimensions (or f_μ for a base shape).
- **C2:** the witness-row entries are computed independently.
- **C3:** A_W·K ≡ 0 mod p.
- **C4:** K contains an identity block, so rank K = d.
- **C5:** the witness minor has nonzero determinant.

**Lemma.** C0–C5 imply col K = ker A_W. Together with the tower lemma (paper Lemma 7.1) and Lemma 4.2(d), this gives HW_μ(J_d^⊥) ⊆ N_μ at every degree. Theorem L, applied to the degree-15 minors, then gives m_λ = 0.

## Evidence (logs in K-LOW/logs)
**Literal self-tests (selftest.log), 0 mismatches throughout:**
- pairing against literally built James polytabloids: 55,613 words;
- random towers against explicit forward lifts in exact rationals: 87,102 words;
- full bases: 8,764 words, with rank equal to f_λ;
- negative control (D+1 in the lift): 23/23 vectors are not highest weight.

**Degree 8 with no engine at all (lit8.jsonl):** 22 shapes and all 2,444 stored rows. AK=0 on every row, and all determinants are nonzero.

**Per degree, C0–C5 (shapes OK / witness rows evaluated):**

| Degree | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
|---|---|---|---|---|---|---|---|
| Shapes OK | 22/22 | 30/30 | 42/42 | 56/56 | 77/77 | 101/101 | 135/135 |
| Witness rows | 200 | 474 | 1,989 | 6,904 | 15,999 | 21,227 | 42,444 |

**Elimination:**
- the agent's own numpy code on every minor;
- big-integer Bareiss on the 241 minors of size ≤ 120;
- Sage over GF(p) on all 446 non-empty minors.

All three agree, and every determinant is nonzero. The other 17 shapes have an empty minor (c = d).

**Degree 15 (recon15_c23a.jsonl):**
- 176/176 OK.
- 169/169 determinants are nonzero and equal the stored values.
- All 169 B matrices are identical, entry by entry, to those of the K-AUDIT/K-REC41 independent evaluator (b15_sha_compare.json).

**Cross-check against indep_eval:** 488 stored kernel rows at degrees 9–14, with 0 mismatches.

**Inputs:** sha256-identical to K-AUDIT/inputs.

## Independence (INDEPENDENCE.md)
- `klow.c`, `lit.py` and `klowpy.py` were written fresh from the paper's definitions. The agent did not read lift.c, kcore.py, eng.py or pyeval.py.
- The agent did read K-AUDIT's one-line-per-item design review of lift.c. The two engines share two natural choices: incremental inversion parity, and caching Φ per shape.
- indep_eval.py was used only for comparison. It is not clean-room, because its author had reviewed lift.c.

## Remaining trusted computing base
1. **Mathematics:** Lemmas 2.2, 2.3, 3.3, 3.5 and 4.2; Props 5.3 and 6.1; Theorem 6.2; Lemma 7.1; the SUFFICIENCY lemma; Kuzmin's lower bound.
2. **One correct evaluator.** klow.c covers degrees 8–15. indep_eval agrees with it at degree 15 and on 488 lower-degree rows.
3. **The eliminators.** Every determinant was computed 2–3 times.
4. **Software and hardware:** Python, numpy, gcc, Sage, the hardware.
5. **Data identity**, by sha256.

## Resources and anomalies
- **Agent time:** 11,748 s, about 3.26 agent-hours.
- **Compute:** core 23 only, nice 12, memory capped at 14G (peak 11.9 GB). About 3.3 core-hours in total.
- **One anomaly:** the pipeline's Sage step for degree 14 failed on a log-file name (pipeline.out shows `sage14 rc=1`). The agent fixed it and reran it by hand; the degree-14 line in sage_det.jsonl shows 134/134. No mismatches anywhere.

## Orchestrator verification (2026-12-06 ~23:35 UTC)
- **lvl_8 … lvl_14_c23a.jsonl:** `"ok": true` counts are 22, 30, 42, 56, 77, 101 and 135, with 0 `"ok": false`.
- **recon15_c23a.jsonl:** 176 true, 0 false.
- **b15_sha_compare.json:** files 169, equal 169, bad [].
- **sage_det.jsonl:** per-degree minors 21, 29, 39, 53, 74, 96 and 134, which sum to 446, all equal and nonzero.
- **Independence:** grep shows that klow.c mentions lift.c only in its header comment ("The author has NOT read K-LCHK lchk/lift.c").
