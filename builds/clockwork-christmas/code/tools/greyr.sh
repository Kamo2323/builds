#!/bin/bash
# tools/greyr.sh OUT A B [A B ...]   grey frames A to B on the two rented test cards, one Blender for each pair, then they come back to OUT
cd "$(dirname "$0")/.."; out=$1; shift; python tools/farm.py sync > /dev/null; i=0
while [ $# -gt 1 ]; do p=xmas-$((2+i%2)); python tools/farm.py sh "cd /job && SLOTS=9 tools/remote.sh grey_$1 frames=$1-$2 grey=1 w=${W:-640} over=1 out=$out" $p | grep -E "Error|WARN part|TIME total" & i=$((i+1)); shift 2; done; wait
python tools/farm.py pull $out > /dev/null; ls $out | wc -l
