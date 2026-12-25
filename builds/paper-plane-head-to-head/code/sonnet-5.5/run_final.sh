#!/bin/bash
# renders one interleaved half of the film (part k of 2); retries (with --resume) if the page ever dies
k=$1
cd "$(dirname "$0")"
for attempt in 1 2 3 4 5 6; do
  node scripts/render.mjs --angle vulkan --range 0-1199 --part $k/2 --out frames --resume --profile p$k >> render_p$k.log 2>&1
  n=$(ls frames | wc -l)
  [ "$n" -ge 1200 ] && break
  echo "attempt $attempt ended with $n frames, retrying" >> render_p$k.log
  sleep 3
done
echo "worker $k done" >> render_p$k.log
