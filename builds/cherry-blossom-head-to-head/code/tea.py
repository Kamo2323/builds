from district import veil
from architecture import *
random.seed(100)
lacquer=mat('Urushi','420e11',.205,.18,0,'981f0d',5,.002,(2,11,2))
tatami=mat('Rush','b68845',.68,0,0,'f0d89a',15,.004,(1,25,1))
silk=mat('Silk','951127',.4,0,0,'ec2b1d',22,.0007)
def pavilion():
 m=Batch()
 m.box((0,0,.62),(12.47,12, .66),dark)
 m.box((0,0,.93),(12.6,12.12,.074),gold)
 for i in range(-6,6):
  for j in range(-3,3):
   m.box((i+.5,j*2+1,.99),(.993,1.99,.081),tatami)
   m.box((i+.013,j*2+1,1.031),(.043,2,.005),ink)
   m.box((i+.013,j*2+1,1.035),(.004,2,.003),brass)
 for i in range(4):
  R=rot(i*pi/2)
  def q(x,y,z):return R@V((x,y,z))
  for j in range(-2,3):
   x=j*2.7
   m.cyl(q(x,-5.43,.17),.28,1.86,dark,14)
   if j==0:continue
   m.cyl(q(x,-5.43,3.38),.165,4.76,dark,24)
   for h,c in [(1.16,gold),(1.32,red),(4.86,brass),(5.07,jade)]:
    m.cyl(q(x,-5.43,h),.196,.158,c,20)
   for k in range(3):m.box(q(x,-5.43,5.21+k*.14),(.48+.19*k,.52+.21*k,.146),[red,gold,dark][k],R)
   if j<0 or j==1:
    lantern(m,q(x,-5.09,4.2),.317,glow,20)
   if i%2 and j<2:
    m.box(q(x+1.35,-5.43,2.77),(2.62,.054,3.39),rice,R)
    for k in range(9):m.box(q(x+k*.31,-5.37,2.78),(.046,.065,3.47),dark,R)
    for k in range(11):m.box(q(x+1.35,-5.36,1.18+k*.32),(2.61,.063,.041),wood,R)
  for s in [-1,1]:railing(m,q(4.09*s,-5.6,1.04),2.85,.81,R)
  for j in range(-17,18):
   m.box(q(j*.33,-5.43,4.99),(.081,.081,.89),dark,R)
  for j in range(2):m.box(q(0,-5.43,4.61+j*.84),(11.7,.32,.14),red,R)
  m.box(q(0,-5.43,4.52),(11.71,.283,.035),gold,R)
 for i in range(-9,10):
  m.box((i*.68,0,5.61),(.149,13,.157),wood)
  m.box((0,i*.68,5.47),(13,.123,.155),dark)
 m.box((0,0,5.8),(13.8,13.8,.26),dark)
 roof(m,(0,0,6.32),7.83,3.88,tile,True)
 m.done('Kissaten')
 for s in [-1,1]:
  for j in range(4):
   tree((s*U(6.7,11.44),U(6,12),.41),U(.75,1.52),1)
   bush((s*U(5,9),U(5,12),0),U(1.75,2.94))
 m=Batch()
 for j in range(290):
  x=U(1,11);y=U(5.8,12.55)
  r=U(.073,.34);m.cyl((x,y,.013),r,.019,pick(leaf),14)
  if j%6==0:
   for a,b in circle(9):m.ball((x+.1*a,y+.1*b,.09),(.062,.063,.132),pick(pink[1:]),8)
 m.done('Lotus')
pavilion()
m=Batch()
for x in [.011,1.14]:
 for y in [-.63,.63]:
  m.lathe((x,y,1.03),[(.061,0),(.085,.04),(.047,.23),(.074,.312)],[ink,lacquer,gold],16)
m.box((.58,0,1.35),(1.412,1.602,.097),ink)
m.box((.58,0,1.39),(1.43,1.612,.027),gold)
m.box((.58,0,1.418),(1.438,1.621,.037),lacquer)
m.box((.58,0,1.438),(1.4,1.591,.007),ink)
m.box((.47,0,1.448),(1.139,1.26,.009),wood)
m.box((.47,0,1.454),(1.127,1.248,.006),silk)
for i in [-1,1]:m.box((.47,i*.608,1.459),(1.127,.004,.005),gold)
for i in range(40):
 for s in [-1,1]:m.box((.021+i*.026,s*.648,1.451),(.006,.044,.006),brass)
# Wheel thrown stoneware
glaze=mat('Raku','05222c',.217,.25,0,'52c4bd',18,.0013,(1,1,.59))
ash=mat('Ash','5a3423',.44,.15,0,'f7e6be',25,.0013)
green=mat('Matcha','457c08',.165,.043,.09,'a9d322',36,.00027)
froth=mat('Froth','cedd70',.38,0,0,'82ac2c',95,.0004)
st=V((.037,0,1.459))
m.lathe(st,[(.115,0),(.134,.005),(.141,.012),(.108,.013)],[ink,gold,lacquer],72)
m.lathe(st,[(.062,.013),(.063,.023),(.056,.029),(.093,.042),(.113,.063),(.125,.101),(.129,.128),(.13,.151),(.127,.154),(.12,.154),(.118,.15),(.114,.077),(.062,.045),(.001,.043)],[ash,brass,glaze,glaze,glaze,glaze,glaze,gold,gold,ash,ash,ash,ash],96)
for z,r in [(.033,.073),(.055,.107),(.116,.127),(.123,.128),(.144,.13)]:m.ring(st+Z*z,r,.0008,gold,96)
# Gilded plum motif
for i in range(7):
 a=U(3.43,5.2);h=U(.078,.112)
 for u,v in circle(5):
  ang=a+u*.054;z=h+.006*v;r=.125+(z-.10)*.19
  m.ball(st+V((r*cos(ang),r*sin(ang),z)),.0043,gold,8)
surface=st+Z*.137
m.cyl(surface-Z*.006,.118,.008,green,112)
# Radial profile of the impact wave, sampled as an actual liquid surface
liquid=Batch()
radial=np.linspace(.00001,.118,192)
for i,r in enumerate(radial):
 liquid.v.extend((x*r,y*r,0) for x,y in circle(144))
 if i:liquid.link(i*144,(i-1)*144,144,green)
tea=liquid.done('Tea surface',surface)
base_xyz=np.array(liquid.v,dtype=np.float32)
for j in range(1030):
 r=.114-U(0,1)**4*.039;a=U(0,tau);q=U(.0004,.0023)
 m.ball(surface+V((r*cos(a),r*sin(a),.00003)),(q,q,.52*q),froth,6)
m.done('Chawan')
def pot():
 m=Batch()
 enamel=mat('Porcelain midnight','052542',.16,.41,0,'215d7a',19,.0009)
 m.lathe((0,0,0),[(.09,0),(.123,.016),(.148,.055),(.16,.095),(.156,.14),(.137,.175),(.095,.196),(.093,.205),(.105,.21),(.104,.218),(.04,.236),(.016,.237),(.023,.247),(.018,.259)],[gold,enamel,enamel,enamel,enamel,enamel,brass,gold,enamel,enamel,gold,gold,brass],72)
 for j in range(42):
  a=tau*j/42;d=V((cos(a),sin(a),0));m.tube([d*r+Z*z for r,z in [(.12,.015),(.147,.055),(.16,.095),(.156,.14),(.136,.175),(.095,.196)]],.00161,brass,5)
 for j in [0,1]:m.ring((0,0,.088+j*.017),.16,.002,gold,72)
 m.tube([(-.105,0,.084),(-.176,0,.105),(-.212,0,.162),(-.239,0,.186),(-.269,0,.191)],[.068,.042,.024,.021,.027],enamel,24)
 m.bar((-.262,0,.19),(-.272,0,.192),.028,gold,20)
 m.bar((-.272,0,.192),(-.274,0,.192),.021,ink,20)
 def handle(a):return (0,.145*cos(a),.126+.24*sin(a))
 m.tube([handle(a) for a in np.linspace(0,pi,60)],.014,dark,14)
 for a in np.linspace(.27,2.86,63):m.bar(handle(a),handle(a+.032),.016,wood if .46<a<2.66 else gold,10)
 m.done('Kyusu',(.453,.271,1.46),1,.21)
pot()
def sweet(p,hue):
 m=Batch()
 m.lathe(p,[(.043,0),(.084,.009),(.094,.021),(.09,.023),(.067,.016),(.001,.012)],[ink,glaze,gold,cream,cream],48)
 for i,(a,b) in enumerate(circle(9)):
  m.ball(V(p)+V((a,b,0))*.022+Z*.045,(.03,.016,.03),hue,16,rot(i*tau/9))
 for i in range(17):m.ball(V(p)+V((U(-.009,.009),U(-.009,.009),.074)),.0041,gold,8)
 m.done('Nerikiri')
sweet((.249,-.117,1.46),pink[1]);sweet((.103,.245,1.46),cream)
m=Batch()
for j in range(2):m.tube([(.246+j*.018,-.376,1.463),(.398+j*.018,-.176,1.463)],[.004,.002],wood,12)
for i in range(9):blossom(m,(U(.18,.48),U(.36,.54),1.467),U(.021,.034),rot(U(0,tau)))
m.done('Table flowers')
def petal():
 m=Batch()
 for i in range(14):
  t=i/13;a=sin(pi*t)**.62
  for j in range(9):
   u=j*.25-1
   m.v.append((.037*(t-.5)-.005*max(0,t-.65)*2.85*exp(-16*u*u),.012*(a+.06*t)*u,.004*(u*u+t**3)))
   if i and j:
    k=len(m.v)-1;m.face((k-10,k-1,k,k-9),pink[4 if i<4 else 1],True)
 return m.build('Last petal')
petal_mesh=petal();drop=put(petal_mesh)

for p in [(-.041,-.183,1.46),(.107,-.201,1.459),(.147,-.228,1.459),(.227,.114,1.46),(.18,.179,1.46),(-.012,.167,1.461),(.061,-.171,1.46)]:
 put(petal_mesh,p,U(.74,1.09),U(0,6))
# The cooling tea drives three translucent curls, with no Monte Carlo volume events.
steam=[]
for j in range(3):
 vapor=mat('Condensation','ffffff');nt=vapor.node_tree
 co=node(nt,'TexCoord').outputs['Generated']
 x=node(nt,'Attribute',attribute_name='steam_u').outputs['Fac']
 z=node(nt,'SeparateXYZ',co).outputs[2]
 drift=node(nt,'VectorMath',co,(0,0,0),operation='ADD');steam.append(drift)
 def product(a,b):return op(nt,'MULTIPLY',a,b)
 def add(a,b):return op(nt,'ADD',a,b)
 swirl=tex(nt,drift.outputs[0],3.05,3,.54)
 edge=op(nt,'ABSOLUTE',add(add(x,-.5),product(.32,add(swirl,-.51))))
 density=op(nt,'EXPONENT',product(-47.,product(edge,edge)))
 density=product(.272,density)
 fac=product(product(density,op(nt,'SINE',product(pi,z))),swirl)
 sh=node(nt,'AddShader',node(nt,'BsdfTransparent').outputs[0],node(nt,'Emission',rgb('fff4e6'),fac).outputs[0])
 plug(nt,nt.nodes['Material Output'].inputs[0],sh.outputs[0])
 m=Batch()
 for k in range(48):
  q=k/47;c=surface+V(((j-1)*.025+.032*sin(q*9+j*2.)*q,.015*cos(q*12+j),q*(.212-.022*j)))
  w=V((.874,-.486,0))*(.016+.037*q)
  m.v.extend([c-w,c+w])
  if k:m.face((k*2-2,k*2-1,k*2+1,k*2),vapor,True)
 o=m.done('Steam');o.visible_shadow=False
 o.data.attributes.new('steam_u','FLOAT','POINT').data.foreach_set('value',np.tile(np.array([0,1],np.float32),48))
lamp('Shoji',(-2.6,-1.7,3.86),312,'ffdbad',3,(.2,0,1.4))
lamp('Pond glints',(.65,1.56,2.94),207,'fff1d8',1.14,(.05,0,1.5))
def animate(sec):
 t=sec-14.91;dt=min(1,max(-1,t))
 for j,drift in enumerate(steam):drift.inputs[1].default_value=(.1*t,j,-.55*t)
 drop.location=surface+V((.004+.08*min(dt,0)*sin(9*dt),.015*dt,max(0,-dt)*.56-.00035))
 drop.rotation_euler=(max(0,-dt)*3,min(0,dt)*2.2,-.37+dt*.7)
 if -.15<t<.52:
  u=radial-.51*t
  h=.00118*np.sin(u*318)*np.exp(-(u/.031)**2)*np.minimum(1,radial/.018)*np.clip(1-t,0,1)*np.clip(t*33,0,1)
  base_xyz[:,2]=np.repeat(h,144)
  tea.data.vertices.foreach_set('co',base_xyz.ravel());tea.data.update()
 elif base_xyz[:,2].any():
  base_xyz[:,2]=0
  tea.data.vertices.foreach_set('co',base_xyz.ravel());tea.data.update()
