"""Air in the hall: a very thin haze and a few specks of dust. daylight.sky calls build().
HAZE is the share of light the air scatters per metre, 0 is off. DUST is the number of specks, 0 is off."""
from math import cos, sin, tau
from random import Random
import layout as L

HAZE = 0.
DUST = 0
FORWARD = .25                  # dust sends a little more light forward than back
WARM = (1., .955, .885)
# Where the specks float: the middle of the hall near the walk, and the row where the walk ends.
CLOUDS = (((-1.4, 2.4, .7), (2.2, 12., 3.6)), ((2.3, 7.2, .8), (6.0, 9.6, 3.2)))


def build(scene):
    if HAZE > 0: haze()
    if DUST > 0: dust()


def haze():
    import bpy
    from forms import box
    m = bpy.data.materials.new('Air')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new('ShaderNodeOutputMaterial')
    v = t.nodes.new('ShaderNodeVolumeScatter')
    v.inputs['Color'].default_value = (*WARM, 1.)
    v.inputs['Density'].default_value = HAZE
    v.inputs['Anisotropy'].default_value = FORWARD
    t.links.new(v.outputs[0], out.inputs['Volume'])
    # The same density everywhere renders fast. The posts, leads and trees outside make the light in it uneven.
    box('Air', (0, L.LENGTH/2, L.HEIGHT/2), (2*L.HALF-.04, L.LENGTH-.04, L.HEIGHT-.04), m)


def dust():
    """Specks of 0.1 to 0.4 mm. Only sunlight makes them bright enough to see. Groups of them drift their own way."""
    from forms import mat, mesh, stamp
    white = mat('Dust speck', (.86, .83, .77), .9)
    rng = Random(5521)
    groups = 8
    size = [(b[0]-a[0])*(b[1]-a[1])*(b[2]-a[2]) for a, b in CLOUDS]
    for (a, b), share in zip(CLOUDS, size):
        for k in range(groups):
            v, f = [], []
            for _ in range(round(DUST*share/sum(size)/groups)):
                c = [rng.uniform(p, q) for p, q in zip(a, b)]
                r = min(.00040, .00013*rng.lognormvariate(0., .45))
                long = rng.uniform(1., 2.6)             # many are short fibres
                w, n = rng.uniform(0, tau), len(v)
                e = (cos(w), sin(w), rng.uniform(-.6, .6))
                v += [tuple(c[i]+s*r*long*e[i] for i in range(3)) for s in (-1, 1)]
                v += [(c[0]-s*r*e[1], c[1]+s*r*e[0], c[2]) for s in (-1, 1)]
                v += [(c[0], c[1], c[2]+s*r) for s in (-1, 1)]
                f += [(n+i, n+j, n+m) for i in (0, 1) for j in (2, 3) for m in (4, 5)]
            o = mesh('Dust', v, f, white)
            way = rng.uniform(0, tau)
            speed = rng.uniform(.006, .022)             # metres per second
            sway, turn = rng.uniform(.01, .03), rng.uniform(5., 9.)
            for frame in range(-30, L.COUNT+31, 30):
                t = frame/L.FPS
                o.location = (cos(way)*speed*t+sway*sin(tau*t/turn), sin(way)*speed*t+sway*cos(tau*t/turn*.8),
                              -.004*t+sway*.6*sin(tau*t/turn*1.3+k))
                stamp(o, frame, 'location')
