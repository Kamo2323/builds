"""The joint tower: ground tower with its indoor gardens, the hanging tower that lowers onto it, and the petals that open."""
from core import *
import mats as M, arch as A, look, core
s = fresh(); random.seed(8); rg = np.random.default_rng(8); PL = lib('plants'); k = A.mset(); k['plants'] = PL; C = coll('joint'); I = np.interp
W, ST, LT, GD, CG = k['wh'], k['st'], k['lt'], k['gd'], k['cg']; BZ, CH, SS = M.metal('Bronze', '8f6a42', .34), M.metal('Champagne', 'cdbb9f', .38), M.steel()
ro = lambda z: float(I(z, [0, 12, 30, 80, 140, 165, 190, L.JOINT_Z], [36, 33, 31, 24, 15.2, 11.4, 5.4, 1.5])); ri = lambda z: float(I(z, [0, 30, 80, 118, 150], [22.5, 21, 15.6, 12.2, 9.6]))
PORT = 240.5; OPEN = 183.0; ribang = lambda z, j: radians(PORT + 22.5 + 45 * j - 17.3 * z / L.JOINT_Z); FL = np.arange(18, 160, 4.0)
def dd(a, b): return (np.asarray(a, float) - b + 180) % 360 - 180      # signed difference of two angles in degrees
def pol(r, a): a = np.radians(a); return np.stack([np.cos(a) * r, np.sin(a) * r], -1)
def win(d, a, b): return 1 - smooth((np.abs(d) - a) / (b - a))      # 1 inside a, 0 outside b
gate = lambda z: 17 * sqrt(max(0, 1 - (max(z - 4, 0) / 15.5)**2)) if z < 19.4 else 0.      # half width of the entrance in degrees
eye = lambda z: 46 * sqrt(max(0, 1 - (max(z - 138, 0) / 22.5)**2)) if z > 133.6 else 0.      # half width of the arch above the sky terrace
RW = lambda z: ri(z) + 3.5 if z <= 122 else ro(z) - .12      # how far a gallery reaches: to the front of the rooms, or to the glass in the open garden floors at the top

# ---------------------------------------------------------------- materials of this tower
dist = lambda t: t.node('CameraData', out='View Distance')
WM = float(os.environ.get('WARM', '.55')); warm = lambda g, b: (1, 1 - (1 - g) * WM, 1 - (1 - b) * WM)      # colour of the lamps. WM 1 is lamp light, 0 is white. In between it looks the way a camera sees it that is set for daylight in the shaft
def edge_(t):
    """Smooth pale cast stone with a joint every 2.4 m, faint water marks and a little dust."""
    u, v, _ = t.uv().xyz(); j = (((u / 2.4).frac() - .5).abs() * -1 + .5) * 2.4; n = t.noise(t.pos(), .7, 4, .6); w = t.noise(t.vec(u * 5, v * .5, 3), 1, 4, .65)
    c = t.mix(n * .45 + w.step(.5, .85) * .35, (.70, .68, .635), (.52, .485, .43)).scale(1 - (1 - j.step(.006, .024)) * dist(t).step(18, 60, 1, 0) * .5); return t.pbr(c, n * .2 + .27, spec=.45)
def teak_(t):
    """Gallery floor: pale stone slabs along the rooms, whose light falls on the first metres. A brass line, then teak boards on the lobes. v is the distance from the rooms."""
    u, v, _ = t.uv().xyz(); near = dist(t).step(16, 46, 1, 0); q = v / .145; lay = q.floor(); r = t.white(t.vec(lay, (u / 2.6 + t.white(t.vec(lay, 3, 1)) * 5).floor(), 2)); e = (q.frac() - .5).abs() * -1 + .5; g = t.noise(t.vec(u * 1.3 + r * 40, v * 26, r * 9), 1, 4, .6); big = t.noise(t.pos(), .32, 3, .6)
    c = t.mix(g * .45 + r * .55, (.27, .145, .070), (.56, .355, .200)).scale(1 - (1 - e.step(.02, .08)) * near * .8)
    w = v - 3.42; pu, pv = u / 1.5 + (v / .684).floor() * .5, v / .684; ps = t.white(t.vec(pu.floor(), pv.floor(), 5)); pj = (((pu.frac() - .5).abs() * -1 + .5) * 1.5).min(((pv.frac() - .5).abs() * -1 + .5) * .684).step(.004, .014); st = t.mix(ps * .5 + t.noise(t.pos(), 2.4, 3, .65) * .5, (.43, .38, .315), (.655, .605, .525)).scale(1 - (1 - pj) * near * .45); br = w.abs().step(.020, .034, 1, 0)
    k_ = (w < 0) * 1.0; c = t.mix(br, t.mix(k_, c, st), (.72, .50, .25)).scale((big - .5) * .5 + 1); return t.add(t.pbr(c, t.fmix(k_, g * .2 + .34, .20), br * .9, normal=t.bump(e.step(.02, .10) * near * (1 - k_), .004, .6), spec=.45), t.emit(c.vmul(warm(.80, .57)), (v.max(0) * -1.05).exp() * 1.3 + .02))
def nose_(t):
    """Oak slats on the curved front and underside of the balconies. A lamp line under the stone rim lights their upper part."""
    u, v, _ = t.uv().xyz(); near = dist(t).step(12, 40, 1, 0); q = v / .11; lay = q.floor(); e = (q.frac() - .5).abs() * -1 + .5; r = t.white(t.vec(lay, (u / 3.1 + t.white(t.vec(lay, 3, 1)) * 5).floor(), 2)); g = t.noise(t.vec(u * .8 + r * 40, v * 20, r * 9), 1, 3, .6)
    c = t.mix(r * .5 + g * .5, (.34, .20, .105), (.60, .405, .24)).scale(1 - (1 - e.step(.04, .16)) * near * .75); return t.add(t.pbr(c, .42, spec=.4), t.emit(c.vmul(warm(.74, .44)), ((v - 1.76) * 3.2).exp() * 1.1 + .03))
def soil_(t):
    P = t.pos(); n = t.noise(P, 1.1, 3, .65); f = t.noise(P, 14, 2, .7); return t.pbr(t.mix(n.step(.42, .60), (.050, .033, .020), (.085, .120, .030)).scale(f * .9 + .55), .95, spec=.2)
def ceil_(t):
    """Oak slat ceiling. The slats follow the ring, with dark gaps, bays between thin ribs, and two continuous lamp lines that light the wood beside them."""
    x, y, _ = t.uv().xyz(); far = dist(t).step(18, 60); on = t.wave() * .75 + .25; sl = y / .17; bay = (x / 4.8).floor(); r = t.white(t.vec(sl.floor(), bay, 4)); gapz = (((sl.frac() - .5).abs() * -1 + .5) * .17).step(.010, .022) * (1 - far) + far * .84
    grain = t.noise(t.vec(x * .7, y * 14, r * 9), 1.6, 3, .65); oak = t.mix((r * .5 + grain * .5), (.50, .36, .22), (.80, .66, .47)); rib = ((x / 4.8).frac() < .035)
    d1 = (y - .62).abs(); d2 = (y - 3.3).abs(); line = (d1 < .06).max(d2 < .06); wash = (d1 * -1.5).exp() * .55 + (d2 * -1.2).exp() * .45; room = t.white(t.vec(bay, (t.pos().xyz()[2] / 4).floor(), 6)); lit = (room > .22) * (room * .6 + .6)
    c = t.mix(rib, oak, (.80, .76, .68)).scale(gapz * .7 + .3); return t.add(t.pbr(c, grain * .2 + .42, spec=.35), t.add(t.emit(warm(.76, .46), line * 9 * on * lit), t.emit(c.vmul(warm(.78, .52)), (wash * 2.0 + .40) * on * lit + .04)))
def room_(t):
    """The rooms behind the galleries, seen through an oak shop front: every bay is a box with its own depth, back wall, shelves, lamp and curtain. No geometry, the ray is followed inside the shader."""
    BAY, H, DEP = 3.6, 3.45, 4.2; u, v, _ = t.uv().xyz(); P = t.pos(); inc = t.inc(); nx, ny, _ = t.nor().xyz(); T_ = t.vec(ny * -1, nx, 0).norm(); dz = t.nor().dot(inc).abs().max(.02); dx = T_.dot(inc) * -1; dy = inc.xyz()[2] * -1
    b = u / BAY; i = b.floor(); x = b.frac() * BAY; fl = (P.xyz()[2] / 4).floor(); r = t.white(t.vec(i, fl, 1)); r2 = t.white(t.vec(i, fl, 7)); tb = DEP / dz; ax = dx.abs().max(1e-3); tx = t.fmix(dx > 0, x, BAY - x) / ax; ay = dy.abs().max(1e-3); ty = t.fmix(dy > 0, v, H - v) / ay
    q = tb.min(tx).min(ty); X, Y, Z = x + dx * q, v + dy * q, dz * q; back = (tb < tx.min(ty)) * 1.0; flat = (ty < tx.min(tb)) * 1.0
    wall = t.ramp(r, [(0, (.62, .42, .24)), (.22, (.66, .58, .46)), (.42, (.20, .29, .19)), (.60, (.58, .24, .13)), (.78, (.09, .20, .23)), (.95, (.64, .46, .18))]); sx, sy = X / .60, Y / .42; bk = t.white(t.vec((X / .075).floor(), sy.floor(), r * 50)); shelf = ((sx.frac() - .5).abs() < .46) * ((sy.frac()) < .80) * (Y > .45) * (Y < 2.6) * (r2 > .45); bh = t.white(t.vec((X / .075).floor(), sy.floor(), r * 31)); shc = t.mix((t.white(t.vec(sx.floor(), sy.floor(), r * 9)) > .34) * (sy.frac() < bh * .22 + .52), (.13, .075, .040), t.ramp(bk, [(0, (.42, .13, .08)), (.18, (.60, .47, .30)), (.36, (.10, .17, .20)), (.52, (.70, .62, .48)), (.68, (.22, .26, .13)), (.82, (.55, .30, .12)), (.95, (.13, .10, .09))]))
    pic = ((X - BAY / 2).abs() < .85) * ((Y - 1.65).abs() < .60) * (r2 < .45); bc = t.mix(shelf, t.mix(pic, wall, t.noise(t.vec(X * 1.4, Y * 1.4, r * 60), 1.2, 3, .5, out=1).vsub((.5, .5, .5)).scale(1.9).vadd((.55, .48, .42))), shc)
    fc = t.mix((Y < 1) * 1.0, (.62, .52, .40), (.34, .19, .10)); col = t.mix(flat, t.mix(back, wall.scale(.9), bc), fc)
    lx, ly, lz = X - BAY * .5, Y - 2.35, Z - 1.7; d2 = lx * lx + ly * ly + lz * lz; lamp = (d2 + .55)._m('POWER', -1) * 2.6 + .30; on = t.fmix((t.white(t.vec(i, fl, 3)) > .16) * 1.0, .22, 1.0) * (r2 * .6 + .7)
    # the front plane: posts, a beam, a glass door rail, linen curtains
    px = ((b.frac() - .5).abs() * -1 + .5) * BAY; post = (px < .07).max(v > H - .42).max(v < .10).max(((x - BAY / 2).abs() < .025) * 1.0); fold = (u * 34 + (v * 2 + u).sin() * .6).sin() * .5 + .5; cu = (px < (r * .5 + .1)) * (r2 > .42) * (v < H - .4) * (1 - post)
    inside = t.emit(col.vmul(warm(.80, .56)), lamp * on * 1.35); linen = t.emit(t.mix(r, warm(.78, .52), (.60, .47, .33)).scale(fold * .34 + .58), on * .46); gl = t.node('BsdfGlossy', Color=(1, 1, 1), Roughness=.02)
    oak = t.pbr(t.mix(t.noise(t.vec(u * 9, v * 1.2, 1), 1, 4, .6), (.30, .17, .085), (.52, .33, .19)), .4, spec=.4); fr = (1 - dz)._m('POWER', 4) * .75 + .05; return t.mixs(post, t.mixs(fr, t.mixs(cu, inside, linen), gl), oak)
def back_(t):
    """What one sees of these rooms from outside: warm walls with pictures, green walls, doorways and planters, washed by the lamps under the ceiling."""
    u, v, _ = t.uv().xyz(); i = (u / 4.8).floor(); fl = (t.pos().xyz()[2] / 4).floor(); r = t.white(t.vec(i, fl, 1)); q = t.white(t.vec(i, fl, 6)); x = (u / 4.8).frac() * 4.8; mid = (x - 2.4).abs(); c = t.ramp(r, [(0, (.76, .60, .42)), (.3, (.74, .70, .62)), (.5, (.34, .44, .31)), (.66, (.66, .34, .21)), (.84, (.17, .32, .36))]); pic = (mid < .9) * ((v - 1.7).abs() < .6)
    c = t.mix(pic, c, t.noise(t.vec(u, v, r * 60), 1.3, 3, .5, out=1).scale(1.1)); c = t.mix((q < .26) * (mid < 1.15) * (v < 2.6), c, (.055, .040, .030)); n = t.noise(t.vec(u * 1.5, v * 1.5, fl * 3), 1, 3, .65); leaf = t.mix(t.noise(t.vec(u * .8, v * .8, fl * 7), 1, 2, .6).step(.56, .62), t.mix(n.step(.35, .68), (.030, .075, .018), (.17, .29, .055)), (.60, .13, .24)); c = t.mix(((q > .66) * (mid < 2.2) * (v < 3.0)).max(n * 1.7 - .30 > v), c, leaf); return t.add(t.pbr(c, .6), t.emit(c.vmul(warm(.78, .52)), ((v - 3.4) * .8).exp() * 1.5 * (r > .2) + .10))
def wall_(t):
    """Back wall of a recessed garden in the hanging tower: tall oak slats, climbing plants in soft patches, lamps along the floor and under the ceiling. v is the height above the garden, which is 12 m high."""
    u, v, _ = t.uv().xyz(); q = u / .42; e = (q.frac() - .5).abs() * -1 + .5; r = t.white(t.vec(q.floor(), 2, 1)); oak = t.mix(r * .6 + t.noise(t.vec(u * 9, v * .5, 1), 1, 3, .6) * .4, (.40, .25, .135), (.64, .45, .28)).scale(e.step(.03, .14) * .6 + .4)
    n = t.noise(t.vec(u * 1.5, v * 1.5, 3), 1, 3, .65); m_ = (t.noise(t.vec(u * .15, v * .10, 5), 1, 3, .6) + n * .10 - v * .012).step(.485, .515); leaf = t.mix(t.noise(t.vec(u * .7, v * .7, 7), 1, 2, .6).step(.58, .63), t.mix(n.step(.35, .68), (.030, .080, .018), (.17, .30, .055)), (.62, .14, .26)); c = t.mix(m_, oak, leaf)
    return t.add(t.pbr(c, .55, spec=.3), t.emit(c.vmul((1, .78, .52)), (v * -.55).exp() * .9 + ((v - 12) * .42).exp() * 1.3 + .08))
def skin_(t, solid=False):
    """Clear coated glass in large panes that lean a little. Far away the rooms behind it turn into a calm picture: on every floor a slab, a warm ceiling in long soft stretches, and planting along the glass. That keeps the distant tower quiet and quick to render. solid: the picture at every distance."""
    x, y, _ = t.uv().xyz(); d = dist(t); far = 1.0 if solid else d.step(105, 300); inc = t.inc(); r = t.white(t.vec((x / 1.5).floor(), ((y - 18) / 4).floor(), 4), 1).vsub((.5, .5, .5)); n = t.nor().vadd(r.scale(t.fmix(far, .010, .024))).vadd(t.noise(t.pos(), .16, 3, out=1).vsub((.5, .5, .5)).scale(.014)).norm(); f = (1 - n.dot(inc).abs()).max(0) ** 4.4; r0 = .42 if solid else y.step(19, 24, .10, .31).max(far * .42); R = f * (1 - r0) + r0
    h = ((y - 18) / 4).frac(); fl = ((y - 18) / 4).floor(); up = y.step(16, 18); bay = t.white(t.vec((x / 3).floor(), fl, 5)); warm = t.noise(t.vec(x * .075, fl * 5.3, 2), 1, 2, .55).step(.38, .60) * (t.white(t.vec(fl, 3, 9)) * .5 + .5)
    g = t.noise(t.vec(x * .13, fl * 3.7, 9), 1, 3, .6).step(.43, .53) * (t.noise(t.vec(x * .9, y * 1.1, 4), 1, 2, .6) * .50 + h).step(.55, .67, 1, 0) * up; fw = t.noise(t.vec(x * .22, fl * 2.9, 5), 1, 2, .6).step(.56, .63); cove = h.step(.52, .89) * h.step(.885, .905, 1, 0); slab = h.step(.900, .915) * h.step(.985, .997, 1, 0) * up
    c = t.mix(slab, t.mix(g, t.mix(warm * (bay * .6 + .4), (.022, .036, .042), (.100, .074, .050)), t.mix(fw, (.075, .135, .042), (.27, .095, .125))), (.44, .40, .34)); inside = t.add(t.node('BsdfDiffuse', Color=c), t.emit((1, .70, .40), (cove * cove * (warm * .75 + .13) * (bay * .4 + .8) + warm * .05) * up + .012))
    gl = t.node('BsdfGlossy', Color=t.mix(f, t.mix(far, (.91, .965, .98), (.97, .97, .94)), (1, 1, 1)), Roughness=.004, Normal=n)
    if solid: return t.mixs(R, inside, gl)
    cov = R + (1 - R) * far; tint = (.93, .975, .965); full = t.mixs(cov, t.node('BsdfTransparent', Color=tint), t.group(fog_group(), Shader=t.mixs((R / cov).min(1), inside, gl))); easy = t.mixs(t.fmix(far, r0 * .94 + .06, 1), t.node('BsdfTransparent', Color=tint), t.node('BsdfGlossy', Color=t.mix(far, (.91, .96, .98), (.42, .41, .39)), Roughness=.2))
    return t.mixs(t.node('LightPath', out='Is Shadow Ray').max(t.node('LightPath', out='Is Diffuse Ray')), full, easy)
def spire_(t):
    """Clear glass of the spire: more sky on it toward the edges, a breath of aqua where one looks through."""
    r = t.white(t.uv().scale(1 / 2.2)._v('FLOOR'), 1).vsub((.5, .5, .5)); n = t.nor().vadd(r.scale(.012)).norm(); f = (1 - n.dot(t.inc()).abs()).max(0) ** 3.6; return t.node('BsdfGlossy', Color=(.95, .98, 1), Roughness=.004, Normal=n), (f * .80 + .20).min(1), (.86, .95, .96)
def globe_(t):
    """Blown glass lamp: a warm heart and a paler rim."""
    f = t.nor().dot(t.inc()).abs(); far = dist(t).step(10, 34); c = t.mix(f * f, (.95, .80, .60), (1, .70, .36)); return t.add(t.pbr((.75, .72, .66), .12), t.emit(c, t.fmix(far, f ** 3 * 5 + .5, 1.3)))
def calm(full, c, e=(0., 0., 0.)):
    """The eye and the mirrors get the full shader. Light on its way through the shaft meets only the mean colour c and the mean glow e, and from its second bounce on a fixed brightness. Cycles jumps over the rest, so the shaft renders faster and with less noise."""
    def b(t):
        lp = lambda k: t.node('LightPath', out=k); A_ = t.pos().xyz()[2].step(100, 140, .55, 1.0); return t.mixs(lp('Is Diffuse Ray'), full(t), t.mixs(lp('Diffuse Depth') > 1.5, t.add(t.node('BsdfDiffuse', Color=c), t.emit(e, 1)), t.emit(t.vec(*c).scale(A_).vadd(e), 1)))
    return b
EW, NW, TK, SO, CE, RM, BK, GW, SG, GB = (material(n, f) for n, f in (('EdgeStone', calm(edge_, (.68, .65, .61))), ('BalconyOak', calm(nose_, (.48, .33, .21), (.101, .055, .026))), ('Teak', calm(teak_, (.53, .44, .36), (.136, .109, .079))), ('Soil', calm(soil_, (.08, .09, .04))), ('Ceil', calm(ceil_, (.60, .48, .35), (.588, .453, .313))), ('Rooms', calm(room_, (.17, .14, .12), (.291, .204, .125))), ('RoomBack', calm(back_, (.38, .37, .30), (.194, .168, .113))), ('GardenWall', wall_), ('SpireGlass', spire_), ('Globe', globe_)))
SK = material('TowerSkin', skin_, fog=False)
OK_ = M.timber(); HS = material('HangSkin', lambda t: skin_(t, True))

# ---------------------------------------------------------------- outside: glass, fins, spire, ribs, calyx
m = Mesh(); n = 96; ang = np.degrees(np.linspace(0, 2 * pi, n, endpoint=False))
def skin(zs, cen, half, mat, nn=96):
    """Glass between two heights. The seam sits in the middle of an opening and moves aside there, so the opening gets a clean curved edge."""
    zs = np.asarray(zs, float); h = np.radians([half(z) for z in zs])[:, None]; a = radians(cen) + h + (2 * pi - 2 * h) * np.linspace(0, 1, nn + 1)[None]; r = np.array([ro(z) for z in zs])[:, None]
    m.grid(np.stack([r * np.cos(a), r * np.sin(a), zs[:, None] + 0 * a], -1), mat, uv=np.stack([a * n * 1.5 / (2 * pi), zs[:, None] + 0 * a], -1))
skin(np.r_[np.arange(2, 19.6, 1.25), 19.5, np.arange(22, 71, 8)], PORT, gate, SK); skin(np.r_[np.arange(70, 131, 10), 133.7], OPEN, lambda z: 0., SK); skin(np.r_[133.7, 136, np.arange(138, 160, 1.5), 160.4, 162], OPEN, eye, SK)
for j in range(0, n, 2):      # slim fins, one between every second pane. They give the round wall fine shadow lines
    a = ang[j]; z = np.r_[np.arange(2, 162, 5.0), 162]; ok = np.array([(gate(q) == 0 or abs(dd(a, PORT)) > gate(q) + 1.6) and (eye(q) == 0 or abs(dd(a, OPEN)) > eye(q) + 2.2) for q in z]); c_, s_ = cos(radians(a)), sin(radians(a))
    P = np.stack([np.stack([c_ * (np.array([ro(q) for q in z]) + o) - s_ * w, s_ * (np.array([ro(q) for q in z]) + o) + c_ * w, z], 1) for w, o in ((-.07, -.05), (-.07, .46), (.07, .46), (.07, -.05))], 1); i = np.flatnonzero(ok[:-1] & ok[1:])
    if len(i): i, e = np.meshgrid(i, np.arange(3), indexing='ij'); q = (i * 4 + e).ravel(); m.raw(P.reshape(-1, 3), np.stack([q, q + 4, q + 5, q + 1], 1), CH, None, False)
def onwall(half, cen, zs, out):
    """Points along the edge of an opening, up one side and down the other, with the direction away from the wall."""
    a = [cen - half(z) for z in zs] + [cen + half(z) for z in zs[::-1]][1:]; z = np.r_[zs, zs[::-1][1:]]; r = np.array([ro(q) + out for q in z]); return np.c_[pol(1, a) * r[:, None], z], np.c_[pol(1, a), 0 * z]
def aside(p, u, off):      # the same line, moved along the wall toward the middle of the opening
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; return p + np.cross(t, u) * off
def even(P, st, *more):
    """Points along a line at an even distance, with other values carried along."""
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.linspace(0, l[-1], max(2, round(l[-1] / st))); return [np.stack([I(u, l, q[:, i]) for i in range(q.shape[1])], 1) for q in (P,) + more]
zs = np.r_[133.8, 138 + 22.5 * np.sin(np.linspace(0, pi / 2, 40))]; p, u_ = even((e := onwall(eye, OPEN, zs, .1))[0], .75, e[1])      # frame round the arch of the sky terrace: pale stone, a bronze strip outside, a line of light inside
FR = [(-.34, -.55), (-.40, .30), (-.32, .52), (-.18, .60), (.18, .60), (.32, .52), (.40, .30), (.34, -.55)]; m.sweep(p, FR, EW, up=u_); m.sweep(p, [(-.10, .60), (.10, .60), (.10, .64), (-.10, .64)], BZ, up=u_, smooth=False); m.tube(aside(p, u_, .40) - u_ * .2, .045, LT, 4)
zs = np.r_[2.6, 4 + 15.4 * np.sin(np.linspace(0, pi / 2, 30))]; p, u_ = even((e := onwall(gate, PORT, zs, .1))[0], .8, e[1]); m.sweep(p, [(x * 1.7, y * 1.6) for x, y in FR], W, up=u_); m.sweep(p, [(-.14, .97), (.14, .97), (.14, 1.0), (-.14, 1.0)], LT, up=u_, smooth=False); m.sweep(aside(p, u_, .70), [(-.09, -1.5), (.09, -1.5), (.09, .72), (-.09, .72)], OK_, up=u_, smooth=False)
# spire between the two flowers: clear glass on a fine lattice, a white core with a ramp and lines of light inside
up = np.linspace(159, L.JOINT_Z - 3, 22); skin(up, 0, lambda z: 0., SG, 60)
for sg in (-1, 1):
    for j in range(10): z = np.linspace(160, 200.6, 30); a = radians(j * 36 + 8) + sg * (z - 160) / 41 * 2.3; r = np.array([ro(q) + .05 for q in z]); m.tube(np.stack([np.cos(a) * r, np.sin(a) * r, z], 1), np.linspace(.115, .06, 30), W, 5, cap=False)
for z in (165.5, 172.5, 179.5, 186, 191.5, 196.5): m.tube(np.c_[A.ring_xy(ro(z) + .07, 48), np.full(48, z)], .10, CH, 5, closed=True)
m.revolve([(1.7, 159), (1.25, 172), (.95, 186), (.72, 200)], W, n=20); z = np.linspace(161, 197, 130); a = z * .62; r = I(z, [161, 197], [6.6, 1.35]); q = np.stack([np.cos(a) * r, np.sin(a) * r, z], 1); m.sweep(q, [(-.75, -.12), (.75, -.12), (.75, .12), (-.75, .12)], W, scale=I(z, [161, 197], [1, .45])[:, None], smooth=False); m.tube(q + np.stack([np.cos(a), np.sin(a), 0 * a], 1) * I(z, [161, 197], [.8, .4])[:, None] + (0, 0, .1), .055, LT, 4)
for r, z, h in ((2.3, 200.2, 1.0), (1.9, 201.8, .8), (1.65, 203.1, .7)): m.revolve([(0, z), (r, z), (r + .15, z + .15), (r + .15, z + h - .15), (r, z + h), (0, z + h)], CH if z != 201.8 else W, n=40)
# ribs, flaring into arches at the ground. A channel with a bronze back and a line of light runs up the outside
RP = [(.42, .62), (.42, .98), (.58, 1.0), (.82, .86), (.97, .52), (1.0, .1), (.97, -.5), (.80, -.86), (.45, -1), (-.45, -1), (-.80, -.86), (-.97, -.5), (-1.0, .1), (-.97, .52), (-.82, .86), (-.58, 1.0), (-.42, .98), (-.42, .62)]
for j in range(8):
    z = np.r_[np.linspace(-1, 30, 14), np.linspace(35, 199, 40)]; a = np.array([ribang(q, j) for q in z]); r = np.array([ro(q) + .9 + 5.5 * max(0, 1 - q / 26)**2.2 for q in z]); p = np.stack([np.cos(a) * r, np.sin(a) * r, z], 1); w = I(z, [0, 30, 150, 199], [2.4, 1.5, .9, .4]); rad = np.stack([np.cos(a), np.sin(a), 0 * a], 1); sc = np.stack([w * .62, w * .9], 1)
    m.sweep(p, RP, W, scale=sc, up=rad, prof_closed=False); m.sweep(p, [(.42, .98), (.42, .62)], W, scale=sc, up=rad, prof_closed=False); m.sweep(p, [(.42, .63), (-.42, .63)], BZ, scale=sc, up=rad, prof_closed=False); m.tube(p + rad * (w * .60)[:, None], w * .045 + .02, LT, 5)
    for sg in (-1, 1):      # arch between neighbouring ribs at the entrance level
        q0 = p[5]; a1 = ribang(0, j) + sg * radians(22.5); top = np.array([cos(a1) * (ro(21) + 1.2), sin(a1) * (ro(21) + 1.2), 21.5]); m.tube(bez(p[2], q0 + (0, 0, 1), top, n=14), np.linspace(.55, .32, 14), W, 8)
def vines(nm, *i):      # flowering vines of one colour, near and far version. If the library has fewer kinds, all of them stand in
    for e in ('', '_far'): c = hidden(nm + e); o = sorted(PL['vine_flower' + e].objects, key=lambda o: o.name); [c.objects.link(q) for q in ([o[k_] for k_ in i if k_ < len(o)] or o)]; PL[nm + e] = c
vines('vinem', 0); vines('vinep', 1, 3); vines('vineb', 2)      # magenta, violet, pink to white
# calyx: broad white blades rising from the lake round the foot, with hanging gardens on their shoulders
pleats = lambda w, q, n, amp: amp * np.asarray(w)[:, None]**.8 * np.abs(np.sin(n * pi / 2 * (np.asarray(q)[None] + 1)))**.8      # folds of a shell: round backs, sharp valleys that run together at the tip. n must be odd, then a back lies in the middle
Sc = A.Site()
for j in range(8):
    a0 = radians(PORT + 45 * j); port = j == 0
    if port: continue
    big = j % 2 == 0; H_ = 92 if big else 62; u = np.linspace(0, 1, 34); zc = -2 + u * H_; rr = np.array([ro(max(q, 0)) for q in zc]) + 2.4 + 15 * (1 - u)**2.6 + (5.0 if big else 6.5) * u**3; a = a0 - radians(17.3) * zc / L.JOINT_Z + .10 * np.sin(u * 3); hw = radians(19 if big else 15) * np.sin(np.clip(u * .86 + .14, 0, 1) * pi)**.62 * (1 - .15 * u)
    q = np.linspace(-1, 1, 57); AA = a[:, None] + hw[:, None] * q[None]; RR = rr[:, None] - 2.6 * (q[None]**2) * (1 - u[:, None] * .3) + pleats(hw / hw.max(), q, 7, .62); P = np.stack([np.cos(AA) * RR, np.sin(AA) * RR, zc[:, None] + 0 * q[None]], -1); inn = P - np.stack([np.cos(AA), np.sin(AA), 0 * AA], -1) * .9
    m.grid(P, W, smooth=True, flip=False); m.grid(inn, W, smooth=True, flip=True)
    for ed in (0, -1): m.tube((P[:, ed] + inn[:, ed]) / 2, np.full(34, .52), W, 7); m.tube(P[:, ed] + (P[:, ed] - inn[:, ed]) * .35, .09, LT, 5)
    m.tube(P[2:-3, 28] + (P - inn)[2:-3, 28] * .10, np.linspace(.26, .08, 29), CH, 6)
    for zt in ((34, 62) if big else (30,)):      # a crescent of garden that grows out of the blade: widest in the middle, thin at both ends
        uz = (zt + 2) / H_; ac, hz = float(I(uz, u, a)), float(I(uz, u, hw)) * .90; rz = float(I(uz, u, rr)); q = np.linspace(-1, 1, 21); t_ = ac + hz * q; sw = (1 - np.abs(q)**2.4)**.7; r0 = rz - 2.6 * q**2 * (1 - uz * .3) - .25; r1 = r0 + .5 + 3.3 * sw
        m.grid(np.stack([np.stack([np.cos(t_) * r, np.sin(t_) * r, z_], 1) for r, z_ in ((r0, zt + .55 + 0 * q), (r1 - .30, zt + .55 + 0 * q), (r1 - .22, zt + .95 + 0 * q), (r1, zt + .95 + 0 * q), (r1 + .10, zt + .75 + 0 * q), (r1 - .15, zt + .1 + 0 * q), ((r0 + r1) / 2, zt - .3 - 1.2 * sw), (r0, zt - .9 - 2.6 * sw))], 1), W, smooth=True); m.grid(np.stack([np.stack([np.cos(t_) * r, np.sin(t_) * r, zt + .62 + 0 * q], 1) for r in (r0, r1 - .25)], 1), SO)
        for i in range(30 if big else 24):
            q_ = random.uniform(-.93, .93); e = float(I(q_, q, sw)); v = float(I(q_, q, r0)) + .4 + random.random() * (2.7 * e); t0 = ac + hz * q_; dr = sin(q_ * 5 + zt + j) > .1; Sc.add(random.choice(('bush_magenta', 'bush_magenta', 'bush_white') if dr else ('bush', 'bush', 'grass', 'fern')) if i % 9 else random.choice(('tree_olive', 'tree_orange')), (v * cos(t0), v * sin(t0), zt + .6), random.uniform(.8, 1.5) if i % 9 else random.uniform(.8, 1.05))
        for i in range(15): q_ = random.uniform(-.88, .88); r_ = float(I(q_, q, r1)); t0 = ac + hz * q_; Sc.add('vine' if sin(q_ * 5 + zt + j) < .3 else 'vine_flower', (r_ * cos(t0), r_ * sin(t0), zt + .9), random.uniform(1.0, 2.2), t0 - pi / 2)
# two garlands of balcony gardens that climb round the glass, one crescent on every floor. They carry the gardens of the inside to the outside, and show the size of the floors from far away
for g0, dg in ((286, -3.5), (16, 6.1)):      # start angle, turn per floor. Seen from the canal the light comes from the left, so the front one climbs to the left. On the other side it was a black band
    for i, z in enumerate(np.arange(22.0, 127, 4)):
        t = i / 26; e = sin(pi * min(1, .16 + t * 1.3, (1.06 - t) * 5 + .1) / 2); ac = radians(g0 + dg * i + 3.0 * sin(i * 2.4)); hw = radians(17.5 * e * (1 + .16 * sin(i * 1.7))); q = np.linspace(-1, 1, 21); t_ = ac + hw * q; sw = (1 - np.abs(q)**2.2)**.8; r0 = ro(z) - .1 + 0 * q; r1 = r0 + .35 + 2.1 * e * sw
        m.grid(np.stack([np.stack([np.cos(t_) * r, np.sin(t_) * r, z_ + 0 * q], 1) for r, z_ in ((r0, z + .50), (r1 - .26, z + .50), (r1 - .22, z + .74), (r1 - .04, z + .74), (r1 + .06, z + .58), (r1, z + .10), (r1 - .5 * sw, z - .20), (r0, z - .34))], 1), W, smooth=True); m.grid(np.stack([np.stack([np.cos(t_) * r, np.sin(t_) * r, z + .56 + 0 * q], 1) for r in (r0, r1 - .24)], 1), SO)
        for j in range(int(24 * e)): q_ = random.uniform(-.94, .94); d_ = float(I(q_, q, r1 - r0)); v = ro(z) - .1 + d_ * random.uniform(.35, .85); t0 = ac + hw * q_; fl = sin(q_ * 3 + i * .8) > .15; Sc.add(random.choice(('bush_magenta', 'bush_coral', 'bush_magenta', 'bush_white') if fl else ('bush', 'bush_white', 'bush_magenta', 'bush_coral')) if j % 6 or d_ < 1.7 else random.choice(('tree_orange', 'tree_olive')), (v * cos(t0), v * sin(t0), z + .55), random.uniform(.80, 1.30) if j % 6 or d_ < 1.7 else random.uniform(.62, .85))
        for j in range(int(10 * e)): q_ = random.uniform(-.90, .90); r_ = float(I(q_, q, r1)); t0 = ac + hw * q_; Sc.add('vinem' if sin(q_ * 3 + i * .8) > .3 else 'vine', (r_ * cos(t0), r_ * sin(t0), z + .72), random.uniform(.35, .80), t0 - pi / 2)
GP = coll('tower_gardens', C); Sc.flush(GP, PL, 'calyx', far=True)
# The big ribs keep the sun off the front garland, and its leaves were nearly black from the canal to the last picture. A wide soft lamp that lights only these plants, about half as strong as the sun, because haze lies in front of them. It comes up while the tower is behind the camera
gl_, gt_ = V((-70, -150, 110)), V((0, 0, 72)); ld_ = D.lights.new('FillGardens', 'AREA'); ld_.shape = 'DISK'; ld_.size = 40; ld_.color = (1, .92, .82); ld_.energy = 7.0 * pi * (gt_ - gl_).length_squared; lo_ = put('FillGardens', ld_, C, tuple(gl_)); lo_.rotation_euler = (gt_ - gl_).to_track_quat('-Z', 'Y').to_euler(); lo_.visible_camera = lo_.visible_glossy = False; lo_.light_linking.receiver_collection = GP
look.curves(ld_, 'energy', np.array([0., 440, 540, 960]), ld_.energy * np.array([0., 0, 1, 1])[:, None])
m.make('joint_tower', C)

# ---------------------------------------------------------------- inside: galleries with soft lobes, planted edges, rooms behind them
LOB, TW = 7, .30; RB = {46: 70, 66: 130, 90: 20, 110: 205}; amp = lambda z: float(I(z, [18, 40, 80, 118, 134, 158], [1.2, 1.2, 1.4, 1.4, 1.2, .8])); nf = lambda z: round((z - 18) / 4); lobe_at = lambda z: [PORT + degrees(nf(z) * TW + 2 * pi * i) / LOB for i in range(LOB)]
GDN = rg.random((40, LOB)) < .70      # two lobes of three are deep gardens with trees, the others are timber decks with seats
def wave(z, a):
    """How far the lobes reach at an angle (0 to 1), how far the edge steps back for the camera, and if the lobe is a garden. The lobes turn by TW from floor to floor and are at most 1.4 m deep. So seen from above no rim crosses the rim of the next floor, and the galleries read as nested rings that twist slowly. Half a lobe per floor made a tangle."""
    x = np.radians(LOB * (a - PORT)) - nf(z) * TW; f = (.5 + .5 * np.cos(x))**1.25; back = 0
    if 120 < z < 144: w = win(dd(a, 177), 34, 62); f = f * (1 - w); back = w * .6      # room for the camera, which comes in here
    if z in RB: f = f * (1 - win(dd(a, RB[z] + 38.7), 40, 56))
    return f, back, GDN[nf(z), np.round(x / (2 * pi)).astype(int) % LOB]
def edge(z, a): f, b, _ = wave(z, a); return ri(z) - 1.0 - amp(z) * f + b      # radius of the outer edge, toward the void
def inner(z, a): f, b, g = wave(z, a); return ri(z) + .12 - amp(z) * f * np.where(g, .22, .92) + b      # radius where the planting ends and the walkway begins
def run(P, closed, z, fine=True):
    """Points along an edge with unit normals toward the void. fine: short steps in the curves and long ones between them. Otherwise even steps, for the plants. Fewer points where the camera never looks."""
    if closed: P = np.concatenate([P, P[:1]])
    a = np.degrees(np.arctan2(P[:, 1], P[:, 0])); seen = (np.abs(dd(a, 311)) < 114) | ((np.abs(dd(a, OPEN)) < 85) & (z > 120)); d = np.diff(P, axis=0); dl = np.linalg.norm(d, axis=1); st = np.full(len(P), .55)
    if fine: h = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); q = max(3, int(.5 / dl.mean())); c = np.abs(np.gradient(np.convolve(np.pad(h, q, mode='edge'), np.ones(2 * q + 1) / (2 * q + 1), 'valid'))) / dl; st = 1 / (1.15 + 5.2 * np.r_[c, c[-1]])
    st = np.where(seen, st, st * 2.7); l = np.r_[0, np.cumsum(dl / st[1:])]; N = round(l[-1]); u = np.linspace(0, l[-1], N + 1)[:N if closed else N + 1]; Q = np.stack([I(u, l, P[:, 0]), I(u, l, P[:, 1])], 1)
    t = np.roll(Q, -1, 0) - np.roll(Q, 1, 0) if closed else np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; return Q, np.stack([-t[:, 1], t[:, 0]], 1)
hole = lambda z: (PORT, 17.5) if z == 18 else (OPEN, eye(z) + 2.4) if z > 134.5 else None      # floors with a gap: the lowest one above the gate, and those beside the arch of the sky terrace
def gallery(z, fn=edge, off=0.):
    if not hole(z): a = np.linspace(0, 360, 1441)[:-1]; return pol(fn(z, a), a), True
    c0, h = hole(z); h += degrees(off / ri(z)); a = np.linspace(c0 + h, c0 + 360 - h, 1400); E = fn(z, a); r1 = ro(z) - .5; P = np.concatenate([pol(np.arange(r1, E[0], -.08), a[0]), pol(E, a), pol(np.arange(E[-1], r1, .08), a[-1])]); P, = even(P, .1); w = np.exp(-(np.arange(-24, 25) / 8.)**2 / 2); w /= w.sum()      # beside a gap the edge turns outward round a soft corner
    X = np.concatenate([2 * P[0] - P[24:0:-1], P, 2 * P[-1] - P[-2:-26:-1]]); return np.stack([np.convolve(X[:, i], w, 'valid') for i in (0, 1)], 1), False
def band(m, P, N, z, pr, mat, closed, lo=0, smooth=True):
    """A strip that follows an edge. pr holds pairs (distance toward the void, height). lo sinks the raised parts into the floor, for the landings of the bridges."""
    pr = np.asarray(pr, float); h = pr[None, :, 1] * np.where(pr[None, :, 1] > 0, 1 - np.reshape(lo, (-1, 1)), 1) * np.ones((len(P), 1)); m.grid(np.concatenate([P[:, None] + N[:, None] * pr[None, :, :1], (z + h)[..., None]], 2), mat, cu=closed, smooth=smooth)
def plate(m, P, r1, z, mat, closed, off=0., k_=1.):
    """Floor or ceiling from an edge out to radius r1. u runs round the tower, v is the distance from r1 (off: measured from the edge instead)."""
    if closed: P = np.concatenate([P, P[:1]])
    a = np.unwrap(np.arctan2(P[:, 1], P[:, 0])); r = np.hypot(P[:, 0], P[:, 1]); O = np.stack([np.cos(a), np.sin(a)], 1) * r1; zz = np.full(len(P), z); u = a * k_; v0, v1 = (r1 - r, 0 * r) if not off else (0 * r, r1 - r); m.grid(np.stack([np.c_[P, zz], np.c_[O, zz]], 1), mat, uv=np.stack([np.c_[u, v0], np.c_[u, v1]], 1), smooth=False)
def posts(m, P, z, h0, h1, w, mat):
    """Thin upright bars, all in one go."""
    o = np.array([(-w, -w), (w, -w), (w, w), (-w, w)]); n_ = len(P); v = np.stack([np.concatenate([P[:, None] + o[None], np.full((n_, 4, 1), z + h)], 2) for h in (h0, h1)], 1).reshape(-1, 3); i, e = np.meshgrid(np.arange(n_) * 8, np.arange(4), indexing='ij'); i, e = i.ravel(), e.ravel(); m.raw(v, np.stack([i + e, i + (e + 1) % 4, i + 4 + (e + 1) % 4, i + 4 + e], 1), mat, None, False)
NOSE = [(-1.32, -.55), (-.62, -.52), (-.26, -.40), (-.07, -.18), (0, .06), (0, .23)]; RIM = [(-.01, .22), (.04, .235), (.05, .27), (.05, .43), (.025, .485), (-.02, .50), (-.24, .50), (-.28, .47), (-.28, .30)]; KERB = [(.19, .30), (.19, .45), (.14, .50), (.05, .50), (0, .45), (0, 0)]
def nearest(A, B): return B[np.argmin(((A[:, None] - B[None])**2).sum(-1), 1)]
def bits(name, build):      # one piece of furniture as an instance
    q = Mesh(); build(q); c = hidden(name); q.make(name, c); return c
FA = [M.plain(f'Cloth{i}', c, .85) for i, c in enumerate(('d9573c', '1d7480', 'e3a52f', 'ece2cf', 'a83a6b'))]; RU = material('Rug', lambda t: (lambda u, v, r: t.pbr(t.mix((((u - .5).abs() * 9).frac() > .5) * 1.0, t.ramp(r, [(0, (.72, .30, .20)), (.34, (.14, .34, .38)), (.67, (.78, .58, .26))]), (.80, .74, .62)), .95))(*t.uv().xyz()[:2], t.rand()))
def chair(q, x, y, a, c): f = lambda dx, dy: (x + dx * cos(a) - dy * sin(a), y + dx * sin(a) + dy * cos(a)); q.box((*f(0, 0), .28), (.74, .72, .26), FA[c], (0, 0, a), .07); q.box((*f(-.33, 0), .56), (.18, .72, .52), FA[c], (0, -.16, a), .07); q.box((*f(0, 0), .08), (.66, .64, .12), TK, (0, 0, a))
def seat(q, c=(0, 3)): q.raw([(-1.15, -1.0, .012), (1.15, -1.0, .012), (1.15, 1.0, .012), (-1.15, 1.0, .012)], [(0, 1, 2, 3)], RU, [(0, 0), (1, 0), (1, 1), (0, 1)]); chair(q, -.35, -.78, pi / 2, c[0]); chair(q, -.35, .78, -pi / 2, c[1]); q.revolve([(0, .44), (.36, .44), (.36, .40), (.05, .38), (.04, .03), (.22, .015)], TK, (.15, 0, 0), 18); q.ball((.15, .05, .53), .07, GB, 10)
def cafe(q): q.revolve([(0, .74), (.42, .74), (.42, .71), (.03, .69), (.03, .03), (.24, .015)], EW, n=20); [q.revolve([(0, .47), (.20, .47), (.21, .43), (.12, .40), (.15, .02)], FA[i], (.72 * cos(i * 2.1 + .4), .72 * sin(i * 2.1 + .4), 0), 14) for i in (0, 1, 2)]
def bench(q): q.box((0, 0, .40), (.52, 2.3, .09), TK, None, .03); [q.box((0, y, .18), (.40, .10, .36), EW) for y in (-.85, .85)]; [q.box((0, y, .50), (.44, .62, .12), FA[c], None, .05) for y, c in ((-.7, 2), (.72, 1))]
def bed_(q): q.box((0, 0, .30), (1.95, .72, .10), TK, None, .03); q.box((.10, 0, .39), (1.70, .64, .12), FA[3], None, .05); q.box((-.72, 0, .52), (.42, .58, .14), FA[0], (0, -.3, 0), .05); [q.box((x, y, .13), (.07, .07, .26), TK) for x in (-.8, .8) for y in (-.28, .28)]
def shade(q):      # a parasol of sixteen canvas panels in two colours that sag a little between the ribs, with a cap and a scalloped edge
    q.tube([(0, 0, 0), (0, 0, 2.62)], .03, BZ, 6); e = np.linspace(-1, 1, 5); q.revolve([(0, 2.74), (.27, 2.63), (.28, 2.59)], FA[3], n=16); q.revolve([(0, .06), (.30, .05), (.32, 0)], EW, n=14)
    for j_ in range(16): a = (j_ + .5 + e * .5) * pi / 8; q.grid(np.stack([np.stack([np.cos(a) * r, np.sin(a) * r, z - dz * (1 - e * e)], 1) for r, z, dz in ((.10, 2.60, 0), (.66, 2.47, .025), (1.20, 2.27, .05), (1.215, 2.13, .11))], 1), FA[3 if j_ % 2 else 0])
def pot(q): q.revolve([(.34, 0), (.46, .10), (.52, .40), (.50, .50), (.44, .50), (.43, .42), (0, .44)], EW, n=20)
FU = {n: bits('atrium_' + n, f) for n, f in dict(seat=seat, seat2=lambda q: seat(q, (1, 2)), seat3=lambda q: seat(q, (4, 3)), cafe=cafe, bench=bench, bed=bed_, shade=shade, pot=pot).items()}; Fp = {}
def furn(kind, p, rot, sc=1.0): Fp.setdefault(kind, []).append((*p, sc, rot))
Sx = A.Site(); mi = Mesh(); BR = {}      # BR: mean edge radius per floor
drift = lambda z, a: np.sin(np.radians(2 * a) + z * .21) + .7 * np.sin(np.radians(5 * a) - z * .13 + 2)      # where the flowers run. The rest stays green, so the colours read as bands and not as confetti
def fam(z):
    """Two flower families for every height, each with two shrubs and a hanging plant of its own colour. They take turns round the shaft, so every group has one clear colour."""
    M_, W_, O_, V_ = ('bush_magenta', 'bush_white', 'vinem'), ('bush_white', 'bush_magenta', 'vineb'), ('bush_coral', 'bush_white', 'vineb'), ('bush_purple', 'bush_white', 'vinep'); return (M_, W_) if z >= 122 else (O_, M_) if z >= 90 else (V_, W_) if z >= 58 else (M_, V_) if z >= 38 else (O_, M_)
def plant_edge(P, N, z, kinds, lo, wd, dens=1.0, h=.42, clear=None):
    """Planting in rows behind an edge, as many as the bed is deep. Low and flowering in front, taller and greener behind. Hanging plants come in curtains with open stretches between them."""
    a = np.degrees(np.arctan2(P[:, 1], P[:, 0])); fl = drift(z, a) + np.array([random.gauss(0, .22) for _ in a]); cu = smooth((np.sin(np.radians(3 * a) + z * .55) + .8 * np.sin(np.radians(7 * a) - z * .31 + 1.3) + .15) / .9); side = np.sin(np.radians(1.5 * a) + z * .09) > 0
    for i in range(len(P)):
        if lo[i] > .3: continue
        rot = atan2(-N[i, 0], N[i, 1]); f1, f2, fv = kinds[int(side[i])]
        for q, (d, pr) in enumerate(((.36, .88), (.82, .56), (1.30, .74), (1.85, .68), (2.40, .62), (2.95, .56), (3.55, .50), (4.15, .44))):
            if (q > 1 and d > wd[i] - .22) or random.random() > pr * dens: continue
            j = P[i] - N[i] * (d + random.uniform(-.10, .10)) + np.array([-N[i, 1], N[i, 0]]) * random.uniform(-.27, .27); x = random.random()
            fr = fl[i] > .30      # more of the beds flower, because the shorter lobes hold fewer shrubs
            if q < 2: kd = (f1 if x < .72 else f2 if x < .90 else 'bush') if fr else ('bush' if x < .36 else 'fern' if x < .58 else 'broad' if x < .74 else 'grass' if x < .88 else f2)
            else: kd = (f1 if x < .52 else f2 if x < .66 else 'broad' if x < .82 else 'bush') if fr else ('bush' if x < .30 else 'fern' if x < .54 else 'broad' if x < .82 else 'grass' if x < .88 else f2)
            Sx.add(kd, (j[0], j[1], z + h - .05), random.uniform(.50, .84) * (1.05 if q == 0 else .9) if q < 2 else random.uniform(.66, 1.05))
        x = random.random(); near_gate = z <= 34 and abs(dd(a[i], PORT)) < 14
        if near_gate or (clear is not None and clear(a[i])): continue
        p = (*(P[i] - N[i] * .02 + np.array([-N[i, 1], N[i, 0]]) * random.uniform(-.3, .3)), z + h + .06); v = (.02 + .62 * cu[i]**1.7) * dens; sc = random.uniform(.36, .62 + .46 * cu[i]) * random.choice((1, .85, .7, 1.15))      # dense curtains with a ragged lower edge, and long stretches without any
        if x < v: Sx.add(fv if fl[i] > -.25 else 'vine', p, sc, rot)      # half of the hanging plants flower
TS = dict(tree_orange=.62, tree_olive=.45, tree_jaca=.30)      # at most 3 m high: the next gallery is 3.45 m above the floor
for z in FL:
    Pd, cl = gallery(z); P, N = run(Pd, cl, z); Kd, _ = gallery(z, inner, 1.12); K, NK = run(Kd, cl, z); deg_ = lambda P: np.degrees(np.arctan2(P[:, 1], P[:, 0])); a, b = deg_(P), deg_(K); r1 = RW(z); full = ro(z) - .12; land = lambda a: np.maximum(*[win(dd(a, RB[z] + o) * ri(z) * pi / 180, 2.2, 2.9) for o in (2.4, 74.95)]) if z in RB else np.zeros(len(a)); lo, lk = land(a), land(b)      # lo: where a bridge crosses the planter
    t = np.roll(Kd, -1, 0) - np.roll(Kd, 1, 0) if cl else np.gradient(Kd, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; Kv = Kd + np.stack([-t[:, 1], t[:, 0]], 1) * .19; A_ = P - N * .28; B_ = nearest(A_, Kv); w_ = np.linalg.norm(B_ - A_, axis=1)
    band(mi, P, N, z, NOSE, NW, cl, lo); band(mi, P, N, z, RIM, EW, cl, lo); mi.grid(np.stack([np.c_[A_ + (B_ - A_) * q, z + (.36 + .10 * sin(pi * q) * (1 + .5 * w_)) * (1 - lo)] for q in (0, .3, .7, 1)], 1), SO, cu=cl); band(mi, K, NK, z, KERB, EW, cl, lk); band(mi, K, NK, z, [(-.035, .014), (-.095, .014)], LT, cl, 0, False)
    plate(mi, K, r1, z, TK, cl, k_=ri(z)); plate(mi, P - N * 1.31, r1, z - .55, CE, cl, 1, ri(z))
    q = K + NK * .095; mi.tube(np.c_[q, z + 1.02 * (1 - lk)], .024, BZ, 4, closed=cl, cap=False); v_ = (np.abs(dd(b, 311)) < 116) | (z > 120); posts(mi, q[v_ & (lk < .3)][::4], z, .45, 1.02, .013, BZ)
    c0, h = hole(z) or (0, 0); b = np.linspace(c0 + h * .97, c0 + 360 - h * .97, 97); B_ = pol(full, b); mi.grid(np.stack([np.c_[B_, np.full(97, z + h_)] for h_ in (-.56, .14)], 1), EW, smooth=False)      # slab edge behind the glass
    if z <= 122:
        h = h and h + 3.2; nb = round(2 * pi * r1 / 3.6 * (1 - h / 180)); b = radians(c0 + h) + np.linspace(0, 2 * pi - 2 * radians(h), nb * 3 + 1); u = -np.linspace(0, 1, nb * 3 + 1) * nb * 3.6
        for r_, mt, s_ in ((r1, RM, 1), (r1 + .14, BK, -1)): q = pol(r_, np.degrees(b)); mi.grid(np.stack([np.c_[q, 0 * b + z], np.c_[q, 0 * b + z + 3.45]], 1), mt, uv=np.stack([np.c_[u * s_, 0 * b], np.c_[u * s_, 0 * b + 3.45]], 1), smooth=False)
        q = pol(r1 - .10, np.degrees(b[:-1:3])); posts(mi, q, z, 0, 3.45, .06, TK); q = pol(r1 + .14, np.degrees(b)); plate(mi, q, full, z, TK, False, k_=r1); plate(mi, q, full, z - .55, CE, False, 1, r1)
        for i in range(0, 96, 6):
            if h and abs(dd(ang[i] + z * 1.7, c0)) < h: continue
            t0 = radians(ang[i] + z * 1.7); L_ = full - r1 - .9; d = np.array([cos(t0), sin(t0)]); mi.box((*(d * (r1 + .14 + L_ / 2)), z + 1.72), (L_, .16, 3.42), BK if i % 12 else EW, (0, 0, t0))
    else:
        for b in np.arange(15, 375, 30):
            if not eye(z) or abs(dd(b, OPEN)) > eye(z) + 7: q = pol(r1 - 1.3, b); mi.revolve([(.13, z), (.13, z + 3.2), (.34, z + 3.45)], EW, (*q, 0), 10)
    Q, NQ = run(Pd, cl, z, False); plant_edge(Q, NQ, z, fam(z), land(deg_(Q)), np.linalg.norm(nearest(Q, Kv) - Q, axis=1), dens=.62 if 130 < z < 137 else 1.0, clear=(lambda b: abs(dd(b, 177)) < 30) if 120 < z < 137 else None)
    for i, c0 in enumerate(lobe_at(z)):
        if abs(dd(c0, 311)) > 112 or (z == 18 and abs(dd(c0, PORT)) < 27) or (118 < z and abs(dd(c0, 177)) < 66) or (z in RB and abs(dd(c0, RB[z] + 38.7)) < 58) or z > 126: continue
        e_ = float(edge(z, np.array(c0))); t0 = radians(c0); add = lambda kd, o, u, k_: (lambda c: (lambda e, i_: Sx.add(kd, (*pol(e + .25 + (i_ - e - .25) * u, c), z + .42), TS[kd] * k_ * random.uniform(.86, 1.0)))(float(edge(z, np.array(c))), float(inner(z, np.array(c)))))(c0 + degrees(o / e_))
        if GDN[nf(z), i]:      # a garden: one tall tree and one or two small ones beside it
            add(random.choice(('tree_orange', 'tree_orange', 'tree_olive', 'tree_jaca')), random.uniform(-.4, .4), .55, 1.0)
            if z < 120: [add(random.choice(('tree_orange', 'tree_olive')), sg * random.uniform(1.8, 2.5), .55, .72) for sg in (-1, 1) if random.random() < .62]
        else:      # a deck: seats in the middle, where it is deepest, and a tree in a round pot on each side. People stand at ri + .75, the chairs end before that
            if z < 120: furn(random.choice(('seat', 'seat2', 'seat3', 'cafe')), (*pol(e_ + 1.80, c0), z + .01), t0 + pi + random.uniform(-.2, .2))
            for sg in (-1, 1) if z < 120 else (0,): o = sg * 2.1 / e_; p = pol(float(edge(z, np.array(c0 + degrees(o)))) + 1.80, c0 + degrees(o)); furn('pot', (*p, z), 0); kd = random.choice(('tree_orange', 'tree_orange', 'tree_olive', 'tree_jaca')); Sx.add(kd, (*p, z + .40), TS[kd] * .95 * random.uniform(.86, 1.0))
    for b in np.arange(random.uniform(0, 11), 360, 12):      # along the rooms: benches and plants in pots
        if abs(dd(b, 311)) > 116 or z > 122 or (z == 18 and abs(dd(b, PORT)) < 24): continue
        p = pol(r1 - .62, b + random.uniform(-3, 3)); f = random.random()
        if f < .36: furn('bench', (*p, z + .01), atan2(p[1], p[0]) + pi)
        elif f < .80: furn('pot', (*p, z), 0, .82); Sx.add(random.choice(('broad', 'fern', 'bush')), (*p, z + .34), random.uniform(.8, 1.1))
mi.make('joint_atrium', C)
# ---------------------------------------------------------------- sky terrace: planted front that hangs over the arch, loungers, trees in pots
mt = Mesh(); a = np.linspace(OPEN - 46.5, OPEN + 46.5, 400); P, N = run(pol(17.1 + .55 * np.cos(np.radians(dd(a, OPEN) * 11.6)), a[::-1]), False, 134); a = np.degrees(np.arctan2(P[:, 1], P[:, 0])); kerb = [(-1.75, 0), (-1.75, .42), (-1.68, .48), (-1.56, .48), (-1.50, .42), (-1.50, .30)]      # the points run the other way round, so the normals look outward
band(mt, P, N, 134, [(-1.32, -.75), (-.62, -.72), (-.26, -.52), (-.07, -.22), (0, .08), (0, .27)], NW, False); band(mt, P, N, 134, [(-.01, .26), (.04, .275), (.05, .31), (.05, .47), (.025, .525), (-.02, .54), (-.12, .54), (-.16, .51), (-.16, .30)], EW, False); band(mt, P, N, 134, [(-.16, .38), (-.85, .50), (-1.50, .38)], SO, False); band(mt, P, N, 134, kerb, EW, False); band(mt, P, N, 134, [(-1.80, .014), (-1.88, .014)], LT, False, 0, False)
q = P - N * 1.74; mt.grid(np.stack([np.c_[q, np.full(len(q), 134.004)], np.c_[pol(ro(134) - .2, a), np.full(len(q), 134.004)]], 1), TK, uv=np.stack([np.c_[np.radians(a) * 13, 0 * a + 6], np.c_[np.radians(a) * 13, 0 * a + 6.6]], 1)); mt.grid(np.stack([np.c_[P - N * 1.32, np.full(len(q), 133.25)], np.c_[pol(ro(133) - .1, a), np.full(len(q), 132.9)]], 1), EW)
P, N = run(pol(17.1 + .55 * np.cos(np.radians(dd((q := np.linspace(OPEN + 46.5, OPEN - 46.5, 400)), OPEN) * 11.6)), q), False, 134, False); a = np.degrees(np.arctan2(P[:, 1], P[:, 0]))
for i in range(len(P)):
    fl = drift(134, a[i] * 1.4) + random.gauss(0, .3); rot = atan2(-N[i, 0], N[i, 1])
    for d in (-.42, -.95, -1.30):
        if random.random() < .80: j = P[i] + N[i] * (d + random.uniform(-.1, .1)); x = random.random(); Sx.add(('bush_magenta' if x < .60 else 'bush_coral' if x < .74 else 'bush_white' if x < .9 else 'bush') if fl > -.1 else ('bush_white' if x < .24 else 'bush' if x < .5 else 'fern' if x < .74 else 'grass'), (*j, 134.36), random.uniform(.48, .82))
    x = random.random(); p = (*(P[i] - N[i] * .02), 134.52)
    if x < (.46 if fl > -.1 else .10): Sx.add('vinem', p, random.uniform(.6, 1.25), rot)
    elif x > .84: Sx.add('vine', p, random.uniform(.6, 1.15), rot)
for o, kd in ((-41, 'pot'), (-33, 'bed'), (-22, 'bed'), (-14, 'seat'), (13, 'seat2'), (21, 'bed'), (25, 'shade'), (32, 'bed'), (40, 'pot')):
    p = pol(12.15 if kd != 'pot' else 12.6, OPEN + o); furn(kd, (*p, 134.01), radians(OPEN + o))
    if kd == 'pot': Sx.add('tree_olive', (*p, 134.4), .52)
mt.make('sky_terrace', C)
# ---------------------------------------------------------------- bridges, lift rails, strands of lamps
mb = Mesh(); LIFT = (6.4, 5.2); WX, WY = 0.0, 6.6      # the water falls on the side away from the camera
for z, a in RB.items():
    r = ri(z) + .05; t = radians(a); p0, p1 = np.array([r * cos(t), r * sin(t), z]), np.array([r * cos(t + 1.35), r * sin(t + 1.35), z]); p = bez(p0, (p0 + p1) / 2 + (0, 0, 1.3), p1, n=26); d = np.array([-(p1 - p0)[1], (p1 - p0)[0], 0]); d /= np.linalg.norm(d); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; w = np.linspace(0, pi, 26); th = .22 + .42 * np.sin(w)
    row = lambda x, h: p + d * x + np.outer(np.broadcast_to(h, 26), (0, 0, 1)); mb.grid(np.stack([row(1.22, .03), row(1.22, .12), row(1.32, .12), row(1.38, -.04), row(1.10, -.10 - th * .55), row(.40, -.12 - th), row(-.40, -.12 - th), row(-1.10, -.10 - th * .55), row(-1.38, -.04), row(-1.32, .12), row(-1.22, .12), row(-1.22, .03)], 1), EW)
    mb.grid(np.stack([row(-1.22, .03), row(1.22, .03)], 1), TK, uv=np.stack([np.c_[l, 0 * l + 6], np.c_[l, 0 * l + 8.44]], 1), smooth=False)
    for sg in (-1, 1): mb.tube(row(sg * 1.27, 1.10), .026, BZ, 5); mb.grid(np.stack([row(sg * 1.27, .12), row(sg * 1.27, 1.02)], 1), CG, smooth=False); mb.grid(np.stack([row(sg * 1.19, .045), row(sg * 1.12, .045)], 1), LT, smooth=False); q = row(sg * 1.27, 0)[2:-2:3]; [mb.tube([v, v + (0, 0, 1.1)], .016, BZ, 4) for v in q]
for dx, dy in ((2.5, 0), (-2.5, 0), (0, 2.5)): mb.tube([(LIFT[0] + dx, LIFT[1] + dy, 2), (LIFT[0] * .55 + dx, LIFT[1] * .55 + dy, 160)], .055, SS, 8)
for dx, dy in ((.25, .1), (-.25, .1)): mb.tube([(LIFT[0] + dx, LIFT[1] + dy, 2), (LIFT[0] * .55 + dx, LIFT[1] * .55 + dy, 160)], .012, SS, 4)
for i in range(26):
    a = i * 2.4; r = 4.5 + (i % 5) * 1.5; z1 = 158; z0 = 26 + (i * 37 % 90); x, y = r * cos(a), r * sin(a)
    if x < 1.5 and abs(y) < 9 or hypot(x - WX, y - WY) < 3.2 or hypot(x * .5 - WX, y * .5 - WY) < 2.6: continue
    mb.tube([(x, y, z0), (x * .5, y * .5, z1)], .009, BZ, 3); q = z0
    while q < z1 - 6: f = (q - z0) / (z1 - z0); mb.ball((x * (1 - .5 * f), y * (1 - .5 * f), q), random.choice((.075, .09, .12)), GB, 12); q += random.choice((3.2, 4.6, 6.4, 8.5))
mb.make('atrium_parts', C)
# ---------------------------------------------------------------- the column of falling water, from a bowl under the roof to the pool in the garden
def fall_(t):
    """Water that breaks up while it falls. The pattern moves with the real falling time: free fall for 13 m, then 16 m/s. So it hangs together at the top and flies past in torn packets lower down."""
    u, v, _ = t.uv().xyz(); tm = t.time(); q = v.max(.01); tf = t.fmix(v > 13, (q * .2039).sqrt(), (v - 13) / 16 + 1.628); x = tm - tf; near = dist(t).step(8, 38, 1, 0); f = t.nor().dot(t.inc()).abs()
    a = t.noise(t.vec(u * 1.5, x * 5.0, 0), 1, 3, .6); b = t.noise(t.vec(u * 7, x * 10, 4), 1, 3, .6); c = t.noise(t.vec(u * 27, x * 22, 8), 1, 2, .6); br = v.step(2, 60); k_ = a * .42 + b * .38 + t.fmix(near, .5, c) * .20
    cv = k_.step(br * .05 + .43, br * .05 + .63) * f.step(.02, .60) * (v > .02) * .66; sh = t.mixs(.45, t.node('BsdfDiffuse', Color=(.86, .92, .96)), t.node('BsdfTranslucent', Color=(.90, .95, 1))); return t.add(sh, t.emit((.72, .86, 1), .10)), cv, None
def pool_(t):
    """Shallow water over dark green tiles, with rings that run away from the falling water and white foam round its foot."""
    P = t.pos(); tm = t.time(); r = P.vsub((WX, WY, 0)).vmul((1, 1, 0)).length(); n = t.noise(P, 1.6, 3, .6, w=tm * .9); a = t.noise(P, 5.5, 3, .6, w=tm * 2.2); ring = ((r * 6 - tm * 9 + n * 5).sin() * (r * -.45).exp() * .8); foam = (t.noise(P.vadd(t.vec(0, 0, tm * 1.4)), 2.6, 5, .7) * 1.25 + (r * -.62).exp() * 1.7 - .55).step(.34, .62)
    nr = t.bump(ring + n * .7 + a * .45, .05, .8); fr = t.node('Fresnel', IOR=1.33, Normal=nr); tile = t.mix(n, (.012, .075, .075), (.035, .170, .150)); return t.mixs(foam, t.mixs((fr + .06).min(1), t.node('BsdfDiffuse', Color=tile), t.node('BsdfGlossy', Color=(1, 1, 1), Roughness=.03, Normal=nr)), t.pbr((.86, .90, .92), .6))
CO, PW = material('Column', fall_), material('PoolWater', pool_); WT = 150.0; v = np.r_[0, np.linspace(.3, 1, 46)**1.5 * (WT - 3.4)][:, None]; mw = Mesh()
for r0, r1, k_ in ((.38, .80, 0), (.72, 1.45, 9)): a = np.linspace(0, 2 * pi, 29)[None]; r = r0 * (1 - .28 * np.exp(-v / 5)) + (r1 - r0) * (v / 147)**1.3; mw.grid(np.stack([WX + np.cos(a) * r, WY + np.sin(a) * r, WT - v * np.ones_like(a)], -1), CO, uv=np.stack([np.broadcast_to(a * (r0 + r1) * .5 + k_, (len(v), 29)), np.broadcast_to(v, (len(v), 29))], -1))
mw.revolve([(0, WT + .75), (1.75, WT + .9), (1.9, WT + .62), (1.7, WT + .1), (1.25, WT - .22), (.7, WT - .2), (0, WT - .05)], EW, (WX, WY, 0), n=40); mw.revolve([(1.30, WT - .24), (1.66, WT + .02)], LT, (WX, WY, 0), n=40); [mw.tube([(WX + 1.8 * cos(a), WY + 1.8 * sin(a), WT + .8), (WX + 2.6 * cos(a), WY * .8 + 2.6 * sin(a), 159.6)], .035, SS, 5) for a in np.arange(6) * pi / 3]
mw.revolve([(5.55, 2.6), (5.55, 3.62), (5.48, 3.72), (4.98, 3.72), (4.90, 3.62), (4.86, 3.30)], EW, (WX, WY, 0), n=72); mw.revolve([(4.90, 3.46), (0, 3.46)], PW, (WX, WY, 0), n=72); mw.revolve([(5.60, 3.16), (5.68, 3.16)], LT, (WX, WY, 0), n=72); mw.make('column', C)
# ---------------------------------------------------------------- the floor of the garden hall: a flower laid in stone, beds shaped like its petals, two channels of water toward the gate
NP = 12; DP = 360 / NP
def inlay_(t):
    """Polished stone with a flower of twelve petals, two more rings of petals round it, and thin brass lines. The lines keep a minimum width in the distance, so they do not flicker."""
    P = t.pos(); x, y, _ = P.xyz(); r = P.vmul((1, 1, 0)).length(); d = dist(t); th = (y._m('ARCTAN2', x) * (180 / pi) - PORT + 720) / DP; w = (d * .00055).max(.030); near = d.step(16, 50, 1, 0)
    def leaf(off, r0, r1, wd): q = ((r - r0) / (r1 - r0)).clamp(); h = (q ** .85 * pi).sin().max(0) ** .8 * wd; e = ((th + off + .5).frac() - .5).abs(); return (e < h) * (r > r0) * (r < r1), ((e - h).abs() * r * radians(DP)) - w
    i1, l1 = leaf(0, 6.8, 15.2, .43); i2, l2 = leaf(.5, 12.4, 22.6, .44); i3, l3 = leaf(0, 22.9, 31.4, .37); arc = ((r / 1.35).frac() - .5).abs() * -1.35 + .675; rad_ = (((th * 4).frac() - .5).abs() * -1 + .5) * r * radians(DP / 4); jo = arc.min(rad_).step(.004, .016); sl = t.white(t.vec((r / 1.35).floor(), (th * 4).floor(), 2)); n = t.noise(P, .5, 4, .62); vein = (t.noise(P, .9, 4, .7, 1.6) - .5).abs().step(0, .035, 1, 0)
    c = t.mix(i2.max(i3), t.mix((r > 22.4) * 1.0, (.50, .43, .345), (.44, .335, .255)), (.665, .615, .535)); c = t.mix(i1 * (1 - i2), c, (.300, .215, .150)); c = t.mix((r < 6.6) * 1.0, c, (.585, .53, .445)); c = c.scale(((sl - .5) * .16 + (n - .5) * .34 + 1) * (1 - (1 - jo) * near * .45)); c = t.mix(vein * .22, c, (.80, .74, .64)); br = l1.min(l2).min(l3).min((r - 6.6).abs() - w * 1.6).min(((r - 22.4).abs() - w * 1.6)); bm = br.step(0, w * .7, 1, 0)
    return t.pbr(t.mix(bm, c, (.78, .55, .27)), t.fmix(bm, n * .16 + .10, .26), bm * .9, spec=.5)
IN = material('Inlay', calm(inlay_, (.59, .52, .44))); mg = Mesh(); PS = 16.2
def ringf(r0, r1, a0, a1, z, mat, n_=96): a = np.linspace(a0, a1, n_); mg.grid(np.stack([np.c_[pol(r_, a), np.full(n_, z)] for r_ in (r0, r1)], 1), mat, smooth=False)
ringf(6.6, 22.4, PORT + PS, PORT + 360 - PS, 3.14, IN); ringf(0.01, 6.6, 0, 360, 2.616, IN); ringf(6.6, 22.4, PORT - PS, PORT + PS, 2.616, IN, 12); ringf(22.4, 31.6, 0, 360, 2.616, IN)
def loop(P, z, pr, mat, smooth=True):      # a strip round a closed outline (counter-clockwise). First number: distance outward
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; N = np.stack([t[:, 1], -t[:, 0]], 1); mg.grid(np.stack([np.c_[P + N * d, np.full(len(P), z + h)] for d, h in pr], 1), mat, cu=True, smooth=smooth)
a = np.linspace(PORT + PS, PORT + 360 - PS, 200); P = np.concatenate([pol(22.4, a), pol(np.linspace(22.4, 6.6, 26)[1:-1], a[-1]), pol(6.6, a[::-1]), pol(np.linspace(6.6, 22.4, 26)[1:-1], a[0])]); loop(P, 2.6, [(0, 0), (0, .44), (.0, .53), (-.05, .58), (-.30, .58), (-.34, .54)], EW); loop(P, 2.6, [(.06, .03), (.13, .03)], LT, False)      # the edge of the garden floor, half a metre above the way in
def bed(a0, r0, r1, hw, kind, z=3.14, tree=None, dens=1.0):
    u = np.linspace(0, 1, 26); w = hw * np.sin(np.clip(u**.85 * pi, 0, pi)).clip(0)**.8; r = r0 + (r1 - r0) * u; P = np.concatenate([pol(r, a0 - w), pol(r[1:-1][::-1], (a0 + w)[1:-1][::-1])]); P, = even(np.concatenate([P, P[:1]]), .42); P = P[:-1]; c = P.mean(0); loop(P, z, [(.0, 0), (.0, .34), (-.05, .40), (-.24, .40), (-.29, .35), (-.29, .22)], EW); loop(P, z, [(.05, .012), (.12, .012)], LT, False)
    mg.ngon(np.c_[c + (P - c) * .97, np.full(len(P), z + (.26 if kind == 'water' else .30))], PW2 if kind == 'water' else SO)
    if kind == 'water': return
    ar = (r1 - r0) * hw * 2 * pi / 180 * (r0 + r1) / 2 * .60; F1, F2 = kind
    for _ in range(int(ar * 2.3 * dens)):
        uu = random.uniform(.06, .94); q = random.uniform(-1, 1); ww = float(I(uu, u, w)); e = max(abs(q), abs(uu - .5) * 1.5); p = pol(r0 + (r1 - r0) * uu, a0 + q * max(0, ww - 22 / (r0 + (r1 - r0) * uu))); x = random.random()
        Sx.add(F2 if e > .74 else F1 if x < .74 else random.choice(('bush', 'fern', 'grass')), (*p, z + .26), random.uniform(.48, .78))
    if tree: p = pol(r0 + (r1 - r0) * .56, a0); Sx.add(tree, (*p, z + .2), {'tree_jaca': .52, 'tree_orange': .95, 'palm': .62, 'tree_olive': .75, 'tree_green': .42}[tree] * random.uniform(.92, 1.08))
PW2 = material('Mirror', lambda t: (lambda nr: t.mixs((t.node('Fresnel', IOR=1.33, Normal=nr) * 1.2 + .05).min(1), t.node('BsdfDiffuse', Color=(.010, .055, .055)), t.node('BsdfGlossy', Color=(1, 1, 1), Roughness=.015, Normal=nr)))(t.bump(t.noise(t.pos(), 2.2, 3, .6, w=t.time() * .7), .03, .35)))
for j, kd in ((1, 'water'), (2, ('bush_magenta', 'bush_white')), (3, 'water'), (4, ('bush_coral', 'bush_white')), (9, 'water'), (10, ('bush_magenta', 'bush_white')), (11, 'water')): bed(PORT + DP * j, 7.6, 14.6, 11.6, kd)
for j, (kd, tr) in enumerate(((('bush_purple', 'bush_white'), 'tree_jaca'), (('bush_coral', 'bush'), 'palm'), (('bush_magenta', 'bush_white'), 'tree_orange'), (('bush', 'fern'), 'tree_jaca'), (('bush', 'fern'), 'palm'), (('bush', 'fern'), 'tree_orange'), (('bush', 'bush_white'), 'tree_jaca'), (('bush', 'fern'), 'palm'), (('bush_magenta', 'bush_white'), 'tree_orange'), (('bush_purple', 'bush_white'), 'tree_jaca'))): bed(PORT + DP * (j + 1.5), 13.4, 21.4, 11.6, kd, tree=tr, dens=1 if j in (0, 1, 2, 8, 9) else .5)
for sg in (-1, 1):
    bed(PORT + sg * 22.6, 15.6, 21.6, 3.9, ('lavender', 'bush_white')); bed(PORT + sg * 33, 24.8, 31.2, 9.5, ('bush_coral', 'bush_white'), 2.616, 'palm'); bed(PORT + sg * 57, 24.8, 31.0, 9.5, ('bush_purple', 'bush_white'), 2.616, 'tree_orange')
    a = PORT + sg * 14.3; q0, q1 = pol(7.6, a), pol(31.4, a); d = (q1 - q0) / np.linalg.norm(q1 - q0); s_ = np.array([-d[1], d[0]]); P = np.array([q0 - s_ * .36, q1 - s_ * .36, q1 + s_ * .36, q0 + s_ * .36]); P, = even(np.concatenate([P, P[:1]]), .8); P = P[:-1]; loop(P, 2.616, [(.16, 0), (.15, .07), (.02, .08), (0, .06), (0, .02)], EW); mg.ngon(np.c_[P, np.full(len(P), 2.655)], PW2); loop(P, 2.616, [(.20, .012), (.26, .012)], LT, False)
for j in range(14):      # slender columns that open like flowers under the lowest gallery
    p = pol(23.6, PORT + 21.5 + j * (317 / 13)); mg.revolve([(.62, 2.6), (.60, 2.78), (.36, 3.2), (.27, 6), (.25, 11), (.32, 14), (.62, 15.9), (1.35, 17.1), (2.0, 17.44)], EW, (*p, 0), 20); mg.revolve([(.66, 2.66), (.74, 2.66)], LT, (*p, 0), 20)
mg.make('garden_hall', C)
Sx.flush(C, PL, 'atrium')
# flowers at the way out: curtains at both ends of the lowest gallery, magenta on the left and violet on the right as one leaves, and a climbing garland round the arch
Sg, gr = A.Site(), random.Random(21); Q, NQ = run(gallery(18)[0], False, 18, False)
for p_, n_, b, q in zip(Q, NQ, dd(np.degrees(np.arctan2(Q[:, 1], Q[:, 0])), PORT), np.hypot(Q[:, 0], Q[:, 1])):
    w = float(smooth((38 - abs(b)) / 14) * smooth((31.5 - q) / 3))
    for _ in range(2):
        if abs(b) > 17 and gr.random() < .72 * w: x = gr.random(); Sg.add(('vinem' if x < .50 else 'vineb' if x < .74 else 'vine') if b > 0 else ('vinep' if x < .52 else 'vineb' if x < .70 else 'vinem' if x < .78 else 'vine'), (*(p_ + n_ * gr.uniform(-.06, .10) + np.array([-n_[1], n_[0]]) * gr.uniform(-.4, .4)), 18.48), gr.uniform(.40, .66) + .75 * w * gr.random()**2, atan2(-n_[0], n_[1]))
zs = np.r_[2.6, 4 + 15.4 * np.sin(np.linspace(0, pi / 2, 30))]; p, u_ = even((e := onwall(gate, PORT, zs, .1))[0], .8, e[1]); g_, u_ = even(aside(p, u_, -.95) - u_ * 1.02, .42, u_)
for i, (p_, n_) in enumerate(zip(g_, u_)):      # it climbs on the left, runs over the top and thins out on the right
    u = i / (len(g_) - 1); w = float(smooth((u - .37) / .10)); x = gr.random() + .22 * sin(u * 23)
    if gr.random() < .92 * w: Sg.add('vinem' if x < .50 else 'vineb' if x < .76 else 'vine', tuple(p_ - n_ * gr.uniform(-.05, .12) + (gr.uniform(-.2, .2), gr.uniform(-.2, .2), gr.uniform(-.1, .5))), gr.uniform(.34, .60) * (.45 + .55 * w), atan2(n_[0], -n_[1]))
    if gr.random() < .34 * w: Sg.add('bush_magenta' if x < .62 else 'bush', tuple(p_ + (0, 0, gr.uniform(-.1, .25))), gr.uniform(.30, .50))      # small tufts hide the straight upper ends
p_ = g_[-1]; furn('pot', (p_[0], p_[1], 2.62), 0, 1.5); [Sg.add(q, (p_[0] + dx, p_[1] + dy, 3.22), k_) for q, dx, dy, k_ in (('bush_magenta', 0, 0, .95), ('bush', .25, .2, .8), ('fern', -.25, -.15, .8))]      # the climber grows out of a planter
Sg.flush(C, PL, 'gate')
for kd, a in Fp.items(): a = np.array(a); scatter('furn_' + kd, a[:, :3], FU[kd], a[:, 3], a[:, 4], col=C)
# ---------------------------------------------------------------- light inside. Mirrors in the crown send the sun down the shaft at a slant. It crosses the view of the camera, so every lobe gets a lit side, a dark side and a shadow on the gallery below
EL = radians(37); ce, se = cos(EL), sin(EL); AIM = [float(q) for q in os.environ.get('AIM', '-58,-24,8').split(',')]; aim = lambda z: float(I(z, [20, 60, 118], AIM))      # the direction it goes, in degrees. It turns with the camera
def beam_(su):
    """Pattern of the sunlight: slots between the floors, wide patches where something stands in the way, and small soft spots from leaves."""
    def f(t):
        P = t.pos(); h = P.dot((su[0], su[1], 0)); y = P.dot((-su[1], su[0], 0)); z = P.xyz()[2]; w = z * ce + h * se; slot = (((w + (y * y) * .022) / 3.45).frac() - .5).abs(); big = t.noise(t.vec(w * .075, y * .11, 3), 1, 2, .5).step(.38, .52); lf = t.noise(t.vec(w * .9, y * .9, 7), 1, 3, .6).step(.34, .58, .30, 1); f_ = slot.step(.42, .30) * big * lf * .8
        return t.emit((1, 1, 1), f_)
    return f
E0 = lambda z: float(edge(z, np.array(aim(z) + 180.)))
def rect(name, c, wd, ht, power, tilt, head, build=None, spread=180., col=(1, 1, 1)):
    lg = D.lights.new(name, 'AREA'); lg.shape = 'RECTANGLE'; lg.size, lg.size_y = wd, ht; lg.energy = power; lg.color = col; lg.spread = radians(spread); q = put(name, lg, C, tuple(c), (tilt, 0, head)); q.visible_camera = q.visible_glossy = q.visible_transmission = q.visible_volume_scatter = False
    if build: lg.use_nodes = True; nt = lg.node_tree; nt.nodes.clear(); t = T(nt); link(nt, build(t), t.n('OutputLight').inputs[0])
    return q
wof = lambda z: z * ce - E0(z) * se; Z0, Z1 = 3.6, 134.0; NB = 8; Hb = (wof(Z1) - wof(Z0)) / NB; zz = np.linspace(2, 140, 700); ww = np.array([wof(q) for q in zz]); PW_ = float(os.environ.get('BEAM', '20'))
for i in range(NB):      # each sheet of light stands across the beam, just inside the near side of the shaft. Together they fill it without a gap. The middle floors get less, so the eye finds the bright garden at the bottom
    z = float(I(wof(Z0) + Hb * i, ww, zz)); su = pol(1, aim(z + Hb * .4)); c = np.array([*(su * (-E0(z) + .4 + Hb / 2 * se)), z + Hb / 2 * ce]); w_ = 2 * E0(z) + 1; q = rect(f'Beam{i}', c, w_, Hb * 1.04, PW_ * float(I(i, [0, 1.5, 4, 7], [1.22, 1.0, .82, 1.12])) * w_ * Hb, pi / 2 - EL, atan2(-su[0], su[1]), beam_(su), 1.6, (1, .93, .81)); q.data.cycles.use_multiple_importance_sampling = False
    look.curves(q, 'hide_render', np.array([0., 258, 259, 414, 415]), np.array([1., 1, 0, 0, 1])[:, None]); look.curves(q.data, 'energy', np.array([0., 259, 282, 960]), q.data.energy * np.array([0., 0, 1, 1])[:, None])      # they cost nothing while the shaft is out of sight, and grow slowly, so nothing jumps
FL_ = float(os.environ.get('FILLIN', '.6'))
for i, (x, y, z_, r, pw) in enumerate(((0, 0, 157, 11, 9000), (-6, 6, 92, 10, 5200), (-9, 7, 44, 14, 6000))):      # weak cool light of the sky from above
    lg = D.lights.new(f'Daylight{i}', 'AREA'); lg.shape = 'DISK'; lg.size = r; lg.color = (.68, .84, 1); lg.energy = pw * FL_; q_ = put(f'Daylight{i}', lg, C, (x, y, z_)); q_.visible_camera = q_.visible_glossy = False
# the air in the shaft: five thin layers that only the camera sees. Each one adds a little light, so a floor looks paler the deeper it lies, and the eye reads the height. A layer close to the camera is clear
HZ = float(os.environ.get('HAZE', '1.2'))
if HZ:
    AI = material('ShaftAir', lambda t: t.mixs(dist(t).step(8, 36) * .035 * HZ, t.node('BsdfTransparent', Color=(1, 1, 1)), t.emit((.84, .94, 1), .26)), fog=False); mh = Mesh(); a = np.linspace(0, 360, 241)
    for z in (26, 46, 66, 86, 106): e_ = edge(z, a) - .02; mh.grid(np.stack([np.c_[pol(e_ * q, a), 0 * a + z + .32] for q in (0, .5, 1)], 1), AI, smooth=False)
    o = mh.make('shaft_mist', C); o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = False
# the hanging tower, made at its final place and lowered by 14 m during the first 1.5 s
hang = put('Hang', None, C); hc = hidden('hang_joint'); ZT = 342.0
hp = lambda z: float(I(z, [L.JOINT_Z + .6, 218, 236, 262, 300, 330, ZT], [1.5, 5.0, 9.6, 14.2, 16.6, 15.4, 13.6]))
hm, hs, hr = Mesh(), A.Site(), random.Random(9); hb = A.Body(hp, 218, ZT, n=72, notch=((320, 12, .66), (280, 12, .66)))      # glass body, two recessed gardens in front of warm walls, four long shells
def hanggreen(z):
    """Planting of a recessed garden: flowers in bands along the rim, hanging plants over it, taller shrubs behind, slender palms and small orange trees with air between them."""
    band_ = lambda a: sin(2 * a + z) + .6 * sin(5 * a - z * .3)
    def row(n, d, kinds, s0, s1, up=0.):
        for i in range(n): a = (i + hr.uniform(-.4, .4)) * 2 * pi / n; hs.add(hr.choice(kinds(band_(a))), tuple(hb.at(a, z, -d - hr.uniform(-.3, .3)) + (0, 0, up)), hr.uniform(s0, s1))
    row(112, .62, lambda b: ('bush_magenta', 'bush_magenta', 'bush_coral', 'bush_white') if b > .1 else ('bush_white', 'bush', 'bush', 'lavender'), .95, 1.45); row(56, 1.9, lambda b: ('bush', 'bush', 'bush_white', 'bush_coral'), 1.0, 1.6); row(9, 2.7, lambda b: ('palm',), .50, .64); row(8, 2.3, lambda b: ('tree_orange',), .85, 1.1)
    for i in range(78): a = (i + hr.uniform(-.4, .4)) * 2 * pi / 78; p = hb.at(a, z, .12); d = hb.at(a, z, 1.0) - p; hs.add('vine_flower' if band_(a) > -.1 else 'vine', tuple(p + (0, 0, .35)), hr.uniform(.8, 1.2 + .5 * sin(7 * a)**2), atan2(d[1], d[0]) - pi / 2)
z = 218.0
for a_, c_, q_ in A.skin(hm, dict(k, hs=HS, mt=CH), hb, 'hs') + [(ZT, ZT, 0)]:
    zz = np.linspace(z, a_, max(2, round((a_ - z) / 6))); A.fins(hm, np.array([hb.out(q) for q in zz]), zz, CH, 2.4, .42, .12); z = c_
    if c_ > a_: A.garden(hm, k, hb, hs, a_, c_ - a_, q_, hr, 0); hanggreen(a_); O = hb.out((a_ + c_) / 2, q_ + .02); O = np.concatenate([O, O[:1]]); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(O, axis=0), axis=1))]; hm.grid(np.stack([np.c_[O, 0 * u + a_ + .1], np.c_[O, 0 * u + c_ - .1]], 1), GW, uv=np.stack([np.c_[u, 0 * u], np.c_[u, 0 * u + 12]], 1), smooth=False)
for c_ in np.arange(4) * pi / 2 + .3:
    ac, hw = lambda u, c_=c_: c_ + .55 * (1 - u), lambda u: .44 * sin(pi * min(1, .12 + .84 * (1 - u)))**.8 + .02
    u, q = np.linspace(0, 1, 48), np.linspace(-1, 1, 41); wd = np.array([hw(v) for v in u]); zz = 224 + 124 * u; fold = lambda w: pleats(w / .46, q, 5, .55); aa = np.array([ac(v) for v in u])[:, None] + wd[:, None] * q[None]; r = np.array([hp(min(v, ZT)) for v in zz])[:, None] + 1.2 + 1.4 * (1 - u[:, None])**4 + 1.3 * (1 - q[None]**2) * np.minimum(1, wd * 2.2)[:, None]; sh = lambda r: np.stack([np.cos(aa) * r, np.sin(aa) * r, zz[:, None] + 0 * aa], -1); P, Q = sh(r + .9 * (.25 + .75 * (1 - q[None]**4)) + fold(wd)), sh(r)
    hm.grid(P, W, smooth=True, flip=True); hm.grid(Q, W, smooth=True)
    for e in (0, -1): hm.tube((P[:, e] + Q[:, e]) / 2, .24, W, 6); hm.tube(Q[2:-2, e], .06, LT, 4)
    u = np.linspace(.04, .90, 40); zz = 224 + 124 * u; r = np.array([hp(min(q, ZT)) + 2.1 + 1.4 * (1 - v)**4 + 1.3 * min(1, hw(v) * 2.2) + .55 * (hw(v) / .46)**.8 for q, v in zip(zz, u)]); a = np.array([ac(v) for v in u]); rad = np.stack([np.cos(a), np.sin(a), 0 * a], 1); p = rad * r[:, None] + np.stack([0 * a, 0 * a, zz], 1); w = np.sin(u * pi / .94)[:, None] * .42 + .06; hm.sweep(p, [(-1, .02), (1, .02), (1, .05), (-1, .05)], BZ, scale=np.c_[w, 0 * w + 1], up=rad, smooth=False); hm.tube(p + rad * .09, .10, LT, 4)      # a bronze line with light on the back of each shell, as on the ribs below
body = A.done(hm, 'hang_joint_body', k, hs, 0, 1)      # 0: the light plants. The camera stays 160 m away, most of the time 400 m
hm2 = Mesh(); q = np.linspace(L.JOINT_Z + 3, 218, 6); A.walls(hm2, np.array([A.ring_xy(hp(z), 48) for z in q]), q, k['gl2']); [A.lip(hm2, A.ring_xy(hp(z), 48), z - .2, .35, .4, W, glow=LT) for z in q]
for r, z, h in ((1.65, L.JOINT_Z + .2, .7), (1.9, L.JOINT_Z + 1.1, .8), (2.3, L.JOINT_Z + 2.1, 1.0)): hm2.revolve([(0, z), (r, z), (r + .15, z + .15), (r + .15, z + h - .15), (r, z + h), (0, z + h)], GD if r != 1.9 else W, n=40)
hm2.make('hang_tip', C).parent = hang; b = inst(body, (0, 0, 0), 0, 1, C); b.parent = hang
fr = np.arange(int(L.T_LOCK * 30) - 66, int(L.T_LOCK * 30) + 40) / 1.0; tt = fr / L.FPS; u = np.clip((tt - L.T_LOCK + 2.0) / 2.0, 0, 1); drop = 13.0 * (1 - u)**1.55 + np.where(tt > L.T_LOCK, -.22 * np.exp(-(tt - L.T_LOCK) * 7) * np.sin((tt - L.T_LOCK) * 26), 0); look.curves(hang, 'location', fr, np.stack([0 * fr, 0 * fr, drop], 1))
# where it meets the ring: a deck with one glass floor between two stone lips and a flowering rim
cm, cs = Mesh(), A.Site(); O = np.array([A.ring_xy(17.9, 96), A.ring_xy(18.1, 96)]); zz = np.array([338., 342.]); A.walls(cm, O, zz, HS); A.fins(cm, O, zz, CH, 1.5, .55, .12)
cm.revolve([(15.2, 346), (19.3, 346), (20.0, 345.7), (20.3, 345.0), (20.1, 344.2), (19.3, 343.2), (18.5, 342.4), (17.9, 342.0)], W, n=96); cm.revolve([(17.8, 338.0), (19.35, 338.0), (19.5, 338.4), (19.85, 338.45), (20.0, 338.1), (19.7, 337.0), (18.7, 335.3), (17.6, 334.3), (17.0, 334.0), (16.8, 337)], W, n=96); cm.revolve([(17.1, 333.95), (18.4, 334.9)], LT, n=64); cm.revolve([(18.45, 342.25), (18.95, 342.75)], LT, n=64)
for i in range(96): a = (i + random.uniform(-.4, .4)) * 2 * pi / 96; r = random.uniform(18.75, 19.2); cs.add(random.choice(('bush_magenta', 'bush_white', 'bush_coral') if sin(3 * a) + .5 * sin(7 * a) > -.1 else ('bush', 'bush_white')), (r * cos(a), r * sin(a), 338.05), random.uniform(.75, 1.15))
for i in range(64): a = (i + random.uniform(-.4, .4)) * 2 * pi / 64; cs.add('vine_flower' if sin(3 * a) + .5 * sin(7 * a) > .2 else 'vine', (19.95 * cos(a), 19.95 * sin(a), 338.45), random.uniform(.30, .75), a - pi / 2)
cs.flush(C, PL, 'collar', far=True); cm.make('collar', C)
# petals: two flowers, joined tip to tip, that open just after the lock. A thin skin over a spine and side ribs, like a leaf, on a hinge with a lever
PK, NV = dict(), 9
def petal_(t):
    """Taut translucent skin. Seen against the sun it glows, and the ribs behind it show as veins. White at the foot, blushing toward the tip."""
    x, s_, _ = t.uv().xyz(); ax = x.abs(); q = (s_ - ax ** 1.5 * .17) * NV; e = (q.frac() - .5).abs() * -1 + .5; near = dist(t).step(60, 170, 1, 0); fine = ((q * 4).frac() - .5).abs() * -1 + .5; vein = e.step(.03, .10, 1, 0).max(ax.step(.02, .055, 1, 0)); n = t.noise(t.vec(x * 3, s_ * 9, t.rand() * 9), 1, 4, .6)
    c = t.mix((s_ * 1.30 - .25 + (n - .5) * .3 + ax * .16).clamp() ** 1.25, (.85, .81, .75), (.87, .31, .44)); c = t.mix(s_.step(.16, .0) * .55, c, (.62, .70, .34)); c = c.scale((1 - vein * .22) * (1 - fine.step(.02, .08, 1, 0) * near * .10) * (n * .16 + .92)); nr = t.bump(e.step(0, .5) * 1.0, .16, .55)
    return t.mixs(.42 + 0, t.pbr(c, n * .15 + .34, normal=nr, spec=.45), t.node('BsdfTranslucent', Color=c.vmul((1.08, .98, .90)), Normal=nr))
PT = material('PetalSkin', petal_)
def petal(ln, wd, seed, garden):
    c = hidden(f'petal{seed}'); m = Mesh(); nt, nq = 44, 21; t = np.linspace(0, 1, nt)[:, None]; q = np.linspace(-1, 1, nq)[None]; prof = lambda t: wd * np.sin(np.clip(t, 0, 1)**.72 * pi * .97 + .03)**.75 * (1 - t * .15) * np.sqrt(np.clip(1 - t**9, 0, 1)) + .03
    def at(q, t): w = prof(t); return np.stack([q * w * np.ones_like(t), .20 * ln * np.sin(t * pi * .62) - 1.5 * q**2 * w / wd + .10 * ln * t**3, t * ln * (1 - .06 * q**2)], -1)
    def nrm(q, t): e = 1e-3; a = at(q, np.minimum(t + e, 1)) - at(q, t - e); b = at(q + e, t) - at(q - e, t); v = np.cross(b, a); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)      # points to the inner side
    P = at(q, t); m.grid(P, PT, uv=np.stack([q * np.ones_like(t), t * np.ones_like(q)], -1)); down = 1 if nrm(np.array([0.]), np.array([.5]))[0, 1] > 0 else -1      # down: the outer side, which faces the ground when the flower is open
    rim = np.concatenate([P[:, 0], P[::-1, -1][1:]]); tr = np.r_[t[:, 0], t[::-1, 0][1:]]; m.tube(rim, .10 - .055 * tr, EW, 7, cap=False)
    x = np.linspace(.02, .985, 40); s0 = at(0 * x, x) + nrm(0 * x, x) * down * (.34 * (1 - x) + .05)[:, None]; m.sweep(s0, [(-.16, -.30), (-.07, .30), (.07, .30), (.16, -.30), (.10, -.42), (-.10, -.42)], EW, scale=(1.25 - 1.0 * x)[:, None], up=-nrm(0 * x, x) * down); m.tube(s0 + nrm(0 * x, x) * down * (.50 * (1.25 - 1.0 * x))[:, None], .030, LT, 4)
    for i in range(1, NV):      # side ribs under the skin, in the places where the shader draws its veins
        for sg in (-1, 1):
            a = np.linspace(0, .985, 12); tt = i / NV + a**1.5 * .17; ok = tt < .985; a, tt = a[ok], tt[ok]
            if len(a) > 3: m.tube(at(a * sg, tt) + nrm(a * sg, tt) * down * .10, np.linspace(.085, .035, len(a)) * (1.1 - .4 * i / NV), EW, 5, cap=False)
    m.tube([(-1.25, 0, 0), (1.25, 0, 0)], .34, SS, 14); [m.tube([(x - .09, 0, 0), (x + .09, 0, 0)], .46, CH, 14) for x in (-.95, .95)]; m.tube([(0, 0, .1), (0, -.55, -1.9)], [.30, .17], EW, 8); m.ball((0, -.55, -1.95), .36, CH, 12)      # hinge drum and the lever that turns it
    if garden:      # a planted hollow in the lower part of the leaf, held by a bronze edge
        a = np.linspace(0, 2 * pi, 40, endpoint=False); tq = .245 + .155 * np.cos(a); qq = .46 * np.sin(a) * (1 - .25 * np.cos(a)); O = at(qq, tq) - nrm(qq, tq) * down * .10; m.tube(O, .075, BZ, 5, closed=True); G = np.stack([at(qq * f, .245 + (tq - .245) * f) - nrm(qq * f, .245 + (tq - .245) * f) * down * .06 for f in (1, .5, .02)], 1); m.grid(G, SO, cu=True)
    m.make('petal', c)
    if garden:
        S = A.Site(); lean = radians(62); R = np.array([[1, 0, 0], [0, cos(lean), sin(lean)], [0, -sin(lean), cos(lean)]])      # the plants stand upright when the flower is open
        for i in range(60): a, f = random.uniform(0, 2 * pi), sqrt(random.random()) * .95; tq = .245 + .155 * cos(a) * f; qq = .46 * sin(a) * (1 - .25 * cos(a)) * f; S.add(random.choice(('bush', 'bush_magenta', 'bush_magenta', 'bush_coral', 'bush_coral', 'bush_white') if f < .82 else ('bush', 'bush', 'fern', 'bush_coral')), tuple(R @ (at(np.array([qq]), np.array([tq]))[0] - nrm(np.array([qq]), np.array([tq]))[0] * down * .02)), random.uniform(.55, .95))
        g = [(PL[n + '_far' if n + '_far' in PL else n], (a := np.array(b))[:, :3], a[:, 3], a[:, 4]) for n, b in S.p.items()]; bake(f'petal{seed}_plants', g, c, 5).rotation_euler = (lean, 0, 0)
    return c
pa, pb, pc_ = petal(25, 5.6, 1, True), petal(17, 4.4, 2, False), petal(25, 5.6, 3, False)      # the flower of the hanging tower opens downward, so its leaves carry no plants
def flower(z0, r0, sign, parent=None, T0=L.T_LOCK, slow=1.9, big=None):
    F = np.arange(int(T0 * 30) - 4, int(T0 * 30) + 120)
    for lay, (pc, nn, off, clo, op, dl) in enumerate(((big or pa, 9, 0, 3, 68, .0), (pb, 9, 20, 8, 38, .22))):
        for j in range(nn):
            a = radians(j * 360 / nn + off + (10 if sign < 0 else 0)); piv = put('piv', None, C, (r0 * cos(a), r0 * sin(a), z0)); piv.parent = parent; piv.rotation_mode = 'XYZ'; o = inst(pc, (0, 0, 0), 0, 1, C); o.parent = piv
            t0 = T0 + .12 + dl + .035 * ((j * 4) % nn); x = np.clip((F / L.FPS - t0) / slow, 0, 1); e = 1 - (1 - x)**3.2 * np.cos(x * 3.0); ang_ = np.radians(clo + (op - clo) * e); rx = ang_ if sign > 0 else pi - ang_       # local +Y points outward after the heading turn
            look.curves(piv, 'rotation_euler', F, np.stack([-rx if sign > 0 else -rx, 0 * rx, np.full(len(F), a - pi / 2)], 1))
flower(164, 11.4, 1, None, L.T_BLOOM, 2.6); flower(246, 11.6, -1, hang, big=pc_)      # the lower flower opens for the camera, the upper one after the lock
mc = Mesh(); S = A.Site(); mc.revolve([(ro(163) - .3, 162.6), (12.0, 162.7), (12.25, 163.1), (12.25, 163.6), (12.05, 163.85), (11.75, 163.85), (11.65, 163.6)], EW, n=96); mc.revolve([(11.7, 163.7), (ro(164) - .05, 163.75)], SO, n=96)      # the ring that carries the hinges, with brackets, struts and a wreath of plants
for i in range(36): a = i * pi / 18; c_, s_ = cos(a), sin(a); mc.tube([(c_ * (ro(159.5) + .1), s_ * (ro(159.5) + .1), 159.6), (c_ * 12.05, s_ * 12.05, 162.8)], .085, CH, 6)
for i in range(70): a = random.uniform(0, 2 * pi); r = random.uniform(11.6, 12.1); S.add(random.choice(('bush', 'bush_magenta', 'bush_white', 'fern')), (r * cos(a), r * sin(a), 163.75), random.uniform(.5, .9))
for i in range(26): a = random.uniform(0, 2 * pi); S.add('vine', (12.25 * cos(a), 12.25 * sin(a), 163.7), random.uniform(.5, .95), a - pi / 2)
S.flush(C, PL, 'wreath', far=True); mc.make('hinge_ring', C)
mt = Mesh(); mt.revolve([(ro(159) - .1, 159.0), (6.9, 159.0), (6.7, 159.25), (6.7, 159.75), (6.9, 159.9), (7.0, 159.4), (ro(159) - .1, 159.4)], EW, n=64); mt.make('top_deck', C)
# the join: a bright core, a pulse lamp and a ring of light racing outward
core_m = material('Core', lambda t: t.emit((1, .80, .50), t.group(_g := core._group('CoreT', lambda t: (lambda x: (x < 0) * ((x * 2.2).exp() * 34 + 3) + (x > 0) * ((x * -3.4).exp() * 420 + 26))(t.time() - L.T_LOCK)))), fog=False)
m = Mesh(); m.ball((0, 0, L.JOINT_Z + .05), .85, core_m, 20); [m.tube([(1.45 * cos(a), 1.45 * sin(a), L.JOINT_Z - .4), (1.45 * cos(a), 1.45 * sin(a), L.JOINT_Z + .5)], .10, GD, 6) for a in np.arange(12) * pi / 6]; m.make('core', C)
l = D.lights.new('Pulse', 'POINT'); l.color = (1, .74, .42); l.shadow_soft_size = 2.5; o = put('Pulse', l, C, (0, -4.5, L.JOINT_Z)); f = np.arange(int(L.T_LOCK * 30) - 90, 961); x = f / L.FPS - L.T_LOCK; look.curves(l, 'energy', f, np.where(x < 0, 26000 * np.exp(np.minimum(x, 0) * 2), 900000 * np.exp(-np.maximum(x, 0) * 2.6) + 60000)[:, None])
# the ring is a thin sheet of glowing air: bright seen from the side, almost nothing seen from above, else it leaves a brown stain on water and trees
wm = material('Shock', lambda t: (lambda r, age: t.add(t.node('BsdfTransparent'), t.emit((1, .90, .72), r.step(.90, .985) ** 2 * r.step(.985, 1, 1, 0) * (age * -1.5).exp() * .42 * t.inc().xyz()[2].abs().max(.07) ** -1.3 * t.inc().xyz()[2].abs().step(.0, .05))))(t.ob().length(), (t.time() - L.T_LOCK).max(0)), fog=False)
m = Mesh(); m.grid(np.stack([np.c_[A.ring_xy(r, 128), np.zeros(128)] for r in np.linspace(.8, 1.0, 9)], 1), wm, cu=True); o = m.make('shock', C, (0, 0, L.JOINT_Z)); f = np.arange(int(L.T_LOCK * 30) - 3, 961); r = np.maximum((f / L.FPS - L.T_LOCK) * L.WAVE_V, .01); look.curves(o, 'scale', f, np.stack([r, r, np.ones(len(f))], 1)); look.curves(o, 'hide_render', f, ((f / L.FPS < L.T_LOCK) | (f / L.FPS > L.T_LOCK + 4)).astype(float)[:, None])
save('joint')
