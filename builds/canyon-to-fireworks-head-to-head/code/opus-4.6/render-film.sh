#!/bin/bash
# bash render-film.sh   All 1,200 frames into out/opus-4.6.mp4, in 5 parts of 240. Run it again to carry on where it stopped.
cd "$(dirname "$0")" || exit 1
mkdir -p out; : > out/list.txt
for a in 0 240 480 720 960; do
  p=seg-$a-$((a + 240)).mp4
  if [ ! -f out/done-$p ]; then node render.mjs $a $((a + 240)) && mv out/$p out/done-$p || exit 1; fi
  echo "file done-$p" >> out/list.txt
done
ffmpeg -v error -y -f concat -safe 0 -i out/list.txt -c copy -movflags +faststart out/opus-4.6.mp4 && echo "Done: out/opus-4.6.mp4"
