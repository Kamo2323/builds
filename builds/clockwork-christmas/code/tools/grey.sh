#!/bin/bash
# Grey film in chunks: tools/grey.sh A B [A B ...]   Finished frames are kept, so it can be run again.
cd "$(dirname "$0")/.."; while [ $# -gt 1 ]; do PRIO=${PRIO:-1} LIMIT=240 tools/bl.sh src/film.py frames=$1-$2 grey=1 w=960 out=work/grey > work/log/grey_$1.txt 2>&1; shift 2; done
