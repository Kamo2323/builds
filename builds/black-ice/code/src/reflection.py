# Model the walker at the camera. The light in the pupil comes from the far shore.
hood=solid('Oilskin',(.018,.006,.003),.14,.4)
ember,_=glow('Lining',(.92,.048,.009),1.28)
glint,_=glow('Carbide',(1,.59,.22),12)
horizonMat,_=glow('Counterlight',(.34,.59,.79),9.2)
walkbody=obj('Witness')
def reflect(o):
    o.visible_camera=False;o.visible_shadow=True;o.visible_diffuse=False;o.visible_transmission=False
    return o
def pebble(center,scale,m,angle=0):
    b.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=14,location=center)
    o=b.context.object;o.scale=scale;o.rotation_euler.y=angle;o.parent=walkbody;o.data.materials.append(m)
    return reflect(o)
def limb(points,r,m):
    return reflect(tube('Joint',[points],m,r,walkbody))
exec(Path('src/walker.py').read_text())
# A strip of mist over the rear horizon
mistRear,out=mat('Silver')
geo=node('NewGeometry').outputs['Position']
n=node('TexNoise');plug(geo,n,0);plug(.38,n,'Scale');plug(6,n,'Detail')
sep=node('SeparateXYZ');plug(geo,sep,0)
a=node('Emission');plug((.4,.68,.94,1),a,0)
plug(mathop('MULTIPLY',mathop('MULTIPLY',n.outputs[0],5.4),mathop('POWER',.86,mathop('ABSOLUTE',sep.outputs[2],0))),a,1)
plug(a.outputs[0],out,0)
rear=reflect(mesh('Last light',[(-200,2,-40),(200,2,-40),(200,2,85),(-200,2,85)],[(0,1,2,3)],[mistRear]))
rear.visible_shadow=False
for k,v in [(0,-112),(361,-112),(401,0)]:
    rear.location.y=v;rear.keyframe_insert('location',frame=k)
for f in range(0,N):
    t=f/30
    pt,(yaw,tilt,roll)=camera(t)
    h=np.load('work/%04d.npz'%f)['w'][56,124] if f>=381 else 0
    walkbody.location=(pt[0],pt[1]-.11,float(h))
    walkbody.rotation_euler.z=radians(-yaw+9*ease((t-12.6)/1.3)-7*ease((t-14.2)/.71))
    for a in ('location','rotation_euler'):walkbody.keyframe_insert(a,frame=f)

