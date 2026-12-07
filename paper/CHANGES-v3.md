# CHANGES v2 → v3 (private manuscript, N(5) = 15)

v1 (`writeup/N5/`) and v2 (`writeup/N5-v2/`) are unchanged. To build v3, run `bash writeup/N5-v3/scripts/build.sh`. It
regenerates `data/table15*`, `data/summary15.json`, `data/status.json`, `data/status_macros.tex` and `paper.pdf` from
the read-only probe logs, and writes only inside `N5-v3/`. The build is clean: 0 undefined references or citations,
25 pages. The sha256 of the build is in `V3-BUILD.sha256`.

Section numbers below are v3 numbers.

| # | Where | Change | Source |
|---|---|---|---|
| 1 | Date line | "PRIVATE DRAFT v3, 7 December 2026". | — |
| 2 | Abstract, verification paragraph | Rewritten. Level (iv) at 65521 is complete (macro). The hardened verifier passed. Level (iii) is complete via the independent evaluator, and a third evaluator rebuilt all 176 certificates. The new Lemma 8.2 removes lift.c from the TCB. The abstract states that there has been no human review. | K-LOW/REPORT.md; K-HARD/logs/full_65521.out; K-AUDIT + K-REC41 recon logs |
| 3 | "Status of this draft" | Points to the AI-assistance statement. | — |
| 4 | Main Theorem hypothesis, "Status of the hypothesis" | The hypothesis is now: the stored chain at 65521 passes the checks of Lemma 8.2 (degrees 8–14) and the certificate checks at degree 15. The status paragraph gives the level (ii) counts, the hardened verifier counts and the K-LOW counts, all as macros generated from the logs. | status.py |
| 5 | §1, Pieri prior art | Replaced with the NOVELTY-FINAL.md wording: Olver and Maliakas–Olver \cite{MO92}, HMS21, and the PieriMaps implementation. Adds the PieriMaps comparison (46 cases, GL_3 and GL_5, 2 ≤ \|λ\| ≤ 5; exact agreement with column-wedge normalisation; scalar λ_a in the PieriMaps tableau basis). Still "we claim no novelty for v_a". | K-NOV2/NOVELTY-FINAL.md §Recommended wording 1; K-NOV2/PIERIMAPS.md |
| 6 | §1, contribution paragraph | Replaced with the NOVELTY-FINAL.md wording 2: each ingredient is known (with citations); the contribution is the combination into a recursive certified tower and its application to (5,15); "to our knowledge". The qualifier about VL98 and the Schützer–Talpo manuscript is kept. Adds wording 3 for N(5) itself ("To our knowledge, no proof of N(5)=15, and no upper bound below 21, has previously appeared (literature search of 6 December 2026 …)"). There is no "first proof" wording. | K-NOV2/NOVELTY-FINAL.md wording 2, 3 |
| 7 | §8, new subsection "What the stored data must satisfy" | New **Lemma 8.2 (sufficiency of the stored data)**, with proof in the paper's notation: checks (C0), (C1), (C3)–(C5) imply (★) at every degree 8–14, so the stored bases can be used in Theorem L. New Remark: Lemma 8.2 is Lemma 8.1 combined with Lemma 7.1 and Cor. 7.2, written for the stored data. It differs in two ways: only the witness rows are used, and no linear independence of the coordinate vectors η is needed. Check C2 (correct evaluation of the entries) is the computational input, (T2). **Answer to the brief:** the SUFFICIENCY lemma is *essentially* equivalent to Lemmas 8.1 + 7.1 + Cor. 7.2, but it is not literally Lemma 8.1. Lemma 8.1 assumes a basis ξ and all rows S. Hence it is added as a separate lemma. | K-LOW/SUFFICIENCY.md §§1–4 |
| 8 | §9.4 (new) "Independent evaluator and hardened verifier" | Describes klow.c (K-LOW), the audit evaluator indep_eval.py (K-AUDIT/K-REC41) and verify_certs_v2.py (K-HARD), with counts as macros. The C-engine-vs-indep_eval entry-by-entry comparison over all certificates is the macro `\StatCompare`. It reads K-REC41/logs/compare_entries.jsonl and says "pending" while that file is absent. | K-LOW, K-AUDIT, K-REC41, K-HARD |
| 9 | §9.5 Trusted computing base | Rewritten as the minimal K-LOW TCB. (T1) mathematics, now including Lemma 8.2. (T2) one correct row evaluator: either complete chain suffices, klow.c (a) or lift.c (b); lift.c is no longer required. (T3) eliminators, including Sage on 446 minors and Bareiss on all 169 degree-15 matrices. (T4) arithmetic: lift.c bounds are audited; klow.c bounds (< 2^45) are argued in its header but not separately audited, as stated. (T5) software, hardware and data identity. A new "Not trusted" list includes lift.c and FFPACK. The old (T4) (degree-14 kernels) and (T5) (verifier) are absorbed. | K-LOW/REPORT.md "Remaining trusted computing base"; K-LOW/src/klow.c header; K-AUDIT/AUDIT-ARITH.md |
| 10 | §10.2 Status table | The level (iii) cells of stages A, B and C are computed by status.py from K-LOW/logs (lvl_*.jsonl, recon15_c23a.jsonl, b15_sha_compare.json) and from the K-AUDIT/K-REC41 recon logs. They were v2 overrides. D–F(iii) now read "not performed (hardened verifier: input validation only)". The note under the table is updated. | status.py |
| 11 | §10.3 D_λ = 0 | The status of the seven partitions is now B(ii) **and** B(iii). | K-LOW lvl_14 |
| 12 | §11 Results | New items: the hardened verifier full run, and K-LOW (463 shapes, 89,237 witness rows, 446 Sage minors, 176 certificates, 7 with D = 0, 169 B matrices identical). At 65519: validation only, no level (iii). | logs as above |
| 13 | §13 Negative controls | Adds the hardened-verifier corruption suite (63/63), the K-LOW D+1 control (23/23 not HW) and the PieriMaps comparison as an external control. | K-HARD/TESTS.md, REPORT.md; K-LOW/logs/selftest.log; K-NOV2/PIERIMAPS.md |
| 14 | §14 Limitations | Rewritten: not formalised and no human review; the evaluators (shared-specification risk, klow.c bounds not audited); second prime without level (iii); the C-vs-indep_eval comparison (macro); direct route; literature inputs not seen; qualified novelty; review status (AI reviews only). Removed: the items "level (iii) partial", "archive must be packaged", and the recommendation to add letter range checks (done in K-HARD). | — |
| 15 | Acknowledgements → "Statement on AI assistance" | A concise, accurate statement. AI agents did the computations, code, literature searches and drafting under the author's direction. "Independent" means separate AI agents with restricted access, not separate human teams. External AI referees were used. No human expert has checked it. The author placeholder stays [AUTHOR]. | — |
| 16 | Bibliography | New \bibitem{MO92} Maliakas–Olver, J. Algebra 148 (1992), no. 1, 68–85, doi:10.1016/0021-8693(92)90237-G. Volume, issue and pages were verified from the stored Crossref record `K-NOV2/logs/raw/cr_pieri` (page "68-85", vol 148, issue 1, May 1992); the text was not seen. \bibitem{ARCH} now names the private archive `KUZMIN5-archive` and says that `K-xxx/…` paths refer to its `reports/` directory. | K-NOV2/logs/raw/cr_pieri |
| 17 | scripts/status.py | Adds parsing of the K-LOW logs, the K-AUDIT/K-REC41 recon logs, compare_entries.jsonl (if present), and the K-HARD full and validation logs plus the REPORT.md test count. New macros: `\StatKlow \NklowShapes \NklowRows \NklowCerts \NklowDzero \NklowBareiss \NklowMinors \NklowMinorsOk \NklowBsame \NklowBfiles \NklowCtrl \NklowLitEight \NieCerts \StatCompare \StatHard \NhardShapes \NhardCerts \StatHardVal \NhardTests \NhardTestsTot \ifKlow \ifCompare`. These are written into status.json as well. | — |
| 18 | data/status_overrides.json | Reduced to one entry, KAUDIT, citing the existing file K-AUDIT/AUDIT-ARITH.md. The v2 overrides for B(iii) and C(iii) were removed because these cells are now computed from logs. | — |
| 19 | scripts/build.sh | Header comment updated for v3. Otherwise identical. | — |

## Numbers that changed through regeneration (not edits)

- `\NdirChildren` (production second route) is 147. It was 142 in v2, read from the current K-LIFT1 logs by
  merge_table.py.

## Filled in after the orchestrator's message (C engine vs indep_eval, all certificates)

- `\StatCompare` now reads, generated from `K-REC41/logs/compare_entries.jsonl` and `K-REC41/logs/ceval_*.out`:
  "complete: 169/169 non-empty certificates compared, 309211 entries, 0 mismatches; C-engine determinants equal to the
  stored values for 169/169". The 7 certificates with D = 0 have an empty B and were not compared.
- `scripts/status.py` also counts the `"match": true` records in `ceval_*.out`.
- (T2) now says that all three evaluators (klow.c, indep_eval, lift.c) agree entry by entry on all 169 non-empty
  degree-15 matrices. This is conditional on `\ifCompare`.
- The Limitations item states that this three-way agreement holds at degree 15 only.
- Paper rebuilt: 0 undefined references, 25 pages.

## Added on the user's instruction (orchestrator message, 2026-12-07)

- **Working title**, not yet confirmed by the user: "The Nagata–Higman nilpotency index for n = 5 is 15". It is a single
  macro `\WorkingTitle` near the top of `paper_src.tex`, so one line changes it. The running head reads "The
  Nagata–Higman index for n = 5". The previous title was "The Nagata–Higman index of nil algebras of index 5 is 15: a
  computer-assisted proof of Kuzmin's conjecture for n = 5". The review package uses the same working title.
- **Reserved DOI** 10.5281/zenodo.24911129, reserved by the user. It does not resolve yet: it is an unpublished draft.
  It was added to \bibitem{ARCH} as "Reserved DOI (not yet published)". (The v2 wording "not yet packaged" had already
  been replaced in v3 by the archive name.) It was also added to the archive README and to START-HERE.md. Nothing was
  uploaded and Zenodo was not contacted.
- Paper rebuilt: 0 undefined references.
