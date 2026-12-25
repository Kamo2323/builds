"""3D standing-wave forms, the logo relief, and the two hold-to-talk keycaps."""
import numpy as np
from PIL import Image, ImageDraw

import targets as T
import wren_form as W


def _sphere_dirs(n, rng):
    v = rng.normal(size=(n, 3))
    return v / np.linalg.norm(v, axis=1)[:, None]


def _nodal_field(v):
    """A Chladni figure wrapped round a sphere: the sum of two spherical harmonics."""
    from scipy.special import sph_harm_y
    theta = np.arccos(np.clip(v[:, 1], -1, 1))
    phi = np.arctan2(v[:, 2], v[:, 0])
    return sph_harm_y(7, 4, theta, phi).real + 0.75 * sph_harm_y(5, 2, theta, phi + 0.6).real


def lace_sphere(n, rng, centre=(0, 5.0, 0), radius=4.7, width=0.030):
    """Grains gathered on the nodal lines, so the figure is open lace you can see through."""
    out, have = [], 0
    while have < n:
        v = _sphere_dirs(400_000, rng)
        f = _nodal_field(v)
        # tangent gradient, to give every line the same width
        a = np.cross(v, [0.0, 1.0, 0.0])
        a /= np.maximum(np.linalg.norm(a, axis=1), 1e-6)[:, None]
        b = np.cross(v, a)
        e = 2e-3
        ga = (_nodal_field((v + a * e) / np.linalg.norm(v + a * e, axis=1)[:, None]) - f) / e
        gb = (_nodal_field((v + b * e) / np.linalg.norm(v + b * e, axis=1)[:, None]) - f) / e
        d = np.abs(f) / np.maximum(np.hypot(ga, gb), 1e-6)
        keep = v[d < width]
        lift = _nodal_field(keep)
        r = radius + rng.normal(0, 0.055, len(keep)) + lift
        out.append(keep * r[:, None])
        have += len(keep)
    return (np.concatenate(out)[:n] + centre).astype("f4")


def rope_knot(n, rng, centre=(0, 5.0, 0), major=3.7, p=2, q=3, strands=5):
    """A (2,3) torus knot laid from fine twisted cords of grains."""
    u = rng.uniform(0, 2 * np.pi, n)

    def curve(u):
        r = major * (1 + 0.42 * np.cos(q * u))
        return np.stack([r * np.cos(p * u), 0.55 * major * np.sin(q * u), r * np.sin(p * u)], 1)

    c = curve(u)
    d = curve(u + 1e-3) - c
    d /= np.linalg.norm(d, axis=1)[:, None]
    a = np.cross(d, [0, 1.0, 0])
    a /= np.maximum(np.linalg.norm(a, axis=1), 1e-6)[:, None]
    b = np.cross(d, a)
    k = rng.integers(0, strands, n)
    ang = k * 2 * np.pi / strands + u * 9.0
    pts = c + (a * np.cos(ang)[:, None] + b * np.sin(ang)[:, None]) * 0.82
    pts += rng.normal(0, 0.062, (n, 3))
    return (pts + centre).astype("f4")


BLOOM_AXIS = np.array([0.0, np.cos(0.95), np.sin(0.95)])


def bloom(n, rng, centre=(0, 5.0, 0)):
    """A rosette of petal outlines, tipped toward the camera: the birthday figure."""
    layers = [(6.1, 6, 0.0, -0.9), (4.9, 6, 0.52, -0.2), (3.7, 5, 0.2, 0.55), (2.5, 5, 0.83, 1.25), (1.35, 4, 0.1, 1.75)]
    w = np.array([l[0] for l in layers])
    which = rng.choice(len(layers), n, p=w / w.sum())
    out = np.zeros((n, 3))
    for i, (rad, k, turn, h) in enumerate(layers):
        m = which == i
        c = int(m.sum())
        t = rng.uniform(0, 2 * np.pi, c)
        ring = rng.choice([1.0, 0.82, 0.64], c, p=[0.52, 0.29, 0.19])
        petal = np.abs(np.sin((t + turn) * k / 2.0)) ** 0.55
        r = rad * ring * (0.42 + 0.58 * petal)
        y = h + 1.15 * (r / rad) ** 3 * petal - 0.6
        veins = rng.random(c) < 0.10
        tv = (np.round((t[veins] + turn) * k / (2 * np.pi) - 0.5) + 0.5) * 2 * np.pi / k - turn
        t[veins] = tv
        r[veins] = rad * rng.uniform(0.15, 0.95, int(veins.sum()))
        y[veins] = h + 1.15 * (r[veins] / rad) ** 3 - 0.6
        out[m] = np.stack([r * np.cos(t), y, r * np.sin(t)], 1)
    out += rng.normal(0, 0.042, (n, 3))
    # tip the flower's own axis from straight up to BLOOM_AXIS
    ang = 0.95
    rot = np.array([[1, 0, 0], [0, np.cos(ang), -np.sin(ang)], [0, np.sin(ang), np.cos(ang)]])
    return (out @ rot.T + centre).astype("f4")


def logo_mask(px=2048):
    """Wren's mark from public/wren.svg as three masks on the 1024 grid: tile, bird, wing."""
    k = px / 1024.0

    def u(x, y):
        return ((112 + 12.5 * x) * k, (112 + 12.5 * y) * k)

    def circle(d, cx, cy, r, fill):
        d.ellipse([*u(cx - r, cy - r), *u(cx + r, cy + r)], fill=fill)

    def quad(a, c, b, n=24):
        t = np.linspace(0, 1, n)[:, None]
        pts = (1 - t) ** 2 * np.array(a) + 2 * (1 - t) * t * np.array(c) + t ** 2 * np.array(b)
        return [u(*p) for p in pts]

    tile = Image.new("L", (px, px), 0)
    ImageDraw.Draw(tile).rounded_rectangle([32 * k, 32 * k, 992 * k, 992 * k], radius=216 * k, fill=255)
    bird = Image.new("L", (px, px), 0)
    d = ImageDraw.Draw(bird)
    circle(d, 30, 38, 15.5, 255)
    circle(d, 42.5, 27, 9.8, 255)
    d.polygon([u(33, 26), u(42, 17.5), u(45, 37)], fill=255)
    d.polygon(quad((51.2, 23.4), (56, 24.6), (60, 27.6)) + quad((60, 27.6), (55.6, 28.2), (51.2, 29.4)), fill=255)
    d.polygon([u(16.5, 36), u(7.8, 15.2), u(9.6, 12.2), u(12.2, 11.0), u(14.6, 11.8), u(27, 29)], fill=255)
    for a, b in (((26.5, 52), (25, 57.5)), ((34.5, 52.5), (34.5, 57.5))):
        d.line([u(*a), u(*b)], fill=255, width=int(3 * 12.5 * k))
        circle(d, *b, 1.5, 255)
    circle(d, 45.6, 24.8, 2.2, 0)
    wing = Image.new("L", (px, px), 0)
    ImageDraw.Draw(wing).polygon(quad((18.5, 38.5), (27, 30.5), (40.5, 34.5)) + quad((40.5, 34.5), (33.5, 46), (18.5, 38.5)), fill=255)
    return [np.asarray(m, np.float32) / 255 for m in (tile, bird, wing)]


def logo_points(n, rng, centre, size):
    """Grain targets for the mark: violet tile, raised white bird, lavender wing."""
    tile, bird, wing = logo_mask()
    ppu = tile.shape[0] / size
    ground = tile * (1 - bird)
    n_bird = int(n * 0.45)
    n_wing = int(n * 0.06)
    n_tile = n - n_bird - n_wing
    a, _ = T.sample_mask(ground, ppu, n_tile, rng, slope=0.5, cap_h=0.10, edge_bias=0.1)
    b, _ = T.sample_mask(bird * (1 - wing), ppu, n_bird, rng, slope=0.8, cap_h=0.40)
    c, _ = T.sample_mask(wing, ppu, n_wing, rng, slope=0.8, cap_h=0.30)
    b[:, 1] += 0.12
    c[:, 1] += 0.36
    pts = np.concatenate([a, b, c])
    pts[:, 0] += centre[0]
    pts[:, 2] += centre[1]
    code = np.concatenate([np.full(n_tile, W.TILE), np.full(n_bird, W.LIGHT), np.full(n_wing, W.SPARK)])
    return pts, code


def rounded_box(half, radius, seg=10, dish=0.0):
    """Triangle mesh for a keycap. Returns interleaved pos(3) normal(3) uv(2); uv<0 off the top face."""
    half = np.array(half, float)
    inner = half - radius
    faces = []
    for axis in range(3):
        for sign in (-1.0, 1.0):
            o = [i for i in range(3) if i != axis]
            # subdivide where the corners curve, one span across the flat middle
            def line(k):
                edge = np.linspace(0, radius, seg)
                return np.unique(np.concatenate([-half[k] + edge, np.linspace(-inner[k], inner[k], 24), half[k] - edge[::-1]]))
            a, b = line(o[0]), line(o[1])
            A, B = np.meshgrid(a, b, indexing="ij")
            P = np.zeros(A.shape + (3,))
            P[..., axis] = sign * half[axis]
            P[..., o[0]] = A
            P[..., o[1]] = B
            C = np.clip(P, -inner, inner)
            N = P - C
            N /= np.linalg.norm(N, axis=-1)[..., None]
            Q = C + N * radius
            top = axis == 1 and sign > 0
            if top and dish:
                r2 = (Q[..., 0] / half[0]) ** 2 + (Q[..., 2] / half[2]) ** 2
                Q[..., 1] -= dish * np.clip(1 - r2, 0, 1)
            uv = np.full(A.shape + (2,), -1.0)
            if top:
                uv[..., 0] = Q[..., 0] / (2 * half[0]) + 0.5
                uv[..., 1] = Q[..., 2] / (2 * half[2]) + 0.5
            V = np.concatenate([Q, N, uv], -1)
            for i in range(len(a) - 1):
                for j in range(len(b) - 1):
                    q = (V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1])
                    faces += [q[0], q[1], q[2], q[0], q[2], q[3]]
    return np.array(faces, "f4")


def legend(kind, size=(2.8, 2.8), px=256):
    """Key legend mask, matching the Mac keys on Wren's own demo poster."""
    w, h = int(size[0] * px), int(size[1] * px)
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    f = T.font(int(px * 0.56), 560)
    m = int(px * 0.36)
    lw = int(px * 0.045)
    if kind == "fn":
        tw = d.textlength("fn", font=f)
        d.text((w - m - tw, m * 0.8), "fn", font=f, fill=255)
        r = int(px * 0.27)
        cx, cy = m + r, h - m - r
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=255, width=lw)
        d.ellipse([cx - r * 0.45, cy - r, cx + r * 0.45, cy + r], outline=255, width=lw)
        d.line([cx - r, cy, cx + r, cy], fill=255, width=lw)
    else:
        tw = d.textlength("control", font=f)
        d.text((w - m - tw, h - m - px * 0.56), "control", font=f, fill=255)
        cx, cy, s = w - m - int(px * 0.2), m + int(px * 0.2), int(px * 0.2)
        d.line([(cx - s, cy + s * 0.55), (cx, cy - s * 0.55), (cx + s, cy + s * 0.55)], fill=255, width=lw + 3, joint="curve")
    return img
