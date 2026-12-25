#!/bin/bash
# sculpt -> low mesh with UVs. args: triangles voxel
cd "$(dirname "$0")"; set -e; T=${1:-37800}; V=${2:-.0070}
python body.py dense $V; ./bl.sh decimate.py $T | grep -E "decim|rror"; 