#!/bin/bash
# Rough version from coarse to fine, so faults show early: tools/rough.sh OUT_DIR STEP [WIDTH] [SAMPLES]
# STEP is the finest step (2 is 15 frames a second). Holds the card for under 5 minutes, then leaves it free for 1 minute. touch work/roughstop ends it.
cd "$(dirname "$0")/.."; o=$1; e=$2; w=${3:-640}; n=${4:-24}; rm -f work/roughstop
for st in 16 8 4 2 1; do [ $st -lt $e ] && break
  while :; do [ -f work/roughstop ] && exit; q=$(HOLD=270 TAILN=400 tools/bl.sh src/render.py $o $w $n 0-899:$st all skip noblur) || { echo "$q" | tail -5; exit 1; }
    echo "$(date +%H:%M) step $st: $(ls $o/*.exr | wc -l) frames"; echo "$q" | grep -q "INFO more" || break; sleep 60; done
done; echo finished
