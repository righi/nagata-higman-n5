#!/bin/bash
# Independent input validation for the klow chain (K-KLAUD validator, items V1-V13), p = 65521.
# (The optional --engine-so SYT cross-check needs the audit's instrumented build, which exports klow_syt_codes; it is not used here.)
# Exit 0 and "VALIDATION OK" on success; exit 2 and "FAIL [Vn]" lines otherwise.
source "$(dirname "$0")/common.sh"
mkdir -p run
$PY code/klow/validate_klow_inputs.py data/p65521 --p 65521 --json run/klow_validate.json
