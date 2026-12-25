#!/bin/bash
# render several views and tile them into temp/fanback/m.jpg. usage: view.sh source "views" [options]
cd "$(dirname "$0")"; O=$(cygpath -m "$PWD/../../../temp/fanback/r"); $( [ "$FB_DEV" = cpu ] || echo python gpu.py ${WAIT:-60} ) "$(cygpath -w "$(command -v bash)")" ./bl.sh render.py ${1} $O ${2} ${@:3} | grep -E "rror|held" | grep -v HIP; [ ${PIPESTATUS[0]} = 0 ] || exit 3; python - "$O" $2 <<'PY'
import sys; from PIL import Image
o=sys.argv[1]; a=[Image.open(f"{o}/{(k+':rest').split(':')[0]}_{(k+':rest').split(':')[1]}.jpg") for k in sys.argv[2:]]; n=1 if len(a)==1 else 2; w,h=a[0].size; m=Image.new('RGB',(w*n,h*((len(a)+n-1)//n))); [m.paste(x,((i%n)*w,(i//n)*h)) for i,x in enumerate(a)]; s=min(1,1920/m.size[0]); m.resize((int(m.size[0]*s),int(m.size[1]*s))).save(o+'/../m.jpg',quality=92)
PY
