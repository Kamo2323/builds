#!/bin/sh
set -eu
# Run from the viewer directory. Point EARSHOT at another installation if needed.
ear=${EARSHOT:-earshot}
mkdir -p tests/r2
if [ "${1:-}" = "--rebuild" ]; then
  "$ear" make --spec sound/bank.json -o sound/bank
  python3 sound/mix.py
fi
ffmpeg -v error -y -i out/ronin-silent.mp4 -i sound/mix.wav -map 0:v:0 -map 1:a:0 \
  -c:v copy -c:a aac -b:a 256k -ar 48000 -movflags +faststart tests/r2/delivery.mp4
ffmpeg -v error -y -i tests/r2/delivery.mp4 -vn -af atrim=end_sample=936000 \
  -ar 48000 -c:a pcm_f32le tests/r2/delivery.wav
"$ear" measure --light sound/mix.wav tests/r2/delivery.wav | tee tests/r2/delivery.txt
mv tests/r2/delivery.mp4 out/ronin.mp4
