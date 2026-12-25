#!/bin/bash
# paints the 4096 skin for the mesh in temp/fanback and writes the game file. about 9 minutes, 8 processor cores, 3 GB of memory, no graphics card
cd "$(dirname "$0")"; set -e; T=../../../temp/fanback
if [ ! -f $T/low0.npz ] || [ ! -f $T/lods.npz ] || [ ! -f $T/fin_orm.jpg ] || [ ! -f $T/fbk.dll ]; then echo "temp/fanback is empty, do the full rebuild from NOTES.md"; exit 1; fi
rm -f $T/fanback.glb; python skin.py 4096; ./bl.sh assemble.py export; python finish_glb.py
