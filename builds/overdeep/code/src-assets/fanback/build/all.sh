#!/bin/bash
# everything from the sculpture to the GLB, about 25 minutes at 4096. usage: ./all.sh 2048|4096
cd "$(dirname "$0")"; set -e; [[ "$1" =~ ^(1024|2048|4096)$ ]] || { echo "usage: ./all.sh 1024|2048|4096"; exit 1; }
./low.sh; ./low2.sh; ./bl.sh decimate1.py 10200; python lods.py; python poses.py | grep -E "miss [1-9][0-9]" || true
python skin.py $1; ./bl.sh assemble.py export; python finish_glb.py
