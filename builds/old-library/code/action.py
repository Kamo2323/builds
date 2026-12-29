"""The moving book: slides out, floats, opens, eleven leaves run over, and it settles on an engraving of comfrey.
Forms, paper and leather are in hero.py. Path and timing are in layout.py."""
from math import pi, sin, radians
import bpy
import numpy as np
import layout as L
import hero as H
from forms import put, stamp

def morph(name,poses,faces,mats,root,uv=None,slot=None):
    """Flip-book of exact shapes. poses is [(film frame, coordinates), ...].
    At any moment only two neighbours contribute, also between whole frames."""
    obj=H.solid(name,poses[0][1],faces,mats,root,uv,slot)
    if len(poses)==1: return obj
    obj.shape_key_add(name='Rest')
    keys=[None]
    for n,(_,coords) in enumerate(poses[1:],1):
        key=obj.shape_key_add(name='Pose %02d'%n,from_mix=False)
        key.data.foreach_set('co',np.asarray(coords,np.float32).ravel())
        keys.append(key)
    for n,key in enumerate(keys):
        if key is None: continue
        for k in range(n-1,min(n+1,len(poses)-1)+1):
            key.value=float(k==n)
            key.keyframe_insert(data_path='value',frame=poses[k][0])
    # Linear interpolation keeps the pose weights complementary.
    for layer in obj.data.shape_keys.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for p in curve.keyframe_points: p.interpolation='LINEAR'
    return obj

def leaf(root,sheet,i,turn=True):
    poses=[(L.film_frame(t),H.leaf_points(i,0,L.bulge(t),t).reshape(-1,3)) for t in H.OPENING]
    if turn:
        begin,end=L.PAGE_TIMES[i]
        begin=max(begin,L.OPEN[1])
        poses+=[(L.film_frame(L.mix(begin,end,k/18)),H.leaf_points(i,L.ease(k,0,18)).reshape(-1,3))
                for k in range(1 if begin==L.OPEN[1] else 0,19)]
    q,v=np.meshgrid(np.arange(H.NX+1)/H.NX,np.arange(H.NY+1)/H.NY)
    morph('Leaf %02d'%i,poses,H.quads(H.NY,H.NX),[sheet],root,np.stack((q,v),-1).reshape(-1,2))

def build(grey,frames):
    if grey:
        brown,paper=H.flat('Calf',(.18,)*3,.45),H.flat('Paper',(.73,)*3,.85)
        front=back=lining=spine=brown; head=tail=fore=paper; sheet=lambda *a: paper
    else:
        front,back,spine,lining=H.calf('cover'),H.calf('back'),H.calf('spine'),H.inside()
        head,tail,fore=(H.edges(n) for n in ('head','tail','fore')); sheet=H.printed
    root=put('The herbal',None)
    # Two halves of the block and a flexible back open together, so the pages roll out of the fold. H.hinge moves the front board.
    v,f,uv,slot=H.board(outer=1)
    board=H.solid('Back board',v,f,[back,lining],root,uv,slot); board.location=(H.BOARD_X,H.MID,0)
    cover=put('Cover hinge',None,root)
    v,f,uv,slot=H.board(outer=-1)
    H.solid('Front board',v,f,[front,lining],cover,uv,slot)
    f,uv,points=H.spine_mesh()
    morph('Leather back',[(L.film_frame(t),points(t)) for t in H.OPENING],f,[spine],root,uv)
    silk=H.flat('Silk',(.4,)*3) if grey else H.silk()
    for end,name in ((1,'Headband'),(-1,'Tailband')):
        f,uv=H.band_mesh(); morph(name,[(L.film_frame(t),H.band_points(t,end)) for t in H.OPENING],f,[silk],root,uv)
    for side in (1,-1):
        f,uv,slot=H.block_mesh(side)
        morph('Pages right' if side>0 else 'Pages left',[(L.film_frame(t),H.block_points(side,t)) for t in H.OPENING],f,[tail,head,fore],root,uv,slot)
    q,w=np.meshgrid(np.arange(H.NX+1)/H.NX,np.arange(H.NY+1)/H.NY)
    morph('Page left',[(L.film_frame(t),H.left_points(t).reshape(-1,3)) for t in H.OPENING],H.quads(H.NY,H.NX),[sheet('v01','left')],root,np.stack((q,w),-1).reshape(-1,2))
    last=len(L.PAGES)-1
    for i in range(last): leaf(root,sheet('r%02d'%i,'v%02d'%i,.09 if i==last-1 else .17),i)
    leaf(root,sheet('plate','v01'),last,False)
    lean=put('Loose neighbour',None)
    lean.location=(L.HERO_X+H.START,L.HERO_Y+.001,L.HERO_Z)
    H.neighbour(lean,grey)
    for frame in frames:
        t=L.clock(frame)
        x,y,z,a,b,c=L.book(t)
        down,nod=H.weight(t)
        root.location=x,y,z+down
        root.rotation_euler=tuple(map(radians,(a+nod,b,c)))
        stamp(root,frame)
        cover.location.x,cover.location.y,cover.rotation_euler.z=H.hinge(t)
        stamp(cover,frame)
        fall=L.clamp((t-L.FALL[0])/(L.FALL[1]-L.FALL[0]))
        lean.rotation_euler.y=-radians(H.TIP*fall**2-.58*sin(pi*L.ease(t,L.FALL[1],L.FALL[1]+.18)))
        stamp(lean,frame,'rotation_euler')
