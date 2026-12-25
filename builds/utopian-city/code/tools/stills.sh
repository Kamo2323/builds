#!/bin/bash
# The key frames at final quality with their times: tools/stills.sh OUT_DIR [FRAMES]   writes OUT_DIR/exr, png and times.txt
cd "$(dirname "$0")/.."; b=$1; F=${2:-672,60,264,884,170,744,444,330,0,540,118,416,608,20,790,96}; mkdir -p $b/exr $b/png
while :; do q=$(HOLD=215 PRIO=${PRIO:-0} TAILN=400 tools/bl.sh src/render.py $b/exr 1920 200 $F all skip) || { echo "$q" | tail; exit 1; }; echo "$q" | grep RENDER | tee -a $b/times.txt; echo "$q" | grep memory; python tools/gradeall.py $b/exr $b/png; echo "$q" | grep -q "INFO more" || break; sleep 30; done; echo stills done
