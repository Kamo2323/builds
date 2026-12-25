from PIL import Image,ImageFont,ImageDraw
from pathlib import Path
import sys
shots={.2:'The city',2:'Floating garden',5:'Waterfall',7.5:'Lantern canal',8.5:'Koi',11.5:'The canal express',15:'Matcha',18.5:'The sacred rope',22:'In bloom',25.5:'Red-crowned cranes',29.5:'Return'}
def filename(t):return Path(f'out/astra-cbc-r1-still-{t:.1f}s.png')
def font(s):return ImageFont.truetype('assets/ShipporiMincho-ExtraBold.ttf',s)
def review():
 for t in map(float,sys.argv[1:]):
  p=filename(t);im=Image.open(p)
  assert im.size==(2560,1440)
  im.resize((896,504),Image.Resampling.LANCZOS).save(f'work/review{t:.1f}s.png')
  x,y={.2:(1544,1112),2:(2070,940),5:(450,613),7.5:(340,420),8.5:(270,1070),11.5:(1870,552),15:(1225,433),18.5:(868,194),22:(272,687),25.5:(1135,498),29.5:(1210,265)}[t]
  im.crop((x-242,y-152,x+242,y+152)).save(f'work/crop{t:.1f}s.png')
  print(p,im.size,im.mode,p.stat().st_size)
def sheet():
 w=1024;h=w*9//16;g=32;b=79
 ink='#0b1724';paper='#fff4e8';pink='#ffadbd';muted='#a3bfca';gold='#deb676'
 im=Image.new('RGB',(3*w+4*g,4*(h+b)+2*g),ink);draw=ImageDraw.Draw(im)
 def label(x,y,txt,size,color=paper,anchor='lm'):draw.text((x,y),txt,font=font(size),fill=color,anchor=anchor)
 x=g+50
 label(x,112,'A S T R A       /       R O U N D   1',28,gold)
 draw.line((x,165,w-60,165),gold,2)
 label(x,278,'桜の都',119,pink)
 label(x,415,'Cherry Blossom City',81)
 label(x,547,'BLENDER  5.3.1      /      CYCLES      /      30 FPS',28,muted)
 for i,(t,name) in enumerate(shots.items(),1):
  x=g+(i%3)*(w+g);y=g+(i//3)*(h+b)
  with Image.open(filename(t)) as pic:
   assert pic.size==(2560,1440) and pic.mode=='RGB'
   im.paste(pic.resize((w,h),Image.Resampling.LANCZOS),(x,y))
  label(x+3,y+h+31,f'{t:04.1f} s',30,pink)
  label(x+156,y+h+31,name,31)
  label(x+w-4,y+h+31,f'F {round(t*30):03d}',24,muted,'rm')
 im.save('out/astra-cbc-r1-sheet.jpg',quality=96,subsampling=0)
 im.resize((1320,round(im.height*1320/im.width)),Image.Resampling.LANCZOS).save('work/sheet.jpg',quality=93)
 print('Sheet',im.size,len(shots),'frames')
if __name__=='__main__':
 if len(sys.argv)>1:review()
 else:sheet()
