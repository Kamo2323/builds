#!/bin/sh
# Joins the rendered pieces and adds the soundtrack. usage: ./join.sh DIR OUT.mp4 [crf]
ffmpeg -v error -y -f concat -safe 0 -i "$1/list.txt" -i audio/soundtrack.wav -map 0:v -map 1:a -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -r 30 -c:v libx264 -preset slow -crf "${3:-14}" -profile:v high -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a aac -b:a 320k -t 57.5 -movflags +faststart "$2"
ffprobe -v error -count_packets -show_entries stream=codec_name,width,height,r_frame_rate,pix_fmt,duration,nb_read_packets,sample_rate,channels -show_entries format=duration,size,bit_rate -of compact "$2"
