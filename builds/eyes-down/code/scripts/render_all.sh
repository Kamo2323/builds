#!/usr/bin/env bash
# Final render of all 450 frames. Resumes: finished frames are skipped, and a crash
# (another program grabbing the GPU, a driver reset) just restarts from the next frame.
cd "$(dirname "$0")/.." || exit 1
B="${BLENDER:-blender}"
mkdir -p frames/exr
for attempt in $(seq 1 40); do
  have=$(ls frames/exr/f[0-9][0-9][0-9][0-9].exr 2>/dev/null | wc -l)
  echo "[driver] attempt $attempt, $have/450 frames done, $(date '+%H:%M:%S')" >> frames/render.log
  [ "$have" -ge 450 ] && break
  "$B" -b blend/final.blend --python-exit-code 1 --python scripts/render.py -- \
      --frames 100-549 --out frames/exr --width 2560 --samples 144 --noise 0.011 --shutter 0.42 >> frames/render.log 2>&1
  have=$(ls frames/exr/f[0-9][0-9][0-9][0-9].exr 2>/dev/null | wc -l)
  [ "$have" -ge 450 ] && break
  nvidia-smi --query-gpu=memory.used,memory.free --format=csv >> frames/render.log 2>&1
  sleep 45
done
echo "[driver] finished with $(ls frames/exr/f[0-9][0-9][0-9][0-9].exr | wc -l)/450 frames at $(date '+%H:%M:%S')" >> frames/render.log
