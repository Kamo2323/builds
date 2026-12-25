#!/bin/bash
# tools/rbl.sh out=work/NAME frames=... [any argument of src/film.py]    Same as tools/bl.sh src/film.py, but on the rented RTX 4090. No waiting for the PC card.
# WHO=yourname in front. It sends the current src folder, renders, and brings the finished pictures back to the same folder here, graded in out/png.
# New letters (text()) must be built once on the PC first: WHO=x NOGPU=1 tools/bl.sh src/film.py frames=... parts=... check=1
case ${WHO:-lead} in lake|shop|lead) POD=${POD:-xmas-2};; *) POD=${POD:-xmas-3};; esac; cd "$(dirname "$0")/.."; out=$(printf '%s\n' "$@" | sed -n 's/^out=//p'); [ -z "$out" ] && { echo "out=work/NAME is missing"; exit 2; }; b=$(date +%s); tag=${WHO:-lead}_$$
python tools/farm.py sync $POD | grep -v "(0, '')"; WAIT=900 python tools/farm.py sh "cd /job && LIMIT=${LIMIT:-600} SLOTS=${SLOTS:-4} tools/remote.sh $tag $*" $POD; python tools/farm.py pull "$out" $POD > /dev/null
case " $* " in *" grey=1 "*|*" check=1 "*) ;; *) python src/post.py "$out" | tail -2;; esac; echo "rented card, $(($(date +%s)-b)) s in all"
