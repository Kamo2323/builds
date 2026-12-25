#!/bin/bash
# tools/bl.sh src/film.py args...   Runs one Blender at a time for this project (lead and helpers, first come first served) and respects ../gpu.lock.
# LIMIT=seconds (default 300). PRIO=0..9, smaller goes first. NOGPU=1: processor only, does not wait for the card (film.py then renders with cpu, or only builds with check=1).
cd "$(dirname "$0")/.."; ROOT=$PWD; Q=$ROOT/work/queue; mkdir -p $Q work/log; me=${WHO:-lead}; LK=$ROOT/../gpu.lock; WP=$(cat /proc/$$/winpid 2>/dev/null || echo $$); q=$ROOT/work/.busy; t=$Q/none; mine=0; slot=0
done_() { [ $slot = 1 ] && rm -rf $q; [ -e "$t" ] && rm -f $t; [ $mine = 1 ] && grep -q christmas-clockwork $LK 2>/dev/null && rm -f $LK; }; trap done_ EXIT
first() { for f in $(ls $Q); do p=$(echo $f | cut -d_ -f3); if kill -0 $p 2>/dev/null; then [ "$Q/$f" = "$t" ]; return; else rm -f $Q/$f; fi; done; return 0; }
me_line() { echo "christmas-clockwork | $(date +%Y-%m-%dT%H:%M:%S) | pid $WP"; }
grab() { (set -C; me_line > $LK) 2>/dev/null; }      # atomic: works only while nobody holds the lock
w0=$(date +%s)
if [ -z "$NOGPU" ]; then t=$Q/${PRIO:-5}_$(date +%s%N)_$$_$me; : > $t; until first; do sleep .7; done; [ -e $LK ] && echo "INFO waiting for gpu.lock: $(cat $LK 2>/dev/null)"; python tools/grab.py "$(cygpath -w $LK)" $WP || { echo "INFO gave up on gpu.lock"; exit 9; }; mine=1; fi
until mkdir $q 2>/dev/null; do p=$(cat $q/pid 2>/dev/null); if [ -n "$p" ] && ! kill -0 $p 2>/dev/null; then rm -rf $q; else sleep .7; fi; done; slot=1; echo $$ > $q/pid
s=$1; shift; n=$(basename $s .py); b=$(date +%s); log=work/log/${me}_$n.log
BL="${BLENDER:?set BLENDER to your Blender 5.3.1 program}"
export PYTHONPATH="$(cygpath -w "$ROOT/src")"; export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 NOGPU
timeout ${LIMIT:-300} "$BL" -b -t 6 --python-use-system-env --factory-startup -noaudio --python-exit-code 7 -P "$s" -- "$@" > $log 2>&1; r=$?
echo "$(date +%H:%M:%S) $me $n waited $((b-w0))s ran $(($(date +%s)-b))s ${NOGPU:+cpu} $*" >> work/queue.log
grep -a -E "^(SAVED|INFO|TIME|WARN)|Error|Traceback|File \"|rror:" $log | grep -v -i " hip" | tail -${TAILN:-22}; [ $r = 124 ] && echo "STOPPED after ${LIMIT:-300} s"; exit $r
