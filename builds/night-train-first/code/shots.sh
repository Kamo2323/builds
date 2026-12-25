node tools/still.mjs "$@" 2>&1 | grep -v favicon | cut -c1-1200
