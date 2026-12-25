#!/bin/sh
# Check one finished piece: contact sheet, one full-size frame, the three biggest jumps and brightness steps. usage: ./look.sh PIECE [every n] [frame no]
f=out/final/$1.mp4
./sheet.sh $f tmp/$1.png ${2:-13} 3 860
ffmpeg -v error -y -i $f -vf "select='eq(n,${3:-60})'" -frames:v 1 -update 1 tmp/$1f.png
python check-cut.py $f 2>&1 | awk '/jumps|brightness/{print;n=0;next} /frames|frozen|black|clipped/{print;next} n++<3'
