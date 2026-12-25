"""PC2 point caches: every simulation writes one, the Mesh Cache modifier plays it back."""
import struct

import numpy as np


def write(path, samples, start_frame):
    """samples: float array (n_frames, n_points, 3)."""
    samples = np.asarray(samples, dtype="<f4")
    n_frames, n_points = samples.shape[0], samples.shape[1]
    with open(path, "wb") as f:
        f.write(b"POINTCACHE2\x00")
        f.write(struct.pack("<iiffi", 1, n_points, float(start_frame), 1.0, n_frames))
        samples.tofile(f)


class Writer:
    """Streams frames to disk so large caches never sit in RAM."""

    def __init__(self, path, n_points, n_frames, start_frame):
        self.n_points, self.n_frames, self.done = n_points, n_frames, 0
        self.f = open(path, "wb")
        self.f.write(b"POINTCACHE2\x00")
        self.f.write(struct.pack("<iiffi", 1, n_points, float(start_frame), 1.0, n_frames))

    def add(self, pts):
        pts = np.asarray(pts, dtype="<f4").reshape(self.n_points, 3)
        self.f.write(pts.tobytes())
        self.done += 1

    def close(self):
        assert self.done == self.n_frames, (self.done, self.n_frames)
        self.f.close()


def read(path):
    with open(path, "rb") as f:
        head = f.read(32)
        assert head[:11] == b"POINTCACHE2"
        _, n_points, start, _, n_frames = struct.unpack("<iiffi", head[12:])
        data = np.fromfile(f, dtype="<f4")
    return data.reshape(n_frames, n_points, 3), int(start)


def attach(ob, path, start_frame, interpolation="LINEAR"):
    mod = ob.modifiers.new("cache", "MESH_CACHE")
    mod.cache_format = "PC2"
    mod.filepath = str(path)
    mod.frame_start = float(start_frame)
    mod.interpolation = interpolation
    mod.deform_mode = "OVERWRITE"
    mod.forward_axis = "POS_Y"
    mod.up_axis = "POS_Z"
    return mod
