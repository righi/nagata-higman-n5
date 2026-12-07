#!/bin/bash
# Build paper/paper.pdf from the archived generated source (paper/paper.tex + paper/data/*.tex). Needs pdflatex + latexmk.
source "$(dirname "$0")/common.sh"
mkdir -p run/paper; cp -r paper/paper.tex paper/data run/paper/
cd run/paper
latexmk -pdf -interaction=nonstopmode -halt-on-error paper.tex > latex.out 2>&1; rc=$?
und=$(grep -c "undefined" paper.log)
echo "PAPER BUILD rc=$rc undefined_refs=$und pages: $(grep -o 'Output written on paper.pdf ([0-9]* pages' paper.log | grep -o '[0-9]* pages')"
sha256sum paper.pdf
