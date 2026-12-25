from core import *
random.seed(238)
water=mat('Jade tide','006582',.077,.29,.032,'15b1af',.19)
t=water.node_tree;b=t.nodes['Principled BSDF']
pos=node(t,'NewGeometry').outputs['Position']
shift=node(t,'VectorMath',pos,(0,0,0),operation='ADD')
co=node(t,'VectorMath',shift.outputs[0],(.72,1.8,1),operation='MULTIPLY').outputs[0]
wave=tex(t,co,2.1,3,.54)
w2=tex(t,co,9,2)
h=node(t,'Bump');h.inputs['Strength'].default_value=.55;h.inputs['Distance'].default_value=.089
plug(t,h.inputs['Height'],op(t,'ADD',wave,op(t,'MULTIPLY',w2,.105)));plug(t,b.inputs['Normal'],h.outputs[0])
b.inputs['Coat Weight'].default_value=.38;b.inputs['Coat Roughness'].default_value=.074;plug(t,b.inputs['Coat Normal'],h.outputs[0])
def animate(sec):
 a=tau*sec/30;shift.inputs[1].default_value=(sin(a)*.58,.48*cos(2*a),.45*cos(a))
m=Batch();m.box((0,0,-1.01),(1800,1900,2),water);m.done('Estuary')
from surfaces import *
def fuji():
 snow=air(mat('Wind-packed snow','a4c0dc',.69,0,0,'fffaff',.024,2),.24,'a7cae8')
 t=granite.node_tree
 p=node(t,'NewGeometry').outputs['Position']
 line=node(t,'Attribute',attribute_name='snowline').outputs['Fac']
 dust=op(t,'MULTIPLY',tex(t,p,.116,7,.68),.54)
 coverage=node(t,'MapRange',op(t,'ADD',line,dust),.688,.851,0,1).outputs[0]
 snowbs=node(t,'BsdfPrincipled')
 plug(t,snowbs.inputs[0],mix(t,tex(t,p,.043,5),'92b1d5','fffaf5'))
 snowbs.inputs['Roughness'].default_value=.73
 relief=node(t,'Bump');relief.inputs['Distance'].default_value=1.84;relief.inputs['Strength'].default_value=.36
 plug(t,relief.inputs['Height'],dust);plug(t,snowbs.inputs['Normal'],relief.outputs[0])
 out=t.nodes['Material Output'].inputs[0]
 whitecap=node(t,'MixShader',.23,snowbs.outputs[0],node(t,'Emission',rgb('a7cae8'),1).outputs[0])
 plug(t,out,node(t,'MixShader',coverage,out.links[0].from_socket,whitecap.outputs[0]).outputs[0])
 pal=[air(mat('Distant range',c,.84,0,0,c2,.04,5),a,d) for c,c2,a,d in [
 ('0c2633','255652',.38,'497ca0'),('124273','4a7793',.4,'689cc9'),('366090','81a4cc',.48,'80a4c7')]]
 rng=np.random.default_rng(591)
 def fract(x,y):
  out=0
  for k in range(8):
   ix=np.floor(x).astype(int);iy=np.floor(y).astype(int)
   a=x-ix;b=y-iy
   field=rng.normal(size=(512,512))
   val=(1-b)*(field[ix%512,iy%512]*(1-a)+field[(ix+1)%512,iy%512]*a)+b*(field[ix%512,(iy+1)%512]*(1-a)+field[(ix+1)%512,(iy+1)%512]*a)
   out+=2**(-k*.86)*val
   x,y=1.69*x-1.11*y,1.11*x+1.69*y
  return out
 for j in range(4):
  nx,ny=(512,181) if j==3 else (364,45)
  y,x=np.mgrid[0:ny,0:nx];a=x/(nx-1);b=y/(ny-1)
  if j==3:
   angle=a*tau
   radius=49+850*(1-b)
   X1=radius*np.cos(angle);Y1=radius*np.sin(angle)
   noise=fract(X1*.011,Y1*.011)
   bend=angle+.021*noise+.035*np.sin(radius*.022+angle*9)
   ridges=fract(np.cos(bend)*16+radius*.003,np.sin(bend)*16-radius*.003)
   z=-31+482*b**1.59+(ridges*10+noise*10+np.abs(ridges)*3.2)*np.minimum(.19+(1-b)*4,1)
   amount=(z+np.minimum(1,(1-b)*9)*(ridges*23+noise*14+fract(X1*.055,Y1*.055)*11)-328)/101+.5
   Y1+=1530
  else:
   X1=(a-.5)*2010;Y1=388+215*j+b*185
   z=(49+32*j+57*np.minimum(1,np.abs(X1/360))+fract(X1*.0058,b*1.12)*24+fract(X1*.022,b*4)*14)*np.sin(pi*b)**.89-16
  m=Batch();m.v=list(map(tuple,np.stack((X1,Y1,z),axis=-1).reshape(-1,3)))
  for v in range(ny-1):
   for u in range(nx-1):
    i=u+v*nx;mt=granite if j==3 else pal[j]
    m.face((i,i+1,i+nx+1,i+nx),mt,True)
  if j==3:m.face(tuple(range(nx*(ny-1),nx*ny)),snow)
  o=m.done('Fuji' if j==3 else 'Foothills')
  if j==3:
   o.data.attributes.new('snowline','FLOAT','POINT').data.foreach_set('value',amount.astype(np.float32).ravel())
fuji()
from skyline import *
