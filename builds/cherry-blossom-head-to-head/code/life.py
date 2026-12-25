from tea import petal_mesh
from architecture import *
random.seed(337)
jet=mat('Pupil','050815',.117,.33)
ivory=mat('Porcelain scales','fff9e2',.26,.24)
fin=mat('Silken fins','ffb25d',.29,.21,.066,'fffddd',8,.001,trans=.41)
ft=fin.node_tree
plug(ft,ft.nodes['Material Output'].inputs[0],node(ft,'MixShader',.64,node(ft,'BsdfTransparent').outputs[0],ft.nodes['Material Output'].inputs[0].links[0].from_socket).outputs[0])
verm=mat('Hi','ff4211',.22,.14,.08)
def koi(n):
 skin=mat('Nishikigoi','fff8da',.162,.24,.065)
 t=skin.node_tree;b=t.nodes['Principled BSDF']
 b.inputs['Coat Weight'].default_value=.79;b.inputs['Coat Roughness'].default_value=.052
 co=node(t,'TexCoord').outputs['Object']
 scale=node(t,'TexVoronoi',co);scale.inputs['Scale'].default_value=34;scale.inputs['Randomness'].default_value=.31
 bump=node(t,'Bump');bump.inputs['Distance'].default_value=.0028;bump.inputs['Strength'].default_value=.45
 plug(t,bump.inputs['Height'],scale.outputs[0]);plug(t,b.inputs['Normal'],bump.outputs[0])
 col=ramp(t,tex(t,co,3.8,2,.56),[(.27,'ffb217' if n else '99170e'),(.494,'ff4104' if not n else 'ffa20b'),(.51,'fff6d8'),(.645,'fffefd'),(.666,'121420')])
 plug(t,b.inputs[0],mix(t,op(t,'MULTIPLY',.26,op(t,'POWER',scale.outputs[0],2.7)),col,'ffc45a'))
 m=Batch()
 pts=[(-.56,-.173,.029),(-.49,-.132,.038),(-.39,-.07,.06),(-.29,-.035,.069),(-.22,-.011,.092),(-.15,.011,.115),(-.068,.022,.13),(.029,.031,.141),(.128,.041,.134),(.194,.043,.127),(.254,.039,.113),(.32,.037,.096),(.371,.032,.076),(.401,.028,.061),(.431,.022,.041),(.462,.02,.026)]
 for i,(x,z,r) in enumerate(pts):
  for a,h in circle(36):m.v.append((x,a*r*.73,z+h*r))
  if i:m.link(36*i-36,36*i,36,skin)
 # Overlapping arcs follow the flank. The row spacing tapers towards the tail.
 for j in range(18):
  for k in range(-9,10):
   xc=-.39+j*.034+(k%2)*.017
   arc=[]
   for a in np.linspace(-1,1,7):
    x=xc+.009*a*a
    i=next(i for i,v in enumerate(pts) if v[0]>=x)
    u,h,r=pts[i-1];v,H,R=pts[i]
    z=h+(H-h)*(x-u)/(v-u);r=r+(R-r)*(x-u)/(v-u)
    th=(k+a*.65)*.146
    arc.append((x,-.73*r*cos(th),z+r*sin(th)))
   m.tube(arc,.00044,ivory if (j+k)%5 else brass,4)
   m.tube([(x,-y,z) for x,y,z in arc],.00044,ivory if (j+k)%5 else brass,4)
 m.ball((.461,0,.02),(.012,.027,.02),fin,24)
 m.ball((.47,0,.02),(.004,.019,.009),dark,16)
 for s in (-1,1):
  p=V((.349,s*.058,.061))
  for offset,r,c in [(0,.0154,brass),(.005,.0127,jet),(.013,.0029,white)]:m.ball(p+V((offset*.47,s*offset,offset*.48)),r,c,20)
  m.tube([(.447,s*.019,.015),(.416,s*.053,.006),(.378,s*.078,-.031),(.354,s*.089,-.033)],[.0024,.002,.001,.0004],fin)
  m.tube([(.28,s*.041,.12),(.25,s*.083,.08),(.248,s*.086,.036),(.242,s*.076,-.004),(.275,s*.056,-.043)],.0016,brass,6)
 def fan(start,end):
  rays=[]
  for i in range(32):
   t=i/31;a=V(start(t));d=V(end(t))
   pts=[]
   for j in range(11):
    u=j/10;q=a.lerp(d,u)+Z*(.024*sin(pi*u)+.009*u*sin(17*t+6*u))+Y*.026*u*sin(6*u+2*t)
    pts.append(q);m.v.append(q)
    if i and j:
     k=len(m.v)-1;m.face((k-12,k-1,k,k-11),fin,True)
   if i%2==0:rays.append((pts,gold if i%8==0 else ivory))
  for pts,color in rays:m.tube(pts,[.00127*(1-j/12) for j in range(11)],color,4)
 for s in (-1,1):
  fan(lambda t:(.205-.114*t,s*.062,-.012),lambda t:(.124-.284*t,s*(.184+.079*sin(t*pi)),-.092-.029*t))
  fan(lambda t:(-.54,.012,-.16+s*.034*t),lambda t:(-.675-.219*t**1.54,-.044,-.252+s*.148*t-.042*t))
 fan(lambda t:(-.28+.437*t,0,.024+.132*t),lambda t:(-.362+.464*t,.013,.047+.128*t+.102*sin(pi*t)))
 return m.build('Kohaku')
koi0=koi(0);koi1=koi(1)
waterdrop=mat('Glints','eefcff',.021,.038)
wt=waterdrop.node_tree
wet=wt.nodes['Principled BSDF'];wet.inputs['Transmission Weight'].default_value=.986;wet.inputs['IOR'].default_value=1.333
fres=node(wt,'Fresnel',1.33).outputs[0]
plug(wt,wet.inputs['Emission Color'],rgb('c1e6ff'))
plug(wt,wet.inputs['Emission Strength'],op(wt,'MULTIPLY',fres,.294))
plug(wt,wt.nodes['Material Output'].inputs[0],node(wt,'MixShader',.78,node(wt,'BsdfTransparent').outputs[0],wet.outputs[0]).outputs[0])
def splash():
 m=Batch()
 beads=[]
 rng=random.Random(175)
 u=rng.uniform
 for j in range(19):
  a=j*tau/19;h=u(.14,.79);rad=u(.21,.59);spread=u(.17,.43);width=u(.046,.141)
  direction=V((cos(a),sin(a),0));side=Z.cross(direction)
  for k in range(41):
   t=k/40
   p=direction*(.091+rad*t**1.67)+Z*(h*(1-(1-t)**1.37)-.03)+side*(.064*sin(t*4+a)*t)
   w=width*(1-t)**1.87+.00035
   for l in range(17):
    s=l/8-1
    m.v.append(p+side*w*s+direction*w*(.23*sin(s*4+a+t*9)+.43*s*s)+Z*w*s*.29*sin(a+7*t))
    if k and l:
     f=len(m.v)-1
     m.face((f-18,f-1,f,f-17),waterdrop,True)
   if k%4==0:
    for l in range(3):
     r=u(.0013,.0081)
     q=p+side*u(-.21,.21)+direction*u(-.114,.177)+Z*u(-.16,.221)
     beads.append((q,(r,r,r*u(1.11,2.1))))
 # Emit droplets only after stitching the sheets so each row is contiguous.
 for q,r in beads:m.ball(q,r,waterdrop,12)
 for j in range(300):
  a=u(0,tau);r=u(.001,.0071)
  m.ball((u(.18,.75)*cos(a),u(.18,.75)*sin(a),u(.089,.96)),(r,r,r*1.41),waterdrop,8)
 return m.build('Spray')
spraymesh=splash()
fish=[]
for i,(x,y,z,at,scale,s) in enumerate([(-.52,-80.45,1.08,8.56,1.45,1),(1.89,-79.82,.82,8.39,1.22,-1),(-.84,-77.7,.63,8.61,.81,1),(-1.36,-86.03,.86,8.18,.79,1)]):
 fish.append((put(koi0 if i%2==0 else koi1,(0,0,0),scale),put(spraymesh),put(spraymesh),V((x,y,z)),at,s,scale))
lamp('Sun on koi',(-2.51,-83,5.08),709,'fff1d2',1.96,(-.11,-80.62,.65))
# Perturb the actual canal normal under the impact sites.
from world import water
wt=water.node_tree;wbs=wt.nodes['Principled BSDF'];pos=node(wt,'NewGeometry').outputs['Position']
impulses=[]
for o,a,b,p,peak,s,scale in fish[:3]:
 for i in range(2):
  center=V((p.x+s*(-1.16+2.35*i),p.y+.3-.56*i,0))
  dist=node(wt,'VectorMath',pos,center,operation='DISTANCE').outputs[1]
  phase=node(wt,'Value');impulses.append((phase,peak-.417+i*.774))
  diff=op(wt,'SUBTRACT',dist,phase.outputs[0])
  wave=op(wt,'SINE',op(wt,'MULTIPLY',diff,27.41))
  mag=op(wt,'MULTIPLY',node(wt,'MapRange',op(wt,'ABSOLUTE',diff),0,.41,1,0).outputs[0],node(wt,'MapRange',dist,.25,1.82,1,0).outputs[0])
  bp=node(wt,'Bump');bp.inputs['Distance'].default_value=.006;bp.inputs['Strength'].default_value=.68
  plug(wt,bp.inputs['Height'],op(wt,'MULTIPLY',mag,wave))
  plug(wt,bp.inputs['Normal'],wbs.inputs['Normal'].links[0].from_socket)
  plug(wt,wbs.inputs['Normal'],bp.outputs[0]);plug(wt,wbs.inputs['Coat Normal'],bp.outputs[0])
# A colony of red-crowned cranes
feather=mat('Mantle','fffcf4',.51,0,.077,'eae2d4',52,.001,trans=.16)
flight=mat('Remiges','101425',.47,.07,0,'434350',21,.001)
crown=mat('Crown','ef1616',.4,0,.14)
def crane():
 m=Batch()
 # An asymmetric breast and tapered tail share a centerline.
 axis=[(-.49,.044,.023),(-.356,.029,.085),(-.22,.011,.136),(-.095,.003,.164),(.047,.004,.161),(.163,.016,.148),(.269,.044,.122),(.353,.076,.087),(.412,.097,.054)]
 for i,(x,z,r) in enumerate(axis):
  for a,h in circle(36):m.v.append((x,a*r*.825,z+h*r))
  if i:m.link(36*i-36,36*i,36,feather)
 pts=[];radii=[]
 for t in np.linspace(0,1,29):
  x=.275+.713*t
  z=.075+.155*t+.043*sin(t*tau-.46)
  pts.append(V((x,-.018*sin(pi*t),z)))
  radii.append(.039+.031*(1-t)**5+.011*t**5)
 m.tube(pts,radii,jet,24)
 m.tube([p+Z*r*.805 for p,r in zip(pts,radii)],[r*.488 for r in radii],feather,14)
 h=pts[-1]+V((.031,0,.013))
 m.ball(h,(.107,.059,.069),jet,32)
 m.ball(h+V((.008,0,.049)),(.072,.048,.024),crown,26,Matrix.Rotation(-.073,3,'Y'))
 m.tube([h+V((x,0,z)) for x,z in [(.063,.003),(.14,.004),(.259,-.009),(.353,-.021)]],[.032,.024,.012,.0017],brass,16)
 for s in (-1,1):
  p=h+V((.039,s*.053,.018))
  m.ball(p,.0101,gold,16);m.ball(p+Y*s*.0054,.0087,jet,12)
  m.bar(h+V((.104,s*.027,.001)),h+V((.329,s*.004,-.018)),.00167,jet,5)
  knee=V((-.681+.041*s,s*.071,-.042+s*.017))
  foot=V((-1.02+.027*s,s*.089,-.088+s*.022))
  m.tube([(-.149,s*.061,-.036),(-.346,s*.059,-.079),(-.448,s*.062,-.074),knee,foot],[.036,.016,.011,.01,.0071],jet,12)
  m.ball(knee,(.026,.013,.012),jet,12)
  for j in range(3):m.tube([foot,foot+V((-.041,(j-1)*.011,-.01)),foot+V((-.117+(j%2)*.018,(j-1)*.017,-.022+.012*j))],[.0042,.0038,.0011],jet,8)
  for k in range(7):
   m.ball((-.376,k*s*.015,.038-.002*k),(.215-.005*k,.041,.018),feather,14,rot(-s*.045*k))
 return m.build('Tancho')
pale=[mat('Ivory plumage',c,.57,.01,.071,trans=.17) for c in ['fffdf4','f9f4f1','fbf8ed','f3f1e8']]
charcoal=[mat('Ink plumage',c,.47,.03,0,'292832',46,.0006) for c in ['0d0e16','1a2028','0e1725']]
def wing(s):
 rng=random.Random(533);u=rng.uniform;m=Batch()
 def blade(p,q,width,c,camber,curve):
  p,q=V(p),V(q);d=q-p;side=Z.cross(d).normalized()
  for j in range(15):
   t=j/14;v=p.lerp(q,t)+sin(t*pi)*(Z*camber+side*curve)
   w=width*(.049+sin(pi*t**1.72)**.46)
   for a in [-1,-.48,0,.56,1]:
    m.v.append(v+w*(side*a-Z*(.231*a*a+.097*a)))
   if j:
    k=len(m.v)-5
    for i in range(k,k+4):m.face((i-5,i-4,i+1,i),c,True)
 # Smooth, continuous cambered wing. The elbow lies behind the wrist.
 def wingpoint(t,a):
  leading=.208-.164*sin(pi*t)**1.39+.071*t
  x=leading-(.456-.15*t+.064*sin(pi*t))*a
  return V((x,s*(.041+.782*t),.041+.118*sin(pi*t*.86)+.044*sin(pi*a)-.087*a*a))
 for j in range(44):
  t=j/43
  for i in range(13):
   m.v.append(wingpoint(t,i/12))
   if i and j:
    k=len(m.v)-1;m.face((k-14,k-1,k,k-13),feather,True)
 for j in range(17):
  t=(j+.21)/17;p=wingpoint(t,.45)
  end=V((-.544+.157*t+u(-.02,.022),s*(.064+t*.852),p.z-.172+u(-.02,.02)))
  blade(p,end,.055,rng.choice(charcoal),.021,-.021*s)
 for j in range(11):
  t=j/10
  p=wingpoint(.842+.113*(1-t),.13+.74*t)
  q=V((.294-.732*t+.043*sin(pi*t),s*(1.328-.46*t**2+.047*sin(t*pi)),.176-.218*t+u(-.024,.018)))
  blade(p,q,.064-.008*cos(6*t),rng.choice(charcoal) if j>1 else feather,.029,-.047*s)
  blade(p-Z*.024,p.lerp(q,u(.35,.52))-Z*.011,.072,rng.choice(pale),-.034,.015*s)
 for layer in [-1,1]:
  for j in range(22):
   t=(j+u(.01,.72))/22
   p=wingpoint(t,.079)+Z*layer*.009
   end=wingpoint(t,1.04)+V((u(-.106,-.025),s*u(.015,.104),layer*.028))
   blade(p,end,.051,rng.choice(pale),layer*.049,.013*s)
 for j in range(12):
  t=j/12;blade(wingpoint(t,.014),wingpoint(t,.67)+V((.018,s*.112,-.021)),.061,rng.choice(pale),-.047,.031*s)
 return m.build('Primaries')
body=crane();wings=[wing(s) for s in [-1,1]]
wing_basis=[np.array([v.co[:] for v in me.vertices],dtype=np.float32) for me in wings]
birds=[]
for j,(x,y,z,r) in enumerate([(1,4,121,.68),(6,9,123.7,.54),(-3.55,12,122.85,.49),(-2,18,119,.44),(6.1,19,118.75,.5),(6,22,125,.52),(-11.25,28,120,.41),(0,31,124,.5),(-6.1,24,126.6,.6)]):
 p=put(body,scale=2.47*r)
 children=[put(w.copy()) for w in wings]
 for o in children:o.parent=p
 birds.append((p,children,V((x,y,z)),j))
# Boats, lamps and drifting petals
def boat():
 m=Batch()
 for j in range(23):
  t=j/11-1;u=.91*sqrt(1-.94*t*t);z=.52+.44*t**4
  m.v.extend([(-u,t*3.25,z),(-u*.76,t*3.25,-.06),(u*.76,t*3.25,-.06),(u,t*3.25,z)])
  if j:
   k=len(m.v)-4
   for i in range(k,k+3):m.face((i-4,i-3,i+1,i),wood)
 m.face((0,1,2,3),dark);m.face((91,90,89,88),dark)
 for j in range(23):
  t=j/11-1;u=.91*sqrt(1-.94*t*t);z=.52+.44*t**4
  if j:
   for i in [4*j,4*j+3]:m.bar(m.v[i-4],m.v[i],.048,gold,8)
  if j%4==1:m.box((0,t*3.25,z-.11),(u*1.98,.31,.06),dark)
 for s in (-1,1):
  for f in (.29,.66):
   m.tube([V(m.v[4*j+(3 if s>0 else 0)]).lerp(V(m.v[4*j+(2 if s>0 else 1)]),f) for j in range(23)],.024,dark,7)
 for s in [-1,1]:
  for a in [-1,1]:
   m.cyl((s*.74,a*1.49,1.16),.043,1.81,red,8)
   lantern(m,(s*.75,a*1.49,1.69),.198,scarlet)
 for i in range(22):
  t=i/21;m.box((1.06*cos(pi*t),0,1.99+.46*sin(pi*t)),(.156,3.37,.065),blue if i%4 else brass,(0,atan(.46*cos(pi*t)/max(.02,sin(pi*t))),0))
 return m.build('Pleasure boat')
skiff=boat()
for s,y in [(-1,-88),(1,-90),(1,-62),(-1,-21),(1,-14),(-1,-121),(1,-137),(-1,-49)]:put(skiff,(s*5.7,y,0),1,U(-.23,.23))
m=Batch()
for j in range(165):
 x=pick([-1,1])*U(1.76,8.34);y=U(-151,-8)
 if min(abs(y-v) for v in [-94,-88,-62,-28,-14,-121,-137,-49,-76,-56,-21])<3.6 and abs(x)>4:continue
 r=U(.126,.265)
 if -2.7<x<-1.7 and -79.3<y<-76.4:x-=1.65
 m.box((x,y,.04),(r*2.35,r*2.35,.105),wood);m.box((x,y,r+.067),(r*1.48,r*1.48,r*1.93),pick([glow,rice,scarlet]))
 for a in [-1,1]:
  for b in [-1,1]:m.cyl((x+a*.734*r,y+b*.734*r,r+.066),.014,2*r,ink,6)
 m.box((x,y,2*r+.066),(1.54*r,1.54*r,.029),gold)
 for k in range(2):
  m.box((x,y,r*(.31+1.49*k)+.067),(r*1.52,r*1.52,.012),red)
 for u,v in circle(5):
  m.ball((x+r*u*.173,y-.743*r,r*(1.02+.18*v)+.067),(.094*r,.021*r,.094*r),red,8)
m.done('Toro nagashi')
drifts=[]
for k in range(9):
 m=Batch()
 for j in range(180):
  matrix=Euler((U(0,6),U(0,6),U(0,6))).to_matrix()
  p=V((U(-8,8),U(-6,6),U(-3.74,4.32)))
  l=matrix@X*U(.022,.074);u=matrix@Y*l.length*.61
  m.quad(p-l,p+u,p+l,p-u,pick(pink))
 drifts.append(m.done('Fubuki'))
def animate(t,deform=True):
 for phase,start in impulses:phase.outputs[0].default_value=(t-start)*2.46 if 0<t-start<.98 else -5
 for o,a,b,p,peak,s,scale in fish:
  dt=t-peak
  o.location=p+V((3.17*s*dt,-.65*dt,-5.24*dt*dt))
  o.rotation_euler=(.13,-atan(-dt*3.5),-.18 if s>0 else pi+.17)
  o.hide_render=abs(dt)>.65
  for i,g in enumerate([a,b]):
   r=dt+.417-i*.774;g.hide_render=not 0<r<.79
   g.location=(p.x+s*(-1.16+2.35*i),p.y+.3-.56*i,0)
   g.scale=((.23+r*1.67)*scale,)*2+(max(0,sin(pi*r/.79))*scale,)
 for parent,kids,p,j in birds:
  dt=t-25.5;a=tau*dt/30
  parent.location=p+V((-44*sin(a)-22*(1-cos(a)),52*(1-cos(a))-21*sin(a),.45*sin(a*15+j)+36*(1-cos(a))))
  parent.rotation_euler=(.21*sin(j+a*5),.058*cos(j+a*5),pi+.39+.13*cos(j)-a)
  parent.hide_render=False
  for k,o in enumerate(kids):
   phase=(24+j%3)*a+[.74,2.1,3.8,1.4,5.5,4.4,2.7,.04,5.01][j]+k*.056
   o.hide_render=False;o.rotation_euler.x=(k*2-1)*(.054+.688*cos(phase)+.093*sin(phase*2))
   # The outboard section lags the shoulder and cups on the upstroke.
   if not deform:continue
   dist=abs((dt+15)%30-15)
   if dist<6:
    raw=wing_basis[k];vv=raw.copy();outer=np.maximum(np.abs(raw[:,1])-.49,0)
    amount=min(1.,6-dist)
    bend=(.46*sin(phase-.4)*np.minimum(1,outer*2.3)+.131)*amount*amount*(3-2*amount)
    vv[:,1]+=(2*k-1)*outer*(np.cos(bend)-1)
    vv[:,2]+=outer*np.sin(bend)
    o.data.vertices.foreach_set('co',vv.ravel());o.data.update()
   elif not o.get('resting',False):
    o.data.vertices.foreach_set('co',wing_basis[k].ravel());o.data.update()
   o['resting']=dist>=6
 for j,o in enumerate(drifts):
  a=tau*t/30
  o.location=(1.61*sin(a*7+j),[-97,-81,-62,-38,-23,27,26,26,28][j]+1.54*cos(4*a),[3,3,3,3,3,33,45,78,89][j]+2.25*sin(a*5+j))
