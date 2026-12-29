"""Run with python -B checks/hall_check.py. No Blender import or image generation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from collections import defaultdict, Counter
from math import cos, sin, radians, hypot, floor, ceil

import hall
import layout as L


class Audit(hall.Geometry):
    def __init__(self, grey):
        super().__init__(grey, self.submit_batch)
        self.tally = Counter()
        self.grid = defaultdict(list)
        self.front = []

    def submit_batch(self, name, verts, faces, keys, part):
        assert len(faces)==len(keys)
        assert not set(keys).difference(part.PALETTE), (part.__name__,set(keys).difference(part.PALETTE))
        self.tally.update(meshes=1, vertices=len(verts), faces=len(faces))
        for f,key in zip(faces,keys):
            a,b,c = (verts[i] for i in f[:3])
            u,v,w = b[0]-a[0], b[1]-a[1], b[2]-a[2]
            x,y,z = c[0]-a[0], c[1]-a[1], c[2]-a[2]
            nx,ny,nz = v*z-w*y, w*x-u*z, u*y-v*x
            assert hypot(nx,ny,nz)>1e-12, (name,key,a,b,c)
            self.tally['quarry sides'] += key.startswith('quarry')
            if key in ('pane','amber','moss','aqua'):
                assert nx*(-a[0]) + ny*(L.LENGTH/2-a[1]) > 0, (a,b,c)
                self.tally['panes']+=1

    def add(self, key, verts, faces):
        super().add(key,verts,faces)
        if self.label=='Oak and peg floor':
            return
        world = [self.at(*v) for v in verts]
        xs,ys,zs = zip(*world)
        a,b,c,d,e,f = min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)
        if self.label.startswith('Courtyard'):
            if d<0:
                # The exterior must miss direct rays to every opening on the south wall.
                xx = [x-y*L.SUN[0]/L.SUN[1] for x,y,z in world]
                zz = [z-y*L.SUN[2]/L.SUN[1] for x,y,z in world]
                assert max(zz)<.85 or min(xx)>L.HALF or max(xx)<-L.HALF, (key,xx,zz)
            return
        if self.label=='Daylight | Entrance' and key in ('stone','chalk','plaster'):
            if e<3 and f>.851:
                self.front.append((a,b,c,d,e,f))
        if e>=1.95 or c>L.BAYS[2]+2.0 or f<.002:
            return
        # The reserved slot includes the neighbour tipped by action.py.
        assert (a>=L.HERO_X+.06699 or b<=L.HERO_X-.02199 or
                c>=L.HERO_Y+.180 or d<=L.HERO_Y-.024 or
                e>=L.HERO_Z+.241 or f<=L.HERO_Z+.00001), (key,self.label,a,b,c,d,e,f)
        for x in range(floor(a-.96),ceil(b+.96)):
            for y in range(floor(c-.96),ceil(d+.96)):
                self.grid[x,y].append((a,b,c,d,e,f))

    def clearance(self, x, y, z0, z1):
        spans = self.grid[floor(x),floor(y)]
        return min((hypot(max(a-x,0,x-b),max(c-y,0,y-d))
                    for a,b,c,d,e,f in spans if z1>=e and z0<=f), default=.96)

    def opening(self, frame):
        # Centre scanline, ignoring the thin lead and slight head roll.
        (x,y,z),yaw,pitch,_,_ = L.camera(L.clock(frame))
        a,b = radians(yaw),radians(pitch)
        clear = 0
        for j in range(81):
            r = (j/80-.5)*L.SENSOR/L.LENS
            u,v,w = sin(a)*cos(b)+cos(a)*r,cos(a)*cos(b)-sin(a)*r,sin(b)
            if v>=0 or z-w*y/v<=.85:
                continue
            for l,m,o,p,q,s in self.front:
                near,far = sorted(((l-x)/u,(m-x)/u)) if abs(u)>1.e-9 else (
                    (-1.e9,1.e9) if l<=x<=m else (1.e9,-1.e9))
                t = max(near,(p-y)/v)
                if t<=min(far,(o-y)/v,-y/v) and q<z+t*w<s:
                    break
            else:
                clear += 1
        return clear/81

    def check(self):
        lamps = hall.arrange(self)
        assert len(lamps)==2*(len(L.BAYS)-1)-1
        distances = defaultdict(lambda: .96)
        for i in range(L.COUNT):
            t = L.clock(i)
            segment = 'south' if t<3.3 else 'aisle' if t<12.33 else 'bay'
            x,y,_,_ = L.body(t)
            assert self.clearance(x,y,.24,1.9)>.28, i
            for right in (True,False):
                x,y,z,a,b = L.foot(t,right)
                for fwd in (-.092,.200):
                    dist = self.clearance(x+fwd*sin(a),y+fwd*cos(a),.002,.23)
                    assert dist>.078, i
                    distances[segment] = min(distances[segment], round(dist,3))
        scores = [self.opening(i) for i in range(round(1.8*L.FPS))]
        print('grey' if self.grey else 'lit',dict(self.tally),'bulbs',len(lamps))
        print('frames',L.COUNT,'heel/toe clearance m',dict(distances))
        print('glass centre scanline frame 0 %.0f%%, minimum %.0f%% at frame %d' %
              (100*scores[0],100*min(scores),scores.index(min(scores))))
        # Stone must stay out of the way during the whole first second.
        assert min(scores[:31])>.80, scores[:31]
        return lamps,dict(distances),scores


if __name__=='__main__':
    grey = Audit(True).check()
    lit = Audit(False).check()
    assert grey==lit
