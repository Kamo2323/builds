#!/bin/bash
# The film before and after in one video, before on top, both in step, with sound: tools/compare.sh BEFORE.mp4 AFTER.mp4 OUT.mp4
set -e; cd "$(dirname "$0")/.."; mkdir -p work/cmp
python - <<'P'
import cv2, numpy as np
for t in ('before', 'after'):
    i = np.zeros((40, 120, 4), np.uint8); i[..., 3] = 120; cv2.putText(i, t, (10, 28), 0, .8, (255, 255, 255, 255), 2, cv2.LINE_AA); cv2.imwrite(f'work/cmp/{t}.png', i)
P
ffmpeg -v error -y -i "$1" -i "$2" -i work/cmp/before.png -i work/cmp/after.png -filter_complex "[0:v][2:v]overlay=10:10[a];[1:v][3:v]overlay=10:10[b];[a][b]vstack,format=yuv420p[v]" -map "[v]" -map 0:a -c:v libx264 -preset slow -crf 17 -c:a aac -b:a 256k -movflags +faststart "$3"
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of compact "$3"
