#!/bin/bash
# tools/deliver.sh   Final film, a copy under 100 MB and four stills from work/final/png and out/score.wav into out/final. It checks the files, but sends nothing.
set -e; cd "$(dirname "$0")/.."; mkdir -p out/final; O=out/final
python tools/preview.py work/final/png $O/christmas-clockwork.mp4 names=0 crf=${CRF:-13}
ffmpeg -y -loglevel error -i $O/christmas-clockwork.mp4 -c:v libx264 -preset slow -b:v 15M -maxrate 24M -bufsize 30M -pix_fmt yuv420p -c:a copy -movflags +faststart $O/christmas-clockwork-under-100mb.mp4
i=0; for s in 0000:poinsettia 0196:great-tree 0372:frozen-lake 0526:santas-workshop; do i=$((i+1)); cp work/final/png/${s%%:*}.png $O/christmas-clockwork-still-$i-${s#*:}.png; done
for f in $O/*.mp4; do echo "$f"; ffprobe -v error -count_frames -show_entries stream=codec_name,pix_fmt,color_space,color_primaries,color_transfer,width,height,r_frame_rate,nb_read_frames,duration,sample_rate -of compact=p=0 "$f"; done; ls -la $O | cut -c30-
