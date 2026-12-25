from architecture import *
random.seed(122)
temples=[pagoda(n,c,True) for n,c in [(4,tile),(3,blue),(2,jade),(1,tile)]]
houses=[pagoda(i,c) for i in [1,2] for c in [tile,jade,blue]]
arch=bridge()
put(bridge(4.01),(0,-102.18,0))
for y in (-68,-43):put(arch,(0,y,0))

gate=torii()
for y in (-76,-56,-29.4):put(gate,(0,y,0))
put(arch,(10.6,13.4,0),(.68,.68,.55),.17)
# Quays and blocks
m=Batch()
for s in [-1,1]:
 for x,width in [(35,52),(101,50),(178,62),(290,119),(448,150)]:
  for a,b in [(-410,-249),(-231,-168),(-150,-19),(1,128),(155,370)]:
   if x==35 and a==1:continue
   m.box((s*x,(a+b)*.5,-.4),(width,b-a,3),stone)
   m.box((s*x,(a+b)*.5,1.14),(width+.24,b-a+.22,.26),cream)
   for y in np.arange(a+9,b-5,17):
    for v in np.arange(x-width*.5+9,x+width*.5-5,17):
     if x==35 and v<26 and y<-10:continue
     if x>=101 and U(0,1)<.47:continue
     pos=(s*v+U(-1,1),y+U(-1,1),1.31)
     if U(0,1)<.19:tree(pos,U(1.37,2.4),ri(0,1))
     else:put(pick(houses),pos,(U(.88,1.24),U(.84,1.22),U(.7,1.85)),pick([0,.1,-.14]))
     if x<178:tree((s*(v-7),y-6,1.3),U(.84,1.77),ri(0,1))
 for j in range(165):
  y=U(-255,-17);x=U(23,61)
  if -171<y<-147 or -252<y<-228:continue
  bush((s*x,y,1.48),U(.8,2.7),ri(0,1))
 for x,y,z in [(35,-120,1.52),(43,-42,1.36),(56,31,1.64),(46,86,1.51),(45,-191,1.27),(32,-261,1.5)]:
  put(temples[ri(0,1)],(x*s,y+U(-7,7),1.31),z)
m.done('Ward platforms')
m=Batch()
for s in (-1,1):
 for j in range(135):
  a=j*1.6-235
  if -169<a<-150:continue
  m.box((s*9.04,a,.48),(.47,1.56,1.09),stone)
  m.box((s*9.01,a,1.11),(.73,1.58,.22),cream)
  if j%3==0:
   m.cyl((s*9,a,1.69),.096,.98,dark)
   m.cyl((s*9,a,2.16),.127,.086,gold)
   if j%6==0:lantern(m,(s*9,a,2.64),.297,glow)
  if j%10==1:tree((s*11.7,a,1.27),U(.8,1.42),pick([0,1,1]))
  if ri(0,2):bush((s*9.7,a,1.54),U(.69,1.34),pick([0,0,1]))
 m.box((s*9.05,-83,1.94),(.087,131,.091),dark)
m.done('Granite walk')
def text(sign,p,size,angle,hue):
 f=bpy.data.curves.new('Shop','FONT');f.font=font;f.body='\n'.join(sign);f.size=size;f.space_line=1.09;f.align_x='CENTER';f.align_y='CENTER';f.extrude=.013;f.materials.append(hue)
 o=obj('Shop',f);o.location=p;o.rotation_euler=(pi/2,0,angle)
font=bpy.data.fonts.load(str(ROOT/'assets/ShipporiMincho-ExtraBold.ttf'))
def shop(n):
 m=Batch();C=pick([blue,red,jade,ink]);r=pick([blue,tile,tile,jade])
 m.box((0,0,4.52),(8.87,8.85,9.04),cream)
 for j in range(3):
  z=j*3
  m.box((0,-4.48,z+1.6),(8.66,.08,2.48),rice if j else ink)
  for k in range(-16,17):
   m.box((k*.269,-4.549,z+1.5),(.05,.074,2.57),dark)
  for k in range(6):m.box((0,-4.57,z+.41*k+.38),(8.64,.07,.057),wood)
  for k in range(-2,3):m.cyl((k*2.15,-4.693,z+1.45),.137,3.01,dark if n%2 else red,10)
  m.box((0,-4.78,z+2.92),(9.02,1.62,.26),dark)
  m.box((0,-5.43,z+2.88),(9,.27,.25),r)
  m.box((0,-5.58,z+2.82),(9,.055,.05),gold)
  for k in range(-16,17):m.bar((k*.27,-4.5,z+3.46),(k*.27,-5.6,z+3.045),.069,r,6)
  if j:
   railing(m,(0,-5.29,z+.08),8.83,.77,rot(0),red if n%2 else dark)
  else:
   for k in range(-5,6):
    m.box((k*.763,-5.17,2.32),(.743,.052,1.08),C)
    m.ball((k*.763,-5.21,2.28),(.178,.019,.178),cream,12)
    m.box((k*.763,-5.21,1.93),(.742,.02,.046),gold)
  if not j or j==2:
   for x in [-3.6,-1.7,1.7,3.6]:lantern(m,(x,-5.65,z+2.11),.33,scarlet if j else glow)
 m.box((.86,-5.54,5.51),(.28,3.26,.211),dark)
 m.box((.86,-6.76,3.54),(.26,1.21,3.85),gold)
 m.box((.86,-6.76,3.54),(.294,1.134,3.71),rice if n%2 else C)
 roof(m,(0,0,9.33),5.41,2.62,r,True)
 return m.build('Machiya')
shops=[shop(i) for i in range(6)]
signs=['桜茶屋','寿司','抹茶','甘味処','蕎麦','和菓子','天ぷら','団子','旅館','花屋']
for s in (-1,1):
 for j,y in enumerate(np.arange(-145,-8,9.12)):
  a=-s*pi*.5;n=ri(0,5);p=V((s*18.1+(1.45 if s>0 else 0)+(3.3 if s>0 and y>-12 else 0),y,1.3))
  put(shops[n],p,1,a)
  text(pick(signs),p+rot(a)@V((.86+s*.165,-6.76,3.54)),.995,0,ink if n%2 else cream)
  if j%4==0:tree((s*11.7,y+3.65,1.21),U(.83,1.22),1)
# Tree platforms
for x,y,z,v,i in [(-15,36,32,.92,2),(3,33,31,.81,3),(1,39,49,.71,2),(-19,36,54,.74,3),(16,34,22,1,2),(-27,37,43,1,2)]:
 m=Batch();m.cyl((0,0,-.45),6.87,.76,dark,32);m.cyl((0,0,-.17),6.94,.114,gold,32)
 for k in range(12):
  u=rot(k*tau/12)@X
  m.bar(u*6.04-Z*.73,Z*-5+Y*4,.24,red)
  lantern(m,u*6.68-Z*1.53,.43,glow)
 m.tube([(0,3,-4.7),(-x*.44,5,-7),(-x*.83,9,-11)],[1.7,2.1,3.8],bark,12)
 m.done('Roost',(x,y,z),v)
 put(temples[i],(x,y,z),v,.16)
 lamp('Lantern pool',(x,y-5.61*v,z+1.4),510,'ff9035',2)
for i in range(65):
 a=U(0,tau);r=U(12,21)
 bush((r*cos(a),40+r*sin(a),1),U(2,5),pick([0,0,1]))

random.seed(311)
# Terraced park belts
m=Batch()
for s in [-1,1]:
 for j in range(55):
  x=U(30,93);y=U(19,116)
  m.ball((x*s,y,-1),(U(11,28),U(8,19),U(2,7)),pick(leaf),10)
  tree((x*s,y,1),U(1.14,3.7),pick([0,0,1]))
 for i in range(480):
  x=pick([U(56,63),U(76,115),U(127,178),U(208,290)])
  y=U(-315,294);r=U(3,13)
  m.ball((s*x,y,-.4),(r,r,U(2,6)),pick(leaf),8)
  if i%2==0:tree((s*x,y,1.9),U(1.8,4.27),pick([0,0,0,1]))
m.done('Promenades')
# Water gardens
import waterfall
from surfaces import moss
def island(x,y,z,r,i,angle=0,detail=False):
 p=V((x,y,z));m=Batch()
 m.lathe(p,[(r*.11,-r*.94),(r*.68,-r*.51),(r*.96,-r*.25),(r,-r*.061),(r*.98,0)],[stone,ink,gold,leaf[0]],32)
 for section in range(3):
  m.ring(p-Z*r*(.26+section*.119),r*(1.008-section*.102),r*.015,[gold,ice,brass][section],48)
 for j,(u,v) in enumerate(circle(37)):
  q=p+V((r*u,r*v,0))*U(.8,.96)
  m.ball(q-Z*r*.2,(r*U(.08,.22),r*.13,r*U(.13,.41)),moss,12)
  bush(q,r*U(.13,.27),pick([0,0,0,1]))
  if j%3==0:tree(q-Z*.06*r,U(.116,.191)*r,pick([0,1,1]))
  if detail:
   for k in range(5):
    q1=q+V((u,v,0))*r*U(.09,.2)
    m.tube([q,q1,q1-Z*U(1.8,7.6)],[.18,.14,.012],pick(leaf),6)
 m.done('Floating garden')
 put(temples[i],p,r*.082,angle)
 waterfall.falls(p,r,angle,detail)
island(32,-213,103,16,0,-2.36,True)
island(-34,-151,91,16,1,-.28,True)
island(-113,-135,108,18,1,-.59)
island(87,-68,112,12,2,-2.4)
island(-71,123,136,10,1,-.78)
island(56,158,124,16,1,-2)
island(-163,24,148,15,1,-.86)
island(144,51,121,18,0,-1.87)
# Refraction bow carried by the spray
def veil(c,amount):
 m=mat('Spectrum',c,.57,0,1.14)
 t=m.node_tree;output=t.nodes['Material Output']
 plug(t,output.inputs[0],node(t,'MixShader',amount,node(t,'BsdfTransparent').outputs[0],t.nodes['Principled BSDF'].outputs[0]).outputs[0])
 return m
waterfall.arc()
from transit import trains,express
def animate(sec):
 waterfall.animate(sec);express(sec)
# The old tree is a shrine. Three strands of rice rope encircle the trunk.
random.seed(1344)
straw=mat('Straw','b8752a',.51,.19,0,'ffdc8a',9,.021)
m=Batch()
def cord(a):
 return V((-.5+12.6*cos(a),41.5+12.92*sin(a),36.7-1.6*cos(4*(a-4.33))))
for j in range(3):
 pts=[]
 for a in np.linspace(0,tau,720):
  phase=81*a+j*tau/3
  pts.append(cord(a)+.21*V((cos(a)*cos(phase),sin(a)*cos(phase),sin(phase))))
 m.tube(pts,.181,straw,9)
for i in range(42):
 a=i*tau/42;pos=cord(a);R=rot(a+pi/2)
 if i%3==0:
  for k in range(4):m.box(pos+R@V((k*.109,-.15,-.5-.287*k)),(.31,.038,.431),white,R@Matrix.Rotation(-.7,3,'Y'))
 else:
  m.lathe(pos,[(.26,-1.23),(.123,-.53),(.172,-.46),(.093,-.12)],[straw,red,gold],16)
m.done('Shimenawa')
# Enamel medallion and wind chimes under the rope
m=Batch();C=V((-5.1,28.47,34.35));R=rot(-.39)@Matrix.Rotation(pi/2,3,'X')
def disk(r,h,l,c):
 m.lathe(C+R@Z*h,[(r,-l*.5),(r,l*.5)],c,72,rot=R)
disk(1.35,0,.24,gold);disk(1.257,.16,.11,red);disk(1.16,.22,.07,brass);disk(1.09,.27,.12,ink)
for j,(x,y) in enumerate(circle(5)):
 m.ball(C+R@V((.552*x,.552*y,.34)),(.382,.216,.062),gold,18,R@rot(tau*j/5))
m.ball(C+R@Z*.39,.178,gold,16)
for j in range(3):
 p=C+R@X*(j-1)*.43-Z*1.04
 m.bar(p,p-Z*(.82+.42*(j==1)),.038,gold)
 p-=Z*(.86+.42*(j==1))
 m.lathe(p,[(.201,-.25),(.161,-.1),(.12,.011),(.038,.06)],gold)
 m.cyl(p-Z*.53,.063,.673,red)
m.done('Goshuin')
for j,(z,x,y) in enumerate([(39,-7,29),(25,-7,27),(50,-5,31),(45,8,31),(14,2,24),(31,1,29),(39,-14,31)]):
 for k in range(14):bush((x+U(-3.2,3.2),y+U(-.84,1.4),z+U(-.6,.6)),U(.62,1.79),1 if j%3==0 else 0,j%3==0)
 m=Batch()
 vine(m,x,y,z)
 m.done('Honeysuckle')
lamp('Glimmer',(-8.1,24.5,36.6),2700,'ffbd78',4,(-5.1,29,34))
lamp('Sun shafts',(-19,18,43),14500,'ffe7b3',6,(1,36,32))
for j in range(4):
 m=Batch();x=-5+j*3
 m.tube([(x-7,35,98),(x-3,32,95.3),(x,31,96),(x+3,34,98)],[.32,.23,.21,.18],bark)
 if j in [1,3]:
  p=V((x,30.9,92.4 if j==3 else 94.16))
  m.bar(p,(x,31,96),.032,brass)
  lantern(m,p,.616,glow if j==3 else scarlet,20)
 m.done('Garden lights')
 for k in range(4):bush((x+U(-1,1),U(30,33),U(95,97)),U(.9,2.1),1,True)
for y in [-29.4,-56,-76]:text('桜宮',(0,y-.39,10.96),.768,0,gold)
