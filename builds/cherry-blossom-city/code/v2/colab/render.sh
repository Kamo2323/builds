#!/usr/bin/env bash
# Render a frame range at final settings, finishing pass included: bash colab/render.sh finalA --frames 450-899 [--b]
# Run it again with the same name to carry on after a disconnect. Frames with a finished PNG are skipped.
# FALL_OUT=/some/folder keeps the PNGs there (a mounted Drive, say). FALL_JOBS sets how many Blenders run at once.
set -euo pipefail
V2="$(cd "$(dirname "$0")/.." && pwd)"
TOOLS="${FALL_TOOLS:-$V2/../tools}"
export BLENDER="${BLENDER:-$TOOLS/blender-5.3.1-linux-x64/blender}"
export PYTHONPATH="$TOOLS/pylib${PYTHONPATH:+:$PYTHONPATH}"
NAME="$1"
shift
cd "$V2"
exec python3 scripts/drive.py "$NAME" --final --jobs "${FALL_JOBS:-2}" "$@"
