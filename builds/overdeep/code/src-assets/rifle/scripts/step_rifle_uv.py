import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rlib import *; import rifle_model, view, uvs
from rifle_model import CH
T = uvs.T; t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
N = rifle_model.build(); BAKE = ('rifle_body', 'prongs', 'charging_lever', 'trigger', 'bottle')
def simplify(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(.7), verts=bm.verts, edges=bm.edges, delimit={'MATERIAL'}); bm.to_mesh(o.data); bm.free()
print('raw', sum(tris(o) for o in N.values()))
for k in ('rifle_body', 'prongs', 'bottle'): simplify(N[k])
for k, o in N.items(): finish(o)
print('built', sum(tris(o) for o in N.values()), round(time.time()-t, 1))
body = uvs.bvh_of([N['rifle_body']])
for k in BAKE:
    b = body if k == 'rifle_body' else uvs.bvh_of([N[k]]); n0 = tris(N[k]); uvs.cull(N[k], b); print(k, n0, '->', tris(N[k]), round(time.time()-t, 1))
cx, cz = CH; arc = lambda d: math.radians(d-78)*20.7; A1 = arc(228)
def dec(m, p):
    n, c = p.normal, p.center
    if m == 'dial': return ('dial', lambda v: (v.x-cx, v.z-cz)) if n.y < -.4 else None
    if m == 'gauge': return ('gauge', lambda v: (204-v.y, A1-arc(math.degrees(math.atan2(v.z-cz, v.x-cx)) % 360)))
    if m == 'ceramic' and -64 < c.y < 33 and c.z > 73 and n.x < -.35 and n.z > .3: return ('shoulder', lambda v: (-v.y, ((v.x+25)*13+(v.z-75)*17)/21.4))
    if m == 'gunmetal' and c.y < -90: return None
    if m in ('ceramic', 'gunmetal'):
        if n.x < -.6: return ('left', lambda v: (-v.y, v.z))
        if n.x > .6: return ('right', lambda v: (v.y, v.z))
def decb(m, p):
    if m == 'enamel' and abs(p.normal.z) < .3: s = 1 if p.center.x < 0 or True else -1; return ('bottle', lambda v, ref=math.atan2(-(p.center.y-112), -p.center.x): (20.6*(ref+((math.atan2(-(v.y-112), -v.x)-ref+math.pi) % (2*math.pi)-math.pi)), v.z))
for k in BAKE: uvs.decal_uv(N[k], decb if k == 'bottle' else dec)
print('decals', round(time.time()-t, 1))
hip = view.cam_from_pose(**view.HIP).translation*1000; eyes = [(hip, 1.), (hip+Vector((-60, 40, 30)), .9), (Vector((0, -128, 131)), .95), (Vector((-260, 60, 200)), .7), (Vector((-60, -260, 210)), .8)]
allb = uvs.bvh_of([N[k] for k in BAKE]); base = lambda p: .34 if p.normal.x < .5 else .26
W = [uvs.face_weight(N[k], allb if k != 'bottle' else uvs.bvh_of([N[k]]), eyes, (lambda p: .55) if k == 'bottle' else base) for k in BAKE]; print('weights', round(time.time()-t, 1))
uvs.unwrap([N[k] for k in BAKE], W); print('uv', round(time.time()-t, 1))
for o in N.values(): xf(o, M=Matrix.Scale(.001, 4))
print('TOTAL', sum(tris(o) for o in N.values())); bpy.ops.wm.save_as_mainfile(filepath=T+'rifle_uv.blend')
