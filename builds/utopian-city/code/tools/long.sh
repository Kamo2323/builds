#!/bin/bash
# A long test in pieces: tools/long.sh out_dir width samples frames parts   Each piece holds the card for up to 4 minutes, then leaves it free for 65 s.
cd "$(dirname "$0")/.."
while true; do r=$(TAILN=400 tools/bl.sh src/render.py "$@" skip) || { echo "$r" | tail -12; exit 1; }; echo "$r" | tail -2; echo "$r" | grep -q "INFO more" || break; sleep 65; done; echo long test done
