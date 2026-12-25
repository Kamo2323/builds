from core import *
random.seed(5422)
pearl=mat('Ivory composite','f3e7d6',.21,.47)
steel=mat('Brushed titanium','6d8392',.26,.69)
windows=[mat('Low-e panels',a,.152,.72,.034,b,.118) for a,b in [('082750','72aecd'),('006161','80d7c5'),('284571','b1bfdc'),('1a3549','67899b'),('234854','99c9ce'),('225e84','e6bc8e')]]
opal=mat('Iridescent','78f6fe',.23,.29,.88)
def tower(kind,n):
 m=Batch();matte=pick([pearl,steel,white]);w=windows[n%6];cap=pick([brass,pearl,gold])
 def garden(p,r,z,d):
  x,y,_=p
  for i in range(19):
   a=U(0,tau);rr=U(.79,1)
   m.ball((x+cos(a)*r*rr,y+sin(a)*d*rr,z+U(.4,1.4)),(U(.61,1.67),U(.49,1.3),U(.74,1.96)),pick(leaf),6)
 def skin(prof,sides,levels,stripe=6,ribs=4):
  def pt(u,a,d=0):
   x,y,z,r,ratio,tw=prof(u)
   return V((x+(r+d)*cos(a+tw),y+(r+d)*ratio*sin(a+tw),z))
  base=len(m.v)
  for j in range(levels+1):
   t=j/levels
   for a in range(sides):m.v.append(pt(t,a*tau/sides))
   if j:m.link(base+(j-1)*sides,base+j*sides,sides,w,False)
  for j in range(levels+1):
   t=j/levels
   if j%stripe==0 or j==levels:
    x,y,z,r,d,tw=prof(t);p=(x,y,z)
    m.lathe(p,[(r+.24,-.41),(r+.54,-.27),(r+.53,.18),(r+.13,.34)],[steel,pearl,cap],sides,d,rot=rot(tw))
   else:
    for k in range(sides):
     a=k*tau/sides;b=(k+1)*tau/sides
     p=pt(t,a,.049);q=pt(t,b,.049)
     m.quad(p-Z*.18,q-Z*.18,q+Z*.064,p+Z*.064,matte)
  for j in range(sides):
   a=j*tau/sides
   m.tube([pt(t,a,.139) for t in np.linspace(0,1,29)],.28 if j%ribs==0 else .058,pearl if j%ribs==0 else steel,6)
   if j%ribs==0:m.tube([pt(t,a,.382) for t in np.linspace(.05,1,23)],.055,cap,5)
  k=len(m.v);m.face(tuple(range(base+levels*sides,base+(levels+1)*sides)),steel)
 if kind==0:
  # Narrow faceted obelisk
  skin(lambda t:(2.6*t*t,0,106*t,12.5*(1-.79*t**1.48),.82,.31),10,34,11,2)
  m.lathe((2.6,0,106),[(2.8,0),(2.4,4),(.45,11),(.061,19)],[w,cap,pearl],10)
  for j in [-1,1]:m.tube([(j*10,1,0),(j*8,1,51),(2+j*4,1,89),(2.62+j*.33,1,117)],[1.5,.9,.57,.093],pearl,6)
 if kind==1:
  # Offset, planted rectangular atria
  for j in range(7):
   z=j*13.8;x=2.1*sin(j*1.72);y=2*cos(j*1.77);a=10.6-.41*j;b=8.5-.26*j
   m.box((x,y,z+6.46),(a*2,b*2,12.8),w)
   for k in range(5):m.box((x,y,z+2.56*k),(a*2+.28,b*2+.28,.23),steel)
   for side in [-1,1]:
    for k in range(-5,6):
     m.box((x+k*a/5,y+side*b,z+6.41),(.161,.42,12.81),pearl)
     m.box((x+side*a,y+k*b/5,z+6.41),(.42,.161,12.81),pearl)
   m.box((x,y,z+12.88),(2*a+2,2*b+2,.63),pearl)
   m.box((x,y,z+13.26),(2*a+1.94,2*b+1.94,.16),cap)
   garden((x,y,0),a,z+13.47,b)
  for j in [-1,1]:m.box((j*4,0,47),(2.4,6,94),steel)
  for z in [97,97.63,98.26]:m.box((0,0,z),(5.16,4.52,.245),pearl)
 if kind==2:
  # Split sails, asymmetric crowns
  for j,height in [(-1,104),(1,79)]:
   def pr(t):return (j*(6.62+3.51*t**3),4*t**3,height*t,5.3*(1-.64*t**5),1.57,.14*j)
   skin(pr,14,32,8,7)
   u=V((0,0,0))
   for side in [-1,1]:
    pts=[]
    for t in np.linspace(0,1,31):
     x,y,z,r,d,q=pr(t);pts.append((x+side*(r+.18),y,z))
    pts.append((j*10.4,4,height+8));m.tube(pts,[.78]*31+[.014],pearl,8)
  for z in [36,63]:m.box((0,0,z),(18,4,1.5),gold)
 if kind==3:
  # Rotating lozenge plates
  skin(lambda t:(0,0,t*106,11.4-3.5*t+.61*sin(t*9),1,1.44*t),6,34,4,2)
  m.lathe((0,0,106),[(7.9,0),(6,3),(2.1,4.7),(.41,5),(.081,13)],[pearl,w,brass,gold],12)
 if kind==4:
  # Sky park and flared observation deck
  skin(lambda t:(0,0,t*76,8.36+3.1*cos(t*pi)**8,.86,0),24,23,7,6)
  m.lathe((0,0,76),[(11,0),(14,2),(14,2.4),(13.6,5),(14.6,5.31),(14,5.89),(11,6)],[pearl,brass,w,gold,pearl,steel],36,.86)
  garden((0,0,0),12.8,82,10.3)
  m.lathe((0,0,82),[(5,0),(4.9,5),(2.7,8),(.2,11),(.06,16)],[w,pearl,steel,gold],20)
 if kind==5:
  # Stepped aquamarine crown
  for j in range(4):
   h=[32,29,18,16][j];z=[0,32,61,79][j];r=12.8-2.37*j
   skin(lambda t:(j*1.45,0,z+t*h,r,.86,.27),8,round(h/3),5,2)
   garden((j*1.45,0,0),r,z+h,r*.86)
  m.lathe((4.3,0,95),[(3,0),(2,5),(.27,8),(.063,17)],[w,cap,steel],8)
 return m.build('Skyline '+str(kind))
styles=[tower(i,j) for i,j in enumerate([2,4,0,1,5,3])]
used=[]
def locate(x,y,h,w,k,angle):
 if any(hypot(x-u,y-v)<w*15+r for u,v,r in used):return
 if any(hypot(x-u,y-v)<w*16+r for u,v,r in [(87,-68,14),(-113,-135,23),(-163,24,17),(144,51,21),(-71,123,14),(56,158,20)]):return
 used.append((x,y,15*w))
 if k==3 and y>0:k=2 if x>0 else 0
 if k==3 and x<0 and y<-96:k=5
 put(styles[k],(x,y,-.6),(w,w,h/100),angle)
for side in [-1,1]:
 for j,(x,y) in enumerate([(94,-154),(86,-68),(92,0),(118,92),(147,182),(120,247),(71,-225),(160,-91),(171,23)]):
  locate(side*x,y,U(68,164),U(.71,1.13),[4,3,2,0,5,1,3,1,2][(j+side)%9],U(-.6,.6))
 for i in range(400):
  x=U(74,468);y=U(-280,336)
  if x<(y+243)*.29 or (y<0 and x<88):continue
  locate(side*x,y,U(28,154)*(1.13 if y>140 else .89),U(.56,1.28),ri(0,5),U(-1.3,1.3))
