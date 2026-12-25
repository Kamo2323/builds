"""Dry grass tufts, river reeds and desert shrubs, generated blade by blade."""
import numpy as np

SEG = 7


class Tufts:
    """A set of grass blades that can be re-posed for any wind strength."""

    def __init__(self, rng, tufts):
        """tufts: list of (x, y, z, radius, length, blades, width)."""
        base, lean, length, bend, width, phase = [], [], [], [], [], []
        for x, y, z, radius, ln, count, wd in tufts:
            a = rng.uniform(0, 6.283, count)
            r = radius * np.sqrt(rng.random(count))
            base.append(np.stack([x + r * np.cos(a), np.full(count, y), z + r * np.sin(a)], 1))
            d = a + rng.normal(0, 0.7, count)
            lean.append(np.stack([np.cos(d), np.zeros(count), np.sin(d)], 1))
            length.append(ln * rng.uniform(0.35, 1.15, count))
            bend.append(rng.uniform(0.08, 0.75, count) * (0.4 + r / max(radius, 1e-6) * 0.8))
            width.append(wd * rng.uniform(0.6, 1.4, count))
            phase.append(rng.uniform(0, 6.283, count))
        self.base = np.concatenate(base)
        self.lean = np.concatenate(lean)
        self.length = np.concatenate(length)
        self.bend = np.concatenate(bend)
        self.width = np.concatenate(width)
        self.phase = np.concatenate(phase)
        n = len(self.length)
        k = np.arange(SEG - 1)
        quad = np.stack([2 * k, 2 * k + 1, 2 * k + 2, 2 * k + 1, 2 * k + 3, 2 * k + 2], 1).ravel()
        self.indices = (np.arange(n)[:, None] * SEG * 2 + quad[None, :]).ravel().astype(np.uint32)

    def pose(self, t=0.0, wind=0.0):
        n = len(self.length)
        s = np.linspace(0, 1, SEG)[None, :, None]
        up = np.array([0.0, 1.0, 0.0])
        L = self.length[:, None, None]
        b = self.bend[:, None, None]
        lean = self.lean[:, None, :]
        flap = 1.0 + 0.35 * np.sin(t * 12.0 + self.phase) + 0.2 * np.sin(t * 27.0 + self.phase * 2.3)
        w = (wind * flap)[:, None, None]
        wdir = np.array([-0.15, 0.0, 1.0])
        p = self.base[:, None, :] + up * L * (s - 0.38 * b * s ** 2 - 0.30 * np.minimum(w, 1.2) * s ** 2) \
            + lean * L * b * s ** 2 * 0.95 + wdir * L * w * s ** 2 * 0.75
        tangent = np.gradient(p, axis=1)
        side = np.cross(lean, up)
        half = self.width[:, None, None] * 0.5 * (1.0 - 0.92 * s ** 1.6)
        left = p - side * half
        right = p + side * half
        verts = np.stack([left, right], 2).reshape(n * SEG * 2, 3)
        nrm = np.cross(np.broadcast_to(side, p.shape), tangent)
        nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=2, keepdims=True), 1e-9)
        normals = np.repeat(nrm[:, :, None, :], 2, 2).reshape(n * SEG * 2, 3)
        return verts.astype(np.float32), normals.astype(np.float32)


def shrub(rng, leaves=2600):
    """A unit-radius desert bush: thousands of little leaves on a lumpy dome."""
    d = rng.normal(0, 1, (leaves, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    d[:, 1] = np.abs(d[:, 1]) - 0.12
    lumps = rng.normal(0, 1, (7, 3))
    lumps /= np.linalg.norm(lumps, axis=1, keepdims=True)
    swell = 0.72 + 0.42 * np.max(np.clip(d @ lumps.T, 0, 1) ** 4, axis=1)
    r = swell * rng.uniform(0.35, 1.0, leaves) ** 0.35
    c = d * r[:, None] * np.array([1.0, 0.85, 1.0])
    u = rng.normal(0, 1, (leaves, 3))
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(u, rng.normal(0, 1, (leaves, 3)))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    size = rng.uniform(0.045, 0.095, leaves)[:, None]
    verts = np.stack([c + u * size, c + v * size * 0.45, c - u * size, c - v * size * 0.45], 1)
    n = np.cross(u, v)
    normals = np.repeat(n[:, None, :], 4, 1)
    base = np.arange(leaves)[:, None] * 4
    idx = (base + np.array([0, 1, 2, 0, 2, 3])[None, :]).ravel()
    return verts.reshape(-1, 3).astype(np.float32), normals.reshape(-1, 3).astype(np.float32), idx.astype(np.uint32)
