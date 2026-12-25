# sh final.sh samples : renders the film in parts to out/v2/part-N.mp4, skips parts that exist, then joins them
cd "$(dirname "$0")"; i=0; : > out/v2/list.txt
for r in "0 7.5" "7.5 15" "15 22.5" "22.5 30" "30 37.5" "37.5 45" "45 52.5" "52.5 57.5"; do
  i=$((i+1)); f=out/v2/part-$i.mp4; echo "file 'part-$i.mp4'" >> out/v2/list.txt
  ffprobe -v error $f >/dev/null 2>&1 && continue
  echo "part $i $(date +%H:%M:%S)"; node tools/film.mjs $f 1920x1080 $1 $r 2>&1 | grep ms | tail -1
done
ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i out/v2/list.txt -c copy out/v2/silent.mp4 && echo "joined $(date +%H:%M:%S)"
