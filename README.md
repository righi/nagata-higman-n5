# KUZMIN5-archive: computation archive for N(5) = 15

Manuscript: *The Nagata–Higman nilpotency index for n = 5 is 15* (`paper/paper.pdf`).
DOI: 10.5281/zenodo.24911129

**Status:** computer-assisted proof. The finite computations have been independently checked (see `TCB.md`), but they have not been formally verified, and no human expert has reviewed the work yet.

## What it proves

Let N(n) be the Nagata–Higman index: the least N such that every associative algebra over a field of characteristic 0
satisfying x^n = 0 satisfies x_1 ⋯ x_N = 0. Kuzmin proved N(n) ≥ n(n+1)/2 and conjectured equality.

The data and code here certify **N(5) = 15**: m_λ = 0 for all 176 partitions λ ⊢ 15, which gives N(5) ≤ 15. This holds
under the trusted computing base in `TCB.md`, and the mathematical argument is in `paper/paper.pdf` (manuscript v4).

**How the certificate works**
- **Kernels.** At p = 65521, the stored kernels of degrees 8–14 give, for every μ ⊢ d, a space N_μ of highest-weight
  vectors containing the true modular survivors HW_μ(J_d^⊥) (paper Lemma 8.2).
- **Degree 15.** For each λ ⊢ 15, a nonsingular D_λ × D_λ matrix B built from the lifts v_a of these spaces certifies
  m_λ = 0 (Theorem L, paper Thm 6.2).
- **From mod p to Q.** Full rank mod p implies full rank over Q (Lemma 3.5).

## Layout

| Path | Content |
|---|---|
| `data/p65521/`, `data/p65519/` | The certificate chain at each prime: `deg8.npz` … `deg14.npz` (per shape: kernel K, row specs, witness rows and columns, corners, kind), `tower.jsonl` (producer log), and `certs/cert_<λ>.json` (176 degree-15 certificates). Byte-identical to the produced files; sha256 in `data/SHA256-p*.txt`. Format: `reports/K-LCHK/CERTS.md`. The `tower_dir` field inside each certificate is a provenance string. In this repository its value has been redacted from the producer's absolute local path to the relative path `data/p<prime>`. No checker uses its value (the hardened verifier only checks that it is a string). This redaction is the only difference from the files as produced and verified: `data/SHA256-p*-as-produced.txt` lists the original checksums, and `data/SHA256-p*.txt` lists the checksums of the files here. |
| `data/indep_eval_B/` | The 169 non-empty degree-15 matrices B computed by the audit evaluator (`code/kaudit/indep_eval.py`). `recon15.py` compares them entry by entry. |
| `code/klow/` | **The independent evaluator (minimal TCB).** `src/klow_v1.c` (row evaluator; exact source of the binary used in the original run), `src/klow.c` (later variant with an optional chain cache; not used by the scripts), `src/klowpy.py` (wrapper and eliminators), `src/check_level.py` (checks C0–C5), `src/recon15.py` (degree-15 certificates), `src/sage_det.py` (second eliminator), `src/selftest.py` + `lit.py` + `selftest_util.py` (tests against literal constructions), `src/lit8.py` (literal degree-8 check), `src/crosscheck.py` + `indep_eval_kaudit.py` (cross-check against the audit evaluator), `order14.txt` and `order15.txt` (work orders). |
| `code/lchk-verifier/` | The original producer and verifiers. `lchk/` contains the producer `tower.py`, `lift.c` (the original C engine), `eng.py`, `kcore.py`, `pyeval.py` and `ffpack.py`. Also `verify_certs.py` (original verifier), `verify_certs_v2.py` (hardened verifier) and `verify_certs_v2.diff`. |
| `code/kaudit/` | The audit evaluator: `indep_eval.py`, `recon.py` (degree-15 reconstruction), `selftest.py`, `bounds.py` (accumulator bounds of lift.c). |
| `scripts/` | Reproduction scripts. All paths are relative to the archive root. |
| `paper/` | Manuscript v4: `paper.tex` (generated source with the status tables filled in), `paper_src.tex` (template), `data/` (generated macros and tables), `paper.pdf`, `CHANGES-v4.md`; rebuilt by `scripts/30_build_paper.sh`. |
| `reports/` | Verification and review reports: `K-LCHK` (original check report, derivation, certificate format), `K-HARD` (hardened verifier, 63 corruption tests), `K-AUDIT` (arithmetic/overflow audit, evaluator audit), `K-LOW` (independent evaluator: report, sufficiency lemma, independence statement), `K-NOV2` (novelty, PieriMaps comparison), `K-NOV` (method novelty), `K-LREV` (AI referee review), `K-CHK` (derivation of the pairing convention). |
| `results/original/` | Logs of the original runs: K-LOW, K-HARD, K-AUDIT, K-REC41, and key K-LCHK logs. Absolute development paths are redacted to `<dev>/…`. |
| `results/cleanroom/` | Logs of the clean-room reproduction (see `REPRODUCTION.md`). |
| `TCB.md` | Exact trusted computing base. |
| `DEPENDENCIES.md`, `env/` | Pinned software versions. |
| `MANIFEST.sha256` | sha256 of every file. It excludes itself and the generated directories `run/` and `build/`. |

The production pipeline (primes 32003/31991), the direct route for k ≤ 3, and the small-n control towers are described
in the paper (§§12–13). They are **not** archived here; their results are reproductions, not part of the TCB.

## Minimal verification (entry point)

To check the proof's computational part with the minimal trusted base, run `scripts/00_check_manifest.sh`, `scripts/01_build.sh`, `scripts/05_validate_klow.sh` and `scripts/10_klow_chain.sh`. The last line of `run/klow/chain.out` must read `KLOW CHAIN DONE ... result=PASS`. The other scripts are redundant checks.

## How to verify

Requirements: Python 3 with numpy, gcc, and SageMath (for the second eliminator only). Exact versions are in
`DEPENDENCIES.md`. Run everything from the archive root, or call the scripts by path; they `cd` to the root themselves.

```bash
bash scripts/00_check_manifest.sh        # sha256 of every file      -> "MANIFEST OK: <n> files"
bash scripts/01_build.sh                 # compile lift.c and klow_v1.c from source
bash scripts/05_validate_klow.sh         # independent input validation for the klow chain (V1-V13) -> "VALIDATION OK"
CPUS="0 1 2 3 4 5 6 7" bash scripts/10_klow_chain.sh   # K-LOW chain at p=65521 (the minimal-TCB proof check)
bash scripts/20_hard_validate.sh         # hardened verifier, input validation, both primes
CPUS="0 1 2 3" bash scripts/21_hard_full.sh            # hardened verifier, all 176 certificates at 65521 (lift.c chain)
STAGEA=1 CPUS="0 1 2 3" bash scripts/21_hard_full.sh   # ... plus all 463 kernels (degrees 8-14)
bash scripts/30_build_paper.sh           # rebuild paper/paper.pdf (needs pdflatex + latexmk)
```

Environment variables:
- `CPUS`: one worker per listed CPU id; workers are pinned with `taskset`.
- `NW`: the number of unpinned workers, used if `CPUS` is unset (default 4).
- `MEMA`, `MEMB`, `MEM`: per-process memory limits via `systemd-run --user --scope`, if available.
- `MEMCAPA`: the memo cap in GB for phase A of the K-LOW chain.
- `NICE`: the nice level.

### Expected output

**`10_klow_chain.sh`.** The last line of `run/klow/chain.out` is `KLOW CHAIN DONE … result=PASS`, and
`run/klow/summary.txt` must show:
- 4 self-tests with 0 mismatches. The negative control (D+1) must give 23/23 not highest weight.
- `lit8`: 22 shapes, 2444 rows, `all_ok: true`.
- `deg d: shapes ok` 22/22, 30/30, 42/42, 56/56, 77/77, 101/101, 135/135 for d = 8 … 14. The witness rows are
  200, 474, 1989, 6904, 15999, 21227, 42444.
- `sage det: minors 446, equal to own det and nonzero 446`.
- `deg 15: certificates ok 176/176 (D=0: 7)`, with 169 determinants equal to the stored ones and nonzero, Bareiss
  cross-check 169, and 169 B matrices identical to the indep_eval B.

**`20_hard_validate.sh`.** `VALIDATION OK` and `RESULT: PASS (validation only)` for both primes.

**`21_hard_full.sh`.** The last line of `run/hard/full_65521.out` is `HARD FULL DONE p=65521 result=PASS`, with
`certs_pass=176/176`. With `STAGEA=1` it also reports `shapes_checked=463/463 shape_bad=0`.

### Runtimes (measured in the clean room; details in `REPRODUCTION.md`)

- **K-LOW chain: 3433 s wall** (CPUs 16–23).
  - Self-tests and lit8: 16 s.
  - Phase A (degrees 8–14), 8 workers × 7G with memo cap 5 GB: 20 min.
  - Sage: 18 s.
  - Phase B (176 certificates), 4 workers × 14G: 37 min.
  - The original single-core run took about 3.3 core-hours.
- **Hardened verifier, stage B (176 certificates):**
  - 4 workers × 7G, arena 500 MW: 43 min wall.
  - One certificate, 4-3-2-2-1-1-1-1, exceeded 7G and was rerun at 14G (see `REPRODUCTION.md`).
  - Use `MEM=14G` or the default arena if memory allows.
- **Hardened verifier, stage A (kernels):** about 1.5 core-hours (original run).

Peak memory is about 12 GB per process with the default memo caps.

## What is *not* in this archive

- the development transcripts;
- large intermediate scratch, such as the corrupted copies of the corruption test suite (965 MB);
- the Macaulay2 installation;
- the production-pipeline sources and data.

The corruption-test driver depends on the development layout. Its results are included: `reports/K-HARD/TESTS.md` and
`results/original/K-HARD/corruption_tests_results.jsonl`.

## Authorship and licence

Author: Michael Amor Righi (ORCID 0009-0006-3170-9540). All code, data and text were produced with substantial AI assistance (see the manuscript's statement
on AI assistance). Licence: the manuscript, data and documentation are licensed under CC BY 4.0 (`LICENSE`). The code (`code/`, `scripts/` and the scripts under `reports/`) is licensed under the Apache License 2.0 (`LICENSE-CODE`).

## Version 4 changes (2026-12-07)
- Manuscript v4 (`paper/`; changes in `paper/CHANGES-v4.md`).
- Arithmetic and code audit of the klow evaluator, with an independent input validator: `reports/K-KLAUD/` (`AUDIT-KLOW.md`), validator `code/klow/validate_klow_inputs.py`, entry script `scripts/05_validate_klow.sh`.
- Test scripts cited by the paper added: `reports/K-CHK/tests/test_basis.py` and `reports/K-LCHK/tests/controls.py` (documentation; they refer to the development layout and are not run from the archive).
- Certificate `tower_dir` provenance strings were redacted to relative paths (see the `data/` row above), and prebuilt binaries were removed.
