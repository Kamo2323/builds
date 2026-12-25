#!/bin/bash
# Finish the film: tools/final.sh exr_dir out.mp4 [png_dir]   grades every frame, adds the soundtrack, encodes for upload
set -e; cd "$(dirname "$0")/.."; d=$1; o=${2:-out/zenith.mp4}; g=${3:-out/frames}; mkdir -p $g;
python src/post.py $d $g png
ffmpeg -v error -y -framerate 30 -start_number 0 -i $g/f%04d.png -i out/score_route2.wav -vf "scale=1920:1080:flags=lanczos,format=yuv420p" -c:v libx264 -preset slow -crf 14 -maxrate 60M -bufsize 90M -profile:v high -g 30 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 320k -ar 48000 -frames:v 900 -t 30 -movflags +faststart "$o"
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration,bit_rate -show_entries format=size,duration -of compact "$o"
