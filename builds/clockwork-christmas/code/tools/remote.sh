#!/bin/bash
# Runs on a rented machine: tools/remote.sh TAG ARGS for src/film.py. At most SLOTS Blenders at the same time.
cd /job; tag=$1; shift; mkdir -p work/log work/slots; n=${SLOTS:-3}
while :; do for i in $(seq 1 $n); do exec 9> work/slots/$i; flock -n 9 && break 2; done; sleep .5; done
PYTHONPATH=/job/src PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 timeout ${LIMIT:-900} ./blender/blender -b --python-use-system-env --factory-startup -noaudio --python-exit-code 7 -P src/film.py -- "$@" > work/log/$tag.log 2>&1; r=$?
grep -a -E '^(SAVED|INFO|TIME|WARN)|Error|Traceback|File "' work/log/$tag.log | tail -${TAILN:-20}; exit $r
