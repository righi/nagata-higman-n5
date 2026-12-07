#!/bin/bash
# Check sha256 of every archived file against MANIFEST.sha256 (exit 0 iff all match).
source "$(dirname "$0")/common.sh"
n=$(grep -c . MANIFEST.sha256)
if sha256sum -c --quiet MANIFEST.sha256; then echo "MANIFEST OK: $n files"; else echo "MANIFEST FAILED"; exit 1; fi
