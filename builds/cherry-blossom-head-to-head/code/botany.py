from core import *
petals=[mat('Yoshino silk',s,.49,0,.068,trans=.43) for s in ['ffb0ca','ffc4d4','ffd7de','fff1ea','ffeef3','ffe4ed','fff7ed']]
filament=mat('Filament','fff7b4',.51,0,.17)
rose=mat('Pollen cup','ec8ba2',.67,0,.12,trans=.3)
for silk in petals:
 t=silk.node_tree
 depth=node(t,'Attribute',attribute_name='flush').outputs['Fac']
 bs=t.nodes['Principled BSDF']
 dye=mix(t,depth,tuple(bs.inputs[0].default_value),'e77d99')
 plug(t,bs.inputs[0],dye)
 plug(t,bs.inputs['Emission Color'],dye)
 plug(t,next(n for n in t.nodes if n.type=='BSDF_TRANSLUCENT').inputs[0],dye)
lamina=[mat('Young leaves',c,.45,0,.025,c2,7,.002,trans=.31) for c,c2 in [('295329','78ac35'),('22421e','449a4b'),('50732b','a4c947')]]
def frond(m,p,a,b,c,size,vein=True):
 # A leaf grows from the stem, the midrib arches and the two margins curl down.
 R=Euler((a,b,c)).to_matrix();x=R@X*size;y=R@Y*size;z=R@Z*size
 col=pick(lamina);pts=[];phase=U(1,6)
 for i in range(9):
  t=i/8;w=.336*sin(pi*t**.75)**.96
  q=p+x*t+z*(.227*sin(t*3)-.22*t*t)+y*.09*sin(t*4)
  m.v.extend([q+y*w+z*w*.27*sin(phase+t*2),q+z*.04,q-y*w-z*w*.34])
  pts.append(q+z*.042)
  if i:
   k=len(m.v)-3
   for j in [k,k+1]:m.face((j-3,j,j+1,j-2),col,True)
 if vein:m.tube(pts,[.009*size*(1-t/10) for t in range(9)],lamina[2],4)
def bloom(m,o,r,R,close=False):
 center=V(o);st=pick(petals);rise=U(.12,.45)
 for j in range(5):
  S=R@rot(j*tau/5+U(-.108,.108));x=S@X*r*U(.841,1.08);y=S@Y*r*U(.88,1.08);z=S@Z*r
  h=rise+U(-.061,.12);N=9 if close else 6
  for i in range(N+1):
   t=i/N
   for l in range(N+1):
    a=l*2/N-1
    w=(.012+.339*sin(pi*t**1.25)**.5+.114*t)*a
    v=t-.085*exp(-21*a*a)*t**5-.112*a*a*t**4
    f=h*t*t+.115*a*a*t+.067*sin(2*t+j)*t+.038*a*t
    m.v.append(center+x*v+y*w+z*f)
    m.flush[len(m.v)-1]=.78*exp(-7.3*t*t)+.079*cos(14*a)*t*(1-t)
    if i and l:
     k=len(m.v)-1
     m.face((k-N-2,k-1,k,k-N-1),st,True)
 if close:
  for j in range(11):
   a=j*2.39;s=U(.13,.25);q=R@V((s*cos(a),s*sin(a),U(.17,.33)))*r
   m.bar(center+q*.16,center+q,.009*r,filament,4);m.ball(center+q,.031*r,gold,6)
 else:
  for j in range(7):
   a=j*2.39;s=.08+.022*j;q=R@V((s*cos(a),s*sin(a),.24+.051*sin(3*a)))*r
   m.bar(center+q*.16,center+q,.011*r,filament,3);m.ball(center+q,.032*r,gold,5)
def cluster():
 m=Batch();m.flush={}
 for j in range(19):
  a=U(0,tau);r=U(.22,.96)
  p=V((r*cos(a),r*sin(a),U(-.36,.41)*sqrt(1-r*r)))
  base=V((0,0,-.58));q=p*.55-Z*.12
  m.tube([base,q,p],[.019,.011,.003],bark,5)
  for t in range(6):
   e=p+V((U(-.29,.29),U(-.29,.29),U(-.26,.24)))
   m.tube([q.lerp(p,.68),e],[.005,.002],dark,4)
   if t%2==0:frond(m,e,U(-2,2),U(-1,1),U(0,6),U(.083,.19),False)
   for k in range(5):
    A=Euler((U(.12,3.8),U(-2,2),U(0,tau))).to_matrix()
    c=e+A@Z*U(.052,.15);m.bar(e,c,.00182,rose,4)
    bloom(m,c,U(.067,.135),A,k==0 and t%3==0)
 mesh=m.build('Flowering spray')
 attr=mesh.attributes.new('flush','FLOAT','POINT')
 data=np.zeros(len(m.v),dtype=np.float32)
 for index,value in m.flush.items():data[index]=value
 attr.data.foreach_set('value',data)
 return mesh
def vine(m,x,y,z):
 for k in range(20):
  p=V((x+U(-3.2,3.2),y+U(-.64,.62),z));phase=U(0,tau)
  pts=[p-Z*l*.218+V((.15*sin(l*.4+phase),.21*cos(l*.34+phase),0)) for l in range(ri(6,23))]
  m.tube(pts,[.022*(1-l/len(pts))+.002 for l in range(len(pts))],leaf[0],6)
  for l,q in enumerate(pts):
   frond(m,q,U(-.67,.67),U(.06,1.23),phase+l*2.4,U(.201,.536)*(1-.42*l/len(pts)))
