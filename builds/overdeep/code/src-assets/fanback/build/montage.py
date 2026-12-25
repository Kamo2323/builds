import sys; from PIL import Image
T=sys.argv[1]; k=sys.argv[2]; n=int(sys.argv[3]) if len(sys.argv)>3 else 2; s=float(sys.argv[4]) if len(sys.argv)>4 else 1
a=[Image.open(T%c).convert('RGB') for c in k]; w,h=[int(q*s) for q in a[0].size]; a=[x.resize((w,h)) for x in a]; o=Image.new('RGB',(w*n,h*((len(a)+n-1)//n))); [o.paste(x,((i%n)*w,(i//n)*h)) for i,x in enumerate(a)]; o.save(T.split('clay')[0].rsplit('/',1)[0]+'/m.jpg',quality=92)
