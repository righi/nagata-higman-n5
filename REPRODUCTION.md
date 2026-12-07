# Clean-room reproduction

The archive was copied to a fresh scratch directory and all scripts were run there:
- the working directory was inside the copy;
- `HOME` pointed to an empty directory;
- the environment was cleared (`env -i`) except for `PATH`, which held only the conda/Sage environment and `/usr/bin:/bin`,
  and the systemd user-session variables.

Before the run, a recursive grep of the copy for absolute home-directory paths and for the development project name found no hits outside `data/`. The only hits in `data/` are
the provenance field `tower_dir` in the certificates, which no checker reads. The logs below are copied verbatim from the
clean room into `results/cleanroom/`. Times are UTC.

Resources:
- CPUs 16–23 only; nice 12.
- Each process ran under `systemd-run --user --scope -p MemoryMax=…`. K-LOW phase A used 8 workers × 7G with a 5 GB memo
  cap; phase B and the hardened verifier used at most 56G in total.

## Environment
```
date: 2026-12-06T23:43:13Z
cleanroom root: <scratch>/cleanroom/KUZMIN5-archive (HOME=<scratch>/cleanroom/home, env -i)
Python 3.12.16
numpy 2.5.5
gcc (conda-forge gcc 16.2.0-7) 16.2.0
sage 10.10
klow.so (built from klow_v1.c): 5c68b0b98d3f8b28f6e02176361fb7c8c8b92a3b5d17002008ccae15cea34367
liblift.so (built from lift.c): 88b77ca13fcb84146b559ed415555a6c1ca98fbe1d4bbc12d3871ae18655cbb1
```

## (i) Manifest
```
MANIFEST OK: 1058 files
```

## (ii) K-LOW independent chain at p = 65521 (degrees 8–14 + all 176 degree-15 certificates)
Result line: `KLOW CHAIN DONE 2026-12-07T00:22:41Z wall_s=3433 result=PASS`

Chain log (`results/cleanroom/klow/chain.out`):
```
KLOW CHAIN START 2026-12-06T23:25:28Z cpus=16 17 18 19 20 21 22 23 klow.so=5c68b0b98d3f8b28
selftest rc=0 2026-12-06T23:25:33Z
lit8 rc=0 2026-12-06T23:25:44Z
phase A start 2026-12-06T23:25:45Z
workerA 6 deg 14 rc=0 2026-12-06T23:39:49Z
workerA 1 deg 14 rc=0 2026-12-06T23:40:01Z
workerA 0 deg 14 rc=0 2026-12-06T23:40:25Z
workerA 3 deg 14 rc=0 2026-12-06T23:40:32Z
workerA 2 deg 14 rc=0 2026-12-06T23:40:37Z
workerA 5 deg 14 rc=0 2026-12-06T23:40:37Z
workerA 7 deg 14 rc=0 2026-12-06T23:40:46Z
workerA 4 deg 14 rc=0 2026-12-06T23:41:21Z
workerA 2 deg 13 rc=0 2026-12-06T23:44:39Z
workerA 0 deg 13 rc=0 2026-12-06T23:44:39Z
workerA 3 deg 13 rc=0 2026-12-06T23:44:40Z
workerA 7 deg 13 rc=0 2026-12-06T23:44:43Z
workerA 5 deg 13 rc=0 2026-12-06T23:44:44Z
workerA 4 deg 13 rc=0 2026-12-06T23:44:47Z
workerA 1 deg 13 rc=0 2026-12-06T23:44:48Z
workerA 6 deg 13 rc=0 2026-12-06T23:45:06Z
workerA 1 deg 12 rc=0 2026-12-06T23:45:33Z
workerA 3 deg 12 rc=0 2026-12-06T23:45:33Z
workerA 4 deg 12 rc=0 2026-12-06T23:45:34Z
workerA 0 deg 12 rc=0 2026-12-06T23:45:34Z
workerA 2 deg 12 rc=0 2026-12-06T23:45:34Z
workerA 7 deg 12 rc=0 2026-12-06T23:45:35Z
workerA 6 deg 12 rc=0 2026-12-06T23:45:35Z
workerA 5 deg 12 rc=0 2026-12-06T23:45:39Z
workerA 6 deg 11 rc=0 2026-12-06T23:45:39Z
workerA 4 deg 11 rc=0 2026-12-06T23:45:39Z
workerA 3 deg 11 rc=0 2026-12-06T23:45:39Z
workerA 0 deg 11 rc=0 2026-12-06T23:45:39Z
workerA 1 deg 11 rc=0 2026-12-06T23:45:39Z
workerA 2 deg 11 rc=0 2026-12-06T23:45:39Z
workerA 5 deg 11 rc=0 2026-12-06T23:45:40Z
workerA 7 deg 11 rc=0 2026-12-06T23:45:40Z
workerA 1 deg 10 rc=0 2026-12-06T23:45:40Z
workerA 0 deg 10 rc=0 2026-12-06T23:45:40Z
workerA 6 deg 10 rc=0 2026-12-06T23:45:40Z
workerA 5 deg 10 rc=0 2026-12-06T23:45:40Z
workerA 7 deg 10 rc=0 2026-12-06T23:45:40Z
workerA 2 deg 10 rc=0 2026-12-06T23:45:40Z
workerA 4 deg 10 rc=0 2026-12-06T23:45:40Z
workerA 3 deg 10 rc=0 2026-12-06T23:45:41Z
workerA 2 deg 9 rc=0 2026-12-06T23:45:41Z
workerA 0 deg 9 rc=0 2026-12-06T23:45:41Z
workerA 1 deg 9 rc=0 2026-12-06T23:45:41Z
workerA 7 deg 9 rc=0 2026-12-06T23:45:41Z
workerA 5 deg 9 rc=0 2026-12-06T23:45:41Z
workerA 6 deg 9 rc=0 2026-12-06T23:45:41Z
workerA 4 deg 9 rc=0 2026-12-06T23:45:41Z
workerA 3 deg 9 rc=0 2026-12-06T23:45:41Z
workerA 0 deg 8 rc=0 2026-12-06T23:45:41Z
workerA 1 deg 8 rc=0 2026-12-06T23:45:41Z
workerA 2 deg 8 rc=0 2026-12-06T23:45:41Z
workerA 7 deg 8 rc=0 2026-12-06T23:45:41Z
workerA 6 deg 8 rc=0 2026-12-06T23:45:41Z
workerA 5 deg 8 rc=0 2026-12-06T23:45:41Z
workerA 3 deg 8 rc=0 2026-12-06T23:45:41Z
workerA 4 deg 8 rc=0 2026-12-06T23:45:41Z
phase A end 2026-12-06T23:45:41Z
sage_det rc=0 2026-12-06T23:45:59Z
phase B start 2026-12-06T23:45:59Z
workerB 0 rc=0 2026-12-07T00:18:43Z
workerB 2 rc=0 2026-12-07T00:18:55Z
workerB 3 rc=0 2026-12-07T00:19:06Z
workerB 1 rc=0 2026-12-07T00:22:41Z
phase B end 2026-12-07T00:22:41Z
selftest {"test": "T1_base_pairing_vs_literal_polytabloid", "words": 55613, "mismatches": 0, "t": 1.6}
selftest {"test": "T2_lift_tower_vs_literal_forward_lift", "words": 87102, "mismatches": 0, "hw_failures": 0, "t": 2.3}
selftest {"test": "T3_negative_control_D_plus_1", "cases": 23, "not_hw": 23}
selftest {"test": "T2b_full_bases_vs_literal_and_branching_rank", "words": 8764, "mismatches": 0, "rank_ne_f": 0, "hw_failures": 0, "t": 1.0}
lit8 records 23 last {"stage": "done", "shapes": 22, "rows": 2444, "engine_mismatch": 0, "all_ok": true}
deg 8: shapes ok 22/22  witness rows 200  bad []
deg 9: shapes ok 30/30  witness rows 474  bad []
deg 10: shapes ok 42/42  witness rows 1989  bad []
deg 11: shapes ok 56/56  witness rows 6904  bad []
deg 12: shapes ok 77/77  witness rows 15999  bad []
deg 13: shapes ok 101/101  witness rows 21227  bad []
deg 14: shapes ok 135/135  witness rows 42444  bad []
sage det: minors 446, equal to own det and nonzero 446, bad []
deg 15: certificates ok 176/176 (D=0: 7); det = stored det, nonzero: 169; Bareiss cross-check 169; B identical to indep_eval B: 169; bad []
RESULT PASS
KLOW CHAIN DONE 2026-12-07T00:22:41Z wall_s=3433 result=PASS
```
Summary (`results/cleanroom/klow/summary.txt`, from `scripts/klow_summary.py`):
```
selftest {"test": "T1_base_pairing_vs_literal_polytabloid", "words": 55613, "mismatches": 0, "t": 1.6}
selftest {"test": "T2_lift_tower_vs_literal_forward_lift", "words": 87102, "mismatches": 0, "hw_failures": 0, "t": 2.3}
selftest {"test": "T3_negative_control_D_plus_1", "cases": 23, "not_hw": 23}
selftest {"test": "T2b_full_bases_vs_literal_and_branching_rank", "words": 8764, "mismatches": 0, "rank_ne_f": 0, "hw_failures": 0, "t": 1.0}
lit8 records 23 last {"stage": "done", "shapes": 22, "rows": 2444, "engine_mismatch": 0, "all_ok": true}
deg 8: shapes ok 22/22  witness rows 200  bad []
deg 9: shapes ok 30/30  witness rows 474  bad []
deg 10: shapes ok 42/42  witness rows 1989  bad []
deg 11: shapes ok 56/56  witness rows 6904  bad []
deg 12: shapes ok 77/77  witness rows 15999  bad []
deg 13: shapes ok 101/101  witness rows 21227  bad []
deg 14: shapes ok 135/135  witness rows 42444  bad []
sage det: minors 446, equal to own det and nonzero 446, bad []
deg 15: certificates ok 176/176 (D=0: 7); det = stored det, nonzero: 169; Bareiss cross-check 169; B identical to indep_eval B: 169; bad []
RESULT PASS
```

## (iii) Hardened verifier
Validation only, both primes (`results/cleanroom/hard/validate_p*.out`):
```
== validate_p65521.out (tail)
VALIDATION OK: {"shapes": 463, "spec_rows": 134208, "K_entries": 8665247, "certs": 176, "cert_rows": 5351, "max_registrations": 1102} t=1.3s
RESULT: PASS (validation only)
exit 0
== validate_p65519.out (tail)
VALIDATION OK: {"shapes": 463, "spec_rows": 134293, "K_entries": 8665455, "certs": 176, "cert_rows": 5351, "max_registrations": 1102} t=1.2s
RESULT: PASS (validation only)
exit 0
HARD VALIDATE DONE 2026-12-06T23:25:57Z result=PASS
```
Full run of the 176 degree-15 certificates at p = 65521 (stage B; `results/cleanroom/hard/full_65521.out`):
Result line: `HARD FULL DONE p=65521 result=PASS wall_s=477 2026-12-07T01:10:21Z`
```
HARD FULL START 2026-12-07T00:19:07Z p=65521 cpus=20 21 22 23 stageA=0 arena_mw=500 mem=7G
stage B start 2026-12-07T00:19:07Z
stage B end 2026-12-07T01:01:45Z
certs_pass=175/176 failed=['4-3-2-2-1-1-1-1']
HARD FULL DONE p=65521 result=FAIL wall_s=2558 2026-12-07T01:01:46Z
HARD FULL START 2026-12-07T01:02:24Z p=65521 cpus=20 stageA=0 arena_mw=500 mem=14G
stage B start 2026-12-07T01:02:24Z
stage B end 2026-12-07T01:10:21Z
certs_pass=176/176 failed=[]
HARD FULL DONE p=65521 result=PASS wall_s=477 2026-12-07T01:10:21Z
```

## (iv) Manuscript build from the archive copy
```
PAPER BUILD rc=0 undefined_refs=0 pages=25 pages
1e7d3b1c0514b4c97f4e73c03ff28664812c3e868354dc011a1ae4ea07a9e649  paper.pdf
```

### Notes on the hardened-verifier run
- **First pass.** 4 workers on CPUs 20–23, `MEM=7G`, `ARENA=500`. Certificate `4-3-2-2-1-1-1-1` was killed by the 7G
  memory limit (exit 137; the scope reported a 7G memory peak) after the validation stage and before its certificate
  check. The other 175 passed. This was a resource kill, not a verification failure.
- **Second pass.** The failed process's logs were kept as `cert_4-3-2-2-1-1-1-1.try1.*` and its queue entry was
  removed. The script was re-run with `CPUS=20 MEM=14G ARENA=500`. It checked only that certificate (PASS) and
  re-summarised all 176: `HARD FULL DONE p=65521 result=PASS`, `certs_pass=176/176`. See
  `results/cleanroom/hard/full65521/cert_status.tsv`.
- **Script change.** `scripts/21_hard_full.sh` was then given the automatic retry on a kill, as in the original K-HARD
  driver. That retry was not exercised in this run.
- **Stage A not re-run.** Stage A (the 463 kernels with the original engine) was not re-run in the clean room. The
  minimal-TCB check of the kernels is the K-LOW chain (ii).

### Notes on the manifest and paper checks
- **Manifest timing.** The manifest check in (i) was run on the final archive content, re-synchronised into the clean
  room after the runs (1058 files). An initial check of the first snapshot (581 files, before the paper, reports and
  logs were added) also passed: `MANIFEST OK: 581 files`.
- **What MANIFEST.sha256 covers.** This REPRODUCTION.md and `results/cleanroom/` were written after that check. They
  are included in the final MANIFEST.sha256.
- **Paper hash.** The paper built in the clean room has 0 undefined references and 25 pages. Its PDF sha256 differs
  from `paper/paper.pdf` only because pdfTeX embeds timestamps.

### Original vs clean room
Original single-core run (`results/original/K-LOW/`) and clean-room run (`results/cleanroom/klow/`):
- identical per-degree counts and witness-row counts;
- 446/446 Sage minors;
- 176/176 certificates;
- 169/169 B matrices identical to indep_eval.

## Post-clean-room change (2026-12-07)
Only the manuscript files `paper/paper_src.tex`, `paper/paper.tex` and `paper/paper.pdf`, and the author line in README.md, were changed after the clean-room run, to fill in the author's name. No code, data or script was changed. MANIFEST.sha256 was regenerated over the same file list.


## Repository redaction (2026-12-07)
For the repository copy, the `tower_dir` provenance string in the 352 certificate files was changed from an absolute local path to `data/p<prime>`, and the prebuilt `*.so.original` binaries were removed, because `scripts/01_build.sh` compiles from source. No other data or code was changed. The hardened verifier's validation-only mode was re-run on the redacted data; see `results/redacted/`.

## Clean-room reproduction for version 4 (2026-12-07)
**Environment.** `env -i`, an empty HOME, run inside a copy of the archive. CPUs 14–23 (10 workers in phase A, 6 in phase B), nice 12, systemd-run memory limits. The code and data were byte-identical to this archive; the files added after the run are `code/klow/validate_klow_inputs.py`, `scripts/05_validate_klow.sh`, documentation, the paper, and these logs.

**Results:**
- `scripts/01_build.sh`: BUILD OK.
- `scripts/10_klow_chain.sh`: `KLOW CHAIN DONE … wall_s=2692 result=PASS`.
  - Self-tests: OK. Literal degree 8: OK.
  - Degrees 8–14: 22/30/42/56/77/101/135 shapes OK (463/463), 0 failures.
  - Sage: all 446 non-empty witness minors equal and nonzero.
  - Degree 15: 176/176 certificates OK (7 with D=0). 169 determinants are nonzero and equal the stored ones; Bareiss cross-check 169; all 169 B matrices identical to the indep_eval B.
- `scripts/20_hard_validate.sh`: PASS at both primes.
- `scripts/05_validate_klow.sh`: run on the final archive with VALIDATION OK (463 shapes, 176 certificates, 0 failures).

**Logs.** `results/cleanroom-v4/`, with paths redacted.

**Resources.** 2,692 s of wall time on 10 cores. Peak memory was about 11 GB per phase-B process.

## Verification of the published archive (2026-12-07)
This run answers a post-publication audit question: has the exact distributed archive passed the complete
verification procedure?

**Input:**
- `KUZMIN5-archive.tar.gz`, downloaded from the published Zenodo record 10.5281/zenodo.24911129 (public URL, no
  authentication);
- sha256 `9278cda4e141d0fe7468079bd4460a921689a9dc7817a7a478d5a2004d6de50b`;
- md5 `b1885967fbbe635bbe2f37b13cb589a6` (equal to the checksum Zenodo reports);
- 37,005,136 bytes;
- extracted into an empty directory.

The archive contains the final manifest, the revised validator and the redacted provenance strings. It is identical to
git tag `v4.0`, apart from build products and empty directories, which git does not track.

**Environment:** `env -i` (PATH = conda/Sage environment + /usr/bin:/bin), an empty HOME, CPUs 14–23, MEMMAX = 20G.

**Results** (`results/cleanroom-published/driver.out`):
- `00_check_manifest.sh`: MANIFEST OK, 1615 files.
- `01_build.sh`: BUILD OK, compiled from source.
- `05_validate_klow.sh`: VALIDATION OK.
- `10_klow_chain.sh`: `KLOW CHAIN DONE … wall_s=2708 result=PASS`.
  - Degrees 8–14: 22/30/42/56/77/101/135 shapes OK (463/463), 0 failures.
  - Sage: 446/446 minors equal and nonzero.
  - Degree 15: 176/176 certificates OK (7 with D=0). 169 determinants are nonzero and equal the stored ones; Bareiss
    agrees on all 169; all 169 B matrices are identical to the indep_eval B.
- `20_hard_validate.sh`: PASS at both primes (validation).

**Resources:** 2,708 s wall on 10 cores (about 7.5 core-hours), peak about 11 GB per process. The extracted archive is
about 48 MB.
