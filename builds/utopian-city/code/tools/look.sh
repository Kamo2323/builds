#!/bin/bash
# Quick look: tools/look.sh name width samples frames parts cols [options]. Renders, grades and makes one sheet at work/v/name.jpg
cd "$(dirname "$0")/.."; n=$1; rm -rf work/v/$n; mkdir -p work/v
TAILN=${TAILN:-12} tools/bl.sh src/render.py work/v/$n $2 $3 $4 $5 ${@:7} || exit 1
case "$*" in *cam=*) export NOSUN=1;; esac
python src/post.py work/v/$n work/v/$n jpg && python tools/sheet.py work/v/$n.jpg $6 $((1920/$6)) "work/v/$n/*.jpg"
