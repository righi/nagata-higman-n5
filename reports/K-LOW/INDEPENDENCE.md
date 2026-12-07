# K-LOW: what is independent of what

## Code written in K-LOW (src/, sha256 in src/SRC.sha256)
| File | Role | Written from |
|---|---|---|
| `klow.c` (built as `klow.so`; source snapshot `klow_v1.c` = the exact source of `klow.so`) | row evaluator: s_5 block expansion, polytabloid pairing (DFS over positions choosing the column of each position, sign = parity of inversions counted when a letter enters a column), right-append lift recursion (chain expansion with coefficient products −D(c)^{-1}), memo of Φ_ν(word) per shape | paper_src.tex Lemma 3.3(b), Def. 5.2 and "Adjoint form"; SUFFICIENCY.md §1 |
| `klow.c` with `KLOW_FMEMO=1` (`klow2.so`) | variant that also caches chain values; benchmarked only (slower, more memory); identical outputs on the two benchmark shapes (A sha256 equal) | same |
| `klowpy.py` | ctypes wrapper; own partitions, corners, hook-length f_λ, tower loading; own numpy mod-p determinant / rank; Bareiss big-int determinant (different algorithm); identity-block check | spec |
| `lit.py`, `selftest_util.py` | LITERAL constructions: James polytabloid e_T = Σ_{τ∈C_T} sgn τ·τw_T as explicit word vectors; s_5 as an explicit word multiset; forward lift u_b by explicit E_{cb} operators with exact rationals; SYT as ballot row words (brute force) | paper definitions only |
| `selftest.py` | engine vs literal (T1, T2, T2b), HW property of literal lifts, branching rank, negative control | — |
| `lit8.py` | degree-8 level recomputed entirely from literal vectors (no engine), all 2 444 stored rows | — |
| `check_level.py` | checks C0–C5 of SUFFICIENCY.md per shape | — |
| `recon15.py` | degree-15 certificate matrices B with the K-LOW engine; det by own numpy elimination (+ Bareiss for D ≤ 120); entry-by-entry comparison with K-AUDIT/K-REC41 saved B (indep_eval output) | — |
| `sage_det.py` | second eliminator: Sage `matrix(GF(p)).det()` (FLINT/LinBox) on every saved witness minor | library |
| `crosscheck.py` | K-LOW engine vs K-AUDIT `indep_eval.py` on sampled rows (interpretation consistency) | — |

**Separation from K-LCHK.** K-LOW did not open `lchk/lift.c`, `lchk/kcore.py`, `lchk/eng.py`, `lchk/pyeval.py` or
`verify_certs.py`, and imports nothing from K-LCHK. It loads only the stored data files (`deg*.npz`, `certs/*.json`).
`lift.c` was not called at all (not even as an oracle).
What K-LOW did read about lift.c: the K-AUDIT line-by-line review table (AUDIT-EVAL.md §1), which describes lift.c's
design in one line per item (e.g. "DFS over positions, row placement, incremental parity", "memoises only Φ per shape
and re-expands the chain sum"). K-LOW's engine is similar in spirit on two points (incremental inversion parity;
Φ memo + chain re-expansion). These are the natural implementations of the formulas; the code was written fresh.
The risk this leaves is a *shared misreading of the specification*; it is addressed by the literal tests (polytabloids
and forward lifts built directly from the definitions, with exact rationals, and HW/branching checks) and by the
mathematics (SUFFICIENCY.md).

## K-AUDIT `indep_eval.py` (copied byte-identically as `src/indep_eval_kaudit.py`, sha256 b84b7a08…)
Read in full. It is a direct transcription of the specification: SYT by recursion sorted by code; pairing by column
insertion with the sign computed at the leaf by an explicit inversion count per column; corners and D(c) recomputed;
memoised φ_c functionals; s_5 by itertools.permutations; big-int determinant. Nothing in it looks copied from C (it is
idiomatic Python, with a different memo structure than the one AUDIT-EVAL attributes to lift.c). However, its author
had reviewed lift.c line by line before writing it, so it is not "clean-room" with respect to lift.c.
In K-LOW it is used **only** as a cross-check (same coordinate interpretation at degrees 9–14; degree-15 B matrices
compared entry by entry). K-LOW's own chain (degrees 8–14 and the degree-15 reconstruction) does not depend on it.
No part of it was found that needed fixing for this use.
