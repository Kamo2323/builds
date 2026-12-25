# tools/views.sh name view... : renders views and builds one contact sheet temp/<name>.jpg
n=$1; shift; timeout 100 node tools/shot.mjs $n "$@" 2>&1 | grep -v "powerPref" | cut -c1-700 | head -${LINES_MAX:-14}; python - "$n" "$#" <<'P'
import sys; from PIL import Image; import os
n,c=sys.argv[1],int(sys.argv[2]); fs=[f'../temp/{n}_{i}.jpg' for i in range(c)]; fs=[f for f in fs if os.path.exists(f)]
k=len(fs); 
if k>1:
    cols=2; w,h=960,540; im=Image.new('RGB',(cols*w,((k+1)//2)*h))
    for i,f in enumerate(fs): im.paste(Image.open(f).resize((w,h),Image.LANCZOS),((i%2)*w,(i//2)*h))
    im.save(f'../temp/{n}.jpg',quality=90)
P
