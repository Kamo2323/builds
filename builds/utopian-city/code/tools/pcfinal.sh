#!/bin/bash
# The final render on this PC in pieces of about 4 minutes, with the card free for 65 s in between: tools/pcfinal.sh out_dir order   order: 0,140,899-800
cd "$(dirname "$0")/.."
while [ ! -e work/pcstop ]; do r=$(TAILN=30 tools/bl.sh src/pcfinal.py "$@") || { echo "$r" | tail -12; exit 1; }; echo "$r" | grep -E '^(RENDER|INFO left)'; echo "$r" | grep -q "INFO left 0" && break; sleep 65; done; echo pc done
