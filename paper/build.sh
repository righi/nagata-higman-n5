#!/bin/bash
# The authoritative build of the manuscript runs in the development tree, where scripts/status.py regenerates
# data/status_macros.tex and the tables from the original logs. This archive ships the generated paper.tex and
# data/*.tex; rebuild the PDF with ../scripts/30_build_paper.sh.
exec bash "$(dirname "$0")/../scripts/30_build_paper.sh"
