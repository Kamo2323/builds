from core import *
flow=[]
def clampmap(t,v,a,b,l=0,h=1):return node(t,'MapRange',v,a,b,l,h).outputs[0]
def mul(t,*args):
 v=args[0]
 for x in args[1:]:v=op(t,'MULTIPLY',v,x)
 return v
def material(light):
 m=mat('Falls lace' if light else 'Emerald current','d3faff' if light else '8fddeb',.098,.091,.18)
 t=m.node_tree;bs=t.nodes['Principled BSDF']
 bs.inputs['Transmission Weight'].default_value=.21 if light else .54;bs.inputs['IOR'].default_value=1.333
 p=node(t,'NewGeometry').outputs['Position']
 shifts=[node(t,'VectorMath',p,(0,0,0),operation='ADD') for _ in range(2)]
 fade=node(t,'Value');flow.append((shifts,fade))
 def falling(scale,freq,depth):
  a,b=[tex(t,node(t,'VectorMath',move.outputs[0],scale,operation='MULTIPLY').outputs[0],freq,depth) for move in shifts]
  return op(t,'ADD',a,op(t,'MULTIPLY',fade.outputs[0],op(t,'SUBTRACT',b,a)))
 noise=falling((3.2,3.2,.254),1.53,4)
 detail=falling((.96,1.08,.14),.82,5)
 height=node(t,'SeparateXYZ',node(t,'TexCoord').outputs['Generated']).outputs[2]
 opacity=mul(t,clampmap(t,noise,.285,.705),clampmap(t,detail,.256,.604),.92 if light else .82,clampmap(t,height,0,.7,.38,1))
 plug(t,bs.inputs[0],ramp(t,noise,[(.29,'5bc2c6'),(.48,'98dfea'),(.64,'fffcfa')]))
 bump=node(t,'Bump');bump.inputs['Distance'].default_value=.042;bump.inputs['Strength'].default_value=.44
 plug(t,bump.inputs['Height'],noise);plug(t,bs.inputs['Normal'],bump.outputs[0])
 shader=node(t,'MixShader',opacity,node(t,'BsdfTransparent').outputs[0],bs.outputs[0])
 plug(t,t.nodes['Material Output'].inputs[0],shader.outputs[0])
 return m
film=[material(i) for i in [0,1]]
def plume():
 m=bpy.data.materials.new('Sunlit veil');m.use_nodes=True;t=m.node_tree;t.nodes.remove(t.nodes['Principled BSDF'])
 p=node(t,'TexCoord').outputs['Generated']
 dist=node(t,'VectorMath',p,(.5,.5,.5),operation='DISTANCE').outputs[1]
 a=tex(t,p,4.4,6)
 den=mul(t,clampmap(t,dist,.18,.5,1,0),clampmap(t,a,.33,.68),.139)
 v=node(t,'VolumePrincipled');plug(t,v.inputs['Density'],den);v.inputs['Color'].default_value=rgb('cff5ff')
 plug(t,v.inputs['Emission Strength'],mul(t,den,.51))
 plug(t,t.nodes['Material Output'].inputs['Volume'],v.outputs[0]);return m
fog=plume()
droplet=mat('Aerosol','b4eeff',.05,.15,.13)
droplet.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=.82
def falls(p,r,a,detail):
 d=V((cos(a),sin(a),0));w=Z.cross(d)
 m=Batch();z=p.z
 lip=p+d*r
 # Distinct currents. Parabolic departure, accelerating fall and a variable wind field.
 rng=random.Random(12+int(z));u=rng.uniform
 for j in range(34):
  bank=j%4;offset=[-.224,-.084,.033,.178][bank]+u(-.061,.061)
  start=lip+w*r*offset-d*r*.51*offset**2
  speed=u(.146,.241);wind=u(-.06,.08)
  length=u(.69,1.18) if j>=9 else 1.025
  width=u(.009,.042)*r*(1.72 if j<9 else .64)
  ph=u(0,6);normal=(w*cos(ph*.76)+d*sin(ph*.76))
  def f(q):
   t=max(0,q)
   return start-Z*(z*t*t)+d*r*(q*speed+.067+.026*t**3*sin(q*15+ph))+w*r*(wind*t*t+.029*sin(q*21+ph)*t*t-.11*t**4)
  prev=None
  for k in range(-1,103):
   q=(k/101)*sqrt(length) if k>=0 else -.61
   c=f(q);ww=width*(1-.63*max(0,q)**.39)*(1+.29*sin(ph+q*65)+.17*sin(q*164))
   sweep=normal.lerp(w,.61*sin(q*5.)+.36).normalized()*ww
   row=[c-sweep,c+Z*.019+d*ww*.39,c+sweep]
   if prev:
    for s in [0,1]:
     if k<39 or rng.random()>.0017*(k-39):m.quad(prev[s],row[s],row[s+1],prev[s+1],film[j%2])
   prev=row
  for k in range(100 if detail else 14):
   q=u(.15,1);c=f(q)+V((u(-1,1),u(-1,1),0))*q*q*r*.199
   width=u(.001,.008)*r
   m.quad(c-w*width,c-Z*width*u(4,17),c+w*width,c+Z*width*4,film[1])
 m.done('Cascade')
 center=lip+d*r*.23-w*.11*r;center.z=1.75
 m=Batch()
 for j in range(3):
  c=center+w*(j-1)*r*.27+Z*(u(-.7,1.8));m.box(c,(r*.69,r*.68,r*.51),fog)
 m.done('Plume')
 if detail and p.x<0:
  m=Batch()
  for i in range(1260):
   q=u(.55,.954);c=f(q)+V((u(-1,4.1),u(-4,5),0));rr=u(.004,.027)
   m.ball(c,(rr,rr,rr*u(1.34,6.51)),droplet,8)
  m.done('Spindrift')
def arc():
 # Density of the light bow fades along the water plume and across the spectrum.
 m=mat('Mist arc','ffffff');t=m.node_tree
 loc=node(t,'NewGeometry').outputs['Position']
 r=node(t,'VectorMath',loc,(-17.35,-147,21),operation='DISTANCE').outputs[1]
 h=node(t,'SeparateXYZ',loc).outputs[2]
 band=clampmap(t,r,10.15,13.68)
 tint=ramp(t,band,[(0,'8663fa'),(.24,'4684ff'),(.37,'24ecf4'),(.48,'57ed8b'),(.61,'fef955'),(.73,'ff8e27'),(.85,'ff4c34'),(1,'fe503a')])
 x=node(t,'SeparateXYZ',loc).outputs[0]
 density=mul(t,clampmap(t,x,-4.75,-9),clampmap(t,h,23,30),tex(t,loc,.42,4),clampmap(t,band,.03,.35),clampmap(t,band,.99,.69),.38)
 sh=node(t,'MixShader',density,node(t,'BsdfTransparent').outputs[0],node(t,'Emission',tint,1.6).outputs[0])
 plug(t,t.nodes['Material Output'].inputs[0],sh.outputs[0])
 g=Batch();g.quad((-34,-147,21),(-4.75,-147,21),(-4.75,-147,36),(-34,-147,36),m)
 o=g.done('Mist bow');o.visible_shadow=False
def animate(sec):
 for i,(shifts,fade) in enumerate(flow):
  u=min(1,max(0,(sec-11)/8))
  fade.outputs[0].default_value=u*u*(3-2*u)
  for j,move in enumerate(shifts):
   move.inputs[1].default_value=(0,0,(sec-30*j)*(9.44+2.35*i))
