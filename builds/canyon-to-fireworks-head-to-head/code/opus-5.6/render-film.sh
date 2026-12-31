#!/bin/bash
# bash render-film.sh   All 1,200 frames into out/opus-5.6.mp4, in 20 parts of 60. Run it again to carry on where it stopped.
cd "$(dirname "$0")" || exit 1
mkdir -p out/parts; : > out/parts/list.txt
for i in $(seq 0 19); do
  p=$(printf %02d.mp4 $i); n=36; [ $i -ge 12 ] && n=40   # samples per frame
  [ -f out/parts/$p ] || node tools/shoot.mjs seg=$((i * 60))-$((i * 60 + 59)) w=1920 sub=$n file=out/parts/$p enc="-c:v libx264 -preset slow -crf 11 -profile:v high -g 60 -bf 2" || exit 1
  echo "file $p" >> out/parts/list.txt
done
ffmpeg -v error -y -f concat -safe 0 -i out/parts/list.txt -c copy -movflags +faststart out/opus-5.6.mp4 && echo "Done: out/opus-5.6.mp4"
