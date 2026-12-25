#!/bin/sh
set -eu
ffmpeg -v error -y -i picture.mp4 -i score.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 320k -ar 48000 -af volume=-1dB -metadata title="Vesper II" -movflags +faststart -t 57.5 Vesper-II.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,pix_fmt,avg_frame_rate,duration,nb_frames,sample_rate,channels:format=duration,size -of json Vesper-II.mp4
