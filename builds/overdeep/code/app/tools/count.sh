#!/bin/bash
# tools/count.sh : the numbers for BUILD.md
cd "$(dirname "$0")/../.."; n() { cat "$@" 2>/dev/null | wc -l; }; k() { echo $(( $(cat "$@" 2>/dev/null | wc -c) / 1000 )); }
G=$(find app/src app/index.html app/serve.mjs -type f \( -name '*.js' -o -name '*.mjs' -o -name '*.html' -o -name '*.css' \) ! -name taau.js); T=$(find app/tools -type f \( -name '*.js' -o -name '*.mjs' -o -name '*.py' -o -name '*.sh' \)); A=$(git ls-files src-assets tools | grep -E '\.(py|mjs|js|sh)$')
echo "- First commit: $(git log --reverse --format='%ad' --date=format:'%d %B %Y, %H:%M' | head -1). Last commit: $(git log -1 --format='%ad' --date=format:'%d %B %Y, %H:%M')."; echo "- Commits: $(git rev-list --count HEAD)."
echo "- Game: $(n $G) lines, $(k $G) KB of code, without the changed copy of the three.js upscaler. The lines are long, so the KB say more."; echo "- Scripts that build the creatures, the rifle and the pictures: $(n $A) lines, $(k $A) KB."; echo "- Tools for tests and videos: $(n $T) lines, $(k $T) KB."
echo "- Models and textures: $(du -sm app/public | cut -f1) MB on disk."
