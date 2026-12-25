#!/bin/bash
# paint.sh low|high scale workers : fills one atlas with several processes
cd "$(dirname "$0")"; python paint.py $1 $2 -1/1 || exit 1; for ((i=0;i<$3;i++)); do python paint.py $1 $2 $i/$3 & done; wait; python paint.py $1 $2 -2/1
