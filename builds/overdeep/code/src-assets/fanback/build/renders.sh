#!/bin/bash
# the check pictures in ../renders, from the exported GLB. uses the shared card in short turns, about a minute each
cd "$(dirname "$0")"; mkdir -p ../renders
for g in "q head side" "back plant:plant nose" "jaw:jaw pit:leglift nape:neck50" "Q:fold leap2:leap neck" "foot eye flank"; do ./view.sh glb "$g" res=1280x720 spp=64 || { echo "stopped at: $g"; exit 3; }
  for v in $g; do n=${v/:/_}; [[ $v == *:* ]] || n=${v}_rest; cp ../../../temp/fanback/r/$n.jpg ../renders/; done; done
./view.sh glb "lod" res=1280x720 spp=64 lod=1 && cp ../../../temp/fanback/r/lod_rest.jpg ../renders/lod1_rest.jpg
