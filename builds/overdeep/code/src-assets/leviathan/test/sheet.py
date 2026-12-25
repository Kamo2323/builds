import sys,glob; from PIL import Image
n=sys.argv[1]; c=int(sys.argv[2]) if len(sys.argv)>2 else 3; w=int(sys.argv[3]) if len(sys.argv)>3 else 760
f=sorted(glob.glob(f'../../../temp/leviathan/out/{n}_[0-9][0-9].jpg')); im=[Image.open(q) for q in f]; h=int(w*im[0].height/im[0].width); r=(len(im)+c-1)//c; S=Image.new('RGB',(c*w,r*h))
for i,q in enumerate(im): S.paste(q.resize((w,h),Image.LANCZOS),((i%c)*w,(i//c)*h))
S.save(f'../../../temp/leviathan/out/{n}.jpg',quality=88)
