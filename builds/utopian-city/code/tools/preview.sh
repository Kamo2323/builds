#!/bin/bash
# Motion test video with sound: tools/preview.sh exr_dir out.mp4 [step]   Same grade as the final film, at the size of the test frames. step 2 uses every second frame (15 a second).
set -e; cd "$(dirname "$0")/.."; d=$1; o=$2; s=${3:-1}; g=work/prev; rm -rf $g $g.seq; mkdir -p $g $g.seq; python src/post.py $d $g jpg
i=0; for ((n=0;n<900;n+=s)); do f=$(printf '%s/f%04d.jpg' $g $n); [ -f $f ] || { echo "MISSING frame $n"; exit 1; }; cp $f $(printf '%s.seq/%04d.jpg' $g $i); i=$((i+1)); done; echo "$i frames"
ffmpeg -v error -y -framerate $((30/s)) -start_number 0 -i $g.seq/%04d.jpg -i out/score_route2.wav -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 17 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -t 30 -movflags +faststart "$o"
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of compact "$o"
