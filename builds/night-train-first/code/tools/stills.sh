# sh tools/stills.sh out.png part time part time ... (8 pairs): frames of finished parts as a sheet
o=$1; shift; i=0; a=""; while [ $# -gt 1 ]; do i=$((i+1)); ffmpeg -hide_banner -loglevel error -y -ss $2 -i out/v2/part-$1.mp4 -frames:v 1 -vf scale=960:-1 out/v2/q$i.png; a="$a -i out/v2/q$i.png"; shift 2; done
ffmpeg -hide_banner -loglevel error -y $a -filter_complex "[0][1]hstack[a];[2][3]hstack[b];[4][5]hstack[c];[6][7]hstack[d];[a][b][c][d]vstack=4" $o
