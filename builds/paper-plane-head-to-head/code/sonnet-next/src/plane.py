"""The paper dart: folded geometry plus the flutter that deforms it each frame.

Local frame: +Z nose, +Y up, +X right. paperMaterial() in materials.slang uses the
same rest coordinates to draw creases and the extra layers of folded paper.
"""
import numpy as np

NOSE_Z, TAIL_Z, HALF_SPAN, KEEL = 0.150, -0.140, 0.098, 0.034


def _grid_indices(ns, nw, base):
    a = (np.arange(ns - 1)[:, None] * nw + np.arange(nw - 1)[None, :]).ravel() + base
    return np.stack([a, a + nw, a + 1, a + 1, a + nw, a + nw + 1], -1).ravel()


class PaperPlane:
    def __init__(self):
        verts, attr, idx, info = [], [], [], []
        base = 0
        ns = 72
        for side in (-1.0, 1.0):
            # wing, with dihedral, camber, a pressed crease and an upturned tip fold
            nw = 34
            s = np.linspace(0, 1, ns)
            w = np.linspace(0, 1, nw)
            S, W = np.meshgrid(s, w, indexing="ij")
            z = NOSE_Z + (TAIL_Z - NOSE_Z) * S
            x = side * (0.0036 * S + (HALF_SPAN - 0.0036) * S * W)
            y = 0.017 * S * W + 0.0045 * np.sin(np.pi * W) * S
            y += np.clip(W - 0.86, 0, 1) * HALF_SPAN * S * 0.62
            # each fold edge leaves a small step in the surface
            y += 0.0011 * S * np.clip((W - 0.64) / 0.03, 0, 1) - 0.0008 * S * np.clip((W - 0.31) / 0.03, 0, 1)
            # the sheet is never perfectly flat
            y += 0.0007 * np.sin(S * 7.0 + side * 1.9) * np.sin(W * 4.0 + side) * S
            # trailing edge dips and rises slightly
            z = z + 0.004 * np.sin(W * 3.2 + side) * np.clip((S - 0.9) / 0.1, 0, 1)
            verts.append(np.stack([x, y, z], -1).reshape(-1, 3))
            attr.append(np.stack([x, y, z, np.zeros_like(x)], -1).reshape(-1, 4))
            idx.append(_grid_indices(ns, nw, base))
            info.append(np.stack([S, W, np.full_like(S, side), np.zeros_like(S)], -1).reshape(-1, 4))
            base += ns * nw
            # keel panel
            nk = 12
            k = np.linspace(0, 1, nk)
            S, K = np.meshgrid(s, k, indexing="ij")
            z = NOSE_Z + (TAIL_Z - NOSE_Z) * S
            y = -KEEL * S * (1 - K)
            x = side * (0.0004 + 0.0032 * S * K + 0.0012 * np.sin(np.pi * K) * S)
            verts.append(np.stack([x, y, z], -1).reshape(-1, 3))
            attr.append(np.stack([x, y, z, np.ones_like(x)], -1).reshape(-1, 4))
            idx.append(_grid_indices(ns, nk, base))
            info.append(np.stack([S, K, np.full_like(S, side), np.ones_like(S)], -1).reshape(-1, 4))
            base += ns * nk
        self.rest = np.concatenate(verts).astype(np.float64)
        self.attr = np.concatenate(attr).astype(np.float32)
        self.info = np.concatenate(info).astype(np.float64)
        self.indices = np.concatenate(idx).astype(np.uint32)

    def deform(self, t, amp):
        """Flutter: trailing edges and tips shiver, the whole wing flexes a little."""
        v = self.rest.copy()
        S, W, side, keel = self.info.T
        wing = 1.0 - keel
        x, z = v[:, 0], v[:, 2]
        lever = (S ** 1.6) * (W ** 1.3)
        ripple = 0.62 * np.sin(2 * np.pi * 12.7 * t + z * 38 + side * 1.4) + \
                 0.38 * np.sin(2 * np.pi * 19.3 * t + x * 55 + z * 21 - side)
        flex = np.sin(2 * np.pi * 6.1 * t + side * 0.8)
        v[:, 1] += wing * amp * (lever * ripple * 1.2 + 0.55 * (W ** 2) * S * flex)
        v[:, 0] += keel * amp * 0.25 * S * np.sin(2 * np.pi * 8.2 * t + z * 30)
        return v

    def normals(self, v):
        tri = self.indices.reshape(-1, 3)
        a, b, c = v[tri[:, 0]], v[tri[:, 1]], v[tri[:, 2]]
        fn = np.cross(b - a, c - a)
        # keep every face pointing the same way as "up" (wings) or "outward" (keel)
        cen = (a + b + c) / 3
        is_keel = self.attr[tri[:, 0], 3] > 0.5
        side = np.where(self.info[tri[:, 0], 2] > 0, 1.0, -1.0)
        flip = np.where(is_keel, fn[:, 0] * side < 0, fn[:, 1] < 0)
        fn[flip] *= -1
        n = np.zeros_like(v)
        for k in range(3):
            np.add.at(n, tri[:, k], fn)
        length = np.linalg.norm(n, axis=1, keepdims=True)
        n = np.where(length > 1e-12, n / np.maximum(length, 1e-12), np.array([0.0, 1.0, 0.0]))
        return n
