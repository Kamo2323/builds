#!/bin/bash
# Run one Blender script for this project: tools/bl.sh script.py args...
# Set BLENDER to the path of Blender 5.3.0. Without it, "blender" from the PATH is used. The log goes to work/log.
cd "$(dirname "$0")/.."; mkdir -p work/log; s=$1; shift; n=$(basename $s .py); src=$PWD/src; command -v cygpath > /dev/null && src=$(cygpath -w "$src")
export PYTHONPATH="$src"; timeout ${LIMIT:-600} "${BLENDER:-blender}" -b --python-use-system-env --factory-startup -noaudio --python-exit-code 7 -P "$s" -- "$@" > "work/log/$n.log" 2>&1; r=$?
grep -E "^(SAVED|RENDER|INFO|TIME|WARN)|Error|error|Traceback|File \"|line [0-9]+" "work/log/$n.log" | grep -v -i "hip" | tail -${TAILN:-25}; [ $r = 124 ] && echo "STOPPED after ${LIMIT:-600} s"; exit $r
