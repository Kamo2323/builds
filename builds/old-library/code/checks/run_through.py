"""python -B checks/run_through.py   Runs every Blender script against the stand-in for bpy, without Blender."""
import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).parent),str(Path(__file__).parents[1])]
import standin, bpy
import layout as L
def loose(m):
    n=len(m.node_tree.nodes); r=standin.reached(m); return n-r
import courtyard, hall, action, walker, daylight
for grey in (True,False):
    for name,part in hall.PARTS.items():
        for key in part.PALETTE:
            m=part.finish(key,grey); assert loose(m)<=(3 if key in courtyard.PALETTE else 1),(name,key,grey,loose(m))
print('hall finishes',{n:len(p.PALETTE) for n,p in hall.PARTS.items()},'in grey and in colour')
# The outdoor sun must find the courtyard under the names the real hall gives it.
hall.build(grey=True)
assert any(o.name.startswith('Hall | Courtyard') for o in bpy.data.objects)
daylight.sky(bpy.context.scene,False,False,[(1,2,3)])
for grey in (True,False):
    del bpy.data.objects[:]; del bpy.data.meshes[:]
    frames=[540,541,575,592,600,640,719]
    action.build(grey,frames); walker.build(grey,frames)
    for o in bpy.data.objects:
        if getattr(o,'keys',None):
            assert all(k.data.last==('co',3*len(o.data.vertices)) for k in o.keys[1:]),o.name
            # At any moment the pose weights add up to one, with the rest pose as remainder.
            marks=sorted({f for k in o.keys for f,_ in k.frames})
            assert marks[0]>=0 and marks[-1]<=L.COUNT,(o.name,marks[0],marks[-1])
            for f in marks: assert sum(v for k in o.keys for g,v in k.frames if g==f)<=1.0001,(o.name,f)
    hidden=[o.name for o in bpy.data.objects if not o.visible_camera]
print('hidden from the camera:',hidden)
print(dict(standin.tally.most_common(6)))
