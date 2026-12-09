#!/bin/bash
# usage: run_all.sh <sdc file> <output dir>   (run from the repo root)
SDC=$1; OUT=$2
mkdir -p "$OUT"
while read c; do
  echo "== $c"
  CORNER=$c SDC=$SDC OUTDIR=$OUT sta -no_splash -exit sta/scripts/run_corner.tcl > "$OUT/log_$c.txt" 2>&1
done < sta/scripts/corners.txt
