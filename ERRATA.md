# Errata and post-publication changes

The Zenodo record 10.5281/zenodo.24911129 (version 4) is the reference release. Its exact contents are the git tag
`v4.0`. Changes after that tag are documentation only: no code, data, certificate or manuscript change. They will be
consolidated into a later Zenodo version if and when one is made.

## Documentation corrections after v4.0 (from a post-publication release audit, 2026-12-07)
1. `README.md`: the directory table described `paper/` as manuscript v3. It is v4. The paper row now lists the actual files.
2. `TCB.md`:
   - the references now say "manuscript v4", and all section, lemma and corollary numbers were checked against the v4 build;
   - Lemma 4.4, Lemma 8.1, Lemma 8.3 and Corollary 8.4 were added to the list of mathematical inputs.
3. `TCB.md` item 5: it said the klow.c arithmetic bounds were "not separately audited". That was stale: the audit
   (`reports/K-KLAUD/AUDIT-KLOW.md`) was completed before release. Item 5 now agrees with the residual-risks section.
4. `TCB.md`: the independent input validator (`validate_klow_inputs.py`, `scripts/05_validate_klow.sh`) is now listed
   explicitly (item 8) as part of the sufficient verification pathway, and the four-step pathway is spelled out.
5. `reports/K-KLAUD/AUDIT-KLOW.md` §6.1: a per-defect justification for D1–D8 was added. It records that no defect was
   corrected in code and separates the fail-stop defects, those not reachable or lossless, and those closed for the
   validated inputs by the validator.
6. `results/cleanroom-published/`: a complete verification run on a fresh copy of the published Zenodo archive bytes.
   See `REPRODUCTION.md`, section "Verification of the published archive".

## Known erratum in the published manuscript (v4)
- §10, cost table, row "Archive": "1,058 files in the manifest". That is the file count of the version-3 clean-room
  snapshot. The published archive's manifest lists 1,615 files. No mathematical statement is affected.
- Title page: "Version 4, 7 December 2026". The record was published on 6 December 2026, US Eastern time.
  The Zenodo publication date is 2026-12-06. Dates in the files and logs that are in UTC (7 December) are correct as UTC timestamps.
