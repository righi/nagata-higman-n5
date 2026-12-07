#!/bin/bash
# Compile the two C evaluators from source (the shipped *.original binaries are NOT used).
source "$(dirname "$0")/common.sh"
set -e
mkdir -p build
CC=${CC:-gcc}
$CC --version | head -1
$CC -O2 -shared -fPIC -o code/lchk-verifier/lchk/liblift.so code/lchk-verifier/lchk/lift.c
$CC -O2 -shared -fPIC -o build/klow.so code/klow/src/klow_v1.c
sha256sum code/lchk-verifier/lchk/liblift.so build/klow.so
echo "BUILD OK $(stamp)"
