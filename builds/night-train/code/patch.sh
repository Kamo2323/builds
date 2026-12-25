#!/bin/sh
# Replaces frames of a finished piece with a re-rendered range. usage: ./patch.sh DIR PIECE PIECE_START PATCH.mp4 PATCH_START
# The old piece is kept as PIECE.old.mp4.
D="$1"; P="$2"; n(){ ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 "$1" | tr -d ',\r'; }
A=$(awk "BEGIN{printf \"%d\", ($5-$3)*30+.5}"); T=$(n "$D/$P.mp4"); K=$(n "$4"); B=$((A+K)); mv "$D/$P.mp4" "$D/$P.old.mp4"
F="[0:v]split[x][y];[x]trim=end_frame=$A,setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[m];[y]trim=start_frame=$B,setpts=PTS-STARTPTS[b]"
if [ "$A" -eq 0 ]; then F="[0:v]trim=start_frame=$B,setpts=PTS-STARTPTS[b];[1:v]setpts=PTS-STARTPTS[m];[m][b]concat=n=2[v]"; elif [ "$B" -ge "$T" ]; then F="[0:v]trim=end_frame=$A,setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[m];[a][m]concat=n=2[v]"; else F="$F;[a][m][b]concat=n=3[v]"; fi
ffmpeg -v error -y -i "$D/$P.old.mp4" -i "$4" -filter_complex "$F" -map "[v]" -r 30 -c:v libx264 -preset veryfast -crf 3 -pix_fmt yuv444p10le "$D/$P.mp4" && echo "$P: frames $A to $((B-1)) replaced, $(n "$D/$P.mp4") of $T frames"
