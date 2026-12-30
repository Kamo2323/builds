#!/bin/bash
# bash render-film.sh   All 1,200 frames into out/opus.mp4, in parts of 50. Run it again to carry on where it stopped.
cd "$(dirname "$0")" || exit 1
mkdir -p out/parts
frames() { ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 "$1" 2>/dev/null; }
: > out/parts/list.txt
for f in $(seq 0 50 1150); do
  # samples per frame: more for the fast, bright and dark places
  if [ $f -lt 400 ]; then spp=44; elif [ $f -lt 500 ]; then spp=42; elif [ $f -lt 550 ]; then spp=49; elif [ $f -lt 650 ]; then spp=54
  elif [ $f -lt 700 ]; then spp=53; elif [ $f -lt 850 ]; then spp=62; else spp=92; fi
  p=out/parts/$(printf %04d $f).mp4
  if [ "$(frames $p)" != 50 ]; then
    node render.mjs f0=$f f1=$((f + 50)) w=1920 h=1080 spp=$spp crf=11 preset=medium out=out/parts/tmp.mp4 || exit 1
    [ "$(frames out/parts/tmp.mp4)" = 50 ] || { echo "part $f is not complete"; exit 1; }
    mv out/parts/tmp.mp4 $p
  fi
  echo "file $(basename $p)" >> out/parts/list.txt
done
ffmpeg -v error -y -f concat -safe 0 -i out/parts/list.txt -c copy -movflags +faststart out/opus.mp4 && echo "Done: out/opus.mp4"
