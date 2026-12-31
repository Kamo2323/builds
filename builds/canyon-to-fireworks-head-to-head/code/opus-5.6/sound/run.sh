#!/bin/bash
# the whole sound from nothing: movement data from the film, layers, mix, checks. About half a minute. Needs Python 3 with numpy, and FFmpeg. The recordings lie in rec/.
set -e; cd "$(dirname "$0")"; mkdir -p work/pic stems
node tools/curves.mjs work/curves.json work/events.json > work/events.txt; python3 -I tools/walls.py ../assets/canyon2_sdf.bin work/curves.json > work/walls.txt
(python3 tools/build.py jet && python3 tools/build.py places) > work/l1.txt 2>&1 & a=$!; (python3 tools/build.py shells && python3 tools/build.py music) > work/l2.txt 2>&1 & b=$!; wait $a; wait $b
python3 src/make.py > work/mix.txt; python3 tools/check.py > work/check.txt & python3 tools/real.py > work/real.txt & wait
