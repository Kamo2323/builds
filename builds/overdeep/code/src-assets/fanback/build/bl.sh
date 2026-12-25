#!/bin/bash
# run a script inside our Blender, print only useful lines
cd "$(dirname "$0")/../../.."; s=$1; shift
tools/blender/blender-5.3.1-windows-x64/blender.exe -b --factory-startup -P src-assets/fanback/build/$s -- "$@" 2>&1 | grep -vE "^(Fra:|Saved|Time:|Blender |$|Read prefs)|Sample |Not freed" | tail -${LINES_OUT:-25}
