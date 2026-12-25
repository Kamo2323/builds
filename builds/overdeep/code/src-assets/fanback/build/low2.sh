#!/bin/bash
# from the decimated mesh onwards (charts, unwrap, pack, tangents)
cd "$(dirname "$0")"; [ "$1" = nocharts ] || python body.py charts
for k in 0 1 2 2; do ./bl.sh unwrap.py ANGLE_BASED | grep rror; python body.py refine $k; done
./bl.sh unwrap.py ANGLE_BASED | grep rror; python body.py low; ./bl.sh tangent.py | grep tang
