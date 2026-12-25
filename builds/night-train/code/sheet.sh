#!/bin/sh
# Contact sheet of a rendered piece. usage: ./sheet.sh in.mp4 out.png [every n frames] [columns] [width]
ffmpeg -v error -y -i "$1" -vf "select='not(mod(n,${3:-6}))',scale=${5:-384}:-2,tile=${4:-5}x$(( ( $(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 "$1" | tr -d ',\r') / ${3:-6} + ${4:-5} ) / ${4:-5} )):padding=3" -fps_mode vfr -frames:v 1 -update 1 "$2"
