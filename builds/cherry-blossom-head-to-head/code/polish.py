from core import *
from flora import fine,sprays,bush,frond,trees
from world import water,shift
random.seed(64)
def flower():
 m=Batch()
 for j in range(5):
  R=rot(tau*j/5)
  u=R@X;v=R@Y
  base=pick(pink[1:4])
  for k in range(9):
   t=k/8
   for i in range(9):
    a=i/4-1
    w=(.06+.333*sin(pi*t**1.37)**.53+.12*t)*a
    h=(.19*t*t+.115*a*a*t+.064*sin(2*t+j)*t)
    m.v.append(u*(t-.104*exp(-22*a*a)*t**5)+v*w+Z*h)
    if i and k:
     b=len(m.v)-1
     m.face((b-10,b-1,b,b-9),base if k>2 else pink[1],True)
 for j in range(18):
  a=j*2.39;r=U(.066,.27);q=V((r*cos(a),r*sin(a),U(.166,.35)))
  m.bar(q*.19,q,.009,cream,5);m.ball(q,.033,gold,6)
 return m.build('Yae')
flowers=[flower() for k in range(4)]
def twig(p,q,r):
 p=V(p);q=V(q)
 m=Batch()
 def at(t):return p.lerp(q,t)+V((r*.12*sin(t*5),r*.25*cos(t*3),r*.39*sin(t*6)))
 m.tube([at(t) for t in np.linspace(0,1,18)],[r*(.122-.115*k/17) for k in range(18)],bark,9)
 for j in range(21):
  a=at(U(.13,1));b=a+r*V((U(-.46,.46),U(-.34,.28),U(-.61,.62)))
  m.tube([a,a.lerp(b,.55)+Z*r*.08,b],[r*.041,r*.026,r*.008],bark,6)
  for k in range(7):
   d=b+r*V((U(-.28,.28),U(-.21,.2),U(-.23,.23)))
   m.bar(b,d,r*.009,leaf[1],5)
   put(pick(flowers),d,r*U(.114,.242),(U(1.48,3.54),U(-1.06,1.19),U(-.81,.81)))
  for k in range(2):
   c=a.lerp(b,U(.41,.84));A=Euler((U(-pi,pi),U(-pi,pi),U(-pi,pi))).to_matrix()
   frond(m,c,U(-2,2),U(-1,1),U(0,tau),r*U(.22,.37))
 m.done('Flowering branch')
twig((-9,25,85),(-5.4,23.8,85.7),.97)
twig((4,26,89),(-.31,24.7,87),1.25)
twig((-27,-306,145),(-15.45,-307,146),3.51)
twig((-28,-305,148),(-18.91,-304,151),3.81)
m=Batch()
m.tube([(-43,-301,127),(-38,-301,141),(-26,-305,145),(-24,-305,149)],[3.1,1.92,.74,.08],bark,12)
m.done('Departure')
for i in range(17):bush((-29+U(-5,5),U(-309,-299),U(141,150)),U(2.4,4.7),1,True)
from district import temples
put(temples[1],(-42,-304,122),1.42,.37)
# More detailed crown silhouettes
for o in list(scene.objects):
 if o.type=='MESH' and o.data in sprays[1] and o.location.z>85 and abs(o.location.x)<51:
  o.data=pick(fine)
# Sunlit network of caustics
t=water.node_tree;b=t.nodes['Principled BSDF']
v=shift.outputs[0];w=node(t,'TexNoise',v);w.inputs['Scale'].default_value=.57
warp=node(t,'VectorMath',w.outputs[1],(.43,.43,.43),operation='MULTIPLY').outputs[0]
v=node(t,'VectorMath',v,warp,operation='ADD').outputs[0]
net=node(t,'TexVoronoi',v,feature='DISTANCE_TO_EDGE');net.inputs['Scale'].default_value=1.41
fac=op(t,'MAXIMUM',0,op(t,'SUBTRACT',1,op(t,'MULTIPLY',net.outputs[0],14)))
fac=op(t,'MULTIPLY',fac,op(t,'MAXIMUM',0,op(t,'SUBTRACT',tex(t,v,1.41),.41)))
plug(t,b.inputs['Base Color'],mix(t,fac,b.inputs['Base Color'].links[0].from_socket,'ceffef'))
# Planted islands in the far bay
m=Batch()
for i in range(170):
 a=U(245,413);x=U(-250,250)
 m.ball((x,a,-.5),(U(13,28),U(12,30),U(1,7)),pick(leaf),10)
m.done('Forest')

m=Batch()
m.lathe((-42,-304,122),[(5,-15),(16,-7),(18,-1),(17,0)],[stone,jade,leaf[0]],28)
m.ring((-42,-304,118),17.5,.4,gold,48)
m.tube([(-43,-301,120),(-43,-301,127)],[4.2,3.2],bark,12)
m.done('Western garden')

# Mist below the falls
haze=bpy.data.materials.new('Spindrift');haze.use_nodes=True;t=haze.node_tree
t.nodes.remove(t.nodes['Principled BSDF'])
co=node(t,'TexCoord').outputs['Generated']
disp=node(t,'VectorMath',co,(0,0,0),operation='ADD')
rad=node(t,'VectorMath',co,(.5,.5,.5),operation='DISTANCE').outputs[1]
fac=op(t,'MAXIMUM',0,op(t,'SUBTRACT',.5,rad))
den=op(t,'MULTIPLY',fac,op(t,'MAXIMUM',0,op(t,'SUBTRACT',tex(t,disp.outputs[0],4.24),.32)))
vol=node(t,'VolumeScatter');plug(t,vol.inputs['Density'],op(t,'MULTIPLY',den,.67))
plug(t,t.nodes['Material Output'].inputs['Volume'],vol.outputs[0])
m=Batch();m.box((-14,-154,22),(14,22,57),haze);m.done('Rainbow mist')
def animate(sec):
 a=tau*sec/30
 disp.inputs[1].default_value=(.24*cos(a*7),0,.41*sin(a*7))
# Leaves and flower clusters at the island edge
for i in range(45):
 a=U(3.21,4.69)
 bush((32+15.2*cos(a),-213+15.2*sin(a),U(103.3,106.27)),U(1.43,3.8),1,True)
for p,q in [((-9,25,90),(-5.84,24.5,89.41)),((2,24,85),(-.38,24,85.26))]:twig(p,q,.82)


# Fine botanical instances replace coarse crowns along the canal.
random.seed(7300)
for o in list(scene.objects):
 p=o.location
 island=(96<p.z<108 and abs(p.x-32)<22 and abs(p.y+213)<22 or
         88<p.z<95 and abs(p.x+34)<22 and abs(p.y+151)<22)
 if o.type!='MESH' or not island and (p.y<-160 or p.y>20 or abs(p.x)>17):continue
 if not island and 7<p.x<15 and p.y<-9 and (o.data in trees[1] or o.data in trees[0]):
  o.scale*=min(1,.70/o.scale.x)
 if o.data in trees[1] or island and o.data in trees[0]:
  o.hide_render=True
  m=Batch();r=o.scale.x
  cherry=o.data in trees[1]
  if island:r*=.81
  m.tube([p,p+r*Z*1.6,p+r*(Z*2.9+X*.17),p+r*(Z*4.44-X*.36)],[.31*r,.233*r,.19*r,.059*r],bark,10)
  for k in range(14):
   a=k*2.4;d=U(.56,2.4);q=p+r*V((d*cos(a),d*sin(a),U(4.5,6.1)-d*.49))
   m.tube([p+r*Z*2.42,p.lerp(q,.65)+Z*.48*r,q-Z*.5*r],[.137*r,.098*r,.032*r],bark,7)
   bush(q,r*U(.911,1.65),int(cherry),cherry)
  m.done('River cherry')
 if o.data in sprays[1]:o.data=pick(fine)


def ivy():
 m=Batch()
 for j in range(35):
  q=V((U(-.84,.84),U(-.73,.64),U(-.32,.41)))
  p=V((0,0,-.52));m.tube([p,q-Z*.18,q],[.022,.013,.006],dark,5)
  for k in range(12):
   frond(m,q+V((U(-.16,.16),U(-.12,.12),U(-.13,.14))),U(-1,1),U(-.87,1.3),U(0,tau),U(.17,.43),False)
 return m.build('Ivy')
greenery=ivy()
for o in list(scene.objects):
 p=o.location
 if o.type!='MESH':continue
 if o.data in sprays[0] and (abs(p.x)<22 and 4<p.y<42 or p.z>82):o.data=greenery
 if o.data in fine and p.y>33 and abs(p.x+2.7)<(p.y-21)*.236+6 and p.z>84: o.location.z-=13


# Open the line of sight toward the summit by bending upper limbs with the crown.
trunk=bpy.data.objects['Mother tree'].data
for v in trunk.vertices:
 x,y,z=v.co
 if z>77 and y>29:
  amount=min(1,(y-29)/7)*max(0,min(1,((y-21)*.236+11-abs(x+2.7))/5))
  v.co.z-=amount*min(13,(z-77)*.67)
trunk.update()
t=water.node_tree;b=t.nodes['Principled BSDF']
b.inputs['Coat Weight'].default_value=.235
plug(t,b.inputs['Emission Color'],rgb('069fad'))
plug(t,b.inputs['Emission Strength'],op(t,'MULTIPLY',.41,node(t,'Fresnel',1.31).outputs[0]))


# Planted roofs with foreground leaf clusters
for o in list(scene.objects):
 if not o.name.startswith('Skyline') or o.location.y>112 or abs(o.location.x)>170:continue
 style=int(o.name.split(' ')[1].split('.')[0])
 for j in range(13):
  a=tau*j/13
  if style==1:
   u=V((2.1*sin(6*1.72)+7.57*cos(a),2*cos(6*1.77)+6.15*sin(a),96.19))
  elif style==4:u=V((11.73*cos(a),10.02*sin(a),82.8))
  elif style==5:u=V((4.3+4.57*cos(a),3.64*sin(a),95.68))
  else:break
  q=put(greenery,o.location+rot(o.rotation_euler.z)@V(tuple(u[k]*o.scale[k] for k in range(3))),U(1.13,2.44),a)
