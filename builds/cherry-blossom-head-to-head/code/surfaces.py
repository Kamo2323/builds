from core import *
def mapped(m,source,size,tint,displacement,blend=.62,rough=.63):
 t=m.node_tree;b=t.nodes['Principled BSDF']
 geom=node(t,'NewGeometry')
 v=node(t,'VectorMath',geom.outputs['Position'],tuple(1/q for q in size),operation='MULTIPLY').outputs[0]
 def image(kind):
  path=next((ROOT/'assets').glob(source+'_'+kind+'_*jpg'))
  im=bpy.data.images.load(str(path),check_existing=True)
  if kind!='diff':im.colorspace_settings.name='Non-Color'
  n=node(t,'TexImage',v,image=im,projection='BOX',projection_blend=.28)
  return n.outputs[0]
 base=node(t,'MixRGB',1,image('diff'),rgb(tint),blend_type='MULTIPLY').outputs[0]
 old=b.inputs[0]
 plug(t,old,mix(t,blend,old.links[0].from_socket if old.links else tuple(old.default_value),base))
 plug(t,b.inputs['Roughness'],op(t,'ADD',.13,op(t,'MULTIPLY',rough,image('rough'))))
 # Convert the tangent slope of the dominant projection plane to world axes.
 vec=node(t,'VectorMath',image('nor_gl'),(.5,.5,.5),operation='SUBTRACT').outputs[0]
 x,y,z=node(t,'SeparateXYZ',vec).outputs
 N=geom.outputs['Normal']
 a=node(t,'VectorMath',N,operation='ABSOLUTE').outputs[0]
 f,g,h=node(t,'SeparateXYZ',a).outputs
 def triple(i,j,k):return node(t,'CombineXYZ',i,j,k).outputs[0]
 d=node(t,'VectorMath',triple(0,x,y),triple(x,0,y),operation='ADD')
 slope=node(t,'Mix',data_type='VECTOR')
 def lerp(q,u,v):
  k=node(t,'Mix',data_type='VECTOR');plug(t,k.inputs[0],q);plug(t,k.inputs[4],u);plug(t,k.inputs[5],v);return k.outputs[1]
 slope=lerp(op(t,'MULTIPLY',h,h),lerp(op(t,'MULTIPLY',g,g),triple(0,x,y),triple(x,0,y)),triple(x,y,0))
 norm=node(t,'VectorMath',node(t,'VectorMath',N,slope,operation='ADD').outputs[0],operation='NORMALIZE').outputs[0]
 bump=node(t,'Bump');bump.inputs['Distance'].default_value=displacement;bump.inputs['Strength'].default_value=.49
 plug(t,bump.inputs['Height'],image('disp'));plug(t,bump.inputs['Normal'],norm);plug(t,b.inputs['Normal'],bump.outputs[0])
 return m
mapped(wood,'wood_planks',(3,3,2.4),'ffb579',.014,.66)
mapped(dark,'wood_planks',(2,2,4),'7e4f42',.009,.42)
mapped(bark,'sakura_bark',(7,7,9),'bf8878',.165,.73)
mapped(cream,'white_plaster_02',(2.7,2.7,2.7),'fff2ce',.012,.52)
mapped(stone,'japanese_stone_wall',(4.7,4.7,3.54),'c5c6cf',.078,.87)
moss=mapped(mat('Wet basalt','253933'),'mossy_rock',(4,4,4),'c6dcad',.128,.88)
granite=mapped(mat('Summit','426088'),'rock_wall_08',(255,255,255),'b7cdf1',4,.67)
def air(m,amount,c):
 t=m.node_tree;o=t.nodes['Material Output'].inputs[0]
 plug(t,o,node(t,'MixShader',amount,o.links[0].from_socket,node(t,'Emission',rgb(c),1).outputs[0]).outputs[0])
 return m
air(granite,.44,'759ac9')
