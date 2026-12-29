"""Light numerical checks only. No Blender needed."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from itertools import product
from math import cos,sin,pi,dist,hypot,radians,atan2,degrees
from pathlib import Path
from statistics import median
import layout as L
from render import frames

def project(cam,q):
    p,yaw,pitch,roll,_=cam
    y,a,r=map(radians,(yaw,pitch,roll))
    dx,dy,dz=(q[i]-p[i] for i in range(3))
    right=dx*cos(y)-dy*sin(y)
    ahead=dx*sin(y)+dy*cos(y)
    up=dz*cos(a)-ahead*sin(a)
    depth=ahead*cos(a)+dz*sin(a)
    scale=L.LENS/(L.SENSOR*depth)
    return (.5+scale*(right*cos(r)+up*sin(r)),
            .5-scale*(up*cos(r)-right*sin(r))*16/9,depth)

def rotate(pt,pose):
    x,y,z=pt
    a,b,c=map(radians,pose[3:])
    y,z=y*cos(a)-z*sin(a),y*sin(a)+z*cos(a)
    x,z=x*cos(b)+z*sin(b),-x*sin(b)+z*cos(b)
    x,y=x*cos(c)-y*sin(c),x*sin(c)+y*cos(c)
    return x+pose[0],y+pose[1],z+pose[2]

def check():
    assert frames("0-719")==list(range(L.COUNT))
    assert frames("2-9/3,0,5")==[0,2,5,8]
    assert L.COUNT==L.FPS*24
    assert L.PAGE_TIMES[-1][1]<=24.5
    assert all(0.52 < b-a < .63 for a,b in zip(L.STEPS,L.STEPS[1:]))
    eyes=[L.camera(L.clock(i)) for i in range(L.COUNT)]
    distance=[dist(a[0],b[0]) for a,b in zip(eyes,eyes[1:])]
    print('frames',len(eyes),'lens mm',L.LENS,'eye travel m',round(sum(distance),3),
          'peak m/s',round(max(distance)*L.FPS,3),'peak stopped step mm',round(max(distance[520:])*1000,3))
    assert max(distance)<.045 and max(distance[520:])<.0019
    for i,name in ((1,'yaw'),(2,'pitch')):
        rates=[(b[i]-a[i])*L.FPS for a,b in zip(eyes,eyes[1:])]
        print(name,'deg/s median, peak',*(round(x,2) for x in (median(map(abs,rates)),max(map(abs,rates)))))
        assert max(map(abs,rates))<170
    floor=10
    for f,cam in enumerate(eyes):
        t=L.clock(f)
        for side in (-1,1):
            x,y,z,r,pitch=L.foot(t,side>0)
            for py,pz in [(-.081,-.072),(.113,-.072),(.172,-.068),(.20,-.057)]:
                floor=min(floor,z+pz*cos(pitch)+py*sin(pitch))
        # The body only throws a shadow. No shoe may enter the picture.
        for right in (True,False):
            x,y,z,r,pitch=L.foot(t,right)
            u,v,depth=project(cam,(x+.18*sin(r),y+.18*cos(r),z-.02))
            assert depth<.05 or not (0<u<1 and 0<v<1),(f,u,v)
    right=[f for f in range(200,270) if 40<eyes[f][1]<75]
    if L.WALK=='a':     # version B leaves the long look to the right out on purpose
        print('look right: %d frames above 40 degrees, film %.1f to %.1f s'%(len(right),right[0]/L.FPS,right[-1]/L.FPS))
        assert len(right)>=22
    print('lowest sole above boards mm',round(floor*1000,4))
    assert floor>=-1e-5
    # Keep the cover and both sides of the spread comfortably in shot.
    margin=1.
    for f in range(402,L.COUNT):
        t=L.clock(f)
        pose=L.book(t)
        hx,hy,turn=L.cover(t)
        points=list(product((0,.17),(-.02,.02),(-.12,.12)))
        points+=[(hx+.16*cos(turn),hy+.16*sin(turn),z) for z in (-.12,.12)]
        for p in points:
            x,y,d=project(eyes[f],rotate(p,pose))
            margin=min(margin,x,y,1-x,1-y)
            assert d>.2 and margin>.035,(f,x,y,d)
            if L.HERO_Y<=rotate(p,pose)[1]<=L.HERO_Y+.2:
                assert abs(rotate(p,pose)[0]-L.HERO_X)<.022
    print('book minimum screen margin %.1f%%'%(100*margin))
    worst=0.
    for i in range(len(L.PAGES)):
        for k in range(17):
            verts=list(L.paper_vertices(i,L.ease(k,0,16),28,9))
            for j in range(10):
                length=sum(dist(a,b) for a,b in zip(verts[j*29:j*29+28],verts[j*29+1:j*29+29]))
                worst=max(worst,abs(length-L.PAGE_W))
    # The fold must stay in order: leaf over block, block over board, at every pose.
    for k in range(13):
        t=L.mix(*L.OPEN,k/12)
        top=list(L.block_vertices(1,t,28,12))[:29]
        plate=list(L.paper_vertices(len(L.PAGES),0,28,1,L.bulge(t)))[:29]
        assert all(b[1]<=a[1]+1e-6 for a,b in zip(top,plate)),k
        low=list(L.block_vertices(1,t,28,12))[-29:]
        assert max(y for x,y in low)<.0172
    last=list(L.paper_vertices(0,1,28,1))[:29]
    left=list(L.block_vertices(-1,L.OPEN[1],28,12))[:29]
    print('settled leaf above left pages, mm %.2f to %.2f'%(1000*min(a[1]-b[1] for a,b in zip(left,last)),1000*max(a[1]-b[1] for a,b in zip(left,last))))
    print('page width drift at key poses, mm',round(1000*worst,4))
    assert worst<.0004

if __name__=='__main__': check()
