#!/bin/bash
# tools/clip/cut.sh <name> <width> <height> <crf> [KEY=value]... : records the clip, scores it and writes temp/<name>.mp4
cd "$(dirname "$0")/../.."; n=$1; w=$2; h=$3; q=$4; shift 4; node tools/clip/make.mjs ../temp/$n.js "$@"; rm -f ../temp/$n.mp4
OD_WAIT=400 OD_LIMIT=2400 node tools/clip/record.mjs $n ../temp/$n.js --w=$w --h=$h --scale=1 --q=grain=.006 --from=20 $([ $w != 1920 ] && echo --out=1920x1080) > ../temp/$n.log 2>&1
node tools/clip/sound.mjs $n >> ../temp/$n.log 2>&1; node tools/clip/mux.mjs $n ../temp/$n.mp4 $q >> ../temp/$n.log 2>&1; echo "finished $(date)" >> ../temp/$n.log
